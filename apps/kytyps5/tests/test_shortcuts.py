# SPDX-License-Identifier: GPL-3.0-or-later
"""The Steam shortcuts for the games (shortcuts.py) on Steam folders made in a temp folder: the launch line with a
game's Screen setting, which shortcuts are the app's, unique names, adding and removing beside other shortcuts, a
line that is no longer the Screen setting's, and the artwork."""

from __future__ import annotations

import ntpath
from pathlib import Path

import pytest
from conftest import make_game

from bc250_core import play, steam
from bc250_core import ps5_screen as screen
from bc250_core.ps5_games import Game, read_game
from kytyps5_manager import LOGO_PATH, ROOT, shortcuts

PNG_ICON = LOGO_PATH.with_name(f"{LOGO_PATH.stem}-128.png")      # Steam gets the PNG beside the WebP icon
OTHER = {"appid": -1234, "AppName": "KytyPS5", "Exe": '"C:\\Kyty\\kyty_emulator.exe"',
         "LaunchOptions": '--game "C:\\Games\\PS5\\x"'}
RELEASE = "C:\\Users\\u\\AppData\\Local\\bc250-windows-suite\\win-kytyps5\\app\\Win-KytyPS5-Manager.exe"


@pytest.fixture
def release(monkeypatch):
    """The app as a release has it: its own program starts the play mode."""
    monkeypatch.setattr(play, "launcher", lambda root, frozen=None, program=None: (RELEASE, [play.FLAG]))


def _steam(tmp_path: Path) -> Path:
    config = tmp_path / "Steam" / "userdata" / "1000" / "config"
    config.mkdir(parents=True)
    (config / "shortcuts.vdf").write_bytes(steam.write_vdf({"shortcuts": {"0": OTHER}}))
    return tmp_path / "Steam"


def test_the_screen_settings_options():
    assert list(screen.SCREENS) == [screen.FULL, screen.WINDOW]                   # full screen first: the default
    assert screen.options(screen.FULL) == ["--fullscreen"]
    assert screen.options(screen.WINDOW) == ["--screen-width", "1280", "--screen-height", "720"]
    assert screen.options("unknown") == ["--fullscreen"]
    assert screen.key(Game(Path("/g/a/eboot.bin"), "A", "PPSA00001")) == "screen/PPSA00001"
    assert screen.key(Game(Path("/g/a/eboot.bin"), "A")) == "screen/a"


def test_the_launch_line_and_whose_shortcut_it_is(release):
    game = Game(Path("D:\\Games\\PS5\\My Game\\eboot.bin"), "My Game")
    assert shortcuts.launch_options(game) == '--game "D:\\Games\\PS5\\My Game" --fullscreen'
    assert shortcuts.launch_options(game, screen.WINDOW) == ('--game "D:\\Games\\PS5\\My Game" --screen-width 1280 '
                                                             '--screen-height 720')
    item = shortcuts.entry(game, "My Game", LOGO_PATH)
    assert item["Exe"] == f'"{RELEASE}"' and item["StartDir"] == f'"{ntpath.dirname(RELEASE)}\\"'
    assert item["LaunchOptions"] == '--play --game "D:\\Games\\PS5\\My Game" --fullscreen'
    assert item["icon"] == str(PNG_ICON) and item["tags"] == {"0": "PS5", "1": "KytyPS5 Manager"}
    assert shortcuts.command(game) == [RELEASE, "--play", "--game", str(game.folder), "--fullscreen"]   # Start game
    assert shortcuts.command(game, screen.WINDOW)[2:] == ["--game", str(game.folder), "--screen-width", "1280",
                                                         "--screen-height", "720"]
    assert shortcuts.ours(item) and shortcuts.for_game(game)(item)
    assert shortcuts.for_game(Game(Path("d:/games/ps5/my game/eboot.bin"), "x"))(item)  # Windows' own rule
    assert not shortcuts.for_game(Game(Path("D:\\Games\\PS5\\Other\\eboot.bin"), "Other"))(item)
    assert not shortcuts.ours(OTHER) and not shortcuts.ours({**item, "LaunchOptions": ""})
    assert not shortcuts.ours({**item, "LaunchOptions": "--play --game"})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play --game "unclosed'})
    assert not shortcuts.ours({**item, "LaunchOptions": '--game "D:\\Games\\PS5\\My Game"'})     # no play mode


def test_a_game_at_the_top_of_a_drive_keeps_its_closing_quote(release):
    """A backslash before the closing quote would take the quote with it, so the folder gets a dot."""
    game = Game(Path("E:\\eboot.bin"), "Loose")
    assert shortcuts.launch_options(game) == '--game "E:\\." --fullscreen'
    assert shortcuts.command(game)[2:4] == ["--game", "E:\\."]


