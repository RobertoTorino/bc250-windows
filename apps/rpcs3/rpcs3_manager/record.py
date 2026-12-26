# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game of RPCS3: core's recorder and gamelog, with the game's
title from its PARAM.SFO (owner, 02-12-2026: every emulator manager records, as BC-250 KytyPS5 Manager does). Only
modules without Qt are loaded."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import gamelog, recorder
from bc250_core.ps3_games import read_game

from . import APP_ID, emulator


def game_of(args: list[str]) -> Path | None:
    """The game in RPCS3's arguments: its EBOOT.BIN, the last one, when it is not an option."""
    return Path(args[-1]) if args and not args[-1].startswith("-") else None


def game_title(eboot: Path) -> str:
    """The game's title from its PARAM.SFO (an installed game's, or a disc's in PS3_GAME), else its folder's name."""
    content = eboot.parent.parent
    game = read_game(content, disc=content.name == "PS3_GAME")
    return (game.title if game else "") or (content.parent if content.name == "PS3_GAME" else content).name or "RPCS3"


def for_game(args: list[str], log: Callable[[str], None]) -> tuple[gamelog.GameLog, recorder.Recorder]:
    """The emulator log of this run and its recording keys. RPCS3 writes its own log anew each time it starts."""
    game = game_of(args)
    title = game_title(game) if game is not None else ""
    run_log = gamelog.GameLog(emulator.emulator_log(), "RPCS3", emulator.rpcs3_log(), emulator.MEMBER,
                              emulator.installed_version(emulator.emulator_home()), title)
    return run_log, recorder.Recorder(APP_ID, title or "RPCS3", log=log)
