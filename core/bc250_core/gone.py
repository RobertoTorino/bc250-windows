# SPDX-License-Identifier: GPL-3.0-or-later
"""The message for a game that is no longer there (owner, 01-11-2026: a renamed game started the emulator without it).
A game manager's play mode shows it instead of the emulator: show_dialog() says which file is missing and what to do.
It closes on OK, or by itself after CLOSE_MS, so Win Game Loader, or Steam for an old shortcut, sees the game end."""

from __future__ import annotations

from pathlib import Path

from .app import create_app
from .appinfo import AppInfo
from .platform import private

CLOSE_MS = 60_000               # the screen closes by itself after this
TITLE = "This game is no longer there"


def desktop_message(app_name: str, game: Path) -> str:
    """The file, and what to do in Win Game Loader, which starts the games (owner, 26-12-2026)."""
    return (f"{private(game)}\n\nIt was renamed, moved or deleted, or it is on a drive that is not in, so {app_name} did "
            "not start it.\n\nOpen Win Game Loader and choose Refresh. It lists the games that are there now, also under "
            "a new name. An old shortcut in Steam keeps looking for the old name.")


def show_dialog(info: AppInfo, app_name: str, game: Path, qt_args: list[str] | None = None) -> int:
    """The BC250 suite's desktop apps: a message box in the suite's design, closed by OK or by itself after CLOSE_MS,
    instead of the emulator; the run wrapper's exit code (1: the game did not run)."""
    from .full import popups
    app = create_app(info, qt_args or [])
    popups.fit_screen()
    popups.MessageBox.warning(None, TITLE, desktop_message(app_name, game), close_ms=CLOSE_MS)
    del app
    return 1
