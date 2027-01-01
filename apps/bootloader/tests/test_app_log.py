# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): each action, what the board said, and why it failed."""

from __future__ import annotations

import pytest

from bc250_core import applog
from bc250_core.full import popups
from efi_bootloader import APP_ID, INFO, engine
from test_engine import HUNG, KEPT
from test_main_window import TABLES, made, read  # noqa: F401 (a fixture)


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "app.log"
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



class Ended:
    """An elevated copy that ended with *code* and printed what the test put in the output file."""

    def __init__(self, code: int) -> None:
        self.code = code

    def poll(self) -> int:
        return self.code


def ran(tmp_path, launch) -> None:
    from PyQt6.QtTest import QTest
    runner = engine.EngineRunner(launch=launch, output=tmp_path / engine.OUTPUT)
    runner.start("persist")
    for _ in range(100):
        if not runner.busy:
            return
        QTest.qWait(20)
    raise AssertionError("the elevated copy did not end")


def test_the_steps_as_administrator(log, qapp, tmp_path):
    def fails(_argv):
        (tmp_path / engine.OUTPUT).write_text("reading\nAccess is denied.\n", encoding="utf-8")
        return Ended(1)

    def declined(_argv):
        raise engine.Declined()

    def broken(_argv):
        raise OSError(2, "The system cannot find the file specified")
    asked = line("ACTION", "As administrator: install.ps1 persist")
    ran(tmp_path, lambda _argv: Ended(0))
    assert log() == [asked, line("RESULT", "As administrator: install.ps1 persist ended with exit code 0.")]
    ran(tmp_path, fails)
    assert log()[-1] == line("RESULT", "As administrator: install.ps1 persist ended with exit code 1. Its last line: "
                             "Access is denied.", "ERROR")
    ran(tmp_path, declined)
    assert log()[-1] == line("RESULT", "As administrator: not allowed at Windows' question.", "WARNING")
    ran(tmp_path, broken)
    assert log()[-1] == line("RESULT", "As administrator: Windows did not start the action: The system cannot find the "
                             "file specified.", "ERROR")


def test_the_elevated_copy_says_why_the_script_did_not_run(log, tmp_path):
    def run(*_args, **_kwargs):
        raise OSError(5, "Access is denied")
    assert engine.run_request("status", tmp_path / engine.OUTPUT, run) == engine.BAD_REQUEST
    assert log() == [line("RESULT", "install.ps1 status did not run: Access is denied.", "ERROR")]


def test_a_status_and_an_action(log, made, monkeypatch):  # noqa: F811
    window = made(TABLES)
    window.refresh()
    read(window, KEPT)
    window.ask_user = lambda question, facts, yes: popups.confirm(window, question, facts, yes)
    monkeypatch.setattr(popups, "ask", lambda _dialog: popups.QDialog.DialogCode.Accepted)
    window.remove_button.click()
    window.runner.end(0, "")
    window.test_button.click()
    window.runner.end(3, "")
    assert log() == [
        line("RESULT", "The ACPI fix is active at this start."), line("ACTION", "Status"), line("RESULT", "Reading…"),
        line("RESULT", "The boot entry: Kept. Starts in the log: 1. The last one: started Windows."),
        line("ACTION", "Remove the ACPI fix? Remove"), line("RESULT", "Removing…"),
        line("CHANGE", "The ACPI fix: removed"),
        line("RESULT", "The fix is removed. Restart to return to the BIOS's own tables."),
        line("ACTION", "Use the ACPI fix for the next start? Test"), line("RESULT", "Setting up the test…"),
        line("RESULT", "The action did not finish (exit code 3). It may have changed something. See the output.",
             "ERROR")]


def test_starts_that_hung(log, made):  # noqa: F811
    read(made(), HUNG)
    assert log()[-2:] == [
        line("RESULT", "The boot entry: Kept. Starts in the log: 4. The last one: started Windows."),
        line("RESULT", "Restarts that hung before the fix: 1", "WARNING")]
