# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings of each game in games.ini: keys, defaults, limits, the playtime and the sessions' files."""

from __future__ import annotations

import pytest

from board_test import gamecfg


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(gamecfg, "CONFIG_PATH", tmp_path / "data" / "games.ini")
    monkeypatch.setattr(gamecfg, "LOG_DIR", tmp_path / "data" / "game-logs")
    return tmp_path / "data"


def test_keys():
    assert gamecfg.slug("Cyberpunk 2077.exe") == "cyberpunk-2077-exe"
    assert gamecfg.slug("???") == "game"
    assert gamecfg.game_key("1091500", "Cyberpunk 2077") == "steam-1091500"
    assert gamecfg.game_key(None, "Hades II") == "hades-ii"


def test_unknown_game_has_the_defaults():
    cfg = gamecfg.load("steam-1")
    assert (cfg.title, cfg.enabled, cfg.interval_s, cfg.total_runtime_s) == ("", True, 2.0, 0.0)
    assert gamecfg.load_all() == []


def test_save_and_load_with_the_interval_held_in_its_limits(data):
    gamecfg.save(gamecfg.GameConfig("steam-1", "Game", enabled=False, interval_s=500))
    cfg = gamecfg.load("steam-1")
    assert (cfg.title, cfg.enabled, cfg.interval_s) == ("Game", False, gamecfg.MAX_INTERVAL_S)
    gamecfg.save(gamecfg.GameConfig("steam-1", "Game", interval_s=0.1))
    assert gamecfg.load("steam-1").interval_s == gamecfg.MIN_INTERVAL_S
    assert (data / "games.ini").is_file()


def test_wrong_values_fall_back_to_the_defaults(data):
    data.mkdir()
    (data / "games.ini").write_text("[steam-1]\ntitle = Game\nenabled = maybe\ninterval_s = fast\n"
                                    "total_runtime_s = long\n", encoding="utf-8")
    cfg = gamecfg.load("steam-1")
    assert (cfg.title, cfg.enabled, cfg.interval_s, cfg.total_runtime_s) == ("Game", True, 2.0, 0.0)


def test_remember_lists_the_game_and_keeps_its_settings():
    gamecfg.save(gamecfg.GameConfig("steam-1", "Old", interval_s=5))
    cfg = gamecfg.remember("steam-1", "New")
    assert (cfg.title, cfg.interval_s) == ("New", 5.0)
    assert [c.key for c in gamecfg.load_all()] == ["steam-1"]


def test_runtime_adds_up():
    gamecfg.add_runtime("hades", "Hades", 600)
    gamecfg.add_runtime("hades", "Other", 120.4)
    cfg = gamecfg.load("hades")
    assert (cfg.title, cfg.last_runtime_s, cfg.total_runtime_s) == ("Hades", 120.0, 720.0)


def test_session_files_newest_first(data):
    logs = data / "game-logs"
    (logs / "frames").mkdir(parents=True)
    for name in ("bc250-game-steam-1-20261201-100000.csv", "bc250-game-steam-1-20261209-100000.csv",
                 "bc250-game-steam-1-20261209-100000.json", "bc250-game-steam-12-20261209-100000.csv"):
        (logs / name).write_text("", encoding="utf-8")
    (logs / "frames" / "bc250-game-steam-1-20261209-100000-1.csv").write_text("", encoding="utf-8")
    assert [p.name for p in gamecfg.session_files("steam-1")] == [
        "bc250-game-steam-1-20261209-100000.csv", "bc250-game-steam-1-20261201-100000.csv"]
