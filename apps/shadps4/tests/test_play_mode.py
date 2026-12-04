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

    def run(command, cwd, log=None, confirm=None):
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

    def fails(command, cwd, log=None, confirm=None):
        raise OSError("not a program")
    assert entry.play_game(["-f", "true", "-g", str(_game(tmp_path))], run=fails) == 1
