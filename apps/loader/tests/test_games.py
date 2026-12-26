# SPDX-License-Identifier: GPL-3.0-or-later
"""The emulators' games in the list: where they are looked for, what starts them and what is missing."""

from __future__ import annotations

import pytest
import samples

from bc250_core import builds
from game_loader import ROOT, games

SUITE = ROOT.parent.parent


@pytest.fixture
def manager(tmp_path, monkeypatch):
    """Win shadPS4 Manager's folder, still empty."""
    monkeypatch.setattr(games, "app_data", lambda app_id: tmp_path / "data" / app_id)
    return tmp_path / "data/win-shadps4"


def test_the_ps4_games_of_the_user_folder_and_a_drive(tmp_path, manager):
    first = samples.put(tmp_path / "home/Games/PS4/[PS4] Beta/eboot.bin")
    picture = samples.put(first.parent / "sce_sys/icon0.png")
    second = samples.put(tmp_path / "card/Games/PS4/Alpha/eboot.bin")
    samples.put(tmp_path / "card/elsewhere/Gamma/eboot.bin")
    samples.put(manager / "app/Win-shadPS4-Manager.exe")
    alpha, beta = games.ps4(tmp_path / "home", lambda: [tmp_path / "card", tmp_path / "empty"])
    assert (alpha.title, alpha.file, alpha.icon) == ("Alpha", second, None)
    assert (beta.title, beta.source, beta.file, beta.icon) == ("Beta", "PS4", first, picture)
    assert beta.command == [str(manager / "app/Win-shadPS4-Manager.exe"), "--play", "-f", "true", "-g", str(first)]
    assert beta.root == manager


def test_the_xbox_360_games_of_the_user_folder_and_a_drive(tmp_path, manager):
    first = xex(tmp_path / "home/Games/XBOX360/Gears of War/default.xex")
    second = xex(tmp_path / "card/Games/XBOX360/Braid.xex")
    xex(tmp_path / "home/Games/PS4/Other/default.xex")
    braid, gears = games.xbox360(tmp_path / "home", lambda: [tmp_path / "card"])
    root = tmp_path / "data/win-xenia"
    assert (braid.title, braid.file, braid.icon) == ("Braid", second, None)
    assert (gears.title, gears.source, gears.file, gears.root) == ("Gears of War", "XBOX 360", first, root)
    assert gears.command == [str(root / "app/Win-Xenia-Manager.exe"), "--play", "--fullscreen=true", str(first)]


def xex(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"XEX2" + bytes(0x100))
    return path


@pytest.mark.parametrize("emulator, app, manager_exe, program", [
    (games.SHADPS4, "win-shadps4", "Win-shadPS4-Manager.exe", "shadPS4.exe"),
    (games.XENIA, "win-xenia", "Win-Xenia-Manager.exe", "xenia_canary.exe")])
def test_it_says_what_is_missing(tmp_path, manager, emulator, app, manager_exe, program):
    root = tmp_path / "data" / app
    assert emulator.needs == f"Install {emulator.manager} first"
    assert samples.put(root / "app" / manager_exe) == emulator.starts
    assert emulator.needs == f"Install {emulator.name} in {emulator.manager} first"
    samples.put(root / "emulator/build" / program)
    samples.put(root / "emulator" / builds.CURRENT, "build")
    assert emulator.needs == ""


def test_a_game_says_what_is_missing(tmp_path, manager):
    samples.put(tmp_path / "Games/PS4/A/eboot.bin")
    xex(tmp_path / "Games/XBOX360/B.xex")
    assert [game.problem for game in games.ps4(tmp_path, lambda: [])] == ["Install Win shadPS4 Manager first"]
    assert [game.problem for game in games.xbox360(tmp_path, lambda: [])] == ["Install Win Xenia Manager first"]


def test_no_folder_is_made(tmp_path, manager):
    assert games.ps4(tmp_path, lambda: []) == games.xbox360(tmp_path, lambda: []) == []
    assert not (tmp_path / "Games").exists()


def test_the_managers_are_the_apps_of_this_suite():
    """The names here are those of the managers' own code: a program, a folder or an emulator renamed there fails here."""
    for emulator, app, package in ((games.SHADPS4, "shadps4", "shadps4_manager"), (games.XENIA, "xenia", "xenia_manager")):
        source = SUITE / "apps" / app / package
        own = (source / "__init__.py").read_text(encoding="utf-8")
        assert f'APP_NAME = "{emulator.manager}"' in own and f'APP_ID = "{emulator.app}"' in own
        assert f'EXE_NAME = "{emulator.starts.stem}"' in own
        assert f'MEMBER = "{emulator.program}"' in (source / "emulator.py").read_text(encoding="utf-8")
