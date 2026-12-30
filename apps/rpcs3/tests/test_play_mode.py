# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode (python -m rpcs3_manager --play ...), as Start game and Win Game Loader start it: RPCS3's build in
use with the game's arguments, in RPCS3's folder, with RPCS3_CONFIG_DIR naming the app's RPCS3 folder while it runs; no
RPCS3, or a game that is gone, starts nothing."""

from __future__ import annotations

import os
from pathlib import Path

from conftest import make_hdd_game

from bc250_core import gamelog, gone, ps3_games, recorder
from rpcs3_manager import __main__ as entry, emulator, userdata

ARGS = list(ps3_games.GAME_ARGS)                # --no-gui --fullscreen


def _install() -> Path:
    home = emulator.emulator_home()
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    return home


def test_play_starts_rpcs3_with_the_game_and_its_folder(tmp_path):
    eboot = make_hdd_game(tmp_path / "game" / "NPUB30009", "flOw")
    ran = []

    def run(command, cwd, log=None, **_parts):
        ran.append((command, cwd, os.environ.get(emulator.CONFIG_DIR)))
        return 3
    assert entry.play_game([*ARGS, str(eboot)], run=run) == 1 and not ran              # no RPCS3 yet
    home = _install()
    assert entry.play_game([*ARGS, str(eboot)], run=run) == 3                          # RPCS3's exit code
    command, cwd, folder = ran[0]
    assert command == [str(home / emulator.VERSION / "rpcs3.exe"), "--no-gui", "--fullscreen", str(eboot)]
    assert cwd == home / emulator.VERSION
    assert folder == str(userdata.rpcs3_home()) + "\\"                                 # the shared RPCS3 folder
    assert emulator.CONFIG_DIR not in os.environ                                       # only while it runs


def test_a_game_that_is_gone_starts_nothing(tmp_path, monkeypatch):
    _install()
    shown = []
    monkeypatch.setattr(gone, "show_dialog", lambda info, name, game, qt_args=None: shown.append(game) or 1)
    ran = []
    moved = tmp_path / "moved" / "USRDIR" / "EBOOT.BIN"
    assert entry.play_game([*ARGS, str(moved)], run=lambda *a, **k: ran.append(a)) == 1
    assert shown == [moved] and not ran


def test_rpcs3_that_cannot_start_is_an_error(tmp_path):
    _install()
    eboot = make_hdd_game(tmp_path / "game" / "NPUB30009", "flOw")

    def fails(command, cwd, log=None, **_parts):
        raise OSError("not a program")
    assert entry.play_game([*ARGS, str(eboot)], run=fails) == 1


def test_the_emulator_log_and_the_recording_keys_go_with_the_game(tmp_path):
    """While the game runs, RPCS3's own log is copied into the emulator log beside the app's log (core's gamelog, View
    logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py)."""
    eboot = make_hdd_game(tmp_path / "game" / "NPUB30009", "flOw")
    home = _install()
    parts = {}

    def run(command, cwd, log=None, **given):
        parts.update(given)
        return 0
    assert entry.play_game([*ARGS, str(eboot)], run=run) == 0
    run_log, keys = parts["gamelog"], parts["recorder"]
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.program == "rpcs3.exe" and run_log.build == emulator.installed_version(home)
    assert run_log.own_log == emulator.rpcs3_log()
    assert run_log.title == "flOw" and keys.title == "flOw"
    parts.clear()
    entry.play_game([], run=run)                                            # RPCS3's own window: no game
    assert parts["recorder"].title == "RPCS3" and parts["gamelog"].title == ""


def test_the_log_names_the_game_that_starts(tmp_path, monkeypatch):
    """The app's log has the game's title before the game starts (View logs shows it)."""
    from bc250_core import applog
    from rpcs3_manager import APP_ID
    eboot = make_hdd_game(tmp_path / "game" / "NPUB30009", "flOw")
    _install()
    said = []
    monkeypatch.setattr(applog.logger(APP_ID), "info", lambda text, *a, **k: said.append(text))

    def run(command, cwd, log=None, **_parts):
        assert said == ["Play: flOw is started."]
        return 0
    assert entry.play_game([*ARGS, str(eboot)], run=run) == 0
