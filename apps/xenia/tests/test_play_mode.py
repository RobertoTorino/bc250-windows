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

    def run(command, cwd, log=None, **_parts):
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

    def fails(command, cwd, log=None, **_parts):
        raise OSError("not a program")
    assert entry.play_game(["--fullscreen=true", str(game)], run=fails) == 1


def test_the_emulator_log_and_the_recording_keys_go_with_the_game(tmp_path):
    """While the game runs, Xenia's own log (xenia.log, --log_file) is copied into the emulator log beside the app's
    log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's
    recorder; record.py)."""
    from bc250_core import gamelog, recorder
    from conftest import make_iso
    game = make_iso(tmp_path / "Halo 3.iso")
    home = _install()
    parts = {}

    def run(command, cwd, log=None, **given):
        parts.update(given)
        return 0
    assert entry.play_game(["--fullscreen=true", str(game)], run=run) == 0
    run_log, keys = parts["gamelog"], parts["recorder"]
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.path == emulator.emulator_log() and run_log.own_log == emulator.log_file()
    assert run_log.program == "xenia_canary.exe" and run_log.build == emulator.installed_version(home)
    assert run_log.title == "Halo 3" and keys.title == "Halo 3"                 # a disc image: its file's name
    parts.clear()
    entry.play_game([], run=run)                                                # Xenia's own window: no game
    assert parts["recorder"].title == "Xenia" and parts["gamelog"].title == ""


def test_the_log_names_the_game_that_starts(tmp_path, monkeypatch):
    """The app's log has the game's title before the game starts (View logs shows it)."""
    from conftest import make_iso
    from bc250_core import applog
    from xenia_manager import APP_ID
    game = make_iso(tmp_path / "Halo 3.iso")
    _install()
    said = []
    monkeypatch.setattr(applog.logger(APP_ID), "info", lambda text, *a, **k: said.append(text))

    def run(command, cwd, log=None, **_parts):
        assert said == ["Play: Halo 3 is started."]
        return 0
    assert entry.play_game(["--fullscreen=true", str(game)], run=run) == 0
