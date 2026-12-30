# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): the tools that are missing, what is installed, turned on or off,
and why that failed. Never the account's name or ID."""

from __future__ import annotations

import pytest

from bc250_core import applog
from quickfix import APP_ID, INFO, perflog, state
from quickfix.main_window import MainWindow
from quickfix.pages import RescuePage, ToolsPage
from test_main_window import Counted, Sensors
from test_perflog import USER, Group, _page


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


def heard(page, monkeypatch, qapp) -> MainWindow:
    """The page in a window, which has its messages in the log."""
    monkeypatch.setattr(MainWindow, "open_sensors", lambda _self: Sensors())
    page.contents.setParent(None)
    window = MainWindow(pages=[Counted("tools")])
    page.say = window.say
    return window


def test_the_tools(log, qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(state, "find_tool", lambda name, _folder: None if name == "stress-ng" else tmp_path / name)
    script = tmp_path / state.SCRIPT
    script.write_text("# x", encoding="utf-8")

    def refused(_command):
        raise RuntimeError("No terminal")
    page = ToolsPage(launch=refused, script=script, folder=tmp_path, opener=lambda _url: False)
    window = heard(page, monkeypatch, qapp)
    page.refresh()
    page.refresh()
    page.install("-All")
    page.sdk_button.click()
    window.close()
    assert log() == [
        line("RESULT", "Tools that are missing: stress-ng"), line("ACTION", "Install tools in a terminal: -All"),
        line("RESULT", "No terminal", "ERROR"), line("ACTION", "Open the page of the Vulkan SDK"),
        line("RESULT", "Windows could not open the page of the Vulkan SDK.", "ERROR")]


def test_the_group_without_the_account(log, qapp, tmp_path, monkeypatch):
    page = _page(tmp_path, Group())
    window = heard(page, monkeypatch, qapp)
    page.turn(True)
    page.turn(False)
    declined = _page(tmp_path / "no", Group(code=perflog.ERROR_CANCELLED))
    declined.say = window.say
    declined.turn(True)
    window.close()
    assert log() == [line("CHANGE", "Performance Log Users: your account is added"),
                     line("CHANGE", "Performance Log Users: your account is removed"),
                     line("RESULT", "Windows' prompt was declined. Nothing changed.", "WARNING")]
    assert USER not in "".join(log())


def test_rescue(log, qapp, monkeypatch):
    page = RescuePage(lambda: True, lambda: False, lambda: True, lambda: True, list, lambda: "")
    window = heard(page, monkeypatch, qapp)
    page.turn(True)
    page.turn(False)
    window.close()
    assert log() == [line("ACTION", "Turn Rescue on"), line("CHANGE", "Rescue: on"), line("ACTION", "Turn Rescue off"),
                     line("RESULT", "The controller service still runs.", "ERROR")]
