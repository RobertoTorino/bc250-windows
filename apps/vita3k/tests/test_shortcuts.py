# SPDX-License-Identifier: GPL-3.0-or-later
"""The Steam shortcuts for the games (shortcuts.py) on Steam folders made in a temp folder: the launch line, which
shortcuts are the app's, unique names, adding and removing beside other shortcuts, and the artwork."""

from __future__ import annotations

import ntpath
from pathlib import Path

import pytest
from conftest import make_game

from bc250_core import play, steam
from bc250_core.vita_games import Game, read_game
from vita3k_manager import LOGO_PATH, ROOT, shortcuts

PNG_ICON = LOGO_PATH.with_name(f"{LOGO_PATH.stem}-128.png")      # Steam gets the PNG beside the WebP icon
OTHER = {"appid": -1234, "AppName": "Vita3K", "Exe": '"C:\\Vita3K\\Vita3K.exe"',
         "LaunchOptions": "--frontend sdl -r PCSB00245"}
RELEASE = "C:\\Users\\u\\AppData\\Local\\bc250-windows-suite\\win-vita3k\\app\\Win-Vita3K-Manager.exe"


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
    game = Game(Path("C:/Vita3K/fs/ux0/app/PCSB00245"), "Persona 4 Golden", "PCSB00245")
    options = shortcuts.launch_options(game)
    assert options == "--frontend sdl -r PCSB00245"                                # the game alone, no --fullscreen
    item = shortcuts.entry(game, "[PS Vita] Persona 4 Golden", LOGO_PATH)
    assert item["Exe"] == f'"{RELEASE}"' and item["StartDir"] == f'"{ntpath.dirname(RELEASE)}\\"'
    assert item["LaunchOptions"] == "--play --frontend sdl -r PCSB00245"
    assert item["icon"] == str(PNG_ICON) and item["tags"] == {"0": "PS Vita", "1": "Vita3K Manager"}
    assert shortcuts.command(game) == [RELEASE, "--play", "--frontend", "sdl", "-r", "PCSB00245"]
    assert shortcuts.ours(item) and shortcuts.for_game(game)(item)
    assert not shortcuts.for_game(Game(Path("C:/Vita3K/fs/ux0/app/PCSE00001"), "Other"))(item)
    assert not shortcuts.ours(OTHER) and not shortcuts.ours({**item, "LaunchOptions": ""})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play --firmware "D:\\PSP2UPDAT.PUP"'})
    assert not shortcuts.ours({**item, "LaunchOptions": "--play --frontend sdl -r"})
    assert not shortcuts.ours({**item, "LaunchOptions": '--play -r "unclosed'})
    assert not shortcuts.ours({**item, "LaunchOptions": "--frontend sdl -r PCSB00245"})     # no play mode


def test_a_folder_name_with_a_space_is_quoted(release):
    """Windows reads a command line by its double quotes: a homebrew's folder name may hold a space."""
    odd = Game(Path("C:/Vita3K/fs/ux0/app/my homebrew"), "Odd")
    assert shortcuts.launch_options(odd) == '--frontend sdl -r "my homebrew"'
    item = shortcuts.entry(odd, "[PS Vita] Odd", LOGO_PATH)
    assert shortcuts.for_game(odd)(item) and shortcuts.command(odd)[-1] == "my homebrew"


def test_a_shortcut_from_the_checkout_runs_the_play_mode_through_powershell():
    game = Game(Path("C:/Vita3K/fs/ux0/app/PCSB00245"), "A", "PCSB00245")
    item = shortcuts.entry(game, "A", LOGO_PATH)
    assert item["Exe"] == f'"{play.POWERSHELL}"' and str(ROOT / "run.ps1") in item["LaunchOptions"]
    assert item["LaunchOptions"].endswith("--play --frontend sdl -r PCSB00245") and shortcuts.ours(item)


def test_names_are_unique():
    a = Game(Path("/a/PCSB00001"), "Game", "PCSB00001")
    b = Game(Path("/a/PCSE00002"), "Game", "PCSE00002")
    c = Game(Path("/a/PCSB00003"), "Other", "PCSB00003")
    assert shortcuts.names([a, b, c]) == {"PCSB00001": "[PS Vita] Game (PCSB00001)",
                                          "PCSE00002": "[PS Vita] Game (PCSE00002)", "PCSB00003": "[PS Vita] Other"}


