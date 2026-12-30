# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode (python -m kytyps5_manager --play ...), as Start game and Win Game Loader start it: KytyPS5's build
in use with its log file and the game's arguments, started in the folder that holds its saves; no KytyPS5, or a game
that is gone, starts nothing."""

from __future__ import annotations

from pathlib import Path

from conftest import make_game

from bc250_core import gone
from kytyps5_manager import __main__ as entry, emulator, record


def _install() -> Path:
    home = emulator.emulator_home()
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    return home


def test_play_starts_kytyps5_with_the_game(tmp_path):
    game = make_game(tmp_path / "Game", "Game").parent
    ran = []

    def run(command, cwd, log=None, **_parts):
        ran.append((command, cwd))
        return 3
    args = ["--game", str(game), "--fullscreen"]
    assert entry.play_game(args, run=run) == 1 and not ran                      # no KytyPS5 yet
    home = _install()
    assert entry.play_game(args, run=run) == 3                                  # KytyPS5's exit code
    command, cwd = ran[0]
    assert command == emulator.command(home, *args) and command[-3:] == args
    assert cwd == emulator.kyty_home() and cwd.is_dir()                         # where its saves are, for every build


def test_a_game_that_is_gone_starts_nothing(tmp_path, monkeypatch):
    _install()
    shown = []
    monkeypatch.setattr(gone, "show_dialog", lambda info, name, game, qt_args=None: shown.append(game) or 1)
    ran = []
    assert entry.play_game(["--game", str(tmp_path / "moved"), "--fullscreen"],
                           run=lambda *a, **k: ran.append(a)) == 1
    assert shown == [tmp_path / "moved"] and not ran


def test_kytyps5_that_cannot_start_is_an_error(tmp_path):
    _install()
    game = make_game(tmp_path / "Game", "Game").parent

    def fails(command, cwd, log=None, **_parts):
        raise OSError("not a program")
    assert entry.play_game(["--game", str(game)], run=fails) == 1


def test_the_game_in_the_arguments():
    assert record.game_of(["--game", "C:\\Games\\PS5\\a", "--fullscreen"]) == Path("C:\\Games\\PS5\\a")
    assert record.game_of(["--fullscreen"]) is None and record.game_of(["--game"]) is None


def test_the_emulator_log_and_the_recording_keys_go_with_the_game(tmp_path):
    """While the game runs, KytyPS5's own log (kyty.log, --printf-output-file) is copied into the emulator log beside
    the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title
    (core's recorder; record.py)."""
    from bc250_core import gamelog, recorder
    game = make_game(tmp_path / "PPSA21567-app0", "ASTRO BOT", "PPSA21567").parent
    home = _install()
    parts = {}

    def run(command, cwd, log=None, **given):
        parts.update(given)
        return 0
    assert entry.play_game(["--game", str(game), "--fullscreen"], run=run) == 0
    run_log, keys = parts["gamelog"], parts["recorder"]
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.path == emulator.emulator_log() and run_log.own_log == emulator.log_file()
    assert run_log.program == "kyty_emulator.exe" and run_log.build == emulator.installed_version(home)
    assert run_log.title == "ASTRO BOT" and keys.title == "ASTRO BOT"           # from its param.json
    plain = make_game(tmp_path / "Plain Game").parent
    entry.play_game(["--game", str(plain)], run=run)
    assert parts["recorder"].title == "Plain Game"                              # without one, its folder's name


def test_the_log_names_the_game_that_starts(tmp_path, monkeypatch):
    """The app's log has the game's title before the game starts (View logs shows it)."""
    from bc250_core import applog
    from kytyps5_manager import APP_ID
    game = make_game(tmp_path / "PPSA21567-app0", "ASTRO BOT", "PPSA21567").parent
    _install()
    said = []
    monkeypatch.setattr(applog.logger(APP_ID), "info", lambda text, *a, **k: said.append(text))

    def run(command, cwd, log=None, **_parts):
        assert said == ["Play: ASTRO BOT is started."]
        return 0
    assert entry.play_game(["--game", str(game), "--fullscreen"], run=run) == 0
