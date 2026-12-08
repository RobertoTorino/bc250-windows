# SPDX-License-Identifier: GPL-3.0-or-later
"""A Steam shortcut per game, where a game is started (on the desktop or in Steam's Big Picture Mode): a non-Steam
game that runs the app's own program in its play mode, which starts PCSX2 with the game alone and full screen
(Win-PCSX2-Manager.exe --play -nogui -fullscreen -- "<game>"; core's play; -nogui also makes PCSX2 exit when the game
does).

The file and its format are core's (bc250_core.steam). The shortcut runs the app's program, not PCSX2's, so its Steam
number (from the program and the name) stays the same when the app brings another PCSX2, and the play mode closes the
game on View, LB and RB held. The play mode adds PCSX2's data folder itself (emulator.command), so a shortcut names
only the game. A PS2 disc carries no pictures, so the artwork is drawn from the app's icon by core's steam_art (owner,
16-10-2026): a background in the icon's color, the icon and the game's title. The pictures from SteamGridDB (core's
covers), when kept for the game, replace the drawn ones they cover: the portrait, the wide picture, the banner and
the logo."""

from __future__ import annotations

import ntpath
import re
from collections.abc import Callable, Iterable
from pathlib import Path

from bc250_core import covers, play, steam, steam_art

from . import EXE_NAME, ROOT, emulator
from .games import Game

TAGS = ("PS2", "PCSX2 Manager")
PREFIX = f"[{TAGS[0]}] "    # before each name, so the same title on another system or on Steam itself is told apart
ARGUMENTS = emulator.GAME_ARGS             # before the game: PCSX2 alone, full screen
COVERS = covers.ALL         # from SteamGridDB: all four, in place of the drawn ones
_LAST = re.compile(r'^(.*)\s"([^"]+)"\s*$')     # (what is before it, the path in double quotes at the end)


def launch_options(game: Game) -> str:
    """PCSX2's launch line after its program: -nogui -fullscreen --, then the game's file in double quotes, as Steam
    writes a path on Windows."""
    return f'{" ".join(ARGUMENTS)} "{game.file}"'


def arguments(game: Game) -> list[str]:
    """PCSX2's arguments for *game*, as its shortcut passes them to the play mode."""
    return [*ARGUMENTS, str(game.file)]


def command(game: Game) -> list[str]:
    """The game in the play mode, as its shortcut starts it, for Start game."""
    program, before = play.launcher(ROOT)
    return [program, *before, *arguments(game)]


def _file(item: dict) -> str:
    """The game a shortcut of this app starts ("" for any other shortcut): the path in double quotes that ends the
    launch options of a shortcut that runs the app's play mode with -nogui. Read as it is written: a Windows path's
    backslashes are no escapes."""
    # By core's field(): Steam has written a shortcut's fields in lower case, and one not recognized was added again
    program = ntpath.basename(str(steam.field(item, "Exe")).strip('"')).lower()
    if program not in play.programs(EXE_NAME):
        return ""
    last = _LAST.search(str(steam.field(item, "LaunchOptions")))
    if last is None:
        return ""
    before = last.group(1).split()
    if play.FLAG not in before or "-nogui" not in before:
        return ""
    return last.group(2)


def _key(path: str) -> str:
    return ntpath.normcase(path.replace("/", "\\"))


def ours(item: dict) -> bool:
    """Any shortcut this app made."""
    return bool(_file(item))


def for_game(game: Game):
    """Recognizes the game's shortcut, whatever its name now."""
    return lambda item: bool(_file(item)) and _key(_file(item)) == _key(str(game.file))


def names(games: Iterable[Game]) -> dict[Path, str]:
    """The name in Steam per game: the system and its title ("[PS2] Title"), with its serial when two games have
    the same title (Steam numbers a shortcut by its program and name, so two names must differ)."""
    games = list(games)
    titles = [g.title for g in games]
    return {g.file: PREFIX + (g.title if titles.count(g.title) == 1 or not g.serial
                              else f"{g.title} ({g.serial})")
            for g in games}


def entry(game: Game, name: str, logo: Path) -> dict:
    """The game's shortcut: the play mode (play.launcher), started in the folder of the program it runs."""
    launcher, before = play.launcher(ROOT)
    return steam.shortcut_entry(f'"{launcher}"', name, f'"{ntpath.dirname(launcher)}\\"',
                                str(steam.shortcut_icon(logo)), play.launch_options(before, launch_options(game)),
                                TAGS)


def in_steam(folder: Path) -> dict[str, str]:
    """The game files that have a shortcut of this app, for any Steam user, with the shortcut's name."""
    return {_file(item): str(steam.field(item, "AppName")) for item in steam.shortcuts(folder) if ours(item)}


def doubles(folder: Path) -> dict[str, int]:
    """The game files that are in Steam more than once, with how many shortcuts are too many (owner,
    20-11-2026): Update Steam leaves one."""
    return steam.doubles(folder, _file)


def cover_name(game: Game) -> str:
    """The name the game's pictures from SteamGridDB are kept under."""
    return covers.name(game.title, game.serial)


def changes(add: Iterable[Game], remove: Iterable[Game], logo: Path, existing: dict[str, str],
            art: bool = True, found: Callable[[Game], dict[str, bytes]] = lambda _game: {}) -> list[steam.Change]:
    """The changes for core's write_shortcuts: the games to add (or bring up to date) and to take out. The names
    are made unique over the games added; a shortcut taken out is named as in Steam (*existing*, from in_steam()),
    so its artwork, numbered by the name, goes too. *found*: a game's pictures from SteamGridDB, in place of the
    drawn ones."""
    add, remove = list(add), list(remove)
    named = names(add)
    result = [steam.Change(entry(g, named[g.file], logo), for_game(g),
                           {**draw_art(g, logo), **found(g)} if art else {})
              for g in add]
    result += [steam.Change(entry(g, existing.get(str(g.file), g.title), logo), for_game(g), remove=True)
               for g in remove]
    return result


# --- The artwork -----------------------------------------------------------------------------------------------

def draw_art(game: Game, logo: Path) -> dict[str, bytes]:
    """The four images as PNG bytes, drawn from the app's icon (*logo*) by core's steam_art: a PS2 disc gives no
    pictures, so the icon with the game's title, and the icon as the logo on the banner."""
    return steam_art.draw_icon_art(logo, game.title, f"{TAGS[0]} · {TAGS[1]}", f"{TAGS[1].upper()} · {TAGS[0]}")