def test_add_then_take_out(tmp_path, qapp):
    folder = _steam(tmp_path)
    first = read_game(make_game(tmp_path / "vita", "One", "PCSB00001", pictures=True))
    second = read_game(make_game(tmp_path / "vita", "Two", "PCSE00002"))
    numbers = steam.write_shortcuts(folder, shortcuts.changes([first, second], [], LOGO_PATH, {}))
    assert shortcuts.in_steam(folder) == {"PCSB00001": "[PS Vita] One", "PCSE00002": "[PS Vita] Two"}
    config = steam.user_folders(folder)[0]
    assert sorted(p.name for p in (config / "grid").iterdir()) == sorted(
        [f"{n}{suffix}.png" for n in numbers for suffix in ("p", "", "_hero")] + [f"{numbers[0]}_logo.png"])
    item = steam.shortcuts(folder)[1]
    assert item["icon"] == str(first.picture("icon0.png"))                      # the game's own icon
    existing = shortcuts.in_steam(folder)
    steam.write_shortcuts(folder, shortcuts.changes([], [first, second], LOGO_PATH, existing))
    assert shortcuts.in_steam(folder) == {} and steam.shortcuts(folder) == [OTHER]
    assert not list((config / "grid").iterdir())                                 # their artwork went too


def test_a_shortcut_taken_out_under_the_name_it_has(tmp_path, release):
    folder = _steam(tmp_path)
    a = Game(Path("/a/PCSB00001"), "Game", "PCSB00001")
    b = Game(Path("/a/PCSE00002"), "Game", "PCSE00002")
    steam.write_shortcuts(folder, shortcuts.changes([a, b], [], LOGO_PATH, {}, art=False))
    grid = steam.user_folders(folder)[0] / "grid"
    grid.mkdir()
    named = steam.appid(f'"{RELEASE}"', "[PS Vita] Game (PCSB00001)")
    (grid / f"{named}p.png").write_bytes(b"P")
    steam.write_shortcuts(folder, shortcuts.changes([], [a], LOGO_PATH, shortcuts.in_steam(folder)))
    assert shortcuts.in_steam(folder) == {"PCSE00002": "[PS Vita] Game (PCSE00002)"} and not list(grid.iterdir())


def test_artwork_sizes_with_and_without_the_games_pictures(tmp_path, qapp):
    from PyQt6.QtGui import QImage
    with_pictures = read_game(make_game(tmp_path, "A", "PCSB00001", pictures=True))
    without = read_game(make_game(tmp_path, "B", "PCSB00002"))
    for game, logo in ((with_pictures, {"_logo"}), (without, set())):
        art = shortcuts.draw_art(game, LOGO_PATH)
        assert set(art) == {"p", "", "_hero"} | logo                             # a logo only from icon0.png
        for suffix in ("p", "", "_hero"):
            image = QImage.fromData(art[suffix], "PNG")
            assert (image.width(), image.height()) == steam.ART[suffix], suffix
    art = shortcuts.draw_art(with_pictures, LOGO_PATH)
    hero = QImage.fromData(art["_hero"], "PNG")
    assert hero.pixelColor(10, 10).name() == "#00ff00"                            # pic0.png fills the banner
    wide = QImage.fromData(art[""], "PNG")
    assert wide.pixelColor(460, 215).name() == "#ff0000"                          # icon0.png in the middle
    logo = QImage.fromData(art["_logo"], "PNG")
    assert (logo.width(), logo.height()) == (128, 128) and logo.pixelColor(10, 10).name() == "#ff0000"


def test_pictures_from_steamgriddb_in_place_of_the_drawn_ones(tmp_path, qapp):
    game = read_game(make_game(tmp_path, "A", "PCSB01234", pictures=True))
    assert shortcuts.COVERS == ("p",) and shortcuts.cover_name(game) == "PCSB01234"
    drawn = shortcuts.draw_art(game, LOGO_PATH)
    change = shortcuts.changes([game], [], LOGO_PATH, {}, found=lambda _g: {"p": b"cover"})[0]
    assert change.art == {**drawn, "p": b"cover"}
    assert shortcuts.changes([game], [], LOGO_PATH, {})[0].art == drawn
