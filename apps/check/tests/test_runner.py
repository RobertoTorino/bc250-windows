# SPDX-License-Identifier: GPL-3.0-or-later
"""The runner with a fake engine in place of board-test.ps1: it writes a report the way the engine does, and the
runner turns it into lines, results, hints and the run's end. Stop, a declined prompt and a start that failed."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from board_test.elevated import Declined
from board_test.runner import ERROR, IDLE, INFO, SUCCESS, WARNING, RunRequest, TestRunner as Runner

REPORT = """\
2026-12-09 16:18:00 - [TEST 00] Platform Identification Test
2026-12-09 16:18:00 - SUCCESS: The board is a BC-250.
2026-12-09 16:18:01 - [TEST 02] Failed Units Test
2026-12-09 16:18:01 - WARNING: A service failed.
2026-12-09 16:18:01 - HINT: Check the service
2026-12-09 16:18:01 - HINT: in Services.
2026-12-09 16:18:02 - [TEST 15] Boot Logs Test
2026-12-09 16:18:02 - ERROR: 3 errors since this start.
2026-12-09 16:18:03 - [TEST 41] Combined CPU + GPU Stress and Telemetry Test
2026-12-09 16:18:03 - INFO: Skipped. Start test 41 (Stability and thermals page) to load the board.
2026-12-09 16:18:04 - All tests completed.
"""


class FakeEngine:
    """The engine's part: it writes *text* to the report the command line names, then ends with *code*. With
    *wait_for_stop* it ends only when the runner's stop file appears, as the engine checks it between tests."""

    def __init__(self, text: str, code: int = 0, wait_for_stop: bool = False):
        self.text, self.code, self.wait_for_stop = text, code, wait_for_stop
        self.argv: list[str] = []
        self.returncode: int | None = None
        self.killed = False

    def __call__(self, argv: list[str]) -> FakeEngine:
        self.argv = argv
        self.report = Path(argv[argv.index("-LogFile") + 1])
        self.stop = Path(argv[argv.index("-StopFile") + 1])
        self.report.write_bytes(b"\xef\xbb\xbf" + self.text.replace("\n", "\r\n").encode())
        return self

    def poll(self) -> int | None:
        if self.returncode is None and (not self.wait_for_stop or self.stop.exists()):
            self.returncode = self.code
        return self.returncode

    def kill(self) -> None:
        self.killed = True
        self.returncode = 1


def run(qapp, runner: Runner, req: RunRequest, before_end=None, timeout: float = 10.0) -> dict:
    """Start *req*, wait for its end and give back what the runner said."""
    seen = {"lines": [], "hints": [], "finished": {}, "started": [], "end": None, "auth": None}
    runner.line.connect(lambda text, level, tid: seen["lines"].append((level, tid)))
    runner.hint.connect(lambda tid, text, sev: seen["hints"].append((tid, text, sev)))
    runner.test_started.connect(seen["started"].append)
    runner.test_finished.connect(lambda tid, status: seen["finished"].__setitem__(tid, status))
    runner.run_finished.connect(lambda code, canceled: seen.__setitem__("end", (code, canceled)))
    runner.auth_failed.connect(lambda text: seen.__setitem__("auth", text))
    runner.start(req)
    deadline = time.monotonic() + timeout
    while seen["end"] is None and time.monotonic() < deadline:
        qapp.processEvents()
        if before_end and runner._proc is not None:
            before_end(runner)
            before_end = None
        time.sleep(0.01)
    assert seen["end"] is not None, "the run never ended"
    return seen


@pytest.fixture
def reports(tmp_path):
    return tmp_path / "reports"


def test_a_run_gives_each_test_its_result_and_hints(qapp, reports):
    engine = FakeEngine(REPORT)
    runner = Runner("e.ps1", elevate=False, launch=engine, reports=reports)
    seen = run(qapp, runner, RunRequest("all", ["00", "02", "15", "41"]))
    assert seen["end"] == (0, False)
    assert seen["started"] == ["00", "02", "15", "41"]
    assert seen["finished"] == {"00": SUCCESS, "02": WARNING, "15": ERROR, "41": IDLE}
    assert seen["hints"] == [("02", "Check the service in Services.", WARNING)]
    assert (INFO, "41") in seen["lines"] and not runner.busy
    assert not engine.stop.exists() and engine.report.parent == reports


def test_the_engine_gets_the_runs_options(qapp, reports):
    engine = FakeEngine(REPORT)
    runner = Runner("e.ps1", elevate=False, launch=engine, reports=reports)
    run(qapp, runner, RunRequest("test-41", ["41"], stress=60, interval=5, copy_desktop=True))
    argv = engine.argv
    assert argv[argv.index("-Only") + 1] == "41" and argv[argv.index("-Interval") + 1] == "5"
    assert "-Gui" in argv and "-NoDesktop" not in argv


def test_stop_ends_the_run_and_the_running_test_is_not_run(qapp, reports):
    text = REPORT.split("2026-12-09 16:18:01 - [TEST 02]")[0] + "2026-12-09 16:18:01 - [TEST 02] Failed Units Test\n"
    engine = FakeEngine(text, wait_for_stop=True)
    runner = Runner("e.ps1", elevate=False, launch=engine, reports=reports)
    seen = run(qapp, runner, RunRequest("all", None), before_end=lambda r: r.cancel())
    assert seen["end"] == (0, True)
    assert seen["finished"] == {"00": SUCCESS, "02": IDLE}


def test_a_declined_prompt_runs_nothing(qapp, reports):
    def declined(argv):
        raise Declined()
    runner = Runner("e.ps1", launch=declined, reports=reports)
    seen = run(qapp, runner, RunRequest("all", None))
    assert seen["end"] == (-1, False) and seen["auth"] and not seen["started"]


def test_a_failed_start_says_why(qapp, reports):
    def failed(argv):
        raise OSError(2, "The system cannot find the file specified")
    runner = Runner("e.ps1", launch=failed, reports=reports)
    seen = run(qapp, runner, RunRequest("all", None))
    assert seen["end"] == (-1, False) and seen["lines"] == [(ERROR, None)]


def test_a_second_run_waits_for_the_first(qapp, reports):
    engine = FakeEngine(REPORT, wait_for_stop=True)
    runner = Runner("e.ps1", elevate=False, launch=engine, reports=reports)
    runner.start(RunRequest("all", None))
    with pytest.raises(RuntimeError):
        runner.start(RunRequest("all", None))
    runner.cancel()
    deadline = time.monotonic() + 10
    while runner.busy and time.monotonic() < deadline:
        qapp.processEvents()
        if runner._proc is not None and not engine.stop.exists():
            runner.cancel()
        time.sleep(0.01)
    assert not runner.busy
