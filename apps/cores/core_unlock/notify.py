# SPDX-License-Identifier: GPL-3.0-or-later
"""The notice when a step of the core test ends: the taskbar button asks for attention (QApplication.alert) and a
message comes from the app's icon in the notification area (Qt's QSystemTrayIcon, as Board Test's). Windows keeps it
in the notification center until you look at it, so you know the test ended without watching the window. A click on
the message or the icon brings the window to the front."""

from __future__ import annotations

from PyQt6 import sip
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QWidget

from . import APP_NAME, LOGO_PATH

NOTIFY_MS = 10_000                      # how long Windows shows the message before it goes to the notification center
_tray: QSystemTrayIcon | None = None    # made at the first notice, kept while the app runs
_window: QWidget | None = None          # the window a click brings to the front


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
