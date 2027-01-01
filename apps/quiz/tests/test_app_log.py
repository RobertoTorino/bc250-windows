# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): a round and its score, the settings, and why something failed. Not every
answer."""

from __future__ import annotations

import pytest

from bc250_core import applog
from playstation_quiz import APP_ID, INFO
from playstation_quiz.scores import ScoreStore
from test_main_window import answer, finish, go_on, window  # noqa: F401 (a fixture)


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


def test_a_round(log, window):  # noqa: F811
    window.quiz.category_buttons["PS1"].click()
    answer(window.quiz)
    go_on(window.quiz)
    finish(window.quiz)
    window.quiz.toggle_mute()
    window.quiz.toggle_mute()
    lines = log()
    assert lines[0] == line("ACTION", "A round: PS1") and "The round is over. Score " in lines[1]
    assert lines[2:] == [line("CHANGE", "Music: off"), line("CHANGE", "Music: on")]


def test_a_damaged_score_file(log, tmp_path):
    ScoreStore(tmp_path / "none.json")
    assert log() == []
    (tmp_path / "scores.json").write_text("{", encoding="utf-8")
    ScoreStore(tmp_path / "scores.json")
    assert len(log()) == 1 and "scores.json could not be read" in log()[0]
