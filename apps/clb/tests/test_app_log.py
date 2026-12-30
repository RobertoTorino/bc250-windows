# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): each step and how it ended, never the gamertag, a token, a
console's name or what is typed in Find a game."""

from __future__ import annotations

import pytest

from bc250_core import appinfo, applog
from console_linkb import APP_ID, INFO
from test_main_window import signed_in, typing, wait  # noqa: F401 (a fixture)


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "app.log"
    monkeypatch.setattr(applog, "_app", "")
    monkeypatch.setattr(appinfo, "_current", INFO)      # core then leaves a window's messages to the app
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


def test_a_session(log, qapp, signed_in):  # noqa: F811
    window, _transport = signed_in
    window.ask = typing("nothing like it")
    window.find_button.click()
    window.ask = typing("")
    window.find_button.click()
    window.wake_button.click()
    wait(qapp, window)
    window.stream_title_button.click()
    window._stream_ended("Fortnite", "The connection was lost.")
    window._stream_ended("Living room", "")
    window.confirm = lambda *_args: True
    window.stream_view.close()
    wait(qapp, window, lambda: window.stream_view is None)
    window.sign_out_button.click()
    lines = log()
    for one in (line("RESULT", "Waking the console…"),
                line("RESULT", "the console is waking up. Give it a few seconds, then refresh or press Stream."),
                line("RESULT", "Streaming Fortnite."),
                line("RESULT", "The stream of Fortnite ended: The connection was lost.", "WARNING"),
                line("RESULT", "The stream of the console ended."),
                line("RESULT", "Signed out. The account is forgotten on this board.")):
        assert one in lines, one
    for personal in ("Living room", "Player One", "nothing like it", "RT-1"):
        assert personal not in "".join(lines)


def test_a_sign_in_that_fails(log, qapp, signed_in):  # noqa: F811
    window, _transport = signed_in
    window._signed_in((False, "The code is no longer valid."))
    assert log()[-1:] == [line("RESULT", "Not signed in: The code is no longer valid.", "ERROR")]


def test_a_sign_in_the_user_cancels_is_no_error(log, qapp, signed_in):  # noqa: F811
    window, _transport = signed_in
    window.cancel_sign_in = True
    window._signed_in((False, "Signing in was canceled."))
    assert log()[-1:] == [line("RESULT", "Not signed in: Signing in was canceled.")]
