# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): what was pressed, what changed and what came of it, with the same line in
the tab that shows the log. Never the name of an account."""

from __future__ import annotations

import logging
import time

import pytest

from bc250_core import applog
from shadps4_manager import APP_ID, INFO, controllers
from shadps4_manager.shadnet_dialog import ShadNetDialog
from test_main_window import _window, folders  # noqa: F401  (the window and its folders in a temp folder)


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


def _finish(window, qapp) -> None:
    deadline = time.monotonic() + 10
    while window.worker.running and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def test_what_was_started_and_what_came_of_it(log, qapp, folders):  # noqa: F811
    window = _window(folders)
    window._start("Installing it…", lambda: (True, "It was installed."))
    _finish(window, qapp)
    lines = log()
    assert line("ACTION", "Installing it…") in lines and line("RESULT", "It was installed.") in lines
    assert lines.index(line("ACTION", "Installing it…")) < lines.index(line("RESULT", "It was installed."))
    window.close()


def test_a_change_and_an_error(log, qapp, folders):  # noqa: F811
    window = _window(folders)
    window.report("One: full screen.", kind=applog.CHANGE)
    window.report("It was not changed.", ok=False)
    assert log()[-2:] == [line("CHANGE", "One: full screen."), line("RESULT", "It was not changed.", "ERROR")]
    window.close()


def test_the_window_shows_the_line_the_file_has(log):
    applog.logger(APP_ID).log(logging.ERROR, "%s", "It failed.", extra={"kind": applog.RESULT})
    shown = applog.line(APP_ID, "It failed.", logging.ERROR)
    assert shown.split(" | ", 1)[1] == log()[-1] and shown.split(" | ")[0].endswith(applog.TAG)


def test_controllers_that_cannot_be_read_are_told_once(log):
    def broken():
        raise RuntimeError("no SDL")
    for _ in range(3):
        assert controllers.Reader(broken).connected() is None
    assert sum("The controllers cannot be read: no SDL" in text for text in log()) == 1


def test_the_account_is_never_written(log, qapp, shad_files):
    from shadps4_manager import userdata
    dialog = ShadNetDialog(shad_files, userdata.read_config(shad_files), userdata.read_users(shad_files),
                           running=lambda: True)
    dialog.npid.setText("Player_1")
    dialog.password.setText("secret")
    dialog._say("Player_1 signed in to srv.shadps4.net:31313.")
    assert log()[-1] == line("RESULT", "the account signed in to srv.shadps4.net:31313.")
    assert dialog.result_label.text().startswith("Player_1")                # the window still says it
    assert not any("Player_1" in text or "secret" in text for text in log())
    dialog.close()
