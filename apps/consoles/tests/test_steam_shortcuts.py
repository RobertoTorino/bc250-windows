# SPDX-License-Identifier: AGPL-3.0-or-later
"""A console's Steam entry (steam_shortcuts.py, jobs.steam_entry), written into a Steam folder made in a temp folder
and read back: what it starts, its artwork, bringing it up to date and taking it out."""

from __future__ import annotations

from pathlib import Path

from bc250_core import steam
from fake_console import MAC, REGIST_KEY, RP_KEY

from consoles_link import LOGO_PATH, jobs, steam_shortcuts
from consoles_link.consoles import RegisteredConsole
from consoles_link.target import Target

CONSOLE = RegisteredConsole("AABBCCDDEEFF", "Living room PS5", "192.168.1.20", Target.PS5_1, REGIST_KEY, RP_KEY, MAC)


def steam_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "Steam"
    (folder / "userdata" / "170579662" / "config").mkdir(parents=True)
    return folder


def test_the_entry_runs_the_programs_direct_start():
    entry = steam_shortcuts.entry(CONSOLE, LOGO_PATH, frozen=True,
                                  program=r"C:\Users\u\AppData\Local\bc250-windows-suite\win-console-link"
                                          r"\app\Win-PS-Remote-Play.exe")
    assert entry["AppName"] == "Living room PS5 (PS Remote Play)"
    assert entry["Exe"].startswith('"C:\\') and entry["Exe"].endswith('Win-PS-Remote-Play.exe"')
    assert entry["StartDir"].endswith('\\app\\"') and entry["LaunchOptions"] == "--stream AABBCCDDEEFF"
    assert steam_shortcuts.ours(CONSOLE)(entry)
    other = RegisteredConsole("001122334455", "PS4-Pro", "192.168.1.21", Target.PS4_10, b"k", b"r")
    assert not steam_shortcuts.ours(other)(entry)
    # From the checkout: run.ps1 in a hidden PowerShell window
    checkout = steam_shortcuts.entry(CONSOLE, LOGO_PATH, frozen=False)
    assert checkout["Exe"].lower().endswith('powershell.exe"') and "run.ps1" in checkout["LaunchOptions"]
    assert checkout["LaunchOptions"].endswith("--stream AABBCCDDEEFF") and steam_shortcuts.ours(CONSOLE)(checkout)


def test_the_job_writes_the_entry_with_its_art_and_takes_it_out(qapp, tmp_path):
    folder = steam_folder(tmp_path)
    closed = []

    def with_steam_closed(change):
        closed.append(True)
        change()
        return False
    added = jobs.steam_entry(CONSOLE, folder, LOGO_PATH, closed=with_steam_closed)
    assert added.ok and "is in Steam's library" in added.message, added.message
    assert steam_shortcuts.in_steam(folder) == {"AABBCCDDEEFF"} and closed == [True]
    [item] = steam.shortcuts(folder)
    number = steam.appid(str(item["Exe"]), str(item["AppName"]))
    grid = folder / "userdata" / "170579662" / "config" / "grid"
    assert any(grid.glob(f"{number}*.png"))                           # the drawn artwork
    again = jobs.steam_entry(CONSOLE, folder, LOGO_PATH, closed=with_steam_closed)
    assert again.ok and len(steam.shortcuts(folder)) == 1             # brought up to date, not added twice
    gone = jobs.steam_entry(CONSOLE, folder, LOGO_PATH, remove=True, closed=with_steam_closed)
    assert gone.ok and "no longer in Steam" in gone.message and steam_shortcuts.in_steam(folder) == set()


def test_steam_that_does_not_close_changes_nothing(tmp_path):
    def refuses(change):
        raise steam.SteamError("Steam did not close within 30 seconds. Nothing changed.")
    outcome = jobs.steam_entry(CONSOLE, steam_folder(tmp_path), LOGO_PATH, closed=refuses)
    assert not outcome.ok and "did not close" in outcome.message
