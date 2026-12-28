# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): what Apply was asked, what changed, and what Windows refused, also in the
administrator's copy."""

from __future__ import annotations

import pytest

from bc250_core import applog
from settings_manager import APP_ID, INFO
from settings_manager import board as b
from test_main_window import Registry, box, settle, window  # noqa: F401 (window is a fixture)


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


def test_apply_and_undo(log, window):  # noqa: F811
    box(window, "ai").click()
    window.apply()
    window.runner.yes()
    settle(window)
    window.undo()
    window.runner.yes()
    settle(window)
    lines = [one for one in log() if "| RESULT |" not in one]
    assert lines == [line("ACTION", "Apply: Windows AI Components off"), line("CHANGE", "Windows AI Components: off"),
                     line("ACTION", "Undo all"), line("CHANGE", "Windows AI Components: on")]


def test_what_windows_refuses(log, window):  # noqa: F811
    box(window, "ai").click()
    window.apply()
    window.runner.ended.emit(1)
    settle(window)
    box(window, "ai").click()
    window.apply()
    window.runner.declined.emit()
    lines = log()
    assert line("RESULT", "Windows did not take: Windows AI Components.", "ERROR") in lines
    assert lines[-1] == line("RESULT", "Nothing changed: no administrator.", "WARNING")
    assert not any("| CHANGE |" in one for one in lines)


def test_the_administrators_copy(log):
    class Refuses(Registry):
        def write(self, setting, value):
            raise PermissionError(13, "Access is denied")
    assert b.elevated_main(["ai=4"], Refuses()) == 1
    assert b.elevated_main(["other=4"], Refuses()) == 1
    assert len(log()) == 2 and all(one.startswith("ERROR") for one in log())
    assert "As administrator: Windows refused Windows AI Components: " in log()[0]
