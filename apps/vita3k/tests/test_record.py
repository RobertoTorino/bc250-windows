# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game (record.py): the game in Vita3K's arguments and its
title. What the keys do and say is core's recorder (core/tests/test_recorder.py), what the log holds core's gamelog
(core/tests/test_gamelog.py)."""

from __future__ import annotations

from conftest import make_game

from bc250_core import gamelog, recorder
from vita3k_manager import APP_ID, emulator, record, userdata


def test_the_game_is_read_from_vita3ks_arguments():
    assert record.game_of(["--frontend", "sdl", "-r", "PCSB00001"]) == "PCSB00001"
    assert record.game_of(["-r", "a game"]) == "a game"
    assert record.game_of([]) == "" and record.game_of(["-r"]) == ""                # Vita3K's own window


def test_the_log_and_the_keys_of_a_run():
    """Vita3K writes its own log anew each time it starts: the emulator log copies in what this run writes."""
    make_game(userdata.storage(userdata.config_dir()), "Gravity Rush", "PCSB00001")
    run_log, keys = record.for_game(["--frontend", "sdl", "-r", "PCSB00001"], lambda line: None)
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.path == emulator.emulator_log() and run_log.program == "Vita3K.exe"
    assert run_log.own_log == emulator.vita3k_log()
    assert run_log.title == keys.title == "Gravity Rush" and keys.app_id == APP_ID
    run_log, keys = record.for_game([], lambda line: None)                        # Vita3K's own window: no game
    assert keys.title == "Vita3K" and run_log.title == ""


def test_the_title_is_the_games_own_else_its_folders_name(tmp_path):
    make_game(tmp_path / "fs", "Gravity Rush", "PCSB00001")
    assert record.game_title("PCSB00001", tmp_path / "fs") == "Gravity Rush"
    assert record.game_title("PCSB00002", tmp_path / "fs") == "PCSB00002"
