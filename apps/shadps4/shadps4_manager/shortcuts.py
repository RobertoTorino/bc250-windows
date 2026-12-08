# SPDX-License-Identifier: GPL-3.0-or-later
"""A Steam shortcut per game: a non-Steam game that runs the app's own program in its play mode, which starts shadPS4
with its launch line, full screen (Win-shadPS4-Manager.exe --play -f true -g "<eboot.bin>"; core's play), with the
game's own pictures as its artwork.

The file and its format are core's (bc250_core.steam). The shortcut runs the app's program, not shadPS4's, so its
Steam number (from the program and the name) stays the same when the app brings another shadPS4, and the play mode
closes the game on View, LB and RB held. The artwork comes
from the game's sce_sys: icon0.png (512 × 512) on the portrait and the wide picture and as the logo on the banner
(Steam's Properties > Customization > Logo), pic1.png (1920 × 1080, its background) on the banner and behind the wide
one; without them the title is drawn on a dark background. A cover from SteamGridDB (core's covers), when one is
kept for the game, is the portrait instead: the game's own pictures fill the other three."""

from __future__ import annotations

import ntpath
import re
from collections.abc import Callable, Iterable
from pathlib import Path

from bc250_core import covers, play, steam

from . import EXE_NAME, ROOT
from .games import Game

GAME_ARGS = ("-f", "true", "-g")      # before a game's eboot.bin: full screen, then the game
_GAME = re.compile(r'(?:^|\s)-g\s+"([^"]+)"')      # the path in double quotes after -g, as it is written
TAGS = ("PS4", "shadPS4 Manager")
PREFIX = f"[{TAGS[0]}] "    # before each name, so the same title on another system or on Steam itself is told apart
COVERS = covers.PORTRAIT    # from SteamGridDB: the portrait alone, the game's own pictures are the rest


def launch_options(game: Game) -> str:
    """shadPS4's launch line after its program: -f true -g, then the game's eboot.bin in double quotes, as Steam
    writes a path on Windows."""
    return f'{" ".join(GAME_ARGS)} "{game.eboot}"'


def command(game: Game) -> list[str]:
    """The game in the play mode, as its shortcut starts it, for Start game."""
    program, before = play.launcher(ROOT)
    return [program, *before, *GAME_ARGS, str(game.eboot)]


def _eboot(item: dict) -> str:
    """The game a shortcut of this app starts ("" for any other shortcut): the path after -g in the launch options
    of a shortcut that runs the app's play mode. Read as it is written: a Windows path's backslashes are no
    escapes."""
    # By core's field(): Steam has written a shortcut's fields in lower case, and one not recognized was added again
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


def for_game(game: Game):
    """Recognizes the game's shortcut, whatever its name now."""
    return lambda item: bool(_eboot(item)) and _key(_eboot(item)) == _key(str(game.eboot))


def names(games: Iterable[Game]) -> dict[Path, str]:
    """The name in Steam per game: the system and its title ("[PS4] Title"), with its ID when two games have
    the same title (Steam numbers a shortcut by its program and name, so two names must differ)."""
    games = list(games)
    titles = [g.title for g in games]
    return {g.eboot: PREFIX + (g.title if titles.count(g.title) == 1 or not g.title_id
                              else f"{g.title} ({g.title_id})")
            for g in games}


def entry(game: Game, name: str, logo: Path) -> dict:
    """The game's shortcut: the play mode (play.launcher), started in the folder of the program it runs."""
    icon = game.picture("icon0.png") or steam.shortcut_icon(logo)
    launcher, before = play.launcher(ROOT)
    return steam.shortcut_entry(f'"{launcher}"', name, f'"{ntpath.dirname(launcher)}\\"', str(icon),
                                play.launch_options(before, launch_options(game)), TAGS)


def in_steam(folder: Path) -> dict[str, str]:
    """The eboot.bin paths that have a shortcut of this app, for any Steam user, with the shortcut's name."""
    return {_eboot(item): str(steam.field(item, "AppName")) for item in steam.shortcuts(folder) if ours(item)}


def doubles(folder: Path) -> dict[str, int]:
    """The eboot.bin paths that are in Steam more than once, with how many shortcuts are too many (owner,
    20-11-2026): Update Steam leaves one."""
    return steam.doubles(folder, _eboot)


