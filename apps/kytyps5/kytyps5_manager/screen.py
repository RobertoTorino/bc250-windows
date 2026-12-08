# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's Screen setting: full screen, or a window of 1280x720. KytyPS5 takes the screen on its command line, so
the choice is kept in the app's own settings, per game, and goes on the line that starts the game: Start game's and
the Steam shortcut's. Full screen is the choice until another is made, as the other managers start a game."""

from __future__ import annotations

from .games import Game

FULL, WINDOW = "full", "window"
WIDTH, HEIGHT = 1280, 720               # KytyPS5's own default window (its --help)
SCREENS = {FULL: "Full screen", WINDOW: f"Window {WIDTH}x{HEIGHT}"}
OPTIONS = {FULL: ("--fullscreen",), WINDOW: ("--screen-width", str(WIDTH), "--screen-height", str(HEIGHT))}
GROUP = "screen"                        # the group in the app's settings, a key per game
TIP = f"Full screen fills the screen. Window {WIDTH}x{HEIGHT} shows the game in a window of that size."


def options(screen: str) -> list[str]:
    """What the choice *screen* adds to the line that starts a game; full screen's for one that is not known."""
    return list(OPTIONS.get(screen, OPTIONS[FULL]))


def key(game: Game) -> str:
    """The game's key in the settings: its ID, else its folder's name."""
    return f"{GROUP}/{game.title_id or game.folder.name}"
