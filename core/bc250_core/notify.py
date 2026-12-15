# SPDX-License-Identifier: GPL-3.0-or-later
"""A desktop notification from an app, as the Bazzite suite's platform.notify sends one with notify-send. A window's
taskbar button asks for attention (QApplication.alert), and a message comes from the app's icon in the notification
area (Qt's QSystemTrayIcon, as core's hourly check shows its own). A click on the message or the icon brings the
window to the front and takes the icon away. Windows holds a message back while a game runs full screen; core's
notice.py is the one for on top of a game."""

from __future__ import annotations

from pathlib import Path

from PyQt6 import sip
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QWidget

NOTIFY_MS = 10_000                      # how long Windows shows the message before it goes to the notification center
_tray: QSystemTrayIcon | None = None    # made at the first notification, kept while the app runs
_window: QWidget | None = None          # the window a click brings to the front


def notify(app: str, title: str, text: str, icon: Path | None = None, window: QWidget | None = None) -> bool:
    """The notification from *app*, with its *icon*: *window*'s taskbar button asks for attention, then the message.
    False without a notification area (the taskbar button still asks)."""
    global _tray, _window
    if window is not None:
        _window = window
        QApplication.alert(window)
    qt = QApplication.instance()
    if qt is None or not QSystemTrayIcon.isSystemTrayAvailable():
        return False
    if _tray is None:
        _tray = QSystemTrayIcon(QIcon(str(icon)) if icon else QIcon(), qt)
        _tray.messageClicked.connect(_raise_window)
        _tray.activated.connect(lambda _reason: _raise_window())
    _tray.setToolTip(app)
    _tray.show()
    _tray.showMessage(title, text, _tray.icon(), NOTIFY_MS)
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
