# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): a run, the tests with a warning or an error, changed settings, and why
something failed. Not every line of the engine: those are in the run's report."""

from __future__ import annotations

import pytest

from bc250_core import applog
from board_test import APP_ID, INFO
from board_test.catalog import TESTS
from board_test.runner import ERROR, SUCCESS, WARNING, RunRequest
from test_main_window import window  # noqa: F401 (a fixture)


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


def test_a_run(log, window):  # noqa: F811
    window.runner.request = request = RunRequest("system", ["00", "02", "03"])
    window._on_run_started(request)
    for test_id, status in (("00", SUCCESS), ("02", WARNING), ("03", ERROR)):
        window._on_test_started(test_id)
        window._on_line("2026-12-09 16:18:01 - a line of the engine", "", test_id)
        window._on_test_finished(test_id, status)
    window._on_run_finished(0, False)
    assert log() == [
        line("ACTION", "Run 3 tests: system"),
        line("RESULT", f"Test 02, {TESTS['02'].name}: a warning", "WARNING"),
        line("RESULT", f"Test 03, {TESTS['03'].name}: an error", "ERROR"),
        line("RESULT", "Finished: 1 passed, 1 with a warning, 1 with an error.")]


def test_a_run_that_does_not_start(log, window):  # noqa: F811
    window.runner.request = request = RunRequest("test-00", ["00"])
    window._on_run_started(request)
    window._on_line("Windows did not start the test engine: Access is denied.", ERROR, None)
    window._on_auth_failed("Windows' prompt was declined. No test ran.")
    window._on_run_finished(-1, False)
    assert log() == [
        line("ACTION", f"Run test 00, {TESTS['00'].name}"),
        line("RESULT", "Windows did not start the test engine: Access is denied.", "ERROR"),
        line("RESULT", "Windows' prompt was declined. No test ran.", "WARNING")]


def test_the_settings(log, window):  # noqa: F811
    window.prefs.set("general/notify", False)
    window.options.set(stress_seconds=300)
    window.options.set(disk_write=True)
    window.options.set(save_baseline=True)              # for one run only: no setting
    assert log() == [line("CHANGE", "Notify me after a long run: off"), line("CHANGE", "Load time, s: 300"),
                     line("CHANGE", "Also test writes: on")]
