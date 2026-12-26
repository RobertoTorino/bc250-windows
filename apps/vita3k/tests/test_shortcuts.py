# SPDX-License-Identifier: GPL-3.0-or-later
"""How a game starts, and the shortcuts earlier versions made (shortcuts.py), on Steam folders made in a temp folder:
the launch line, which shortcuts are the app's, and taking them out beside other shortcuts."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import put_in_steam

from bc250_core import play, steam
from bc250_core.vita_games import Game
from vita3k_manager import ROOT, shortcuts

OTHER = {"appid": -1234, "AppName": "Vita3K", "Exe": '"C:\\Vita3K\\Vita3K.exe"',
         "LaunchOptions": "--frontend sdl -r PCSB00245"}
RELEASE = "C:\\Users\\u\\AppData\\Local\\bc250-windows-suite\\win-vita3k\\app\\Win-Vita3K-Manager.exe"
GAME = Game(Path("C:/Vita3K/fs/ux0/app/PCSB00245"), "Persona 4 Golden", "PCSB00245")


@pytest.fixture(autouse=True)
def release(monkeypatch):
    """The app as a release has it: its own program starts the play mode."""
    monkeypatch.setattr(play, "launcher", lambda root, frozen=None, program=None: (RELEASE, [play.FLAG]))


def test_the_launch_line():
    # The game alone, no --fullscreen
    assert shortcuts.command(GAME) == [RELEASE, "--play", "--frontend", "sdl", "-r", "PCSB00245"]


def test_whose_shortcut_it_is():
    item = {"Exe": f'"{RELEASE}"', "LaunchOptions": "--play --frontend sdl -r PCSB00245"}
    assert shortcuts.ours(item) and shortcuts.for_game(GAME)(item)
    assert shortcuts.ours({key.lower(): value for key, value in item.items()})          # as Steam has written it too
    assert not shortcuts.for_game(Game(Path("C:/Vita3K/fs/ux0/app/PCSE00001"), "Other"))(item)
    assert not shortcuts.ours(OTHER) and not shortcuts.ours({**item, "LaunchOptions": ""})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play --firmware "D:\\PSP2UPDAT.PUP"'})
    assert not shortcuts.ours({**item, "LaunchOptions": "--play --frontend sdl -r"})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play -r "unclosed'})
    assert not shortcuts.ours({**item, "LaunchOptions": "--frontend sdl -r PCSB00245"})     # no play mode


def test_a_folder_name_with_a_space_is_quoted():
    """Windows reads a command line by its double quotes: a homebrew's folder name may hold a space."""
    odd = Game(Path("C:/Vita3K/fs/ux0/app/my homebrew"), "Odd")
    item = {"Exe": f'"{RELEASE}"', "LaunchOptions": '--play --frontend sdl -r "my homebrew"'}
    assert shortcuts.for_game(odd)(item) and shortcuts.command(odd)[-1] == "my homebrew"


def test_a_shortcut_from_the_checkout_is_the_apps_too(monkeypatch):
    monkeypatch.undo()                                                           # the real launcher
    program, before = play.launcher(ROOT)
    item = {"Exe": f'"{program}"', "LaunchOptions": f'{" ".join(before)} --frontend sdl -r {GAME.name}'}
    assert play.FLAG in before and shortcuts.ours(item) and shortcuts.for_game(GAME)(item)


def test_taken_out_with_their_artwork_beside_other_shortcuts(tmp_path):
    folder, other = tmp_path / "Steam", Game(Path("/a/PCSE00002"), "Other")
    put_in_steam(folder, [GAME, GAME, other], [OTHER])
    grid = steam.user_folders(folder)[0] / "grid"
    grid.mkdir()
    for title in (GAME.title, "Other"):
        number = steam.appid(f'"{RELEASE}"', f"[PS Vita] {title}")
        (grid / f"{number}p.png").write_bytes(b"P")
    (grid / "1234p.png").write_bytes(b"P")                                       # another program's
    assert shortcuts.count(folder) == 3 and shortcuts.in_steam(folder) == {"PCSB00245", "PCSE00002"}
    steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.for_game(GAME))])    # one game, its double too
    assert shortcuts.in_steam(folder) == {"PCSE00002"} and len(list(grid.iterdir())) == 2
    steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.ours)])              # every one
    assert shortcuts.count(folder) == 0 and steam.shortcuts(folder) == [OTHER]
    assert [path.name for path in grid.iterdir()] == ["1234p.png"]
