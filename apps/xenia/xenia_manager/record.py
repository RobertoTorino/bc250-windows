# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game of Xenia: core's recorder and gamelog, with the game's
title read from the game itself (owner, 02-12-2026: every emulator manager records, as BC-250 KytyPS5 Manager does).
Only modules without Qt are loaded."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import gamelog, recorder
from bc250_core.xbox360_games import read_game

from . import APP_ID, emulator


def game_of(args: list[str]) -> Path | None:
    """The game in Xenia's arguments: the last one when it is not an option."""
    return Path(args[-1]) if args and not args[-1].startswith("-") else None


def game_title(path: Path) -> str:
    """The game's title from the game itself, else the file's name."""
    game = read_game(path)
    return (game.title if game else "") or path.stem or "Xenia"


def for_game(args: list[str], log: Callable[[str], None]) -> tuple[gamelog.GameLog, recorder.Recorder]:
    """The emulator log of this run and its recording keys."""
    game = game_of(args)
    title = game_title(game) if game is not None else ""
    run_log = gamelog.GameLog(emulator.emulator_log(), "Xenia", emulator.log_file(), emulator.MEMBER,
                              emulator.installed_version(emulator.emulator_home()), title)
    return run_log, recorder.Recorder(APP_ID, title or "Xenia", log=log)
