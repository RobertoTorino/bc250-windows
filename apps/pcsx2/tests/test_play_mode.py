# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode (python -m pcsx2_manager --play ...), as Start game and Win Game Loader start it: PCSX2's build in use
with the app's data folder and the shortcut's arguments, in PCSX2's folder; no PCSX2, or a game that is gone,
starts nothing."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from conftest import make_disc

from bc250_core import applog, gamelog, gone, ps2_games, recorder
from pcsx2_manager import __main__ as entry, emulator

ARGS = list(ps2_games.GAME_ARGS)               # -nogui -fullscreen --


def _install() -> Path:
    home = emulator.emulator_home()
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    return home


def test_play_starts_pcsx2_with_the_game(tmp_path):
    game = tmp_path / "Game.iso"
    game.write_bytes(b"")
    ran = []

    def run(command, cwd, log=None, **_parts):
        ran.append((command, cwd))
        return 3
    assert entry.play_game([*ARGS, str(game)], run=run) == 1 and not ran                # no PCSX2 yet
    home = _install()
    assert entry.play_game([*ARGS, str(game)], run=run) == 3                            # PCSX2's exit code
    command, cwd = ran[0]
    assert command == emulator.command(home, *ARGS, str(game))
    assert command[1:3] == ["-datapath", str(emulator.data_parent())] and cwd == home / emulator.VERSION


def test_the_game_started_goes_to_the_apps_log(tmp_path, monkeypatch):
    """By its file's name alone, as the Bazzite suite's run wrapper writes it."""
    game = make_disc(tmp_path / "Ratchet.iso")
    _install()
    lines = []
    monkeypatch.setattr(applog, "setup", lambda *a, **k: None)
    monkeypatch.setattr(applog, "logger", lambda _app: SimpleNamespace(info=lines.append, error=lines.append))
    entry.play_game([*ARGS, str(game)], run=lambda *a, **k: 0)
    assert lines == ["Play: Ratchet.iso is started."]
    lines.clear()
    entry.play_game([], run=lambda *a, **k: 0)                              # PCSX2's own window: no game
    assert lines == []


def test_a_game_that_is_gone_starts_nothing(tmp_path, monkeypatch):
    _install()
    shown = []
    monkeypatch.setattr(gone, "show_dialog", lambda info, name, game, qt_args=None: shown.append(game) or 1)
    ran = []
    assert entry.play_game([*ARGS, str(tmp_path / "moved.iso")], run=lambda *a, **k: ran.append(a)) == 1
    assert shown == [tmp_path / "moved.iso"] and not ran


def test_pcsx2_that_cannot_start_is_an_error(tmp_path):
    _install()
    game = tmp_path / "Game.iso"
    game.write_bytes(b"")

    def fails(command, cwd, log=None, **_parts):
        raise OSError("not a program")
    assert entry.play_game([*ARGS, str(game)], run=fails) == 1


def test_the_emulator_log_and_the_recording_keys_go_with_the_game(tmp_path):
    """While the game runs, PCSX2's own log (emulog.txt in its data folder) is copied into the emulator log beside the
    app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title
    (core's recorder; record.py)."""
    game = make_disc(tmp_path / "Ratchet.iso")
    home = _install()
    parts = {}

    def run(command, cwd, log=None, **given):
        parts.update(given)
        return 0
    assert entry.play_game([*ARGS, str(game)], run=run) == 0
    run_log, keys = parts["gamelog"], parts["recorder"]
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.program == "pcsx2-qt.exe" and run_log.build == emulator.installed_version(home)
    assert run_log.title == "Ratchet" and keys.title == "Ratchet"           # no catalog: its file's name
    parts.clear()
    entry.play_game([], run=run)                                            # PCSX2's own window: no game
    assert parts["recorder"].title == "PCSX2" and parts["gamelog"].title == ""
