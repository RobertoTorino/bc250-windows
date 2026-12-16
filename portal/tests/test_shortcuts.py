# SPDX-License-Identifier: GPL-3.0-or-later
"""The header's shortcuts: what each one starts, from what the machine has."""

from pathlib import Path

import pytest

from bc250_core.platform import WINDOWS
from bc250_portal import shortcuts

BRAVE = Path("C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe")      # an example, not looked for


def found():
    return BRAVE


def none():
    return None


def test_steam_and_the_file_manager(tmp_path):
    (tmp_path / "steam.exe").write_bytes(b"")
    assert shortcuts.steam(lambda: tmp_path) == shortcuts.Start((str(tmp_path / "steam.exe"),))
    with pytest.raises(shortcuts.Missing, match="Steam is not installed"):
        shortcuts.steam(lambda: tmp_path / "gone")                  # the folder the registry names has no steam.exe
    with pytest.raises(shortcuts.Missing, match="Steam is not installed"):
        shortcuts.steam(none)
    home = tmp_path / "someone"
    assert shortcuts.files(home) == shortcuts.Start(target=str(home))       # Explorer opens a folder
    assert shortcuts.files().target == str(Path.home())


def test_youtube_needs_brave_browser():
    start = shortcuts.youtube(found)
    assert start.argv == (str(BRAVE), "--start-maximized", "https://www.youtube.com/") and not start.target
    with pytest.raises(shortcuts.Missing, match="Brave Browser is required. Install it to open YouTube."):
        shortcuts.youtube(none)


def test_discord_opens_in_brave():
    """Discord (owner, 25-11-2026): its web app in a maximized window of Brave Browser, and a message while it is missing."""
    assert shortcuts.discord(found).argv == (str(BRAVE), "--start-maximized", "https://discord.com/app")
    with pytest.raises(shortcuts.Missing, match="Brave Browser is required.*to open Discord"):
        shortcuts.discord(none)


def test_twitch_opens_in_brave():
    """Twitch (owner, 25-11-2026): in a maximized window of Brave Browser, and a message while it is missing."""
    assert shortcuts.twitch(found).argv == (str(BRAVE), "--start-maximized", "https://www.twitch.tv/")
    with pytest.raises(shortcuts.Missing, match="Brave Browser is required.*to open Twitch"):
        shortcuts.twitch(none)


def test_the_weather_opens_its_forecast_in_brave():
    """A click on the weather (owner, 02-12-2026): the place's forecast at yr.no, by its
    coordinates, in a window of Brave Browser."""
    assert shortcuts.weather(52.37, 4.89, found).argv == (
        str(BRAVE), "https://www.yr.no/en/forecast/daily-table/52.3700,4.8900")
    with pytest.raises(shortcuts.Missing, match="Brave Browser is required.*to open the weather"):
        shortcuts.weather(52.37, 4.89, none)


def test_brave_is_found_as_windows_finds_a_program():
    """The App Paths entry of brave.exe (only read); nothing off Windows, and no entry for a name nobody has."""
    assert shortcuts.app_path("no-such-program-of-the-suite.exe") is None
    if not WINDOWS:
        assert shortcuts.app_path(shortcuts.BRAVE_EXE) is None
    else:
        there = shortcuts.app_path(shortcuts.BRAVE_EXE)
        assert there is None or there.is_file()


def test_github_opens_in_the_browser_windows_opens_an_address_with():
    assert shortcuts.github() == shortcuts.Start(target="https://github.com/")
    assert shortcuts.github().line() == "https://github.com/"


@pytest.mark.parametrize("page", ["bluetooth", "network", "sound", "display"])
def test_the_settings_are_pages_of_windows_settings(page):
    start = shortcuts.settings(page)
    assert start == shortcuts.Start(target=f"ms-settings:{page}") and not start.argv
    assert {"bluetooth": shortcuts.bluetooth_settings, "network": shortcuts.network_settings,
            "sound": shortcuts.sound_settings, "display": shortcuts.display_settings}[page]() == start


def test_the_screenshot_app_is_snipping_tool(tmp_path, monkeypatch):
    """Windows' Snipping Tool (owner, 02-12-2026), by its App Paths entry; without it, what is looked for."""
    program = tmp_path / "SnippingTool.exe"
    assert shortcuts.screenshot(lambda: program) == shortcuts.Start((str(program),))
    monkeypatch.setattr(shortcuts, "app_path", lambda name: tmp_path / name)
    assert shortcuts.screenshot().argv == (str(program),)
    with pytest.raises(shortcuts.Missing, match="Snipping Tool could not be found"):
        shortcuts.screenshot(lambda: None)
