# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep off: a setting with a pin goes off again when it came back, such as Game Bar's recording after a new GPU driver.

A shortcut in the user's Startup folder starts the app with --keep-off, only while a setting has a pin. That copy has no
window. It waits until the sign-in has settled, looks once, turns off what came back, and ends."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from pathlib import Path

from bc250_core import applog, elevated, platform
from bc250_core.hourly import startup_folder

from . import APP_NAME, ROOT
from .board import Board, arguments

ARGUMENT = "--keep-off"
SETTLE = 45                             # s after the sign-in: Windows itself turns some settings on then
LOOK = 0.5                              # s between two looks at the administrator's copy


def shortcut(folder: Path | None = None) -> Path:
    """The name that install.ps1 removes."""
    return (folder or startup_folder()) / f"{APP_NAME} keep off.lnk"


def set_shortcut(needed: bool, folder: Path | None = None) -> None:
    """The shortcut is there while a setting has a pin. OSError when Windows did not take it."""
    link = shortcut(folder)
    if not needed:
        link.unlink(missing_ok=True)
        return
    if link.is_file():
        return
    import subprocess
    program, *words = elevated.command(__package__, ROOT, ARGUMENT)
    try:
        platform.make_shortcut(link, Path(program), subprocess.list2cmdline(words), description=f"{APP_NAME}: keep off")
    except RuntimeError as error:
        raise OSError(str(error)) from error


def as_administrator(words: list[str], launch: Callable[[list[str]], object] = elevated.ElevatedProcess) -> bool:
    """The administrator's copy, until it ends. False when the user said no."""
    try:
        process = launch(elevated.command(__package__, ROOT, "--set", *words))
    except elevated.Declined:
        applog.result("Keep off: no administrator, so nothing more was changed.", logging.WARNING)
        return False
    except OSError as error:
        applog.result(f"Keep off: Windows did not start the administrator's copy: {error}", logging.ERROR)
        return False
    while process.poll() is None:
        time.sleep(LOOK)
    return True


def run(board: Board, ask: Callable[[list[str]], bool] = as_administrator, wait: Callable[[float], None] = time.sleep) -> int:
    """One look. The user's own settings first: they need no question of Windows."""
    if not board.kept:
        return 0
    wait(SETTLE)
    board.find()
    back = board.came_back()
    for administrator in (False, True):
        keys = [key for key in back if board.by_key[key].needs_administrator == administrator]
        if not keys:
            continue
        changes = board.prepare(dict.fromkeys(keys, False))
        words = arguments({key: value for key, value in changes.items() if board.by_key[key].needs_administrator})
        if words and not ask(words):
            board.tidy()
            continue
        board.write_own(changes)
        board.find()
        wrong = board.finish(changes)
        for key in changes:
            setting = board.by_key.get(key)
            if setting is not None and setting not in wrong:
                applog.change(f"{setting.name}: off again")
        if wrong:
            applog.result(f"Keep off: Windows did not take {', '.join(setting.name for setting in wrong)}.", logging.ERROR)
    return 0
