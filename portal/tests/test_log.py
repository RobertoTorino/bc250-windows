# SPDX-License-Identifier: GPL-3.0-or-later
"""What the portal writes in its log (owner, 27-12-2026): what the user did, what came of it and each setting that
changed, with the tags Logwatch Manager reads. Never the weather's place or an address with it."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from bc250_core import applog
from bc250_core.full import popups
from bc250_core.full.popups import MessageBox

from bc250_portal import INFO, gamepad, main_window as mw, portal_update, sysinfo
from bc250_core.updates import ReleaseInfo
from bc250_portal.sources import Records
from conftest import install_program
from test_window import entry_of, launched, wait_for, window  # noqa: F401 (fixtures)


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the portal's log, without the time and the tag."""
    path = tmp_path / "portal.log"
    monkeypatch.setattr(applog, "_app", INFO.app_id)
    monkeypatch.setattr(applog, "_told", set())
    monkeypatch.setattr(applog, "_shown", ("", 0.0))
    monkeypatch.setattr(applog, "_hook", lambda _log: None)
    applog.setup(INFO.app_id, path, private=True)
    yield lambda: [line.split(" | ", 1)[1] for line in path.read_text(encoding="utf-8").splitlines()]
    logger = applog.logger(INFO.app_id)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def line(kind: str, text: str, level: str = "INFO") -> str:
    return f"{level} | {INFO.name} | {kind} | {text}"


def ended(window, launched, status: str) -> None:  # noqa: F811
    assert wait_for(lambda: window.pending is not None)
    launched[-1][1].write_text(f"{status}\n")
    window._check_pending()


def test_an_install_an_update_and_an_uninstall(window, launched, log, monkeypatch):  # noqa: F811
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    entry = entry_of(window, "upscaler")
    window.install(entry)
    install_program("upscaler")
    ended(window, launched, "0")
    window.records.set("upscaler", "upscaler-v0.0.1")
    window.install(entry)
    ended(window, launched, "0")
    window.install(entry)
    ended(window, launched, "0")
    window.uninstall(entry)
    ended(window, launched, "0")
    done = line("RESULT", f"{entry.name}: the install is done, exit status 0")
    assert log() == [line("ACTION", f"Install: {entry.name} ({entry.tag})"), done,
                     line("ACTION", f"Update: {entry.name} ({entry.tag})"), done,
                     line("ACTION", f"Reinstall: {entry.name} ({entry.tag})"), done,
                     line("ACTION", f"Uninstall: {entry.name} ({entry.tag})"),
                     line("RESULT", f"{entry.name}: the uninstall is done, exit status 0")]


def test_an_install_that_fails_is_an_error(window, launched, log, monkeypatch):  # noqa: F811
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: MessageBox.Button.Yes)
    entry = entry_of(window, "upscaler")
    window.install(entry)
    ended(window, launched, "1")
    assert log()[-1] == line("RESULT", f"{entry.name}: the install failed, exit status 1", "ERROR")


def test_an_app_that_opens(window, log, monkeypatch):  # noqa: F811
    class Process:
        def poll(self):
            return None
    monkeypatch.setattr(mw.subprocess, "Popen", lambda *a, **k: Process())
    entry = entry_of(window, "upscaler")
    window.open_app(entry, "app.exe")
    window.open_app(entry, "app.exe")
    opens = line("ACTION", f"Open: {entry.name}")
    assert log() == [opens, line("RESULT", f"{entry.name} started."),
                     opens, line("RESULT", f"{entry.name} runs already. Its window comes to the front.")]


def test_the_settings(window, log, monkeypatch):  # noqa: F811
    monkeypatch.setattr(mw.autostart, "set_enabled", lambda on: None)
    window._set_login(True)
    window._set_sound(False)
    window._set_music(False)
    window._show_icons(False)
    window._next_touch_speed()
    window.example_wallpaper()
    menu = window.wallpaper_menu()
    for percent in (65, 70, 75):                        # the slider moves: one line when the menu closes
        window.transparency_slider.setValue(percent)
    menu.aboutToHide.emit()
    window.remove_wallpaper()
    assert log() == [line("CHANGE", text) for text in (
        "Start at login: on", "Sound: off", "Music: off", "Icons on Desktop: off", "Touchpad speed: 125 %",
        "Wallpaper: the example", "Wallpaper transparency: 75 %", "Wallpaper: none")]


def test_a_setting_windows_refuses_is_no_change(window, log, monkeypatch):  # noqa: F811
    def refuse(_on):
        raise OSError("refused")
    monkeypatch.setattr(mw.autostart, "set_enabled", refuse)
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: None)
    window._set_login(True)
    assert log() == []


def test_the_weathers_place_is_not_in_the_log(window, log, monkeypatch):  # noqa: F811
    """The place can be where the user lives: not when it is chosen, and not when its forecast does not open, with
    core's own line of the message."""
    monkeypatch.setattr(popups, "ask", lambda dialog: 0)
    monkeypatch.setattr(window, "update_weather", lambda: None)
    monkeypatch.setattr(mw.shortcuts, "app_path", lambda program: Path("brave.exe"))
    window.launch = lambda argv: False
    window.set_place(mw.weather.Place("Amsterdam", "North Holland", "Netherlands", 52.37, 4.89))
    window.open_weather()
    window.set_place(None)
    text = "\n".join(log())
    assert "Weather: a place is chosen" in text and "The weather could not be opened" in text
    assert not re.search(r"Amsterdam|Holland|52\.3|4\.89", text)


def test_errors_nobody_saw(window, log, tmp_path):  # noqa: F811
    def broken(*_args, **_kwargs):
        raise OSError("broken")
    assert not gamepad.Gamepad(source_factory=broken).start()
    assert sysinfo.query(run=broken) == {}
    record = tmp_path / "broken.json"
    record.write_text("{", encoding="utf-8")
    assert Records(record).tags() == {}
    Records(tmp_path / "none.json")                     # the first start: nothing to say
    found = portal_update.check("someone/suite", "portal-v", [], "test",
                                release_of=lambda *a, **k: ReleaseInfo("9.0.0", "portal-v9.0.0", "https://x"),
                                read=broken)
    assert found.changes is None and found.sha256 == ""
    lines = log()
    assert len(lines) == 5 and all(one.startswith("WARNING | ") for one in lines)
