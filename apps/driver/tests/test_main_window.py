# SPDX-License-Identifier: GPL-3.0-or-later
"""The window offscreen: core's template with its three pages, the driver it reads, the switch for the driver's logs and
the practice. No test starts the elevated copy."""

from __future__ import annotations

import pytest
from PyQt6.QtTest import QSignalSpy
from PyQt6.QtWidgets import QApplication

from bc250_core import driver_logs
from bc250_core.elevated import Declined
from bc250_core.full import popups
from bc250_core.full.pages import PagedWindow
from bc250_core.sensors import Reading
from gpu_driver import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, driver, mock, recovery
from gpu_driver.main_window import FOOTER, LOGS_OFF, LOGS_ON, MOCK, PRACTICE_PAGE, MainWindow


class Sensors:
    def read(self):
        return Reading()

    def close(self):
        pass


class Ended:
    def __init__(self, code):
        self.code = code

    def poll(self):
        return self.code


@pytest.fixture
def made(qapp, monkeypatch):
    """Makes windows that read made-up values, and closes them."""
    windows = []
    monkeypatch.setattr(MainWindow, "open_sensors", lambda _self: Sensors())

    def make(reading=(driver.RIGHT, driver.VERSION), left=lambda: 0, count=lambda: 0, launch=None) -> MainWindow:
        def none(_argv):
            raise AssertionError("no elevated copy in a test")
        windows.append(MainWindow(reading if callable(reading) else lambda: reading, left, count, launch or none))
        return windows[-1]
    yield make
    for window in windows:
        window.close()


@pytest.fixture
def asked(monkeypatch):
    """Every question of the practice, answered with yes."""
    texts: list[str] = []
    monkeypatch.setattr(popups, "confirm", lambda _w, question, facts, _yes: texts.append(f"{question} {facts}") or True)
    return texts


def on(window: MainWindow) -> set[str]:
    return {action for action in mock.ACTIONS if window.buttons[action].isEnabled()}


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_is_the_suites_template(made):
    window = made()
    window.resize(1280, 720)
    window.show()
    assert isinstance(window, PagedWindow) and window.windowTitle() == APP_NAME
    assert [page.name for page in window.pages] == ["Driver", "Settings", "Practice"] and window.footer.text() == FOOTER
    assert window.logo.isVisible() and window.logo.renderer.isValid()       # the Nagi logo
    assert (window.title.x() < window.divider.x() < window.footer.x() < window.logo.x()         # | Powered by Nagi
            and window.logo.geometry().bottom() < window.stack.y())
    window.grab()
    window.open_page(PRACTICE_PAGE)
    assert window.buttons[mock.INSTALL].isVisible() and not window.record_button.isVisible()
    window.grab()


@pytest.mark.parametrize("reading, word, version", [
    ((driver.RIGHT, driver.VERSION), "Installed", driver.VERSION.split("-")[0]),
    ((driver.OTHER, "1.2.3.4"), "Other", "1.2.3.4"),
    ((driver.NONE, ""), "None", "—"),
    ((driver.NO_BOARD, ""), "No BC-250", "—"),
])
def test_the_boxes_show_the_driver(made, reading, word, version):
    window = made(reading)
    assert (window.driver_box.value, window.version_box.value) == (word, version)
    assert reading[1] in window.version_box.toolTip()
    assert window.record_button.isEnabled() == (reading[0] in (driver.RIGHT, driver.OTHER))
    assert window.record_button.lit and window.stop_button.lit          # Windows asks for an administrator


def test_a_failed_reading_is_said(made):
    def fail():
        raise OSError("no")

    assert made(fail).driver_box.value == "Unknown"


# --- The driver's logs -----------------------------------------------------------------------------------------

def test_the_logs_follow_the_registry(made):
    left = [0]
    window = made(left=lambda: left[0], count=lambda: 3)
    assert (window.logs_box.value, window.files_box.value, window.hint) == ("Off", "3", LOGS_OFF)
    assert not window.stop_button.isEnabled()
    left[0] = 58
    window.look()
    assert (window.logs_box.value, window.hint) == ("On, 58 min", LOGS_ON)
    assert window.stop_button.isEnabled()
    window.open_page(PRACTICE_PAGE)
    left[0] = 0
    window.look()                                               # the other page keeps its own hint
    assert window.hint == window.pages[PRACTICE_PAGE].hint
    window.open_page(0)
    assert window.hint == LOGS_OFF


