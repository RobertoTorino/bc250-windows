# SPDX-License-Identifier: GPL-3.0-or-later
"""The play mode's recording keys and emulator log for a game of PPSSPP: core's recorder and gamelog, with the game's
title from its PARAM.SFO (owner, 02-12-2026: every emulator manager records, as BC-250 KytyPS5 Manager does). Only
modules without Qt are loaded."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bc250_core import gamelog, recorder

from . import APP_ID, emulator
from .games import pbp_part, read_disc, read_sfo

PBP_HEAD = 1 << 16                      # bytes of an EBOOT.PBP read: its PARAM.SFO comes first, the game after it


def game_of(args: list[str]) -> Path | None:
    """The game in PPSSPP's arguments: the last one, when it is not an option."""
    return Path(args[-1]) if args and not args[-1].startswith("-") else None


def pbp_title(path: Path) -> str:
    """The title in an EBOOT.PBP's PARAM.SFO, "" without one. Only its start is read, not the whole game into the
    memory the game needs (games.read_pbp reads it all)."""
    try:
        with path.open("rb") as file:
            sfo = read_sfo(pbp_part(file.read(PBP_HEAD), "PARAM.SFO") or b"")
    except OSError:
        return ""
    return " ".join(str(sfo.get("TITLE") or "").split())


def game_title(path: Path) -> str:
    """The game's title from its PARAM.SFO (in the disc image or the EBOOT.PBP), else the file's or folder's name."""
    if path.suffix.lower() == ".pbp":
        return pbp_title(path) or path.parent.name or "PPSSPP"
    game = read_disc(path)
    return (game.title if game else "") or path.stem or "PPSSPP"


def for_game(args: list[str], log: Callable[[str], None]) -> tuple[gamelog.GameLog, recorder.Recorder]:
    """The emulator log of this run and its recording keys. PPSSPP adds its log to emulator.ppsspp_log, so the last
    game's goes first: the emulator log copies in what this run writes."""
    try:
        emulator.ppsspp_log().unlink(missing_ok=True)
    except OSError:
        pass
    game = game_of(args)
    title = game_title(game) if game is not None else ""
    run_log = gamelog.GameLog(emulator.emulator_log(), "PPSSPP", emulator.ppsspp_log(), emulator.MEMBER,
                              emulator.installed_version(emulator.emulator_home()), title)
    return run_log, recorder.Recorder(APP_ID, title or "PPSSPP", log=log)
