# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode (python -m xenia_manager --play ...), as a game's Steam shortcut starts it: Xenia's build in use
with the app's storage folder and the shortcut's arguments, in Xenia's folder; no Xenia, or a game that is gone,
starts nothing."""

from __future__ import annotations

from pathlib import Path

from bc250_core import gone
from xenia_manager import __main__ as entry, emulator


def _install() -> Path:
    home = emulator.emulator_home()
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    return home


def test_play_starts_xenia_with_the_game(tmp_path):
    game = tmp_path / "Game.iso"
    game.write_bytes(b"")
    ran = []

    def run(command, cwd, log=None):
        ran.append((command, cwd))
        return 3
    assert entry.play_game(["--fullscreen=true", str(game)], run=run) == 1 and not ran     # no Xenia yet
    home = _install()
    assert entry.play_game(["--fullscreen=true", str(game)], run=run) == 3               # Xenia's exit code
    command, cwd = ran[0]
    assert command == emulator.command(home, "--fullscreen=true", str(game))
    assert command[1].startswith("--storage_root=") and cwd == home / emulator.VERSION


def test_a_game_that_is_gone_starts_nothing(tmp_path, monkeypatch):
    _install()
    shown = []
    monkeypatch.setattr(gone, "show_dialog", lambda info, name, game, qt_args=None: shown.append(game) or 1)
    ran = []
    assert entry.play_game(["--fullscreen=true", str(tmp_path / "moved.iso")], run=lambda *a, **k: ran.append(a)) == 1
    assert shown == [tmp_path / "moved.iso"] and not ran


def test_xenia_that_cannot_start_is_an_error(tmp_path):
    _install()
    game = tmp_path / "Game.iso"
    game.write_bytes(b"")

    def fails(command, cwd, log=None):
        raise OSError("not a program")
    assert entry.play_game(["--fullscreen=true", str(game)], run=fails) == 1
