# SPDX-License-Identifier: GPL-3.0-or-later
"""The notice when a long run ends while the window is in the background (Settings > General), as Bazzite's
notify-send: the taskbar button asks for attention (QApplication.alert) and a message comes from the app's icon in
the notification area (Qt's QSystemTrayIcon, as core's hourly check and Nexus Release Tool show theirs). A click on
the message or the icon brings the window to the front."""

from __future__ import annotations

from PyQt6 import sip
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QWidget

from . import APP_NAME, LOGO_PATH

LONG_RUN_S = 60                         # a run this long or longer gets the notice
NOTIFY_MS = 10_000                      # how long Windows shows the message before it goes to the notification center
_tray: QSystemTrayIcon | None = None    # made at the first notice, kept while the app runs
_window: QWidget | None = None          # the window a click brings to the front


def wanted(seconds: float, active: bool, on: bool) -> bool:
    """Whether a run that took *seconds* gets the notice: the setting is on, the run was long and the window is not
    the active one."""
    return on and not active and seconds >= LONG_RUN_S


def notify(summary: str, body: str, window: QWidget | None = None) -> bool:
    """The notice: *window*'s taskbar button asks for attention, then the message. False without a notification
    area (the taskbar button still asks)."""
    global _tray, _window
    if window is not None:
        _window = window
        QApplication.alert(window)
    app = QApplication.instance()
    if app is None or not QSystemTrayIcon.isSystemTrayAvailable():
        return False
    if _tray is None:
        _tray = QSystemTrayIcon(QIcon(str(LOGO_PATH)), app)
        _tray.setToolTip(APP_NAME)
        _tray.messageClicked.connect(_raise_window)
        _tray.activated.connect(lambda _reason: _raise_window())
    _tray.show()
    _tray.showMessage(summary, body, _tray.icon(), NOTIFY_MS)
    return True


def _raise_window() -> None:
    if _tray is not None:
        _tray.hide()                    # the icon is only there for the message
    if _window is None or sip.isdeleted(_window):
        return
    if _window.isMinimized():
        _window.showNormal()
    _window.raise_()
    _window.activateWindow()
