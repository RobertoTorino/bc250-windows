# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game of shadPS4: core's recorder and gamelog, with the
game's title read from its param.sfo (owner, 02-12-2026: every emulator manager records, as BC-250 KytyPS5 Manager
does). Only modules without Qt are loaded."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import applog, gamelog, recorder
from bc250_core.ps4_games import read_game

from . import APP_ID, emulator
from .userdata import game_log, shadps4_home


def game_title(eboot: Path) -> str:
    """The game's title from its param.sfo, else its folder's name."""
    game = read_game(eboot)
    return (game.title if game else "") or eboot.parent.name or "shadPS4"


def own_logs(folder: Path) -> list[Path]:
    """The files shadPS4 writes a game's log to: shad_log.txt, or with its setting for a log per game on, <the
    game's ID>.log beside it (userdata.game_log). The emulator log copies the one this run writes."""
    try:
        return [path for path in folder.iterdir() if path.suffix in (".log", ".txt") and path.is_file()]
    except OSError as error:
        applog.unreadable(folder, error)
        return []


def for_game(game: Path | None, log: Callable[[str], None]) -> tuple[gamelog.GameLog, recorder.Recorder]:
    """The emulator log of this run, with shadPS4's own log copied in, and its recording keys."""
    title = game_title(game) if game is not None else ""
    run_log = gamelog.GameLog(emulator.emulator_log(), "shadPS4", None, emulator.MEMBER,
                              emulator.installed_version(emulator.emulator_home()), title,
                              own_logs=lambda: own_logs(game_log(shadps4_home()).parent))
    return run_log, recorder.Recorder(APP_ID, title or "shadPS4", log=log)
