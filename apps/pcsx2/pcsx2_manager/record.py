# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game of PCSX2: core's recorder and gamelog, with the game's
title as PCSX2 names it (owner, 02-12-2026: every emulator manager records, as BC-250 KytyPS5 Manager does). Only
modules without Qt are loaded."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import gamelog, pcsx2_catalog as catalogue, recorder
from bc250_core.ps2_games import read_disc

from . import APP_ID, emulator, userdata


def game_of(args: list[str]) -> Path | None:
    """The disc image in PCSX2's arguments: the one after --, else the last one when it is not an option."""
    if "--" in args[:-1]:
        return Path(args[args.index("--") + 1])
    return Path(args[-1]) if args and not args[-1].startswith("-") else None


def game_title(disc: Path, build: Path | None = None) -> str:
    """The game's title as PCSX2 names it (the GameIndex.yaml of the build in use), else from the file's name."""
    build = build or emulator.build_folder(emulator.emulator_home())
    titles = catalogue.titles(catalogue.resources(build)) if build is not None else {}
    game = read_disc(disc, titles)
    return (game.title if game else "") or disc.stem or "PCSX2"


def for_game(args: list[str], log: Callable[[str], None]) -> tuple[gamelog.GameLog, recorder.Recorder]:
    """The emulator log of this run and its recording keys. PCSX2 writes its own log anew each time it starts."""
    game = game_of(args)
    title = game_title(game) if game is not None else ""
    run_log = gamelog.GameLog(emulator.emulator_log(), "PCSX2", userdata.log_file(userdata.pcsx2_home()),
                              emulator.MEMBER, emulator.installed_version(emulator.emulator_home()), title)
    return run_log, recorder.Recorder(APP_ID, title or "PCSX2", log=log)
