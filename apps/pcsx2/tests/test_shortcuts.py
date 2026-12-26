# SPDX-License-Identifier: GPL-3.0-or-later
"""The Steam shortcuts for the games (shortcuts.py) on Steam folders made in a temp folder: the launch line, which
shortcuts are the app's, unique names, adding and removing beside other shortcuts, and the drawn artwork."""

from __future__ import annotations

import ntpath
from pathlib import Path, PureWindowsPath

import pytest
from conftest import make_disc

from bc250_core import play, steam
from bc250_core.ps2_games import Game, read_disc
from pcsx2_manager import LOGO_PATH, ROOT, shortcuts

PNG_ICON = LOGO_PATH.with_name(f"{LOGO_PATH.stem}-128.png")      # Steam gets the PNG beside the WebP icon
OTHER = {"appid": -1234, "AppName": "PCSX2", "Exe": '"C:\\PCSX2\\pcsx2-qt.exe"',
         "LaunchOptions": '-nogui -fullscreen -- "C:\\Games\\x.iso"'}
RELEASE = "C:\\Users\\u\\AppData\\Local\\bc250-windows-suite\\win-pcsx2\\app\\Win-PCSX2-Manager.exe"


@pytest.fixture
def release(monkeypatch):
    """The app as a release has it: its own program starts the play mode."""
    monkeypatch.setattr(play, "launcher", lambda root, frozen=None, program=None: (RELEASE, [play.FLAG]))


def _steam(tmp_path: Path) -> Path:
    config = tmp_path / "Steam" / "userdata" / "1000" / "config"
    config.mkdir(parents=True)
    (config / "shortcuts.vdf").write_bytes(steam.write_vdf({"shortcuts": {"0": OTHER}}))
    return tmp_path / "Steam"


def test_the_launch_line_and_whose_shortcut_it_is(release):
    game = Game(PureWindowsPath("D:\\Games\\PS2\\My Game.iso"), "My Game")
    assert shortcuts.launch_options(game) == '-nogui -fullscreen -- "D:\\Games\\PS2\\My Game.iso"'
    item = shortcuts.entry(game, "My Game", LOGO_PATH)
    assert item["Exe"] == f'"{RELEASE}"' and item["StartDir"] == f'"{ntpath.dirname(RELEASE)}\\"'
    assert item["LaunchOptions"] == '--play -nogui -fullscreen -- "D:\\Games\\PS2\\My Game.iso"'
    assert item["icon"] == str(PNG_ICON) and item["tags"] == {"0": "PS2", "1": "PCSX2 Manager"}
    assert shortcuts.command(game) == [RELEASE, "--play", "-nogui", "-fullscreen", "--", str(game.file)]  # Start game
    assert shortcuts.ours(item) and shortcuts.for_game(game)(item)
    assert shortcuts.for_game(Game(PureWindowsPath("d:/games/ps2/my game.iso"), "x"))(item)       # Windows' own rule
    assert not shortcuts.for_game(Game(PureWindowsPath("D:\\Games\\PS2\\Other.iso"), "Other"))(item)
    assert not shortcuts.ours(OTHER) and not shortcuts.ours({**item, "LaunchOptions": ""})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play "D:\\Games\\My Game.iso"'})       # no -nogui
    assert not shortcuts.ours({**item, "LaunchOptions": "--play -nogui -fullscreen --"})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play -nogui "unclosed'})
    assert not shortcuts.ours({**item, "LaunchOptions": '-nogui -fullscreen -- "D:\\Games\\My Game.iso"'})  # no play mode


def test_a_shortcut_from_the_checkout_runs_the_play_mode_through_powershell():
    game = Game(PureWindowsPath("D:\\Games\\a.iso"), "A")
    item = shortcuts.entry(game, "A", LOGO_PATH)
    assert item["Exe"] == f'"{play.POWERSHELL}"' and str(ROOT / "run.ps1") in item["LaunchOptions"]
    assert item["LaunchOptions"].endswith('--play -nogui -fullscreen -- "D:\\Games\\a.iso"')
    assert shortcuts.ours(item) and shortcuts.for_game(game)(item)


