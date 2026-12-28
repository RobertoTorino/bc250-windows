# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): each step and how it ended, never an account, an address, a PIN, a
passcode or a console's name."""

from __future__ import annotations

import pytest

from bc250_core import appinfo, applog
from consoles_link import APP_ID, INFO, direct
from consoles_link.consoles import ConsoleStore
from consoles_link.jobs import Outcome
from test_direct import PS4 as REGISTERED, FakeOps as DirectOps, _until
from test_main_window import Answers, FakeOps, _registered, _window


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


PERSONAL = ("Living room", "PS4-Pro", "PS4-728", "192.168", "4321", "player")


def test_a_console_is_used_and_removed(log, qapp, config_dir):
    ConsoleStore(config_dir / "win-console-link").put(_registered())
    w = _window(config_dir, answers=Answers(True, "4321"))
    try:
        w.search_button.click()
        w.wake_button.click()
        w.rest_button.click()
        w.passcode_button.click()
        w.remove_button.click()
    finally:
        w.close()
    assert log() == [
        line("RESULT", "Searching…"), line("RESULT", "2 found."), line("RESULT", "Waking the console…"),
        line("RESULT", "Wake-up sent."), line("RESULT", "Putting the console in rest mode…"),
        line("RESULT", "No session.", "ERROR"), line("RESULT", "Login passcode saved for the console."),
        line("CHANGE", "A registered console is removed"), line("RESULT", "Removed the console.")]


def test_the_account_stays_out_of_it(log, qapp, config_dir):
    from consoles_link.psn import Account

    class Ops(FakeOps):
        def psn_account(self, redirect):
            account = Account(bytes(range(1, 9)), "player")
            return Outcome(True, f"Account ID of your PSN account player: {account.code}, filled in.", account)
    w = _window(config_dir, Ops())
    try:
        w.ask_redirect = lambda: "https://example.com/redirect?code=v3.SECRET"
        w.find_account_id()
        code = w.account
    finally:
        w.close()
    text = "".join(log())
    assert "Account ID of your PSN account ••••••" in text
    assert code and code not in text and "SECRET" not in text and "player" not in text


def test_the_direct_stream(log, qapp):
    ops = DirectOps(Outcome(True, "PS4-728 is on.", REGISTERED), Outcome(False, "The console ended the stream."))
    stream = direct.DirectStream(REGISTERED, qapp, ops, full_screen=False)
    assert _until(qapp, lambda: stream.window.status.text().startswith("The console ended the stream."))
    stream.window.close()
    lines = log()
    assert lines == [
        line("RESULT", "A stream starts without the main window."),
        line("RESULT", "Waking the console from rest mode…"), line("RESULT", "the console is on."),
        line("RESULT", "The console ended the stream.", "ERROR")]
    assert not any(personal in "".join(lines) for personal in PERSONAL)
