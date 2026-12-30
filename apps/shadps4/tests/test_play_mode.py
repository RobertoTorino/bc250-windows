# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode (python -m shadps4_manager --play ...), as a game's Steam shortcut starts it: shadPS4's build in use
with the shortcut's arguments, started in the folder that holds shadPS4's own folder, its quit question answered;
no shadPS4, or a game that is gone, starts nothing."""

from __future__ import annotations

from pathlib import Path

from bc250_core import gone, play
from shadps4_manager import __main__ as entry, emulator, userdata


def _install() -> Path:
    home = emulator.emulator_home()
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    return home


def _game(tmp_path: Path) -> Path:
    game = tmp_path / "CUSA00001" / "eboot.bin"
    game.parent.mkdir()
    game.write_bytes(b"")
    return game


def test_the_game_in_shadps4s_arguments():
    assert entry.game_of(["-f", "true", "-g", "D:\\Games\\PS4\\CUSA00001\\eboot.bin"]) == Path(
        "D:\\Games\\PS4\\CUSA00001\\eboot.bin")
    assert entry.game_of(["--game", "x"]) == Path("x") and entry.game_of(["-b"]) is None and entry.game_of([]) is None


def test_play_starts_shadps4_with_the_game(tmp_path):
    game = _game(tmp_path)
    ran = []

    def run(command, cwd, log=None, confirm=None, **_parts):
        ran.append((command, cwd, confirm))
        return 3
    assert entry.play_game(["-f", "true", "-g", str(game)], run=run) == 1 and not ran    # no shadPS4 yet
    home = _install()
    assert entry.play_game(["-f", "true", "-g", str(game)], run=run) == 3                # shadPS4's exit code
    command, cwd, confirm = ran[0]
    assert command == [str(home / emulator.VERSION / emulator.MEMBER), "-f", "true", "-g", str(game)]
    # In the folder above shadPS4's own (its portable folder "user"), which is there by then
    assert cwd == userdata.shadps4_home().parent and (cwd / "user").is_dir()
    assert confirm is play.press_enter                                                   # its quit question


def test_a_game_that_is_gone_starts_nothing(tmp_path, monkeypatch):
    _install()
    shown = []
    monkeypatch.setattr(gone, "show_dialog", lambda info, name, game, qt_args=None: shown.append(game) or 1)
    ran = []
    moved = tmp_path / "moved" / "eboot.bin"
    assert entry.play_game(["-f", "true", "-g", str(moved)], run=lambda *a, **k: ran.append(a)) == 1
    assert shown == [moved] and not ran


def test_shadps4_that_cannot_start_is_an_error(tmp_path):
    _install()

    def fails(command, cwd, log=None, confirm=None, **_parts):
        raise OSError("not a program")
    assert entry.play_game(["-f", "true", "-g", str(_game(tmp_path))], run=fails) == 1


def test_the_emulator_log_and_the_recording_keys_go_with_the_game(tmp_path):
    """While the game runs, shadPS4's own log is copied into the emulator log beside the app's log (core's gamelog,
    View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py)."""
    from bc250_core import gamelog, recorder
    game = _game(tmp_path)
    home = _install()
    parts = {}

    def run(command, cwd, log=None, confirm=None, **given):
        parts.update(given)
        return 0
    assert entry.play_game(["-f", "true", "-g", str(game)], run=run) == 0
    run_log, keys = parts["gamelog"], parts["recorder"]
    assert isinstance(run_log, gamelog.GameLog) and isinstance(keys, recorder.Recorder)
    assert run_log.path == emulator.emulator_log() and run_log.path.parent == emulator.emulator_home().parent
    log_folder = userdata.game_log(userdata.shadps4_home()).parent      # shad_log.txt or <ID>.log, chosen as it runs
    log_folder.mkdir(parents=True, exist_ok=True)
    (log_folder / "shad_log.txt").write_text("x")
    assert run_log.own_log is None and run_log.own_logs() == [log_folder / "shad_log.txt"]
    assert run_log.program == "shadPS4.exe"
    assert run_log.build == emulator.installed_version(home) and run_log.title == "CUSA00001"   # no param.sfo
    assert keys.title == "CUSA00001" and keys.app_id == "win-shadps4"
    parts.clear()
    entry.play_game(["-b"], run=run)                                            # shadPS4's own window: no game
    assert parts["recorder"].title == "shadPS4" and parts["gamelog"].title == ""


def test_the_emulator_log_copies_the_log_this_run_writes(tmp_path):
    """shadPS4 writes shad_log.txt, or with a log per game <the game's ID>.log: both are candidates, nothing else."""
    from shadps4_manager import record
    for name in ("shad_log.txt", "CUSA00001.log", "notes.ini"):
        (tmp_path / name).write_text("x")
    (tmp_path / "old").mkdir()
    assert sorted(path.name for path in record.own_logs(tmp_path)) == ["CUSA00001.log", "shad_log.txt"]
    assert record.own_logs(tmp_path / "missing") == []


def test_the_log_names_the_game_that_starts(tmp_path, monkeypatch):
    """The app's log has the game's title before the game starts (View logs shows it)."""
    from bc250_core import applog
    from shadps4_manager import APP_ID
    game = _game(tmp_path)
    _install()
    said = []
    monkeypatch.setattr(applog.logger(APP_ID), "info", lambda text, *a, **k: said.append(text))

    def run(command, cwd, log=None, **_parts):
        assert said == ["Play: CUSA00001 is started."]
        return 0
    assert entry.play_game(["-f", "true", "-g", str(game)], run=run) == 0
