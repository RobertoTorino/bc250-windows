# SPDX-License-Identifier: GPL-3.0-or-later
"""The emulators' games in the list: where they are looked for, what starts them and what is missing."""

from __future__ import annotations

import json
import struct

import pytest
import samples
from PyQt6.QtCore import QSettings

from bc250_core import builds, pc_games, ps5_screen
from bc250_core.processes import Detail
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


def test_the_ps5_games_of_the_user_folder_and_a_drive(tmp_path, manager):
    root = tmp_path / "data/win-kytyps5"
    first = ps5_game(tmp_path / "home/Games/PS5/PPSA00001-app0", "Beta", "PPSA00001")
    picture = samples.put(first / "sce_sys/icon0.png")
    second = ps5_game(tmp_path / "card/Games/PS5/Alpha", "Alpha", "PPSA00002")
    alpha, beta = games.ps5(tmp_path / "home", lambda: [tmp_path / "card"])
    assert (alpha.title, alpha.file, alpha.icon) == ("Alpha", second, None)
    assert (beta.title, beta.source, beta.file, beta.root, beta.icon) == ("Beta", "PS5", first, root, picture)
    assert beta.command == [str(root / "app/Win-KytyPS5-Manager.exe"), "--play", "--game", str(first), "--fullscreen"]


def test_a_ps5_game_starts_with_the_screen_setting_of_its_manager(tmp_path, manager):
    """The settings are those of the manager's own INFO: the same file, the same key."""
    ps5_game(tmp_path / "Games/PS5/A", "A", "PPSA00001")
    ps5_game(tmp_path / "Games/PS5/B", "B", "PPSA00002")
    kept = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, "bc250-windows-suite", "win-kytyps5")
    kept.setValue("screen/PPSA00002", ps5_screen.WINDOW)
    kept.sync()
    first, second = games.ps5(tmp_path, lambda: [])
    assert first.arguments[3:] == ["--fullscreen"]
    assert second.arguments[3:] == ["--screen-width", "1280", "--screen-height", "720"]


def ps5_game(folder, title, title_id):
    samples.put(folder / "eboot.bin")
    samples.put(folder / "sce_sys/param.json", json.dumps({"titleId": title_id, "localizedParameters": {
        "defaultLanguage": "en-US", "en-US": {"titleName": title}}}))
    return folder


def test_the_ps3_games_of_the_user_folder_a_drive_and_rpcs3(tmp_path, manager):
    root = tmp_path / "data/win-rpcs3"
    first = ps3_game(tmp_path / "home/Games/PS3/Souls/PS3_GAME", "Demon's Souls")
    second = ps3_game(tmp_path / "card/Games/PS3/Ico/PS3_GAME", "Ico")
    third = ps3_game(root / "RPCS3/dev_hdd0/game/NPUB30001", "Flower")
    fourth = ps3_game(tmp_path / "elsewhere/Vice/PS3_GAME", "Vice")
    samples.put(root / "RPCS3/config/games.yml", f"BLUS00004: {(tmp_path / 'elsewhere/Vice').as_posix()}/\n")
    souls, flower, ico, vice = games.ps3(tmp_path / "home", lambda: [tmp_path / "card"])
    assert (ico.file, flower.file, vice.file) == (second, third, fourth)
    assert (souls.title, souls.source, souls.file, souls.root, souls.icon) == ("Demon's Souls", "PS3", first, root, None)
    assert souls.command == [str(root / "app/Win-RPCS3-Manager.exe"), "--play", "--no-gui", "--fullscreen", str(first)]


def test_a_ps3_game_needs_the_firmware_and_a_whole_disc(tmp_path, manager):
    root = tmp_path / "data/win-rpcs3"
    ps3_game(tmp_path / "Games/PS3/A/PS3_GAME", "A")
    samples.put(root / "app/Win-RPCS3-Manager.exe")
    samples.put(root / "emulator/build/rpcs3.exe")
    samples.put(root / "emulator" / builds.CURRENT, "build")
    problem = lambda: [game.problem for game in games.ps3(tmp_path, lambda: [])]                    # noqa: E731
    assert problem() == ["Install the firmware of a PS3 in Win RPCS3 Manager first"]
    samples.put(root / "RPCS3/dev_flash/vsh/etc/version.txt", "release:04.9200:")
    assert problem() == ["Its PS3_DISC.SFB is missing or damaged"]
    samples.put(tmp_path / "Games/PS3/A/PS3_DISC.SFB", ".SFB")
    assert problem() == [""]


def ps3_game(content, title):
    samples.put(content / "PARAM.SFO").write_bytes(sfo(title))
    return samples.put(content / "USRDIR/EBOOT.BIN")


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


def sfo(title):
    """A PARAM.SFO with the title alone."""
    text = title.encode() + b"\0"
    head = b"\0PSF" + struct.pack("<4I", 0x101, 36, 44, 1) + struct.pack("<HHIII", 0, 0x0204, len(text), len(text), 0)
    return head + b"TITLE\0\0\0" + text


def pbp(title):
    """The start of an EBOOT.PBP: its PARAM.SFO."""
    first = sfo(title)
    return b"\0PBP" + struct.pack("<9I", 0x10000, 40, *[40 + len(first)] * 7) + first


def test_the_ps_vita_games_installed_in_vita3k(tmp_path, manager):
    root = tmp_path / "data/win-vita3k"
    picture = samples.put(vita_game(root, "PCSB00245", "Persona 4 Golden") / "sce_sys/icon0.png")
    vita_game(root, "PCSE00020", "Alpha")
    samples.put(tmp_path / "Games/Vita/Not installed.vpk")
    alpha, persona = games.vita()
    assert (alpha.title, alpha.icon, alpha.problem) == ("Alpha", None, "Install Win Vita3K Manager first")
    assert (persona.title, persona.source, persona.root, persona.icon) == ("Persona 4 Golden", "PS Vita", root, picture)
    assert persona.command == [str(root / "app/Win-Vita3K-Manager.exe"), "--play", "--frontend", "sdl", "-r", "PCSB00245"]


