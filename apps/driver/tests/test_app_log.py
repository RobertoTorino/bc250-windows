# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its own log (owner, 27-12-2026): the driver it found, the driver's logs turned on or off and
why not, and a practice as a practice. No test starts the elevated copy."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QDialog

from bc250_core import applog, driver_logs
from bc250_core.elevated import Declined
from bc250_core.full import popups
from gpu_driver import APP_ID, INFO, driver, mock, recovery
from test_main_window import Ended, made  # noqa: F401 (a fixture)

FOUND = f"The GPU runs the suite's driver. Version {driver.VERSION}."


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "driver.log"
    monkeypatch.setattr(applog, "_app", "")
    monkeypatch.setattr(applog, "_told", set())
    monkeypatch.setattr(applog, "_shown", ("", 0.0))
    monkeypatch.setattr(applog, "_hook", lambda _log: None)
    applog.setup(APP_ID, path, private=True)
    yield lambda: [line.split(" | ", 1)[1] for line in path.read_text(encoding="utf-8").splitlines()]
    logger = applog.logger(APP_ID)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def line(kind: str, text: str, level: str = "INFO") -> str:
    return f"{level} | {INFO.name} | {kind} | {text}"


def wait(qtbot_window, qapp) -> None:
    from PyQt6.QtTest import QTest
    for _ in range(100):
        if not qtbot_window.admin.busy:
            return
        QTest.qWait(20)
    raise AssertionError("the elevated copy did not end")


def test_the_logs_on_and_off(log, made, qapp):  # noqa: F811
    left = [0]
    window = made(left=lambda: left[0], launch=lambda _argv: Ended(driver_logs.DONE))
    window.set_logs(60)
    left[0] = 60                                        # what the elevated copy wrote
    wait(window, qapp)
    window.look()
    window.set_logs(0)
    left[0] = 0
    wait(window, qapp)
    window.look()
    ours = [one for one in log() if "administrator" not in one and "permission" not in one]
    assert ours == [line("RESULT", FOUND), line("ACTION", "Record the driver's logs for 60 minutes"),
                    line("CHANGE", "The driver's logs: on for 60 minutes"), line("ACTION", "Stop the driver's logs"),
                    line("CHANGE", "The driver's logs: off")]


def test_logs_that_go_off_by_themselves(log, made):  # noqa: F811
    left = [5]
    window = made(left=lambda: left[0])
    window.look()
    left[0] = 0
    window.look()
    window.look()
    assert log() == [line("RESULT", FOUND), line("RESULT", "The driver's logs are on, 5 minutes left."),
                     line("RESULT", "The driver's logs are off now.")]


def test_why_the_logs_were_not_turned_on(log, made, qapp):  # noqa: F811
    def no(_argv):
        raise Declined()
    window = made(launch=no)
    window.set_logs(10)
    wait(window, qapp)
    assert log()[-1] == line("RESULT", "The logs were not turned on. Windows asked for permission and got a no.", "WARNING")
    window = made(launch=lambda _argv: Ended(driver_logs.NO_VALUE))
    window.set_logs(10)
    wait(window, qapp)
    assert log()[-1] == line("RESULT", "The logs were not turned on. Windows did not take the setting.", "ERROR")


def test_the_elevated_copy_says_what_windows_said(log, monkeypatch, tmp_path):
    monkeypatch.setenv("ProgramData", str(tmp_path))

    def fail(_value):
        raise OSError(5, "Access is denied")
    driver_logs.apply("10", fail, None)
    driver_logs.apply("10", lambda _where: None, fail)
    assert log() == [
        line("RESULT", "The folder for the driver's logs could not be made safe: Access is denied.", "ERROR"),
        line("RESULT", "Windows did not take the setting GameLogUntil: Access is denied.", "ERROR")]


def test_a_driver_that_cannot_be_read(log, made):  # noqa: F811
    def fail():
        raise OSError(5, "Access is denied")
    made(reading=fail)
    assert log() == [line("RESULT", "Windows did not say which driver the GPU runs: Access is denied.", "WARNING")]


def test_a_practice_says_that_it_is_one(log, made, monkeypatch):  # noqa: F811
    """Nobody may read an install in the log that never was one."""
    monkeypatch.setattr(popups, "ask", lambda _dialog: QDialog.DialogCode.Accepted)
    window = made()
    window.buttons[mock.INSTALL].click()
    window.buttons[recovery.CHECK].click()
    window.start_again()
    lines = log()[1:]
    assert lines == [line("ACTION", "Practice the install? Practice"),
                     line("ACTION", "Practice the checks before a driver install"),
                     line("ACTION", "Start the practice again")]
