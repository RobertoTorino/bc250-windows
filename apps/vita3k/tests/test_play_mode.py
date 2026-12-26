# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode (python -m vita3k_manager --play ...), as Start game and Win Game Loader start it: Vita3K's build
in use with the game's arguments, in Vita3K's folder, its portable junction pointing at the app's Vita3K folder; no
Vita3K starts nothing."""

from __future__ import annotations

from pathlib import Path

from conftest import make_game

from bc250_core import gamelog, recorder
from vita3k_manager import __main__ as entry, emulator, userdata

ARGS = ["--frontend", "sdl", "-r"]


def _install() -> Path:
    home = emulator.emulator_home()
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    return home


def test_play_starts_vita3k_with_the_game_and_its_folder():
    ran = []

    def run(command, cwd, log=None, **_parts):
        ran.append((command, cwd))
        return 3
    assert entry.play_game([*ARGS, "PCSB00001"], run=run) == 1 and not ran          # no Vita3K yet
    home = _install()
    assert entry.play_game([*ARGS, "PCSB00001"], run=run) == 3                      # Vita3K's exit code
    command, cwd = ran[0]
    assert command == [str(home / emulator.VERSION / "Vita3K.exe"), "--frontend", "sdl", "-r", "PCSB00001"]
    assert cwd == home / emulator.VERSION
    portable = home / emulator.VERSION / "portable"
    assert portable.is_junction() and portable.resolve() == userdata.config_dir().resolve()   # the shared folder


def test_vita3k_that_cannot_start_is_an_error():
    _install()

    def fails(command, cwd, log=None, **_parts):
        raise OSError("not a program")
    assert entry.play_game([*ARGS, "PCSB00001"], run=fails) == 1


def test_the_emulator_log_and_the_recording_keys_go_with_the_game():
    """While the game runs, Vita3K's own log is copied into the emulator log beside the app's log (core's gamelog,
    View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder;
    record.py)."""
    make_game(userdata.storage(userdata.config_dir()), "Gravity Rush", "PCSB00001")
    home = _install()
    parts = {}

    def run(command, cwd, log=None, **given):
        parts.update(given)
        return 0
    assert entry.play_game([*ARGS, "PCSB00001"], run=run) == 0
    run_log, keys = parts["gamelog"], parts["recorder"]
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.program == "Vita3K.exe" and run_log.build == emulator.installed_version(home)
    assert run_log.own_log == emulator.vita3k_log()
    assert run_log.title == "Gravity Rush" and keys.title == "Gravity Rush"
    parts.clear()
    entry.play_game([], run=run)                                            # Vita3K's own window: no game
    assert parts["recorder"].title == "Vita3K" and parts["gamelog"].title == ""
