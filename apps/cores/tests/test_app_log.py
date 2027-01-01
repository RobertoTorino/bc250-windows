# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): each step, each attempt before its load starts, so the log says
what ran when the board froze, the switch cores.on, and why a test did not start."""

from __future__ import annotations

import pytest

from bc250_core import applog
from core_unlock import APP_ID, INFO, engine, progress
from core_unlock.session import ScriptSession
from test_main_window import (  # noqa: F401 (fixtures)
    ALL, SCAN, STATUS, asked, control, no_sensors, notes, online, press, results, runs, startup, window,
)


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
    runner.start("cores-on")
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
    asked = line("ACTION", "As administrator: install.ps1 cores-on")
    ran(tmp_path, lambda _argv: Ended(0))
    assert log() == [asked, line("RESULT", "As administrator: install.ps1 cores-on ended with exit code 0.")]
    ran(tmp_path, fails)
    assert log()[-1] == line("RESULT", "As administrator: install.ps1 cores-on ended with exit code 1. Its last line: "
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


def test_a_scan(log, qapp, online, runs):  # noqa: F811
    w = window()
    press(w)
    w._on_unlock_finished("status", 0, STATUS)
    w.scan = dict(SCAN)
    w.job = "scan"
    w._on_finished(0)
    assert log() == [
        line("ACTION", "Step 1, Scan: Scan"), line("RESULT", "The core test runs: --scan --mask 0x77"),
        line("RESULT", "Scan: mask 0x77, threads 12, cores 0 1 2 4 5 6, stress-ng 1, prime95 -, load stress-ng.")]


def test_an_attempt_is_in_the_log_before_its_load(log, qapp, results, online):  # noqa: F811
    online[:] = ALL
    results(phase="bisect", runs=control())
    w = window()
    w._on_notice(["attempt", "1", "core3", "6,7"])
    w._on_notice(["load", "1", "60", "70", "3200"])
    w._on_notice(["result", "1", "core3", "WHEA"])
    w._on_notice(["result", "1", "core7", "PASS"])
    assert log() == [line("RESULT", "Round 1, core 3: the load starts."),
                     line("RESULT", "Round 1, core 3: WHEA", "WARNING"), line("RESULT", "Round 1, core 7: PASS")]


def test_the_unlock_and_the_restart(log, qapp, results, runs):  # noqa: F811
    results(runs=control())
    w = window()
    w._unlock()
    w._on_unlock_finished("cores-on", 0, "")
    assert line("CHANGE", "The switch cores.on: on, for the test") in log()
    w._start_countdown("restart", 15)
    w._countdown_now()
    assert log()[-2:] == [line("RESULT", "The board restarts by itself in 15 s."),
                          line("RESULT", "The app restarts the board now.")]
    w._run_unlock("cores-off", "uninstall")
    w._on_unlock_finished("cores-off", 1, "")
    assert log()[-1] == line("RESULT", "install.ps1 cores-off failed. The page Output says why.", "ERROR")


def test_a_note_is_in_the_log_once(log, qapp, results):  # noqa: F811
    results(runs=control())
    w = window()
    w._unlock_ended("Windows' administrator prompt was declined. Nothing changed.")
    applog._shown = ("", 0.0)                           # as if a while went by
    w._render()
    w._show_line()
    assert len(log()) == 1


def test_a_test_that_does_not_start(log, qapp, results, monkeypatch):  # noqa: F811
    def fail(_self, _args):
        raise OSError(2, "not found")
    results(runs=control()[:1])
    monkeypatch.setattr(ScriptSession, "start", fail)
    w = window()
    w._run_test()
    assert log()[-1].startswith(f"ERROR | {INFO.name} | RESULT | Could not start the test:")


def test_a_test_that_stops_and_one_that_ends(log, qapp, results, runs):  # noqa: F811
    results(runs=control())
    w = window()
    w.job, w.errors = "test", ["no load tool"]
    w._on_finished(1)
    assert log()[-1] == line("RESULT", "The test stopped: no load tool", "ERROR")
    w.job = "test"
    w._on_finished(0)
    assert log()[-1].startswith(line("RESULT", "Stock cores passed. All 3 rounds passed."))


def test_the_settings_and_the_shortcut(log, qapp, online, startup):  # noqa: F811
    w = window()
    w._set("time_secs", "time", 1200)
    w._turn_boot()
    w._arm()
    w._arm()
    w._pause()
    assert log()[:5] == [line("CHANGE", "Load per attempt: 20 min"), line("CHANGE", "Same boot: off"),
                         line("CHANGE", "The window now opens after a sign-in."), line("ACTION", "Pause"),
                         line("CHANGE", "The window no longer opens after a sign-in.")]


def test_a_results_file_that_cannot_be_read(log, monkeypatch, tmp_path):
    def fail(*_args, **_kwargs):
        raise PermissionError(13, "Permission denied")
    with monkeypatch.context() as patched:
        patched.setattr(progress.Path, "read_text", fail)
        for _ in range(2):
            progress.read_config(tmp_path / "config")
    lines = log()
    assert len(lines) == 1 and lines[0].endswith("config could not be read: Permission denied.")
