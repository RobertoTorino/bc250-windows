# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its own log (owner, 27-12-2026): what was pressed, which settings changed, and what came of it.
Never what was searched, and never the text of a line that is ignored."""

from __future__ import annotations

import pytest

from bc250_core import applog
from logwatch_manager import APP_ID, INFO, control, ignored, main_window, options
from logwatch_manager.records import ERROR, Record
from test_main_window import Runner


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


@pytest.fixture
def window(log, qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(control, "state", lambda: None)
    monkeypatch.setattr(control, "tell", lambda _code: False)
    monkeypatch.setattr(control, "installed_version", lambda: "")
    monkeypatch.setattr(main_window.popups, "confirm", lambda *_a, **_k: True)
    window = main_window.MainWindow(Runner(), lambda: tmp_path / "days")
    yield window
    window.close()


def test_a_setting(log, window):
    window.set_option(options.FULL, False)
    window.set_option(options.RETENTION, 2)
    assert log()[-2:] == [line("CHANGE", "Logging: Full: off."), line("CHANGE", "Retention: 2 weeks.")]
    assert window.said == "Retention: 2 weeks."


def test_turning_the_service_off(log, window):
    window.turn_off()
    window.action_ended(control.DONE)
    window.action_ended(control.FAILED)
    lines = log()
    assert line("ACTION", "Turning off Logwatch Service…") in lines
    assert line("RESULT", "Turning off Logwatch Service: done.") in lines
    assert lines[-1].startswith("ERROR | ") and "| RESULT | Turning off Logwatch Service: " in lines[-1]


def test_an_ignored_line_without_its_text(log, window):
    window.set_ignored(Record(1.0, ERROR, "system", "python.exe", "a private text"), ignored.KNOWN)
    assert log()[-1].startswith(line("CHANGE", "Known issue. The line is skipped "))
    assert not any("private text" in text for text in log())


def test_what_a_chosen_row_says_is_not_logged(log, window):
    before = log()
    window.search_page.said.emit("3 times, the first at 1.")
    assert window.said.startswith("3 times") and log() == before
