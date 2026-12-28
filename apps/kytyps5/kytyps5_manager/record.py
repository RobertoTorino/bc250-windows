# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game of KytyPS5: core's recorder and gamelog, with the
game's title read from its param.json (owner, 02-12-2026: every emulator manager records). Only modules without Qt
are loaded."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import applog, gamelog, recorder
from bc250_core.ps5_games import GAME, read_param, title_of

from . import APP_ID, emulator


def game_of(args: list[str]) -> Path | None:
    """The game in KytyPS5's arguments: the folder that follows --game."""
    for option, value in zip(args, args[1:]):
        if option == GAME:
            return Path(value)
    return None


def game_title(folder: Path) -> str:
    """The game's title from its param.json, else its folder's name."""
    try:
        text = (folder / "sce_sys" / "param.json").read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        applog.unreadable(folder / "sce_sys" / "param.json", error)
        text = ""
    return title_of(read_param(text)) or folder.name or "KytyPS5"


def for_game(game: Path | None, log: Callable[[str], None]) -> tuple[gamelog.GameLog, recorder.Recorder]:
    """The emulator log of this run, with KytyPS5's own log copied in, and its recording keys."""
    title = game_title(game) if game is not None else ""
    run_log = gamelog.GameLog(emulator.emulator_log(), "KytyPS5", emulator.log_file(), emulator.MEMBER,
                              emulator.installed_version(emulator.emulator_home()), title)
    return run_log, recorder.Recorder(APP_ID, title or "KytyPS5", log=log)
