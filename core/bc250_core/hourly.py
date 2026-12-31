# SPDX-License-Identifier: GPL-3.0-or-later
"""An app's hourly check in the background (owner, 07-12-2026: "Startup shortcut + tray", for Nexus Dependencies and
Garbage Remover, which is Win Garbage Remover since 31-12-2026).

The app's install.ps1 puts a shortcut in the user's Startup folder (startup_folder(), as Windows reports it), so the
check starts at sign-in; --uninstall removes it. It runs without a window: run() runs the app's check off the GUI
thread right after the start and then once an hour. When something needs the user, an icon in the notification area
shows the check's text; a click on it, or on the icon, opens the app. When all is well, it says nothing and shows no
icon. Nothing goes in the registry and nothing needs an administrator."""

from __future__ import annotations

import ctypes
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QLockFile, QObject, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from . import platform
from .updates import UpdateChecker

INTERVAL_MS = 60 * 60 * 1000            # once an hour
FIRST_MS = 2 * 60 * 1000                # after the start: sign-in settles first
MESSAGE_MS = 30 * 1000                  # how long Windows shows the message before it goes to the notification center


@dataclass(frozen=True)
class Note:
    """What a check found: "" when nothing needs the user. *fix*: the app can fix it, so a click opens it to offer
    that (Nexus Dependencies' --fix)."""
    text: str = ""
    fix: bool = False


def startup_folder() -> Path:
    """The user's Startup folder, where Windows looks at sign-in: Windows' own answer (the known folder Startup, which
    a user or a policy may have moved), else its standard place in the Start menu."""
    if platform.WINDOWS:
        path = _known_folder("{B97D20BB-F46A-4C97-BA10-5E3608430854}")      # FOLDERID_Startup
        if path:
            return path
    return platform.start_menu() / "Startup"


def _known_folder(guid: str) -> Path | None:
    class GUID(ctypes.Structure):
        _fields_ = [("data1", ctypes.c_ulong), ("data2", ctypes.c_ushort), ("data3", ctypes.c_ushort),
                    ("data4", ctypes.c_ubyte * 8)]
    folder_id = GUID()
    found = ctypes.c_wchar_p()
    try:
        ole32 = ctypes.windll.ole32
        if ole32.CLSIDFromString(guid, ctypes.byref(folder_id)) != 0:
            return None
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None, ctypes.byref(found)) != 0:
            return None
        return Path(found.value) if found.value else None
    except (AttributeError, OSError):
        return None
    finally:
        if found:
            ctypes.windll.ole32.CoTaskMemFree(found)


def shortcut(app_name: str, folder: Path | None = None) -> Path:
    """The app's shortcut in the Startup folder, as its install.ps1 names it."""
    return (folder or startup_folder()) / f"{app_name} hourly check.lnk"


class Hourly(QObject):
    """Runs *check* now (after *first_ms*) and every *interval_ms*, and shows what it found through *notify*.
    *open_app* opens the app: True when the note offers a fix."""

    def __init__(self, title: str, check: Callable[[], Note], open_app: Callable[[bool], None],
                 notify: Callable[[str, str], bool] | None = None, icon: Path | None = None,
                 first_ms: int = FIRST_MS, interval_ms: int = INTERVAL_MS, parent: QObject | None = None):
        super().__init__(parent)
        self.title = title
        self.open_app = open_app
        self.note = Note()
        self.tray: QSystemTrayIcon | None = None
        self.icon = icon
        self._notify = notify or self._tray_notify
        self._check = check
        self.worker = UpdateChecker(self)
        self.worker.finished.connect(self._checked)
        self.worker.failed.connect(lambda _error: None)          # a check that fails says nothing: the next hour tries
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.setInterval(interval_ms)
        QTimer.singleShot(first_ms, self.check)
        self.timer.start()

    def check(self) -> None:
        if not self.worker.running:
            self.worker.start(self._check)

    def _checked(self, result: object) -> None:
        self.note = result if isinstance(result, Note) else Note()
        if self.note.text:
            self._notify(self.title, self.note.text)
        elif self.tray is not None:
            self.tray.hide()

    def clicked(self) -> None:
        """The message or the icon was clicked: open the app, to fix it when the note says it can."""
        self.open_app(self.note.fix)
        if self.tray is not None:
            self.tray.hide()

    def _tray_notify(self, title: str, text: str) -> bool:
        """The message from an icon in the notification area; False where Windows has no notification area."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return False
        if self.tray is None:
            self.tray = QSystemTrayIcon(QIcon(str(self.icon)) if self.icon else QIcon(), self)
            self.tray.setToolTip(title)
            self.tray.messageClicked.connect(self.clicked)
            self.tray.activated.connect(lambda _reason: self.clicked())
        self.tray.show()
        self.tray.showMessage(title, text, self.tray.icon(), MESSAGE_MS)
        return True


def run(app_id: str, title: str, check: Callable[[], Note], open_app: Callable[[bool], None],
        icon: Path | None = None) -> int:
    """The background process the Startup shortcut starts: one per app and user, no window, until sign-out."""
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    lock = hold(app_id)
    if lock is None:
        return 0                                                # it runs already: one check per app and user
    hourly = Hourly(title, check, open_app, icon=icon)
    app.setProperty("hourly", hourly)                           # kept alive with the application
    return app.exec()


def hold(app_id: str) -> QLockFile | None:
    """The lock of the app's hourly check, held while it runs; None when another check holds it. It has no window,
    so there is nothing to bring to the front and no reason to wait (instance.already_running waits for a window)."""
    from . import instance
    lock = QLockFile(instance.lock_path(instance.server_name(f"{app_id}-hourly")))
    lock.setStaleLockTime(0)                                    # stale only when its process is gone
    return lock if lock.tryLock(0) else None


def detached() -> int:
    """subprocess creation flags for a program the background check starts: its own process group, no console."""
    return 0x08000000 | 0x00000200 if os.name == "nt" else 0          # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP


__all__ = ["FIRST_MS", "INTERVAL_MS", "Hourly", "Note", "detached", "hold", "run", "shortcut", "startup_folder"]
