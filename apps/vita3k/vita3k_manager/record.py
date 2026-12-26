# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game of Vita3K: core's recorder and gamelog, with the game's
title from its param.sfo in Vita3K's storage (owner, 02-12-2026: every emulator manager records, as BC-250 KytyPS5
Manager does). Only modules without Qt are loaded."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import gamelog, recorder
from bc250_core.vita_games import read_game

from . import APP_ID, emulator, userdata


def game_of(args: list[str]) -> str:
    """The game in Vita3K's arguments: its folder name, the word after -r; "" for Vita3K's own window."""
    return args[args.index("-r") + 1] if "-r" in args[:-1] else ""


def game_title(name: str, vita_fs: Path | None = None) -> str:
    """The game's title from its param.sfo in the Vita FS (ux0\\app\\<name>), else its folder's name."""
    game = read_game((vita_fs or userdata.storage(userdata.config_dir())) / "ux0" / "app" / name)
    return (game.title if game else "") or name


def for_game(args: list[str], log: Callable[[str], None]) -> tuple[gamelog.GameLog, recorder.Recorder]:
    """The emulator log of this run and its recording keys. Vita3K writes its own log anew each time it starts."""
    name = game_of(args)
    title = game_title(name) if name else ""
    run_log = gamelog.GameLog(emulator.emulator_log(), "Vita3K", emulator.vita3k_log(), emulator.MEMBER,
                              emulator.installed_version(emulator.emulator_home()), title)
    return run_log, recorder.Recorder(APP_ID, title or "Vita3K", log=log)
