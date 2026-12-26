# SPDX-License-Identifier: GPL-3.0-or-later
"""A PS5 game's Screen setting: full screen, or a window of 1280x720. KytyPS5 takes the screen on its command line, so
the choice is kept in Win KytyPS5 Manager's settings, per game, and goes on the line that starts the game: Start
game's and the Steam shortcut's. Full screen is the choice until another is made, as the other managers start a game.

Win KytyPS5 Manager keeps the choice, and Win Game Loader starts a game with it too."""

from __future__ import annotations

from PyQt6.QtCore import QSettings

from .ps5_games import GAME, Game

FULL, WINDOW = "full", "window"
WIDTH, HEIGHT = 1280, 720               # KytyPS5's own default window (its --help)
SCREENS = {FULL: "Full screen", WINDOW: f"Window {WIDTH}x{HEIGHT}"}
OPTIONS = {FULL: ("--fullscreen",), WINDOW: ("--screen-width", str(WIDTH), "--screen-height", str(HEIGHT))}
GROUP = "screen"                        # the group in the app's settings, a key per game
TIP = f"Full screen fills the screen. Window {WIDTH}x{HEIGHT} shows the game in a window of that size."


def options(screen: str) -> list[str]:
    """What the choice *screen* adds to the line that starts a game; full screen's for one that is not known."""
    return list(OPTIONS.get(screen, OPTIONS[FULL]))


def folder(game: Game) -> str:
    """The game's folder as it goes on a line. One that ends in a backslash (a drive's top) gets a dot, since a
    backslash before the closing quote would take the quote with it."""
    path = str(game.folder)
    return path + "." if path.endswith("\\") else path


def arguments(game: Game, screen: str = FULL) -> list[str]:
    """KytyPS5's arguments for *game*: its folder, then what its Screen setting adds."""
    return [GAME, folder(game), *options(screen)]


def key(game: Game) -> str:
    """The game's key in the settings: its ID, else its folder's name."""
    return f"{GROUP}/{game.title_id or game.folder.name}"


def chosen(settings: QSettings, game: Game) -> str:
    """The game's Screen setting in Win KytyPS5 Manager's *settings*; full screen until one is chosen."""
    kept = str(settings.value(key(game), FULL))
    return kept if kept in SCREENS else FULL
