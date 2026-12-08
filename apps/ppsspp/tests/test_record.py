# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game (record.py): the game in PPSSPP's arguments and its
title. What the keys do and say is core's recorder (core/tests/test_recorder.py), what the log holds core's gamelog
(core/tests/test_gamelog.py)."""

from __future__ import annotations

from pathlib import Path

from conftest import make_disc, make_pbp

from bc250_core import gamelog, recorder
from ppsspp_manager import APP_ID, emulator, record


def test_the_game_is_read_from_ppsspps_arguments():
    log = f"--log={emulator.ppsspp_log()}"
    game = "D:\\Games\\PSP\\a -b.iso"
    assert record.game_of([log, "--fullscreen", "--pause-menu-exit", game]) == Path(game)
    assert record.game_of([game]) == Path(game)
    assert record.game_of([]) is None and record.game_of([log]) is None            # PPSSPP's own window


def test_the_log_and_the_keys_of_a_run(tmp_path):
    """PPSSPP adds to its log, so the last game's goes before a run: the emulator log copies in this run's only."""
    disc = make_disc(tmp_path / "games" / "Patapon.iso", "Patapon")
    emulator.ppsspp_log().parent.mkdir(parents=True, exist_ok=True)
    emulator.ppsspp_log().write_text("the last game's lines")
    run_log, keys = record.for_game([*emulator.log_args(), "--fullscreen", str(disc)], lambda line: None)
    assert not emulator.ppsspp_log().exists()
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.path == emulator.emulator_log() and run_log.program == "PPSSPPWindows64.exe"
    assert run_log.own_log == emulator.ppsspp_log()
    assert run_log.title == keys.title == "Patapon" and keys.app_id == APP_ID
    run_log, keys = record.for_game(emulator.log_args(), lambda line: None)       # PPSSPP's own window: no game
    assert keys.title == "PPSSPP" and run_log.title == ""


def test_the_title_is_the_games_own_else_the_files_name(tmp_path):
    assert record.game_title(make_disc(tmp_path / "a.iso", "Patapon")) == "Patapon"
    assert record.game_title(make_disc(tmp_path / "b.cso", "Lumines", cso=True)) == "Lumines"
    assert record.game_title(make_pbp(tmp_path / "GAME" / "Cave Story", "Cave Story+")) == "Cave Story+"
    (tmp_path / "Bare").mkdir()
    (tmp_path / "Bare" / "EBOOT.PBP").write_bytes(b"not a PBP")
    assert record.game_title(tmp_path / "Bare" / "EBOOT.PBP") == "Bare"
    assert record.game_title(tmp_path / "gone.iso") == "gone"
