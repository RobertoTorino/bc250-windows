# SPDX-License-Identifier: AGPL-3.0-or-later
"""A console's Steam entry (steam_shortcuts.py, jobs.steam_entry), written into a Steam folder made in a temp folder
and read back: what it starts, its artwork, bringing it up to date and taking it out."""

from __future__ import annotations

from dataclasses import replace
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
    # From the checkout: core's checkout_start(), no terminal
    checkout = steam_shortcuts.entry(CONSOLE, LOGO_PATH, frozen=False)
    assert checkout["Exe"].lower().endswith('pythonw.exe"') and "start.pyw --wait" in checkout["LaunchOptions"]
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


def test_a_renamed_console_keeps_its_entry_and_the_other_games_stay(qapp, tmp_path):
    folder = steam_folder(tmp_path)
    other = {"appid": -1234, "AppName": "RetroArch", "Exe": '"C:\\RetroArch\\retroarch.exe"', "LaunchOptions": "",
             "LastPlayTime": 1700000000, "tags": {"0": "Emulators"}}
    path = folder / "userdata" / "170579662" / "config" / "shortcuts.vdf"
    path.write_bytes(steam.write_vdf({"shortcuts": {"0": other}}))

    def closed(change):
        change()
        return True
    assert "starts again" in jobs.steam_entry(CONSOLE, folder, LOGO_PATH, closed=closed).message
    values = steam.read_vdf(path.read_bytes())
    values["shortcuts"]["1"]["LastPlayTime"] = 1750000000
    path.write_bytes(steam.write_vdf(values))
    renamed = replace(CONSOLE, nickname="Bedroom")
    assert jobs.steam_entry(renamed, folder, LOGO_PATH, closed=closed).ok
    values = steam.read_vdf(path.read_bytes())["shortcuts"]
    assert list(values) == ["0", "1"] and values["0"] == other
    assert values["1"]["AppName"] == "Bedroom (PS Remote Play)" and values["1"]["LastPlayTime"] == 1750000000
    assert jobs.steam_entry(renamed, folder, LOGO_PATH, remove=True, closed=closed).ok
    assert steam.read_vdf(path.read_bytes()) == {"shortcuts": {"0": other}}


def test_the_artwork_has_steams_sizes(qapp, tmp_path):
    from PyQt6.QtGui import QImage
    art = steam_shortcuts.draw_art(CONSOLE, LOGO_PATH)
    assert QImage.fromData(art["_logo"], "PNG").size() == QImage(str(LOGO_PATH)).size()     # the icon, over the banner
    for suffix, size in steam.ART.items():
        if suffix != "_logo":
            image = QImage.fromData(art[suffix], "PNG")
            assert (image.width(), image.height()) == size, suffix
    logo = QImage.fromData(steam_shortcuts.draw_art(CONSOLE, tmp_path / "none.png")["_logo"], "PNG")
    assert (logo.width(), logo.height()) == steam.ART["_logo"]      # without the icon: the console's name


def test_a_steam_without_users_is_said(qapp, tmp_path):
    outcome = jobs.steam_entry(CONSOLE, tmp_path / "nowhere", LOGO_PATH, closed=lambda change: change() or False)
    assert not outcome.ok and "no users" in outcome.message


def test_steam_that_does_not_close_changes_nothing(tmp_path):
    def refuses(change):
        raise steam.SteamError("Steam did not close within 30 seconds. Nothing changed.")
    outcome = jobs.steam_entry(CONSOLE, steam_folder(tmp_path), LOGO_PATH, closed=refuses)
    assert not outcome.ok and "did not close" in outcome.message