def test_record_offers_the_times_and_asks_windows_once(made):
    commands = []
    window = made(launch=lambda argv: commands.append(argv) or Ended(driver_logs.DONE))
    window.resize(1280, 720)
    window.show()
    window.record_button.click()
    menu = window.findChild(popups.Menu)
    assert [action.text() for action in menu.actions()] == ["60 minutes", "30 minutes", "20 minutes", "10 minutes"]
    menu.actions()[0].trigger()
    menu.close()
    window.set_logs(10)                                         # one at a time
    assert not window.record_button.isEnabled()
    spy = QSignalSpy(window.admin.ended)
    assert spy.wait(5000)
    assert len(commands) == 1 and commands[0][-2:] == ["--game-logs", "60"]
    assert window.said == "" and window.record_button.isEnabled()


@pytest.mark.parametrize("result, words", [(Declined(), "did not give"), (OSError(5, "Broken"), "Broken"),
                                           (driver_logs.NO_VALUE, driver_logs.WORDS[driver_logs.NO_VALUE]), (99, "code 99")])
def test_what_went_wrong_is_said(made, result, words):
    def launch(_argv):
        if isinstance(result, Exception):
            raise result
        return Ended(result)

    window = made(left=lambda: 5, launch=launch)
    window.stop_button.click()
    for _ in range(100):
        QApplication.processEvents()
        if not window.admin.busy:
            break
        QSignalSpy(window.admin.ended).wait(50)
    assert window.said.startswith("The logs were not turned off.") and words in window.said


# --- The practice ----------------------------------------------------------------------------------------------

def test_the_steps_never_change_what_was_read(made, asked):
    readings = []
    window = made(lambda: readings.append(1) or (driver.RIGHT, driver.VERSION))
    assert on(window) == {mock.INSTALL}
    for action in (mock.INSTALL, mock.RESTART, mock.FINISH):
        window.buttons[action].click()
        assert asked[-1].endswith(MOCK) and window.output.toPlainText().startswith("Mock.")
    assert on(window) == {mock.REPAIR, mock.REMOVE}
    window.buttons[mock.REMOVE].click()
    assert window.driver_box.value == "Installed" and len(readings) == 1
    window.start_again()
    assert on(window) == {mock.INSTALL} and window.output.toPlainText() == ""


def test_a_no_does_nothing(made, monkeypatch):
    monkeypatch.setattr(popups, "confirm", lambda *a: False)
    window = made((driver.NONE, ""))
    window.buttons[mock.INSTALL].click()
    window.buttons[recovery.BACKUP].click()
    assert window.board.phase == mock.ABSENT and not window.way_back.backups and window.output.toPlainText() == ""


def test_the_way_back_is_practice_too(made, asked):
    window = made()
    buttons = window.buttons
    assert set(buttons) == {*mock.ACTIONS, *recovery.ACTIONS}
    assert not buttons[recovery.GO_BACK].isEnabled() and not buttons[recovery.RESTORE].isEnabled()
    for action in (recovery.LIMIT, recovery.POINT, recovery.POINT, recovery.BACKUP, recovery.RESTORE, recovery.CHECK,
                   recovery.REBOOT, recovery.BIOS, recovery.SAFE_MODE):
        before = len(asked)
        buttons[action].click()
        assert window.output.toPlainText().startswith("Mock.")
        assert len(asked) == before + (action != recovery.CHECK) and asked[-1].endswith(MOCK)
    assert "turning the limit off" in asked[0] and buttons[recovery.LIMIT].text() == "Off"
    buttons[recovery.GO_BACK].click()
    menu = window.findChild(popups.Menu)
    assert [action.text() for action in menu.actions()] == ["Restore point 2", "Restore point 1"]
    menu.actions()[0].trigger()
    menu.close()
    assert "Restore point 2" in window.output.toPlainText() and window.driver_box.value == "Installed"
