# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): what was pressed. Never a password, nor how long it is."""

from __future__ import annotations

import pytest

from bc250_core import applog
from password_generator import APP_ID, INFO
from password_generator.generator import LONG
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


def test_the_buttons_and_never_the_password(log, window):  # noqa: F811
    seen = [window.password]
    window.length_buttons[LONG].click()
    seen.append(window.password)
    window.copy_button.click()
    window.new_button.click()
    seen.append(window.password)
    lines = log()
    assert lines == [line("ACTION", "New password"), line("ACTION", "Copy"), line("ACTION", "New password"),
                     line("RESULT", "The password is off the clipboard.")]
    assert not any(password in one for password in seen for one in lines)
