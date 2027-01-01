# SPDX-License-Identifier: GPL-3.0-or-later
"""The Settings page offscreen: its boxes, its menus, the question and Undo. No test starts the elevated copy."""

from __future__ import annotations

import pytest

from bc250_core.elevated import Declined
from bc250_core.full import popups
from gpu_driver import driver, driver_settings as ds
from gpu_driver.main_window import SETTINGS_PAGE, MainWindow
from test_app_log import line, log  # noqa: F401 (a fixture)
from test_driver_settings import BOARD, Records, Tool
from test_main_window import Ended, Sensors


@pytest.fixture
def page(qapp, monkeypatch):
    """Makes the window on its Settings page. The elevated copy is apply() on the made-up tool."""
    windows, asked = [], []
    monkeypatch.setattr(MainWindow, "open_sensors", lambda _self: Sensors())
    monkeypatch.setattr(popups, "confirm", lambda _w, question, _facts, _yes: asked.append(question) or True)

    def make(tool=None, records=None, found=driver.RIGHT, launch=None, read=None) -> MainWindow:
        tool, records = tool or Tool(), records or Records()
        run = launch or (lambda argv: Ended(ds.apply(*argv[-2:], tool, records)))
        window = MainWindow(lambda: (found, driver.VERSION), lambda: 0, lambda: 0, run, read or (lambda: ds.read(tool)), records)
        windows.append(window)
        window.asked = asked
        window.resize(1280, 720)
        window.show()
        window.open_page(SETTINGS_PAGE)
        return window
    yield make
    for window in windows:
        window.close()


def boxes(window) -> list[str]:
    return [*(box.value for box in window.setting_boxes.values()), window.after_box.value]


def choose(window, what: str, word: str) -> None:
    window.change_buttons[what].click()
    menu = window.findChildren(popups.Menu)[-1]
    next(action for action in menu.actions() if action.text() == word).trigger()
    menu.close()


def test_the_settings_are_read_when_the_page_opens(page):
    reads = []
    window = page(read=lambda: reads.append(1) or ds.read(Tool()))
    assert boxes(window) == ["1800 MHz", "38", "BIOS curve", "No change"] and len(reads) == 1
    assert all(button.isEnabled() for button in window.change_buttons.values()) and not window.undo_button.isEnabled()
    window.look()
    window.open_page(0)
    assert len(reads) == 1
    window.grab()


def test_the_lowest_row_only_shows(page):
    shown = {"DpmIdleMHz": 500, "DpmPowerCapW": 0, "OcTier": 2, "CpuTempC": None}
    window = page(Tool({**BOARD, **shown}))
    assert [box.value for box in window.shown_boxes.values()] == ["500 MHz", "Off", "Liquid cooling", "87 °C"]
    assert all("only shows it" in box.toolTip() for box in window.shown_boxes.values())


def test_a_change_waits_for_the_restart_and_undo_takes_it_back(page, qapp, log):  # noqa: F811
    tool = Tool()
    window = page(tool)
    choose(window, ds.CLOCK, "1500 MHz")
    assert not window.change_buttons[ds.CLOCK].isEnabled()
    wait_for(window)
    assert window.asked == ["Change the GPU clock speed to 1500 MHz?"] and window.said == ""
    assert boxes(window) == ["1800 MHz", "38", "BIOS curve", "Restart needed"] and tool.own["DpmMaxMHz"] == 1500
    assert log()[-1] == line("CHANGE", "The driver's settings: 1500 MHz, 38 Compute Units, BIOS curve. They count after the next restart")
    assert "1800 MHz" in window.undo_button.toolTip()
    window.undo_button.click()
    wait_for(window)
    assert window.asked[-1] == "Put back 1800 MHz?" and tool.own == BOARD
    assert boxes(window)[-1] == "No change" and not window.undo_button.isEnabled()


def wait_for(window) -> None:
    from PyQt6.QtTest import QTest
    for _ in range(100):
        if not window.setter.busy:
            return
        QTest.qWait(20)
    raise AssertionError("the elevated copy did not end")


def test_two_changes_and_the_value_that_is_set_already(page):
    window = page()
    choose(window, ds.CUS, "38 Compute Units")
    assert window.asked == [] and not window.setter.busy
    for what, word in ((ds.CUS, "24 Compute Units"), (ds.FAN, "Quiet")):
        choose(window, what, word)
        wait_for(window)
    assert boxes(window) == ["1800 MHz", "38", "BIOS curve", "Restart needed"]
    assert "24 Compute Units, Quiet" in window.after_box.toolTip()


def test_a_no_changes_nothing(page, monkeypatch):
    window = page()
    monkeypatch.setattr(popups, "confirm", lambda *_a: False)
    choose(window, ds.FAN, "Performance")
    assert not window.setter.busy


@pytest.mark.parametrize("result, words", [(Declined(), "did not give"), (ds.NOT_SET, ds.WORDS[ds.NOT_SET]), (99, "code 99")])
def test_what_went_wrong_is_said(page, result, words):
    def launch(_argv):
        if isinstance(result, Exception):
            raise result
        return Ended(result)
    window = page(launch=launch)
    choose(window, ds.CLOCK, "1000 MHz")
    wait_for(window)
    assert window.said.startswith("The setting was not changed.") and words in window.said
    assert window.change_buttons[ds.CLOCK].isEnabled()


def test_no_buttons_without_the_driver_or_an_answer(page):
    def fail():
        raise OSError("the driver's tool ended with code 1")
    for window in (page(found=driver.NONE), page(read=fail)):
        assert boxes(window) == ["—"] * 4
        assert not any(button.isEnabled() for button in (*window.change_buttons.values(), window.undo_button))
    assert "code 1" in window.said


def test_a_board_that_ran_24_cus_only(page):
    window = page(Tool(dict.fromkeys(BOARD)))
    assert boxes(window) == ["2000 MHz", "24", "Standard", "No change"] and not window.change_buttons[ds.CUS].isEnabled()
