# SPDX-License-Identifier: GPL-3.0-or-later
"""presses: every button and menu entry the user presses is in the log, before what it does, by a name without data."""

from __future__ import annotations

import gc
import weakref

import pytest
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QCheckBox, QMenu, QPushButton, QToolButton

from bc250_core import appinfo, applog, presses
from bc250_core.appinfo import AppInfo
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton
from bc250_core.full.view import SymbolButton
from bc250_core.widgets import ActionPill, Pill, WheelGuard


@pytest.fixture
def written(qapp, monkeypatch) -> list[str]:
    found: list[str] = []
    monkeypatch.setattr(applog, "action", found.append)
    guard = WheelGuard.install(qapp)
    yield found
    qapp.removeEventFilter(guard)
    WheelGuard._instance = None


def shown(widget):
    widget.show()
    widget.hide()
    widget.show()                       # a second look follows it no second time
    return widget


def test_a_press_is_written_once_and_before_what_it_does(written):
    button = shown(QPushButton("&Refresh"))
    button.clicked.connect(lambda: written.append("it acts"))
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    button.click()                      # as a controller and Enter do
    button.setEnabled(False)
    button.click()
    assert written == ["Pressed: Refresh", "it acts"] * 2


def test_each_kind_of_button_has_a_name(written):
    box, tool = QCheckBox("Ask first"), QToolButton()
    tool.setToolTip("Steam: open Steam.")
    tile = QToolButton()
    tile.setToolTip("<p><b>Tips &amp; tricks</b></p><p>What it does.</p>")
    buttons = [box, box, tile, ActionButton("Change", "Fan speed"), SymbolButton(glyphs.play, "Play"), tool,
               Pill("3", "Games"), ActionPill("Update", "The app"), QToolButton()]
    for button in buttons:
        shown(button).click()
    names = ("Ask first, on", "Ask first, off", "Tips & tricks", "Change, Fan speed", "Play", "Steam", "Games",
             "Update, The app", "a button without a name (QToolButton)")
    assert written == [f"Pressed: {name}" for name in names]


def test_a_menus_entry_is_written_once_also_from_a_menu_in_it(written):
    window = shown(QPushButton("Menu"))
    menu = popups.Menu(window, keep=True)
    menu.add(None, "Print", lambda: written.append("it prints"))
    under = menu.add_menu("Clock")
    under.add(None, "30 minutes", lambda: None)
    for each in (menu, under):
        each.popup(QPoint(0, 0))
    menu.actions()[0].trigger()
    under.actions()[0].trigger()
    menu.close()
    assert sorted(written) == ["Chosen: 30 minutes", "Chosen: Print", "it prints"]


def test_somebodys_data_stays_out(written, monkeypatch):
    host, menu = ActionButton("home-server", "Host"), QMenu()
    presses.named(host, "Host")
    presses.named(menu, "a place")
    menu.addAction("Amsterdam")
    shown(host).click()
    shown(menu).actions()[0].trigger()
    menu.close()
    info = AppInfo("win-test-lines", "Win Test", "1.0.0", private_messages=True)
    monkeypatch.setattr(appinfo, "_current", info)
    monkeypatch.setattr(applog, "_app", info.app_id)
    shown(ActionButton("Stream", "Someone's console")).click()
    assert written == ["Pressed: Host", "Chosen: a place", "Pressed: Stream"]


def test_the_log_keeps_no_widget_alive(written):
    button = shown(QPushButton("Close"))
    gone = weakref.ref(button)
    del button
    gc.collect()
    assert gone() is None
