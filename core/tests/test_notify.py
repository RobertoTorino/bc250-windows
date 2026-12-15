# SPDX-License-Identifier: GPL-3.0-or-later
"""The desktop notification: the taskbar button asks, the message comes from the app's icon in the notification
area, and a click brings the window back and takes the icon away. Windows' own notification area is faked."""

from __future__ import annotations

from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QWidget

from bc250_core import notify


def test_the_message_comes_from_the_apps_icon(qapp, monkeypatch, tmp_path):
    shown, alerted = [], []
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: True))
    monkeypatch.setattr(QSystemTrayIcon, "showMessage", lambda self, title, text, icon, ms: shown.append((title, text)))
    monkeypatch.setattr(QApplication, "alert", staticmethod(lambda widget, ms=0: alerted.append(widget)))
    monkeypatch.setattr(notify, "_tray", None)
    window = QWidget()
    window.showMinimized()
    assert notify.notify("Win PCSX2 Manager", "No controller connected", "Switch your controller on.",
                         tmp_path / "icon.png", window)
    tray = notify._tray
    assert shown == [("No controller connected", "Switch your controller on.")] and alerted == [window]
    assert tray.isVisible() and tray.toolTip() == "Win PCSX2 Manager"
    tray.messageClicked.emit()
    assert not tray.isVisible() and not window.isMinimized()
    window.close()


def test_without_a_notification_area_only_the_taskbar_button_asks(qapp, monkeypatch):
    alerted = []
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: False))
    monkeypatch.setattr(QApplication, "alert", staticmethod(lambda widget, ms=0: alerted.append(widget)))
    monkeypatch.setattr(notify, "_tray", None)
    window = QWidget()
    assert not notify.notify("Win Board Test", "x", "y", window=window)
    assert alerted == [window] and notify._tray is None
    window.close()
