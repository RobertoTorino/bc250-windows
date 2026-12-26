# SPDX-License-Identifier: GPL-3.0-or-later
"""How a game starts, and the shortcuts in Steam that earlier versions of the app made.

A game starts in the app's own program in its play mode, which starts Vita3K with the launch line for one game alone
(Win-Vita3K-Manager.exe --play --frontend sdl -r <title ID>; core's play). The SDL frontend is Vita3K's plain window: it
runs the game given by -r and quits with it; Vita3K's full window (its Qt frontend) stays open after the game and needs
a mouse to close. --fullscreen is left out: Vita3K writes it into its config.yml as "boot apps full screen", for every
later start of its own window too. The play mode closes the game on View, LB and RB held. Win Game Loader starts a game
the same way.

The app no longer puts games in Steam (owner, 26-12-2026: Win Game Loader starts them). It still knows its own shortcuts,
by that launch line, so it can take them out. The file and its format are core's (bc250_core.steam)."""

from __future__ import annotations

import ntpath
import re
from pathlib import Path

from bc250_core import play, steam
from bc250_core.vita_games import GAME_ARGS, Game

from . import EXE_NAME, ROOT

# (what is before it, the game's folder name at the end: in double quotes when it holds a space, else one word)
_LAST = re.compile(r'^(.*)\s(?:"([^"]+)"|([^\s"]+))\s*$')


def command(game: Game) -> list[str]:
    """The game in the play mode, for Start game."""
    program, before = play.launcher(ROOT)
    return [program, *before, *GAME_ARGS, game.name]


def _name(item: dict) -> str:
    """The game a shortcut of this app starts ("" for any other shortcut): the word after -r that ends the launch
    options of a shortcut that runs the app's play mode."""
    # By core's field(): Steam has written a shortcut's fields in lower case, and one not recognized stayed behind
    program = ntpath.basename(str(steam.field(item, "Exe")).strip('"')).lower()
    if program not in play.programs(EXE_NAME):
        return ""
    last = _LAST.search(str(steam.field(item, "LaunchOptions")))
    if last is None:
        return ""
    before = last.group(1).split()
    if play.FLAG not in before or before[-1:] != ["-r"]:
        return ""
    return last.group(2) or last.group(3)


def ours(item: dict) -> bool:
    """Any shortcut this app made."""
    return bool(_name(item))


def for_game(game: Game) -> steam.Match:
    """Recognizes the game's shortcut, whatever its name now."""
    return lambda item: _name(item) == game.name


def in_steam(folder: Path) -> set[str]:
    """The games (by their folder's name) that have a shortcut of this app, for any Steam user."""
    return {_name(item) for item in steam.shortcuts(folder) if ours(item)}


def count(folder: Path) -> int:
    """How many shortcuts of this app Steam has, over all its users."""
    return sum(map(ours, steam.shortcuts(folder)))


def removal(match: steam.Match) -> steam.Change:
    """The change for core's write_shortcuts that takes out every shortcut *match* accepts, with its artwork."""
    return steam.Change({"appid": 0}, match, remove=True)