def test_the_ps_vita_game_that_runs_is_known_by_its_name(tmp_path, manager):
    root = tmp_path / "data/win-vita3k"
    vita_game(root, "PCSB00245", "One")
    vita_game(root, "PCSE00020", "Two")
    runs = pc_games.running(games.vita(), lambda: [Detail(5, 1, "Vita3K.exe", 5, 0, False)],
                            lambda pid: str(root / "emulator/build/Vita3K.exe"), lambda pid: "Vita3K.exe -r PCSE00020")
    assert list(runs) == ["vita:PCSE00020"]


def vita_game(root, name, title):
    folder = root / "Vita3K/fs/ux0/app" / name
    samples.put(folder / "eboot.bin")
    samples.put(folder / "sce_sys/param.sfo").write_bytes(sfo(title))
    return folder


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
    (games.KYTYPS5, "win-kytyps5", "Win-KytyPS5-Manager.exe", "kyty_emulator.exe"),
    (games.SHADPS4, "win-shadps4", "Win-shadPS4-Manager.exe", "shadPS4.exe"),
    (games.RPCS3, "win-rpcs3", "Win-RPCS3-Manager.exe", "rpcs3.exe"),
    (games.PCSX2, "win-pcsx2", "Win-PCSX2-Manager.exe", "pcsx2-qt.exe"),
    (games.PPSSPP, "win-ppsspp", "Win-PPSSPP-Manager.exe", "PPSSPPWindows64.exe"),
    (games.VITA3K, "win-vita3k", "Win-Vita3K-Manager.exe", "Vita3K.exe"),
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
    samples.put(tmp_path / "Games/PS5/F/eboot.bin")
    samples.put(tmp_path / "Games/PS4/A/eboot.bin")
    ps3_game(tmp_path / "Games/PS3/E/PS3_GAME", "E")
    samples.put(tmp_path / "Games/PS2/C.chd")
    samples.put(tmp_path / "Games/PSP/D.chd")
    xex(tmp_path / "Games/XBOX360/B.xex")
    assert [game.problem for game in games.ps5(tmp_path, lambda: [])] == ["Install Win KytyPS5 Manager first"]
    assert [game.problem for game in games.ps4(tmp_path, lambda: [])] == ["Install Win shadPS4 Manager first"]
    assert [game.problem for game in games.ps3(tmp_path, lambda: [])] == ["Install Win RPCS3 Manager first"]
    assert [game.problem for game in games.ps2(tmp_path, lambda: [])] == ["Install Win PCSX2 Manager first"]
    assert [game.problem for game in games.psp(tmp_path, lambda: [])] == ["Install Win PPSSPP Manager first"]
    assert [game.problem for game in games.xbox360(tmp_path, lambda: [])] == ["Install Win Xenia Manager first"]


def test_no_folder_is_made(tmp_path, manager):
    for find in (games.ps5, games.ps4, games.ps3, games.ps2, games.psp, games.xbox360):
        assert find(tmp_path, lambda: []) == []
    assert games.vita() == []
    assert not (tmp_path / "Games").exists()


def test_the_managers_are_the_apps_of_this_suite():
    """The names here are those of the managers' own code: a program, a folder or an emulator renamed there fails here."""
    for emulator, app, package in ((games.KYTYPS5, "kytyps5", "kytyps5_manager"),
                                   (games.SHADPS4, "shadps4", "shadps4_manager"), (games.RPCS3, "rpcs3", "rpcs3_manager"),
                                   (games.PCSX2, "pcsx2", "pcsx2_manager"),
                                   (games.PPSSPP, "ppsspp", "ppsspp_manager"),
                                   (games.VITA3K, "vita3k", "vita3k_manager"), (games.XENIA, "xenia", "xenia_manager")):
        source = SUITE / "apps" / app / package
        own = (source / "__init__.py").read_text(encoding="utf-8")
        assert f'APP_NAME = "{emulator.manager}"' in own and f'APP_ID = "{emulator.app}"' in own
        assert f'EXE_NAME = "{emulator.starts.stem}"' in own
        assert f'MEMBER = "{emulator.program}"' in (source / "emulator.py").read_text(encoding="utf-8")
    pcsx2 = (SUITE / "apps/pcsx2/pcsx2_manager/userdata.py").read_text(encoding="utf-8")
    assert 'app_data(APP_ID) / "PCSX2"' in pcsx2 and 'home / "bios"' in pcsx2      # where a BIOS is looked for
    ppsspp = (SUITE / "apps/ppsspp/ppsspp_manager/emulator.py").read_text(encoding="utf-8")
    assert 'app_data(APP_ID) / "PPSSPP"' in ppsspp                              # and PPSSPP's memory stick
    rpcs3 = (SUITE / "apps/rpcs3/rpcs3_manager/emulator.py").read_text(encoding="utf-8")
    assert 'app_data(APP_ID) / "RPCS3"' in rpcs3                                # and RPCS3's own folder
    vita3k = SUITE / "apps/vita3k/vita3k_manager"
    assert 'app_data(APP_ID) / "Vita3K"' in (vita3k / "emulator.py").read_text(encoding="utf-8")     # and Vita3K's
    assert 'STORAGE = "fs"' in (vita3k / "userdata.py").read_text(encoding="utf-8")
