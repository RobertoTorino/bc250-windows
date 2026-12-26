# SPDX-License-Identifier: GPL-3.0-or-later
"""How a game starts, and the shortcuts earlier versions made (shortcuts.py), on Steam folders made in a temp folder:
the launch line, which shortcuts are the app's, and taking them out beside other shortcuts."""

from __future__ import annotations

from pathlib import PureWindowsPath

import pytest
from conftest import put_in_steam

from bc250_core import play, steam
from bc250_core.psp_games import Game
from ppsspp_manager import ROOT, shortcuts

OTHER = {"appid": -1234, "AppName": "PPSSPP", "Exe": '"C:\\PPSSPP\\PPSSPPWindows64.exe"',
         "LaunchOptions": '--fullscreen --pause-menu-exit "C:\\Games\\x.iso"'}
RELEASE = "C:\\Users\\u\\AppData\\Local\\bc250-windows-suite\\win-ppsspp\\app\\Win-PPSSPP-Manager.exe"
GAME = Game(PureWindowsPath("D:\\Games\\PSP\\My Game.iso"), "My Game")


@pytest.fixture(autouse=True)
def release(monkeypatch):
    """The app as a release has it: its own program starts the play mode."""
    monkeypatch.setattr(play, "launcher", lambda root, frozen=None, program=None: (RELEASE, [play.FLAG]))


def test_the_launch_line():
    assert shortcuts.command(GAME) == [RELEASE, "--play", "--fullscreen", "--pause-menu-exit", str(GAME.file)]


def test_whose_shortcut_it_is():
    item = {"Exe": f'"{RELEASE}"', "LaunchOptions": '--play --fullscreen --pause-menu-exit "D:\\Games\\PSP\\My Game.iso"'}
    assert shortcuts.ours(item) and shortcuts.for_game(GAME)(item)
    assert shortcuts.ours({key.lower(): value for key, value in item.items()})          # as Steam has written it too
    assert shortcuts.for_game(Game(PureWindowsPath("d:/games/psp/my game.iso"), "x"))(item)   # Windows' own rule
    assert not shortcuts.for_game(Game(PureWindowsPath("D:\\Games\\PSP\\Other.iso"), "Other"))(item)
    assert not shortcuts.ours(OTHER) and not shortcuts.ours({**item, "LaunchOptions": ""})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play "D:\\Games\\My Game.iso"'})
    assert not shortcuts.ours({**item, "LaunchOptions": "--play --fullscreen --pause-menu-exit"})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play --fullscreen --pause-menu-exit "unclosed'})
    assert not shortcuts.ours({**item,                                                                # no play mode
                               "LaunchOptions": '--fullscreen --pause-menu-exit "D:\\Games\\My Game.iso"'})


def test_a_shortcut_from_the_checkout_is_the_apps_too(monkeypatch):
    monkeypatch.undo()                                                           # the real launcher
    program, before = play.launcher(ROOT)
    item = {"Exe": f'"{program}"', "LaunchOptions": f'{" ".join(before)} --fullscreen --pause-menu-exit "{GAME.file}"'}
    assert play.FLAG in before and shortcuts.ours(item) and shortcuts.for_game(GAME)(item)


def test_taken_out_with_their_artwork_beside_other_shortcuts(tmp_path):
    folder, other = tmp_path / "Steam", Game(PureWindowsPath("C:\\2.iso"), "Other")
    put_in_steam(folder, [GAME, GAME, other], [OTHER])
    grid = steam.user_folders(folder)[0] / "grid"
    grid.mkdir()
    for title in ("My Game", "Other"):
        number = steam.appid(f'"{RELEASE}"', f"[PSP] {title}")
        (grid / f"{number}p.png").write_bytes(b"P")
    (grid / "1234p.png").write_bytes(b"P")                                       # another program's
    assert shortcuts.count(folder) == 3 and shortcuts.in_steam(folder) == {str(GAME.file), str(other.file)}
    steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.for_game(GAME))])    # one game, its double too
    assert shortcuts.in_steam(folder) == {str(other.file)} and len(list(grid.iterdir())) == 2
    steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.ours)])              # every one
    assert shortcuts.count(folder) == 0 and steam.shortcuts(folder) == [OTHER]
    assert [path.name for path in grid.iterdir()] == ["1234p.png"]
