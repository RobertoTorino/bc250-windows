# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game (record.py): the disc image in PCSX2's arguments and
its title. What the keys do and say is core's recorder (core/tests/test_recorder.py), what the log holds core's
gamelog (core/tests/test_gamelog.py)."""

from __future__ import annotations

from pathlib import Path

from conftest import make_disc

from bc250_core import gamelog, recorder
from pcsx2_manager import APP_ID, emulator, record, userdata


def test_the_disc_is_read_from_pcsx2s_arguments():
    assert record.game_of(["-nogui", "-fullscreen", "--", "D:\\Games\\PS2\\a -b.iso"]) == Path("D:\\Games\\PS2\\a -b.iso")
    assert record.game_of(["D:\\Games\\PS2\\a.iso"]) == Path("D:\\Games\\PS2\\a.iso")
    assert record.game_of([]) is None and record.game_of(["-bios"]) is None           # PCSX2's own window


def test_the_title_is_pcsx2s_else_from_the_files_name(tmp_path):
    disc = make_disc(tmp_path / "games" / "Game (USA).iso")
    build = tmp_path / "2.9.217"
    (build / "resources").mkdir(parents=True)
    (build / "resources" / "GameIndex.yaml").write_text('SLUS-12345:\n  name: "Ratchet & Clank"\n')
    assert record.game_title(disc, build) == "Ratchet & Clank"
    assert record.game_title(disc, tmp_path / "no titles") == "Game (USA)"
    assert record.game_title(tmp_path / "gone.iso", build) == "gone"
    assert record.game_title(disc) == "Game (USA)"                      # no PCSX2 installed


def test_the_log_and_the_keys_of_a_run(tmp_path):
    disc = make_disc(tmp_path / "games" / "Game (USA).iso")
    run_log, keys = record.for_game(["-nogui", "-fullscreen", "--", str(disc)], lambda line: None)
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.path == emulator.emulator_log() and run_log.program == "pcsx2-qt.exe"
    assert run_log.own_log == userdata.pcsx2_home() / "logs" / "emulog.txt"     # PCSX2's own, written anew each start
    assert run_log.title == keys.title == "Game (USA)" and keys.app_id == APP_ID
    run_log, keys = record.for_game([], lambda line: None)                      # PCSX2's own window: no game
    assert keys.title == "PCSX2" and run_log.title == ""