def test_names_are_unique():
    a = Game(Path("/1.iso"), "Game", "SLUS-00001")
    b = Game(Path("/2.iso"), "Game", "SLES-00002")
    c = Game(Path("/3.iso"), "Other", "SLUS-00003")
    assert shortcuts.names([a, b, c]) == {a.file: "[PS2] Game (SLUS-00001)", b.file: "[PS2] Game (SLES-00002)",
                                          c.file: "[PS2] Other"}


def test_add_then_take_out(tmp_path, qapp, release):
    folder = _steam(tmp_path)
    first = read_disc(make_disc(tmp_path / "games" / "One.iso", "SLUS_000.01"))
    second = read_disc(make_disc(tmp_path / "games" / "Two.iso", "SLUS_000.02"))
    numbers = steam.write_shortcuts(folder, shortcuts.changes([first, second], [], LOGO_PATH, {}))
    assert shortcuts.in_steam(folder) == {str(first.file): "[PS2] One", str(second.file): "[PS2] Two"}
    config = steam.user_folders(folder)[0]
    assert sorted(p.name for p in (config / "grid").iterdir()) == sorted(
        f"{n}{suffix}.png" for n in numbers for suffix in ("p", "", "_hero", "_logo"))     # the logo: the icon
    existing = shortcuts.in_steam(folder)
    steam.write_shortcuts(folder, shortcuts.changes([], [first, second], LOGO_PATH, existing))
    assert shortcuts.in_steam(folder) == {} and steam.shortcuts(folder) == [OTHER]
    assert not list((config / "grid").iterdir())                                 # their artwork went too


def test_a_shortcut_taken_out_under_the_name_it_has(tmp_path, release):
    folder = _steam(tmp_path)
    a = Game(PureWindowsPath("C:\\1.iso"), "Game", "SLUS-00001")
    b = Game(PureWindowsPath("C:\\2.iso"), "Game", "SLES-00002")
    steam.write_shortcuts(folder, shortcuts.changes([a, b], [], LOGO_PATH, {}, art=False))
    grid = steam.user_folders(folder)[0] / "grid"
    grid.mkdir()
    named = steam.appid(f'"{RELEASE}"', "[PS2] Game (SLUS-00001)")
    (grid / f"{named}p.png").write_bytes(b"P")
    steam.write_shortcuts(folder, shortcuts.changes([], [a], LOGO_PATH, shortcuts.in_steam(folder)))
    assert shortcuts.in_steam(folder) == {"C:\\2.iso": "[PS2] Game (SLES-00002)"} and not list(grid.iterdir())


def test_the_drawn_artwork(tmp_path, qapp):
    from PyQt6.QtGui import QImage
    game = Game(Path("/games/Okami.iso"), "Okami", "SLUS-21115")
    art = shortcuts.draw_art(game, LOGO_PATH)
    assert set(art) == {"p", "", "_hero", "_logo"}                               # a PS2 disc gives no pictures
    assert QImage.fromData(art["_logo"], "PNG").size() == QImage(str(LOGO_PATH)).size()   # the app's icon instead
    for suffix in ("p", "", "_hero"):
        image = QImage.fromData(art[suffix], "PNG")
        assert (image.width(), image.height()) == steam.ART[suffix], suffix


def test_pictures_from_steamgriddb_in_place_of_the_drawn_ones(tmp_path, qapp):
    """All four from SteamGridDB: a PS2 disc brings none. The title is the file's name, whose tags are left out
    when SteamGridDB is asked."""
    from bc250_core import covers
    game = read_disc(make_disc(tmp_path / "Gran Turismo 4 (USA) (v2.00).iso", "SCUS_973.28"))
    assert game.title == "Gran Turismo 4 (USA) (v2.00)" and covers.search_title(game.title) == "Gran Turismo 4"
    assert shortcuts.COVERS == ("p", "", "_hero", "_logo") and shortcuts.cover_name(game) == "SCUS-97328"
    drawn = shortcuts.draw_art(game, LOGO_PATH)
    change = shortcuts.changes([game], [], LOGO_PATH, {}, found=lambda _g: {"p": b"cover", "_hero": b"hero"})[0]
    assert change.art == {**drawn, "p": b"cover", "_hero": b"hero"}             # the others stay drawn
    assert shortcuts.changes([game], [], LOGO_PATH, {})[0].art == drawn
