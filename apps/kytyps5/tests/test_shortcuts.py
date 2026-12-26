# SPDX-License-Identifier: GPL-3.0-or-later
"""How a game starts, and the shortcuts earlier versions made (shortcuts.py), on Steam folders made in a temp folder:
the launch line, which shortcuts are the app's, and taking them out beside other shortcuts."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import put_in_steam

from bc250_core import play, steam
from bc250_core import ps5_screen as screen
from bc250_core.ps5_games import Game
from kytyps5_manager import ROOT, shortcuts

OTHER = {"appid": -1234, "AppName": "KytyPS5", "Exe": '"C:\\Kyty\\kyty_emulator.exe"',
         "LaunchOptions": '--game "C:\\Games\\PS5\\x"'}
RELEASE = "C:\\Users\\u\\AppData\\Local\\bc250-windows-suite\\win-kytyps5\\app\\Win-KytyPS5-Manager.exe"
GAME = Game(Path("D:\\Games\\PS5\\My Game\\eboot.bin"), "My Game")


@pytest.fixture(autouse=True)
def release(monkeypatch):
    """The app as a release has it: its own program starts the play mode."""
    monkeypatch.setattr(play, "launcher", lambda root, frozen=None, program=None: (RELEASE, [play.FLAG]))


def test_the_screen_settings_options():
    assert list(screen.SCREENS) == [screen.FULL, screen.WINDOW]                   # full screen first: the default
    assert screen.options(screen.FULL) == ["--fullscreen"]
    assert screen.options(screen.WINDOW) == ["--screen-width", "1280", "--screen-height", "720"]
    assert screen.options("unknown") == ["--fullscreen"]
    assert screen.key(Game(Path("/g/a/eboot.bin"), "A", "PPSA00001")) == "screen/PPSA00001"
    assert screen.key(Game(Path("/g/a/eboot.bin"), "A")) == "screen/a"


def test_the_launch_line():
    assert shortcuts.command(GAME) == [RELEASE, "--play", "--game", str(GAME.folder), "--fullscreen"]
    assert shortcuts.command(GAME, screen.WINDOW)[2:] == ["--game", str(GAME.folder), "--screen-width", "1280",
                                                         "--screen-height", "720"]


def test_whose_shortcut_it_is():
    item = {"Exe": f'"{RELEASE}"', "LaunchOptions": '--play --game "D:\\Games\\PS5\\My Game" --fullscreen'}
    assert shortcuts.ours(item) and shortcuts.for_game(GAME)(item)
    assert shortcuts.ours({key.lower(): value for key, value in item.items()})          # as Steam has written it too
    window = '--play --game "D:\\Games\\PS5\\My Game" --screen-width 1280 --screen-height 720'
    assert shortcuts.for_game(GAME)({**item, "LaunchOptions": window})                  # whatever its Screen setting
    assert shortcuts.for_game(Game(Path("d:/games/ps5/my game/eboot.bin"), "x"))(item)  # Windows' own rule
    assert not shortcuts.for_game(Game(Path("D:\\Games\\PS5\\Other\\eboot.bin"), "Other"))(item)
    assert not shortcuts.ours(OTHER) and not shortcuts.ours({**item, "LaunchOptions": ""})
    assert not shortcuts.ours({**item, "LaunchOptions": "--play --game"})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play --game "unclosed'})
    assert not shortcuts.ours({**item, "LaunchOptions": '--game "D:\\Games\\PS5\\My Game"'})     # no play mode


def test_a_game_at_the_top_of_a_drive():
    """The folder gets a dot there, for the closing quote in a shortcut (core's ps5_screen.folder)."""
    game = Game(Path("E:\\eboot.bin"), "Loose")
    assert shortcuts.command(game)[2:4] == ["--game", "E:\\."]
    assert shortcuts.for_game(game)({"Exe": f'"{RELEASE}"', "LaunchOptions": '--play --game "E:\\." --fullscreen'})


def test_a_shortcut_from_the_checkout_is_the_apps_too(monkeypatch):
    monkeypatch.undo()                                                           # the real launcher
    program, before = play.launcher(ROOT)
    item = {"Exe": f'"{program}"', "LaunchOptions": f'{" ".join(before)} --game "{GAME.folder}" --fullscreen'}
    assert play.FLAG in before and shortcuts.ours(item) and shortcuts.for_game(GAME)(item)


def test_taken_out_with_their_artwork_beside_other_shortcuts(tmp_path):
    folder, other = tmp_path / "Steam", Game(Path("/2/eboot.bin"), "Other")
    put_in_steam(folder, [GAME, GAME, other], [OTHER])
    grid = steam.user_folders(folder)[0] / "grid"
    grid.mkdir()
    for title in ("My Game", "Other"):
        number = steam.appid(f'"{RELEASE}"', f"[PS5] {title}")
        (grid / f"{number}p.png").write_bytes(b"P")
    (grid / "1234p.png").write_bytes(b"P")                                       # another program's
    assert shortcuts.count(folder) == 3 and shortcuts.in_steam(folder) == {str(GAME.eboot), str(other.eboot)}
    steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.for_game(GAME))])    # one game, its double too
    assert shortcuts.in_steam(folder) == {str(other.eboot)} and len(list(grid.iterdir())) == 2
    steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.ours)])              # every one
    assert shortcuts.count(folder) == 0 and steam.shortcuts(folder) == [OTHER]
    assert [path.name for path in grid.iterdir()] == ["1234p.png"]
