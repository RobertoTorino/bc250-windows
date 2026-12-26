# SPDX-License-Identifier: GPL-3.0-or-later
"""The games the app can start: the installed GOG games, as core's pc_games.py reads them, the PS4 games in Games/PS4 and
the programs the user added.

An emulator is called only when its game starts (owner, 26-12-2026). For a PS4 game that is Win shadPS4 Manager's own
program in its play mode, without its window: it starts shadPS4, records and closes the game as it always does."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import builds, pc_games, play, ps4_games
from bc250_core.drives import removable_drives
from bc250_core.pc_games import Game
from bc250_core.platform import app_data

SHADPS4 = "win-shadps4"                 # Win shadPS4 Manager's folder, with its program and shadPS4
MANAGER, EMULATOR = "Win-shadPS4-Manager.exe", "shadPS4.exe"


def added(entries: list[dict]) -> list[Game]:
    """The programs the user added, as the settings keep them: a title and a program."""
    return [Game(key=f"added:{entry['program']}", title=str(entry["title"]), source="Added",
                 program=Path(str(entry["program"])))
            for entry in entries if entry.get("title") and entry.get("program")]


def ps4(home: Path | None = None, drives: Callable[[], list[Path]] = removable_drives) -> list[Game]:
    """The PS4 games in Games/PS4, in the user's folder and on each removable drive. No folder is made."""
    root = app_data(SHADPS4)
    program = root / "app" / MANAGER
    needs = ("Install Win shadPS4 Manager first" if not program.is_file() else
             "" if builds.program(root / "emulator", EMULATOR) else "Install shadPS4 in Win shadPS4 Manager first")
    folders = [place / ps4_games.GAMES_HOME for place in (home or Path.home(), *drives())]
    return [Game(key=f"ps4:{game.eboot}", title=game.title, source="PS4", program=program,
                 arguments=[play.FLAG, *ps4_games.GAME_ARGS, str(game.eboot)], root=root,
                 icon=game.picture("icon0.png"), file=game.eboot, needs=needs)
            for game in ps4_games.scan(folders)]


def find(entries: list[dict]) -> list[Game]:
    return sorted(pc_games.gog() + ps4() + added(entries), key=lambda game: game.title.lower())
