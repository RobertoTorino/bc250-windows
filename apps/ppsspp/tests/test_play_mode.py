# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode (python -m ppsspp_manager --play ...), as a game's Steam shortcut starts it: PPSSPP's build in use
pointed at the app's memory stick, with its log and the shortcut's arguments, in PPSSPP's folder; no PPSSPP, or a game
that is gone, starts nothing."""

from __future__ import annotations

from pathlib import Path

from conftest import make_disc

from bc250_core import gamelog, gone, recorder
from ppsspp_manager import __main__ as entry, emulator
from ppsspp_manager.games import ppsspp_home

ARGS = list(emulator.GAME_OPTIONS)              # --fullscreen --pause-menu-exit


def _install() -> Path:
    home = emulator.emulator_home()
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    return home


def test_play_starts_ppsspp_with_the_game(tmp_path):
    game = tmp_path / "Game.iso"
    game.write_bytes(b"")
    ran = []

    def run(command, cwd, log=None, **_parts):
        ran.append((command, cwd))
        return 3
    assert entry.play_game([*ARGS, str(game)], run=run) == 1 and not ran                # no PPSSPP yet
    home = _install()
    assert entry.play_game([*ARGS, str(game)], run=run) == 3                            # PPSSPP's exit code
    command, cwd = ran[0]
    assert command == emulator.command(home, *emulator.log_args(), *ARGS, str(game))
    assert command[1] == f"--log={emulator.ppsspp_log()}" and cwd == home / emulator.VERSION
    pointer = home / emulator.VERSION / emulator.POINTER                                # the shared memory stick
    assert pointer.read_bytes() == b"\xef\xbb\xbf" + str(ppsspp_home()).encode("utf-8")


def test_a_game_that_is_gone_starts_nothing(tmp_path, monkeypatch):
    _install()
    shown = []
    monkeypatch.setattr(gone, "show_dialog", lambda info, name, game, qt_args=None: shown.append(game) or 1)
    ran = []
    assert entry.play_game([*ARGS, str(tmp_path / "moved.iso")], run=lambda *a, **k: ran.append(a)) == 1
    assert shown == [tmp_path / "moved.iso"] and not ran


def test_ppsspp_that_cannot_start_is_an_error(tmp_path):
    _install()
    game = tmp_path / "Game.iso"
    game.write_bytes(b"")

    def fails(command, cwd, log=None, **_parts):
        raise OSError("not a program")
    assert entry.play_game([*ARGS, str(game)], run=fails) == 1


def test_the_emulator_log_and_the_recording_keys_go_with_the_game(tmp_path):
    """While the game runs, PPSSPP's own log (the file its --log option names) is copied into the emulator log beside
    the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title
    (core's recorder; record.py)."""
    game = make_disc(tmp_path / "Patapon.iso", "Patapon")
    home = _install()
    parts = {}

    def run(command, cwd, log=None, **given):
        parts.update(given)
        return 0
    assert entry.play_game([*ARGS, str(game)], run=run) == 0
    run_log, keys = parts["gamelog"], parts["recorder"]
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.program == "PPSSPPWindows64.exe" and run_log.build == emulator.installed_version(home)
    assert run_log.own_log == emulator.ppsspp_log()
    assert run_log.title == "Patapon" and keys.title == "Patapon"
    parts.clear()
    entry.play_game([], run=run)                                            # PPSSPP's own window: no game
    assert parts["recorder"].title == "PPSSPP" and parts["gamelog"].title == ""
