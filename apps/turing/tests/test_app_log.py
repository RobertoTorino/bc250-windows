# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): the screen that comes and goes, changed settings, and why something
failed. Never the place of the weather or your own text."""

from __future__ import annotations

import pytest

from bc250_core import applog
from conftest import wait_until
from test_main_window import BERLIN, FOUND, FakeOpenMeteo, make, shortcuts  # noqa: F401 (fixtures)
from turing_screen import APP_ID, INFO, autostart, screen
from turing_screen.link import State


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


def test_the_screen_comes_and_goes(log, make):  # noqa: F811
    _window, link = make()
    for _ in range(3):
        link.state_changed.emit(State("searching"))
    link.state_changed.emit(State("connected", FOUND, screen.TURING_35))
    for _ in range(3):
        link.state_changed.emit(State("error", FOUND, message="Access is denied"))
    assert log() == [
        line("RESULT", "No screen found."),
        line("RESULT", f"The screen is connected on COM3: {screen.TURING_35.name}"),
        line("RESULT", "The screen on COM3: Access is denied", "ERROR")]


def test_the_settings(log, make, monkeypatch):  # noqa: F811
    window, _link = make()
    window.set_brightness(70)
    window.set_power(True)
    window.switch_autostart()
    window.set_look("title", "Robin's board")
    window.set_look("theme", "Console")
    window.set_clock("hours", 12)

    def fail(*_args):
        raise OSError("Access is denied")
    monkeypatch.setattr(autostart, "set_enabled", fail)
    window.switch_autostart()
    lines = log()
    assert lines[1:] == [
        line("CHANGE", "Brightness: 70 %"), line("ACTION", "Turn the screen off"),
        line("CHANGE", "Start with Windows: on"), line("CHANGE", "Text at the top: changed"),
        line("CHANGE", "Theme: Console"), line("CHANGE", "Clock: 12-hour"),
        line("RESULT", "The app could not change the shortcut: Access is denied", "ERROR")]
    assert "Robin" not in "".join(lines)


def test_the_weather_without_its_place(log, make, qapp):  # noqa: F811
    answers = FakeOpenMeteo(fail=True)
    window, _link = make(fetch=answers)
    window.set_place(BERLIN)
    assert wait_until(qapp, lambda: window.weather_unavailable)
    answers.fail = False
    window.update_weather()
    assert wait_until(qapp, lambda: window.weather is not None)
    lines = log()
    assert line("RESULT", "The weather: The app cannot reach Open-Meteo. Check the network.", "WARNING") in lines
    assert lines[-1] == line("RESULT", "The app has the weather now.") and "Berlin" not in "".join(lines)
