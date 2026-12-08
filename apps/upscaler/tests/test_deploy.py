# SPDX-License-Identifier: GPL-3.0-or-later
"""HLX FSR 4 in place of a game's FSR 3.1 DLL: deployed under the game's DLL name with the game's file kept as
*.original.dll, removed again with HLX FSR 4's own files."""

from __future__ import annotations

from pathlib import Path

import pytest

from upscaler import backend
from tests.conftest import FAKE_GAME_DLL, HLX


def dll_of(game: Path) -> Path:
    return game / "Engine" / "Plugins" / "FSR3" / "ThirdParty" / "Win64" / backend.UPSCALER_DLL


def test_find_game_dlls(game, payload):
    found = backend.find_game_dlls(game, payload)
    assert [g.path for g in found] == [dll_of(game)]
    assert found[0].state == "Game's own DLL" and not found[0].deployed
    assert backend.find_game_dlls(game, payload, max_depth=2) == []


def test_deploy_and_remove_round_trip(game, payload):
    target = dll_of(game)
    assert backend.deploy(target, payload) == [target]
    assert target.read_bytes() == HLX and backend.original_path(target).read_bytes() == FAKE_GAME_DLL
    [info] = backend.find_game_dlls(game, payload)
    assert info.deployed and info.matches_payload and not info.restored and info.state == "HelixSR deployed"
    dep = backend.Deployment(str(target), backend.MODE_REPLACE, "g", "3.4.1")
    assert backend.deployment_state(dep, payload) == ("ok", "In place")
    assert backend.scan_game(game, payload).state() == ("ok", "HelixSR 3.4.1 installed")
    for name in backend.HLX_FILES:
        (target.parent / name).write_text("written by HLX FSR 4")
    backend.remove(target, payload)
    assert target.read_bytes() == FAKE_GAME_DLL and not backend.original_path(target).exists()
    assert not any((target.parent / name).exists() for name in backend.HLX_FILES)


def test_redeploy_keeps_real_original(game, payload):
    target = dll_of(game)
    backend.deploy(target, payload)
    newer = HLX + b"newer build"
    (payload / backend.HLX_DLL).write_bytes(newer)
    backend.deploy(target, payload)
    assert target.read_bytes() == newer and backend.original_path(target).read_bytes() == FAKE_GAME_DLL
    backend.remove(target, payload)
    assert target.read_bytes() == FAKE_GAME_DLL


def test_a_game_that_put_its_file_back(game, payload):
    target = dll_of(game)
    backend.deploy(target, payload)
    target.write_bytes(FAKE_GAME_DLL + b" updated")              # a game update
    [after] = backend.find_game_dlls(game, payload)
    assert after.restored and after.state == "Game's own DLL again"
    dep = backend.Deployment(str(target), backend.MODE_REPLACE, "g", "3.4.1")
    assert backend.deployment_state(dep, payload) == ("bad", backend.RESTORED)


def test_deploy_errors(game, payload, tmp_path):
    with pytest.raises(backend.HelixError, match="not an FSR 3.1 upscaler DLL"):
        backend.deploy(game / "SomeGame.exe", payload)
    with pytest.raises(backend.HelixError, match="does not exist"):
        backend.deploy(game / "Win64" / backend.UPSCALER_DLL, payload)
    with pytest.raises(backend.HelixError, match="no HLX FSR 4 yet"):
        backend.deploy(dll_of(game), tmp_path / "empty")
    assert dll_of(game).read_bytes() == FAKE_GAME_DLL


def test_remove_refuses_foreign_dll(game, payload):
    target = dll_of(game)
    with pytest.raises(backend.HelixError):
        backend.remove(target, payload)
    assert target.read_bytes() == FAKE_GAME_DLL


def test_deployment_state_detects_problems(game, payload, tmp_path):
    target = dll_of(game)
    dep = backend.Deployment(str(target), backend.MODE_REPLACE, "g", "3.4.1")
    assert backend.deployment_state(dep, payload)[0] != "ok"      # not deployed yet
    backend.deploy(target, payload)
    target.unlink()
    assert backend.deployment_state(dep, payload) == ("warn", "Only the backup is left")
    gone = backend.Deployment(str(tmp_path / "gone" / backend.UPSCALER_DLL), backend.MODE_REPLACE, "g", "1")
    assert backend.deployment_state(gone, payload) == ("bad", "Folder gone")


def test_deployment_state_after_switching_releases(game, payload):
    """A payload replaced by another release: deployments of an older one are older, of a newer one newer."""
    target = dll_of(game)
    backend.deploy(target, payload)
    dep = backend.Deployment(str(target), backend.MODE_REPLACE, "g", helixsr_version="3.4.1")
    assert backend.deployment_state(dep, payload) == ("ok", "In place")
    (payload / backend.HLX_DLL).write_bytes(HLX + b"3.3.0")
    (payload / "README.md").write_text("# HelixSR 3.3.0\n", encoding="utf-8")
    assert backend.deployment_state(dep, payload) == ("warn", "Newer build")
    dep.helixsr_version = "3.2.0"
    assert backend.deployment_state(dep, payload) == ("warn", backend.OLDER) and backend.needs_update(dep, payload)
    backend.update_deployment(dep, payload)
    assert target.read_bytes() == HLX + b"3.3.0" and backend.original_path(target).read_bytes() == FAKE_GAME_DLL