def test_a_shortcut_from_the_checkout_runs_the_play_mode_through_powershell():
    game = Game(Path("D:\\Games\\PS5\\a\\eboot.bin"), "A")
    item = shortcuts.entry(game, "A", LOGO_PATH)
    assert item["Exe"] == f'"{play.POWERSHELL}"' and str(ROOT / "run.ps1") in item["LaunchOptions"]
    assert item["LaunchOptions"].endswith('--play --game "D:\\Games\\PS5\\a" --fullscreen')
    assert shortcuts.ours(item) and shortcuts.for_game(game)(item)


def test_names_are_unique():
    a = Game(Path("/1/eboot.bin"), "Game", "PPSA00001")
    b = Game(Path("/2/eboot.bin"), "Game", "PPSA00002")
    c = Game(Path("/3/eboot.bin"), "Other", "PPSA00003")
    assert shortcuts.names([a, b, c]) == {a.eboot: "[PS5] Game (PPSA00001)", b.eboot: "[PS5] Game (PPSA00002)",
                                          c.eboot: "[PS5] Other"}


def test_add_then_take_out(tmp_path, qapp, release):
    folder = _steam(tmp_path)
    first = read_game(make_game(tmp_path / "games" / "one", "One", pictures=True))
    second = read_game(make_game(tmp_path / "games" / "two", "Two", "PPSA00002"))
    numbers = steam.write_shortcuts(folder, shortcuts.changes([first, second], [], LOGO_PATH, {}))
    assert shortcuts.in_steam(folder) == {str(first.eboot): "[PS5] One", str(second.eboot): "[PS5] Two"}
    config = steam.user_folders(folder)[0]
    names = sorted(p.name for p in (config / "grid").iterdir())
    assert all(f"{n}{suffix}.png" in names for n in numbers for suffix in ("p", "", "_hero"))
    assert len([n for n in names if n.endswith("_logo.png")]) == 1               # the game with icon0.png alone
    existing = shortcuts.in_steam(folder)
    steam.write_shortcuts(folder, shortcuts.changes([], [first, second], LOGO_PATH, existing))
    assert shortcuts.in_steam(folder) == {} and steam.shortcuts(folder) == [OTHER]
    assert not list((config / "grid").iterdir())                                 # their artwork went too


def test_a_line_that_is_not_the_screen_settings(tmp_path, release):
    """A game in Steam whose Screen setting changed: Update Steam has its line to bring up to date."""
    folder = _steam(tmp_path)
    one = read_game(make_game(tmp_path / "games" / "one", "One"))
    two = read_game(make_game(tmp_path / "games" / "two", "Two", "PPSA00002"))
    steam.write_shortcuts(folder, shortcuts.changes([one, two], [], LOGO_PATH, {}, art=False))
    assert shortcuts.old_lines(folder, [one, two], LOGO_PATH) == set()
    wanted = lambda game: screen.WINDOW if game == two else screen.FULL
    assert shortcuts.old_lines(folder, [one, two], LOGO_PATH, wanted) == {str(two.eboot)}
    steam.write_shortcuts(folder, shortcuts.changes([one, two], [], LOGO_PATH, shortcuts.in_steam(folder), art=False,
                                                    screen_of=wanted))
    assert shortcuts.old_lines(folder, [one, two], LOGO_PATH, wanted) == set()
    assert len(shortcuts.in_steam(folder)) == 2                                   # changed in place, not added


def test_the_artwork_from_the_games_own_pictures(tmp_path, qapp):
    from PyQt6.QtGui import QImage
    game = read_game(make_game(tmp_path / "one", "One", pictures=True))
    art = shortcuts.draw_art(game, LOGO_PATH)
    assert set(art) == {"p", "", "_hero", "_logo"}
    assert art["_logo"] == game.picture("icon0.png").read_bytes()                 # the file as it is
    for suffix in ("p", "", "_hero"):
        image = QImage.fromData(art[suffix], "PNG")
        assert (image.width(), image.height()) == steam.ART[suffix], suffix
    plain = read_game(make_game(tmp_path / "two", "Two"))
    assert set(shortcuts.draw_art(plain, LOGO_PATH)) == {"p", "", "_hero"}        # no icon0.png: no logo


def test_a_cover_from_steamgriddb_in_place_of_the_drawn_portrait(tmp_path, qapp):
    from bc250_core import covers
    game = read_game(make_game(tmp_path / "one", "One"))
    assert shortcuts.COVERS == covers.PORTRAIT and shortcuts.cover_name(game) == covers.name("One", "PPSA00001")
    drawn = shortcuts.draw_art(game, LOGO_PATH)
    change = shortcuts.changes([game], [], LOGO_PATH, {}, found=lambda _g: {"p": b"cover"})[0]
    assert change.art == {**drawn, "p": b"cover"}
