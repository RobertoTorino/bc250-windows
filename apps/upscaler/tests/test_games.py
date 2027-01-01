# SPDX-License-Identifier: GPL-3.0-or-later
"""The games list and keeping games current: a game that put its own DLL back, Update older games, what Run with
HelixSR installs into, Steam's AppIDs and whether a game is running."""

from __future__ import annotations

from pathlib import Path

from upscaler import backend
from tests.conftest import FAKE_GAME_DLL, HLX

NEWER_DLL = HLX + b"3.5.0"


def dll_of(game: Path) -> Path:
    return game / "Engine" / "Plugins" / "FSR3" / "ThirdParty" / "Win64" / backend.UPSCALER_DLL


def newer_payload(payload: Path) -> None:
    (payload / backend.HLX_DLL).write_bytes(NEWER_DLL)
    (payload / "README.md").write_text("# HelixSR 3.5.0\n", encoding="utf-8")


def test_a_game_that_put_its_own_dll_back(game, payload):
    """A game update or Steam's file check puts the game's DLL back and leaves HelixSR's backup: Original restored,
    not an older build, and Update older games puts HelixSR back without touching the backup."""
    target = dll_of(game)
    backend.deploy(target, payload)
    dep = backend.Deployment(str(target), backend.MODE_REPLACE, "SomeGame", helixsr_version="3.4.1")
    assert backend.deployment_state(dep, payload) == ("ok", "In place") and not backend.needs_update(dep, payload)
    target.write_bytes(FAKE_GAME_DLL)
    info = backend.inspect_dll(target, payload)
    assert info.restored and info.deployed and info.state == "Game's own DLL again"
    assert backend.deployment_state(dep, payload) == ("bad", backend.RESTORED) and backend.needs_update(dep, payload)
    backend.update_deployment(dep, payload)
    assert target.read_bytes() == HLX and backend.original_path(target).read_bytes() == FAKE_GAME_DLL
    assert backend.deployment_state(dep, payload) == ("ok", "In place")


def test_update_older_builds(game, payload):
    target = dll_of(game)
    backend.deploy(target, payload)
    dep = backend.Deployment(str(target), backend.MODE_REPLACE, "g", helixsr_version="3.4.1")
    newer_payload(payload)
    assert backend.deployment_state(dep, payload) == ("warn", backend.OLDER)
    assert not backend.inspect_dll(target, payload).restored                # an older HelixSR, not the game's DLL
    assert backend.needs_update(dep, payload)
    backend.update_deployment(dep, payload)
    assert backend.deployment_state(dep, payload) == ("ok", "In place")
    assert target.read_bytes() == NEWER_DLL and backend.original_path(target).read_bytes() == FAKE_GAME_DLL


def test_a_newer_build_is_left_alone(game, payload):
    """Deployments of a newer release than the payload (an older release imported by hand) are not updated."""
    target = dll_of(game)
    backend.deploy(target, payload)
    dep = backend.Deployment(str(target), backend.MODE_REPLACE, "g", helixsr_version="9.0.0")
    newer_payload(payload)
    assert backend.deployment_state(dep, payload) == ("warn", "Newer build") and not backend.needs_update(dep, payload)


def test_game_scan_states_and_targets(game, payload, tmp_path):
    empty = tmp_path / "NoFsr"
    empty.mkdir()
    assert backend.scan_game(empty, payload).state() == ("neutral", "No AMD FSR 3.1 DLL. This game needs HelixSR Scaler.")
    target = dll_of(game)
    generic = target.with_name(backend.FIDELITYFX_DLL)
    generic.write_bytes(FAKE_GAME_DLL)
    other = game / "Launcher" / backend.FIDELITYFX_DLL                          # only the generic DLL in this folder
    other.parent.mkdir()
    other.write_bytes(FAKE_GAME_DLL)
    scan = backend.scan_game(game, payload, "1234")
    assert scan.usable and scan.app_id == "1234" and scan.state() == ("info", "Not installed")
    assert sorted(d.path for d in scan.targets()) == sorted([target, other])   # the upscaler DLL where there are both
    backend.deploy(target, payload)
    scan = backend.scan_game(game, payload)
    assert [d.path for d in scan.targets()] == [target]                         # where HelixSR is
    assert scan.state() == ("ok", "HelixSR 3.4.1 installed")
    newer_payload(payload)
    assert backend.scan_game(game, payload).state() == ("warn", "Another HelixSR build installed. HelixSR 3.5.0 is available.")
    target.write_bytes(FAKE_GAME_DLL)
    assert backend.scan_game(game, payload).state() == ("bad", "The game put its own DLL back")


def test_steam_app_ids(tmp_path):
    library = tmp_path / "steamapps"
    (library / "common" / "Some Game").mkdir(parents=True)
    (library / "appmanifest_2420110.acf").write_text(
        '"AppState"\n{\n\t"appid"\t\t"2420110"\n\t"name"\t\t"Some Game"\n\t"installdir"\t\t"Some Game"\n}\n',
        encoding="utf-8")
    (library / "appmanifest_1.acf").write_text("garbage", encoding="utf-8")
    assert backend.steam_app_ids([library, tmp_path / "gone"]) == {library / "common" / "Some Game": "2420110"}


def test_game_running(tmp_path):
    """A game runs when an .exe of its folder is in Windows' list of processes, whatever the case of its name."""
    game = tmp_path / "Game"
    (game / "Binaries" / "Win64").mkdir(parents=True)
    (game / "Binaries" / "Win64" / "Game-Win64-Shipping.exe").write_bytes(b"MZ")
    listed = [(4, 0, "System"), (100, 4, "steam.exe"), (200, 100, "GAME-WIN64-SHIPPING.EXE")]
    assert backend.game_running(game, lambda: listed)
    assert not backend.game_running(game, lambda: listed[:2])
    assert not backend.game_running(tmp_path / "Empty", lambda: listed)


def test_scan_can_be_cancelled(game, payload):
    assert backend.find_game_dlls(game, payload, cancelled=lambda: True) == []


def test_steam_tools_are_not_games():
    tools = ("Steamworks Shared", "Steam Controller Configs")
    assert all(backend.is_steam_tool(Path("C:/lib/common") / name) for name in tools)
    assert not any(backend.is_steam_tool(Path("C:/lib/common") / name) for name in ("Steamworks Game", "GodOfWar",
                                                                                     "Steam"))
