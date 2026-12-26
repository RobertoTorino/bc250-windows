# SPDX-License-Identifier: GPL-3.0-or-later
"""How a game starts, and the shortcuts in Steam that earlier versions of the app made.

A game starts in the app's own program in its play mode, which starts shadPS4 with its launch line, full screen
(Win-shadPS4-Manager.exe --play -f true -g "<eboot.bin>"; core's play). The play mode closes the game on View, LB and RB
held. Win Game Loader starts a game the same way.

The app no longer puts games in Steam (owner, 26-12-2026: Win Game Loader starts them). It still knows its own shortcuts,
by that launch line, so it can take them out. The file and its format are core's (bc250_core.steam)."""

from __future__ import annotations

import ntpath
import re
from pathlib import Path

from bc250_core import play, steam
from bc250_core.ps4_games import GAME_ARGS, Game

from . import EXE_NAME, ROOT

_GAME = re.compile(r'(?:^|\s)-g\s+"([^"]+)"')      # the path in double quotes after -g, as it is written


def command(game: Game) -> list[str]:
    """The game in the play mode, for Start."""
    program, before = play.launcher(ROOT)
    return [program, *before, *GAME_ARGS, str(game.eboot)]


def _eboot(item: dict) -> str:
    """The game a shortcut of this app starts ("" for any other shortcut): the path after -g in the launch options
    of a shortcut that runs the app's play mode. Read as it is written: a Windows path's backslashes are no
    escapes."""
    # By core's field(): Steam has written a shortcut's fields in lower case, and one not recognized stayed behind
    if ntpath.basename(str(steam.field(item, "Exe")).strip('"')).lower() not in play.programs(EXE_NAME):
        return ""
    options = str(steam.field(item, "LaunchOptions"))
    found = _GAME.search(options)
    return found.group(1) if found and play.FLAG in options[:found.start()].split() else ""


def _key(path: str) -> str:
    return ntpath.normcase(path.replace("/", "\\"))


def ours(item: dict) -> bool:
    """Any shortcut this app made."""
    return bool(_eboot(item))


def for_game(game: Game) -> steam.Match:
    """Recognizes the game's shortcut, whatever its name now."""
    return lambda item: bool(_eboot(item)) and _key(_eboot(item)) == _key(str(game.eboot))


def in_steam(folder: Path) -> set[str]:
    """The eboot.bin paths that have a shortcut of this app, for any Steam user."""
    return {_eboot(item) for item in steam.shortcuts(folder) if ours(item)}


def count(folder: Path) -> int:
    """How many shortcuts of this app Steam has, over all its users."""
    return sum(map(ours, steam.shortcuts(folder)))


def removal(match: steam.Match) -> steam.Change:
    """The change for core's write_shortcuts that takes out every shortcut *match* accepts, with its artwork."""
    return steam.Change({"appid": 0}, match, remove=True)