def old_tags(folder: Path) -> set[str]:
    """The eboot.bin paths whose shortcut has other tags than TAGS: bringing it up to date gives it the
    tags of now."""
    return {_eboot(item) for item in steam.shortcuts(folder)
            if ours(item) and list(dict(item.get("tags") or {}).values()) != list(TAGS)}


def cover_name(game: Game) -> str:
    """The name the game's pictures from SteamGridDB are kept under."""
    return covers.name(game.title, game.title_id)


def logo_missing(folder: Path, game: Game, name: str, logo: Path) -> bool:
    """Whether a Steam user lacks the logo of the game's shortcut (*name*: its name in Steam), as a shortcut made
    before the app set one does; False for a game without icon0.png, which gets none."""
    if game.picture("icon0.png") is None:
        return False
    number = entry(game, name, logo)["appid"] & 0xFFFFFFFF
    return any(not (config / "grid" / f"{number}_logo.png").is_file() for config in steam.user_folders(folder))


def changes(add: Iterable[Game], remove: Iterable[Game], logo: Path, existing: dict[str, str],
            art: bool = True, found: Callable[[Game], dict[str, bytes]] = lambda _game: {}) -> list[steam.Change]:
    """The changes for core's write_shortcuts: the games to add (or bring up to date) and to take out. The names
    are made unique over the games added; a shortcut taken out is named as in Steam (*existing*, from in_steam()),
    so its artwork, numbered by the name, goes too. *found*: a game's pictures from SteamGridDB, in place of the
    drawn ones."""
    add, remove = list(add), list(remove)
    named = names(add)
    result = [steam.Change(entry(g, named[g.eboot], logo), for_game(g),
                           {**draw_art(g, logo), **found(g)} if art else {})
              for g in add]
    result += [steam.Change(entry(g, existing.get(str(g.eboot), g.title), logo), for_game(g), remove=True)
               for g in remove]
    return result


# --- The artwork -----------------------------------------------------------------------------------------------

def draw_art(game: Game, logo: Path) -> dict[str, bytes]:
    """The portrait, the wide picture and the banner as PNG bytes, and the game's icon0.png as the logo on the banner
    (without it no logo: Steam shows the name there)."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter

    icon = QImage(str(game.picture("icon0.png") or logo))
    background = QImage(str(game.picture("pic1.png") or ""))
    images = {}
    for suffix in ("p", "", "_hero"):
        width, height = steam.ART[suffix]
        image = QImage(width, height, QImage.Format.Format_ARGB32)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        gradient = QLinearGradient(0, 0, 0, height)
        gradient.setColorAt(0, QColor("#0b1d3a"))
        gradient.setColorAt(1, QColor("#030810"))
        painter.fillRect(0, 0, width, height, gradient)
        if suffix != "p" and not background.isNull():
            _cover(painter, background, width, height)
            if suffix == "":
                painter.fillRect(0, 0, width, height, QColor(0, 0, 0, 110))
        if suffix != "_hero" and not icon.isNull():
            side = min(width, height) * (0.7 if suffix == "p" else 0.62)
            top = height * 0.12 if suffix == "p" else (height - side) / 2
            painter.drawImage(QRectF((width - side) / 2, top, side, side), icon)
        if suffix == "p":
            font = QFont()
            font.setBold(True)
            font.setPixelSize(int(width * 0.07))
            painter.setFont(font)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(width * 0.05, height * 0.72, width * 0.9, height * 0.2),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, game.title)
        painter.end()
        images[suffix] = _png(image)
    own = game.picture("icon0.png")
    if own is not None and not icon.isNull():
        images["_logo"] = own.read_bytes()      # the file as it is, as Steam copies a logo chosen in its settings
    return images


def _cover(painter, picture, width: int, height: int) -> None:
    """*picture* filling the whole area, cut to its shape from the middle."""
    from PyQt6.QtCore import QRectF
    scale = max(width / picture.width(), height / picture.height())
    w, h = width / scale, height / scale
    painter.drawImage(QRectF(0, 0, width, height), picture,
                      QRectF((picture.width() - w) / 2, (picture.height() - h) / 2, w, h))


def _png(image) -> bytes:
    from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)
