# SPDX-License-Identifier: GPL-3.0-or-later
"""The games the app can start: the installed GOG games, as core's pc_games.py reads them, and the programs the user
added."""

from __future__ import annotations

from pathlib import Path

from bc250_core import pc_games
from bc250_core.pc_games import Game


def added(entries: list[dict]) -> list[Game]:
    """The programs the user added, as the settings keep them: a title and a program."""
    return [Game(key=f"added:{entry['program']}", title=str(entry["title"]), source="Added",
                 program=Path(str(entry["program"])))
            for entry in entries if entry.get("title") and entry.get("program")]


def find(entries: list[dict]) -> list[Game]:
    return sorted(pc_games.gog() + added(entries), key=lambda game: game.title.lower())
