# SPDX-License-Identifier: GPL-3.0-or-later
"""How a game starts, and the shortcuts in Steam that earlier versions of the app made.

A game starts in the app's own program in its play mode, which starts PPSSPP with the game full screen and an Exit game
entry in PPSSPP's pause menu (Win-PPSSPP-Manager.exe --play --fullscreen --pause-menu-exit "<game>"; core's play). The
play mode closes the game on View, LB and RB held. Win Game Loader starts a game the same way.

The app no longer puts games in Steam (owner, 26-12-2026: Win Game Loader starts them). It still knows its own shortcuts,
by that launch line, so it can take them out. The file and its format are core's (bc250_core.steam)."""

from __future__ import annotations

import ntpath
import re
from pathlib import Path

from bc250_core import play, steam
from bc250_core.psp_games import GAME_ARGS, Game

from . import EXE_NAME, ROOT

_LAST = re.compile(r'^(.*)\s"([^"]+)"\s*$')     # (what is before it, the path in double quotes at the end)


def command(game: Game) -> list[str]:
    """The game in the play mode, for Start game."""
    program, before = play.launcher(ROOT)
    return [program, *before, *GAME_ARGS, str(game.file)]


def _file(item: dict) -> str:
    """The game a shortcut of this app starts ("" for any other shortcut): the path in double quotes that ends the
    launch options of a shortcut that runs the app's play mode with --fullscreen. Read as it is written: a Windows
    path's backslashes are no escapes."""
    # By core's field(): Steam has written a shortcut's fields in lower case, and one not recognized stayed behind
    program = ntpath.basename(str(steam.field(item, "Exe")).strip('"')).lower()
    if program not in play.programs(EXE_NAME):
        return ""
    last = _LAST.search(str(steam.field(item, "LaunchOptions")))
    if last is None:
        return ""
    before = last.group(1).split()
    if play.FLAG not in before or "--fullscreen" not in before:
        return ""
    return last.group(2)


def _key(path: str) -> str:
    return ntpath.normcase(path.replace("/", "\\"))


def ours(item: dict) -> bool:
    """Any shortcut this app made."""
    return bool(_file(item))


def for_game(game: Game) -> steam.Match:
    """Recognizes the game's shortcut, whatever its name now."""
    return lambda item: bool(_file(item)) and _key(_file(item)) == _key(str(game.file))


def in_steam(folder: Path) -> set[str]:
    """The game files that have a shortcut of this app, for any Steam user."""
    return {_file(item) for item in steam.shortcuts(folder) if ours(item)}


def count(folder: Path) -> int:
    """How many shortcuts of this app Steam has, over all its users."""
    return sum(map(ours, steam.shortcuts(folder)))


def removal(match: steam.Match) -> steam.Change:
    """The change for core's write_shortcuts that takes out every shortcut *match* accepts, with its artwork."""
    return steam.Change({"appid": 0}, match, remove=True)
