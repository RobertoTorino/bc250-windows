# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game (record.py): the game in RPCS3's arguments and its
title. What the keys do and say is core's recorder (core/tests/test_recorder.py), what the log holds core's gamelog
(core/tests/test_gamelog.py)."""

from __future__ import annotations

from pathlib import Path

from conftest import make_disc_game, make_hdd_game

from bc250_core import gamelog, recorder
from rpcs3_manager import APP_ID, emulator, record


def test_the_game_is_read_from_rpcs3s_arguments():
    eboot = "D:\\Games\\PS3\\a -b\\PS3_GAME\\USRDIR\\EBOOT.BIN"
    assert record.game_of(["--no-gui", "--fullscreen", eboot]) == Path(eboot)
    assert record.game_of([eboot]) == Path(eboot)
    assert record.game_of([]) is None and record.game_of(["--no-gui"]) is None     # RPCS3's own window


def test_the_log_and_the_keys_of_a_run(tmp_path):
    """RPCS3 writes its own log anew each time it starts: the emulator log copies in what this run writes."""
    eboot = make_hdd_game(tmp_path / "game" / "NPUB30009", "flOw")
    run_log, keys = record.for_game(["--no-gui", "--fullscreen", str(eboot)], lambda line: None)
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.path == emulator.emulator_log() and run_log.program == "rpcs3.exe"
    assert run_log.own_log == emulator.rpcs3_log()
    assert run_log.title == keys.title == "flOw" and keys.app_id == APP_ID
    run_log, keys = record.for_game([], lambda line: None)                        # RPCS3's own window: no game
    assert keys.title == "RPCS3" and run_log.title == ""


def test_the_title_is_the_games_own_else_its_folders_name(tmp_path):
    assert record.game_title(make_disc_game(tmp_path / "Disc", "Demon's Souls")) == "Demon's Souls"
    assert record.game_title(tmp_path / "Gone" / "PS3_GAME" / "USRDIR" / "EBOOT.BIN") == "Gone"
    assert record.game_title(tmp_path / "NPUB30009" / "USRDIR" / "EBOOT.BIN") == "NPUB30009"
