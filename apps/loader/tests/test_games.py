# SPDX-License-Identifier: GPL-3.0-or-later
"""The emulators' games in the list: where they are looked for, what starts them and what is missing."""

from __future__ import annotations

import struct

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


def test_the_ps2_games_of_the_user_folder_and_a_drive(tmp_path, manager):
    first = samples.put(tmp_path / "home/Games/PS2/SLUS_215.53.Lumines Plus.chd")
    second = samples.put(tmp_path / "card/Games/PS2/Ico/Ico (Europe).cso")
    samples.put(tmp_path / "home/Games/PS2/BIOS/SCPH-70012.bin")
    ico, lumines = games.ps2(tmp_path / "home", lambda: [tmp_path / "card"])
    root = tmp_path / "data/win-pcsx2"
    assert (ico.title, ico.file, ico.icon) == ("Ico (Europe)", second, None)
    assert (lumines.title, lumines.source, lumines.file, lumines.root) == ("Lumines Plus", "PS2", first, root)
    assert lumines.command == [str(root / "app/Win-PCSX2-Manager.exe"), "--play", "-nogui", "-fullscreen", "--",
                               str(first)]


def test_a_ps2_game_has_the_title_of_pcsx2_and_needs_a_bios(tmp_path, manager, monkeypatch):
    root, seen, scan = tmp_path / "data/win-pcsx2", [], games.ps2_games.scan
    samples.put(tmp_path / "Games/PS2/A.chd")
    samples.put(root / "app/Win-PCSX2-Manager.exe")
    samples.put(root / "emulator/build/pcsx2-qt.exe")
    samples.put(root / "emulator" / builds.CURRENT, "build")
    samples.put(root / "emulator/build/resources/GameIndex.yaml", 'SLUS-21553:\n  name: "Lumines Plus"\n')
    monkeypatch.setattr(games.ps2_games, "scan", lambda folders, titles: seen.append(titles) or scan(folders, titles))
    [game] = games.ps2(tmp_path, lambda: [])
    assert game.problem == "Add the BIOS of a PS2 in Win PCSX2 Manager first"
    samples.put(root / "PCSX2/bios/SCPH-70012.bin")
    assert [game.problem for game in games.ps2(tmp_path, lambda: [])] == [""]
    assert seen[-1] == {"SLUS-21553": "Lumines Plus"}


def test_the_psp_games_of_the_user_folder_a_drive_and_the_memory_stick(tmp_path, manager):
    root = tmp_path / "data/win-ppsspp"
    first = samples.put(tmp_path / "home/Games/PSP/Lumines (USA).chd")
    second = samples.put(tmp_path / "card/Games/PSP/Daxter/Daxter.chd")
    third = root / "PPSSPP/PSP/GAME/Cave/EBOOT.PBP"
    third.parent.mkdir(parents=True)
    third.write_bytes(pbp("Cave Story"))
    cave, daxter, lumines = games.psp(tmp_path / "home", lambda: [tmp_path / "card"])
    assert (cave.title, cave.file) == ("Cave Story", third)
    assert (daxter.title, daxter.file, daxter.icon) == ("Daxter", second, None)
    assert (lumines.title, lumines.source, lumines.file, lumines.root) == ("Lumines (USA)", "PSP", first, root)
    assert lumines.command == [str(root / "app/Win-PPSSPP-Manager.exe"), "--play", "--fullscreen", "--pause-menu-exit",
                               str(first)]


def pbp(title):
    """The start of an EBOOT.PBP: its PARAM.SFO with the title."""
    text = title.encode() + b"\0"
    sfo = b"\0PSF" + struct.pack("<4I", 0x101, 36, 44, 1) + struct.pack("<HHIII", 0, 0x0204, len(text), len(text), 0)
    sfo += b"TITLE\0\0\0" + text
    return b"\0PBP" + struct.pack("<9I", 0x10000, 40, *[40 + len(sfo)] * 7) + sfo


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
    (games.PCSX2, "win-pcsx2", "Win-PCSX2-Manager.exe", "pcsx2-qt.exe"),
    (games.PPSSPP, "win-ppsspp", "Win-PPSSPP-Manager.exe", "PPSSPPWindows64.exe"),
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
    samples.put(tmp_path / "Games/PS2/C.chd")
    samples.put(tmp_path / "Games/PSP/D.chd")
    xex(tmp_path / "Games/XBOX360/B.xex")
    assert [game.problem for game in games.ps4(tmp_path, lambda: [])] == ["Install Win shadPS4 Manager first"]
    assert [game.problem for game in games.ps2(tmp_path, lambda: [])] == ["Install Win PCSX2 Manager first"]
    assert [game.problem for game in games.psp(tmp_path, lambda: [])] == ["Install Win PPSSPP Manager first"]
    assert [game.problem for game in games.xbox360(tmp_path, lambda: [])] == ["Install Win Xenia Manager first"]


def test_no_folder_is_made(tmp_path, manager):
    for find in (games.ps4, games.ps2, games.psp, games.xbox360):
        assert find(tmp_path, lambda: []) == []
    assert not (tmp_path / "Games").exists()


def test_the_managers_are_the_apps_of_this_suite():
    """The names here are those of the managers' own code: a program, a folder or an emulator renamed there fails here."""
    for emulator, app, package in ((games.SHADPS4, "shadps4", "shadps4_manager"), (games.PCSX2, "pcsx2", "pcsx2_manager"),
                                   (games.PPSSPP, "ppsspp", "ppsspp_manager"), (games.XENIA, "xenia", "xenia_manager")):
        source = SUITE / "apps" / app / package
        own = (source / "__init__.py").read_text(encoding="utf-8")
        assert f'APP_NAME = "{emulator.manager}"' in own and f'APP_ID = "{emulator.app}"' in own
        assert f'EXE_NAME = "{emulator.starts.stem}"' in own
        assert f'MEMBER = "{emulator.program}"' in (source / "emulator.py").read_text(encoding="utf-8")
    pcsx2 = (SUITE / "apps/pcsx2/pcsx2_manager/userdata.py").read_text(encoding="utf-8")
    assert 'app_data(APP_ID) / "PCSX2"' in pcsx2 and 'home / "bios"' in pcsx2      # where a BIOS is looked for
    ppsspp = (SUITE / "apps/ppsspp/ppsspp_manager/emulator.py").read_text(encoding="utf-8")
    assert 'app_data(APP_ID) / "PPSSPP"' in ppsspp                              # and PPSSPP's memory stick
