# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its own log (owner, 27-12-2026): a series, each of its runs and why it stopped, and what the
user does with the logs. The keys and the screens of a series stay in steps.log."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFileDialog

from bc250_core import applog
from bc250_core.keep_dialog import KeepDialog
from game_benchmark import APP_ID, INFO, history, main_window, runner
from game_benchmark.log_dialog import LogDialog
from test_main_window import TOMB, row_of, window  # noqa: F401 (a fixture)


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "benchmark.log"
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


def test_a_series_and_its_runs(log, window):  # noqa: F811
    window.play_button.click()
    lines = log()
    assert lines[0] == line("ACTION", f"Start a series: {TOMB}")
    assert [one for one in lines if ": Done" in one] == [
        line("RESULT", f"{TOMB}, the warm-up: Done, 71.5 FPS. Warm-up, does not count."),
        *(line("RESULT", f"{TOMB}, run {run}: Done, {71.5 + run} FPS.") for run in range(1, 6))]
    assert line("RESULT", "At the end: Every setting is still right") in lines
    assert lines.count(line("RESULT", "5 runs count. Compare shows them.")) == 1       # said once, after the reading
    assert not [one for one in lines if "Key " in one or "Screen " in one] and len(lines) < 40
    assert not [one for one in lines if not one.startswith("INFO")]


def test_why_a_series_stopped(log, window):  # noqa: F811
    window.machine.problem = "The game cannot start."
    window.play_button.click()
    assert [one for one in log() if "cannot start" in one] == [line("RESULT", "Stopped: The game cannot start.", "ERROR")]


def test_a_setting_that_is_not_right(log, window, monkeypatch):  # noqa: F811
    window.machine.not_right = ["Hibernation is on."]
    monkeypatch.setattr(main_window.popups, "confirm", lambda *_: False)
    window.play_button.click()
    assert line("RESULT", "Not ready: Hibernation is on.", "WARNING") in log()


def test_a_step_that_failed_is_a_warning(log, window, monkeypatch):  # noqa: F811
    monkeypatch.setattr(window.machine, "prepare", lambda _keys: ["WSL is still running", "Widgets closed"])
    runner.Series(main_window.profiles.SOTTR, window.machine, window.runs_folder, keys={"wsl"}).start(threaded=False)
    assert line("RESULT", "WSL is still running", "WARNING") in log() and line("RESULT", "Widgets closed") in log()


def test_what_the_user_does_with_the_logs(log, window, monkeypatch, tmp_path):  # noqa: F811
    name = "SOTTR_BC-250_frametimes_2026-12-18_09.00.00.txt"
    row = row_of(window, name)
    window.table.item(row, 0).setCheckState(Qt.CheckState.Unchecked)
    window.table.item(row, 0).setCheckState(Qt.CheckState.Checked)
    monkeypatch.setattr(LogDialog, "exec", lambda dialog: dialog.start.setValue(2) or LogDialog.DialogCode.Accepted)
    window.table.selectRow(row)
    window.view_button.click()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(tmp_path / "Game.html"), ""))
    window.save_button.click()
    monkeypatch.setattr(KeepDialog, "exec", lambda _dialog: KeepDialog.DialogCode.Accepted)
    window.table.selectRow(row_of(window, name))
    window.delete_button.click()
    lines = [one for one in log() if "Saved as" not in one]
    assert lines == [line("CHANGE", f"Left out of Compare: {name}"), line("CHANGE", f"Counts on Compare: {name}"),
                     line("CHANGE", f"The part that counts of {name}: 2.0 s to its end"),
                     line("ACTION", f"Save the comparison: {TOMB}"), line("ACTION", f"Delete logs: {name}"),
                     line("RESULT", "1 log deleted.")]


def test_a_log_that_stays_is_an_error_once(log, window, monkeypatch):  # noqa: F811
    monkeypatch.setattr(KeepDialog, "exec", lambda _dialog: KeepDialog.DialogCode.Accepted)
    monkeypatch.setattr(main_window.keep, "delete", lambda _paths: ["run.txt (Access is denied)"])
    window.table.selectRow(0)
    window.delete_button.click()
    assert [one for one in log() if "RESULT" in one] == [
        line("RESULT", "Not deleted: run.txt (Access is denied)", "ERROR")]


def test_a_history_that_cannot_be_read(log, tmp_path):
    (tmp_path / history.NAME).write_text("not a database, and longer than its first page's name", encoding="utf-8")
    assert history.load(tmp_path) == []
    (tmp_path / runner.STATE).write_text("{", encoding="utf-8")
    assert runner.load(tmp_path) is None
    assert len(log()) == 2 and all(one.startswith("WARNING") for one in log())
