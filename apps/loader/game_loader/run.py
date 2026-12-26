# SPDX-License-Identifier: GPL-3.0-or-later
"""Starting a game with session.py beside it, and ending one. The game goes on when the app is closed."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path

from bc250_core import elevated, processes
from bc250_core.applog import EMULATOR_LOG
from bc250_core.pc_games import Game
from bc250_core.platform import allow_foreground, app_data

from . import APP_ID, ROOT


def log_file(game: Game | None = None) -> Path:
    """The log of the games. A game of an emulator has it in the folder of that emulator's app."""
    return (game.root if game and game.file and game.root else app_data(APP_ID)) / EMULATOR_LOG


def start(game: Game, recorder: bool = False, paused: bool = False,
          starter: Callable[[list[str]], None] = processes.start) -> None:
    """*recorder*: Nexus Flight Recorder stops until the game ends. *paused*: core's pauses end with the game."""
    from . import session
    allow_foreground()                  # the game's window may come to the front
    starter(elevated.command(__package__, ROOT, session.FLAG, session.pack(game, recorder, paused)))


def stop(found: Iterable[processes.Detail], end: Callable[[list[int]], object] = processes.end) -> None:
    """Ends the game's processes at once, without saving. session.py stays to write how it ended."""
    end([detail.pid for detail in found])
