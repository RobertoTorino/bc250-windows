# SPDX-License-Identifier: GPL-3.0-or-later
"""The header's shortcuts (owner, 12-11-2026): the file manager, Steam, Discord (owner, 25-11-2026), YouTube, Twitch
(owner, 25-11-2026), GitHub (owner, 18-11-2026), and Windows' Bluetooth, network, sound and display settings, each a
symbol that starts a program outside the suite. What to start is found here, from what the machine has: Explorer on
the home folder, Steam's own steam.exe in the folder its registry key names (core's steam.py), Discord's web app,
YouTube and Twitch each in a maximized window of Brave Browser (which must be installed), GitHub in the browser
Windows opens an address with, the pages of Windows' Settings by their ms-settings addresses, and Windows' Snipping Tool for the Screenshot symbol
(owner, 02-12-2026). A click on the
weather opens the place's forecast at yr.no in Brave Browser (owner, 02-12-2026: wttr.in had no weather data
anymore). A shortcut whose program is missing raises Missing with the line the window shows.

Brave Browser is found as Windows finds a program by its name: the App Paths entry of brave.exe, the user's own
first, then the machine's (only read). Snipping Tool is found the same way, else in Windows' System32 folder."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from bc250_core import steam as core_steam
from bc250_core.platform import WINDOWS

BRAVE_EXE, BRAVE_NAME = "brave.exe", "Brave Browser"
SNIPPING_EXE = "SnippingTool.exe"
APP_PATHS = r"Software\Microsoft\Windows\CurrentVersion\App Paths"
YOUTUBE_URL = "https://www.youtube.com/"
TWITCH_URL = "https://www.twitch.tv/"
GITHUB_URL = "https://github.com/"
DISCORD_URL = "https://discord.com/app"
# The forecast of a place, by its coordinates
WEATHER_URL = "https://www.yr.no/en/forecast/daily-table/{latitude:.4f},{longitude:.4f}"
# The page of Windows' Settings for each shortcut, by its address.
SETTINGS = {"bluetooth": "ms-settings:bluetooth", "network": "ms-settings:network", "sound": "ms-settings:sound",
            "display": "ms-settings:display"}

# Looked up when called, so a test can replace them.
Find = Callable[[], Path | None]


class Missing(RuntimeError):
    """The shortcut's program is not on this machine; str() is what the window says."""


@dataclass(frozen=True)
class Start:
    """What a shortcut starts: a program with its arguments (*argv*), or what Windows opens with its own program for
    it (*target*: a folder, a web address, a page of Settings)."""
    argv: tuple[str, ...] = ()
    target: str = ""

    def line(self) -> str:
        """What is started, for the message when it could not be."""
        return self.target or " ".join(self.argv)


def steam(find: Find | None = None) -> Start:
    folder = (find or core_steam.windows_steam)()
    program = folder / "steam.exe" if folder is not None else None
    if program is None or not program.is_file():
        raise Missing("Steam is not installed on this system.")
    return Start((str(program),))


def files(home: Path | None = None) -> Start:
    """Explorer, on the home folder."""
    return Start(target=str(home or Path.home()))


def app_path(program: str) -> Path | None:
    """Where Windows finds *program* by its name: its App Paths entry, the user's own first, then the machine's (only
    read). None off Windows, without an entry, or when the file it names is gone."""
    if not WINDOWS:
        return None
    import winreg
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, rf"{APP_PATHS}\{program}") as key:
                found = Path(str(winreg.QueryValueEx(key, "")[0]).strip('"'))
        except OSError:
            continue
        if found.is_file():
            return found
    return None


def brave(what: str, find: Find | None = None) -> str:
    """Brave Browser's program; Missing, naming *what* it was to open, when it is not installed."""
    program = (find or (lambda: app_path(BRAVE_EXE)))()
    if program is None:
        raise Missing(f"{BRAVE_NAME} is required. Install it to open {what}.")
    return str(program)


def youtube(find: Find | None = None) -> Start:
    """YouTube in a maximized window of Brave Browser (owner, 25-11-2026: in place of its fullscreen kiosk mode)."""
    return Start((brave("YouTube", find), "--start-maximized", YOUTUBE_URL))


def discord(find: Find | None = None) -> Start:
    """Discord's web app in a maximized window of Brave Browser, as YouTube."""
    return Start((brave("Discord", find), "--start-maximized", DISCORD_URL))


def twitch(find: Find | None = None) -> Start:
    """Twitch in a maximized window of Brave Browser, as YouTube."""
    return Start((brave("Twitch", find), "--start-maximized", TWITCH_URL))


def weather(latitude: float, longitude: float, find: Find | None = None) -> Start:
    """The forecast of the place at *latitude*, *longitude* at yr.no, in a window of Brave Browser."""
    return Start((brave("the weather", find), WEATHER_URL.format(latitude=latitude, longitude=longitude)))


def github() -> Start:
    """GitHub in the browser Windows opens an address with: a window with its tabs and address bar, not a kiosk."""
    return Start(target=GITHUB_URL)


def settings(page: str) -> Start:
    """Windows' Settings on *page*: "bluetooth", "network", "sound" or "display"."""
    return Start(target=SETTINGS[page])


def bluetooth_settings() -> Start:
    return settings("bluetooth")


def network_settings() -> Start:
    return settings("network")


def sound_settings() -> Start:
    return settings("sound")


def display_settings() -> Start:
    return settings("display")


def screenshot(find: Find | None = None) -> Start:
    """Windows' Snipping Tool: by its App Paths entry, else in System32."""
    program = (find or _snipping_tool)()
    if program is None:
        raise Missing("Snipping Tool could not be found. The portal looks for it among Windows' programs.")
    return Start((str(program),))


def _snipping_tool() -> Path | None:
    found = app_path(SNIPPING_EXE)
    if found is not None:
        return found
    system = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / SNIPPING_EXE
    return system if WINDOWS and system.is_file() else None
