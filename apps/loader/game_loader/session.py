# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs beside a game, from its start to its end: the app's own program with --session and the game. It starts the game,
writes the log, and listens to the controllers. Holding PS and Options for a second holds the game where it is, and
once more lets it go on, without the window (owner, 19-12-2026). A game that starts without a controller gets a notice
over it. Without a controller library the game runs all the same. It also holds core's recording keys while the game
runs (recorder.py): a video, a screenshot and a burst of screenshots (owner, 01-01-2027).
How the game started and ended is in the app's own log too, which the window may write at the same time.

It takes almost nothing from the game: it looks at the buttons and the keys four times a second, and at the processes only when the
program it started has ended. The game goes on when this process is ended."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from bc250_core import applog, notice, pauses, pc_games, play, recorder
from bc250_core.gamelog import GameLog, exit_text
from bc250_core.pc_games import Game
from bc250_core.platform import app_data, outside_bundle

from . import APP_ID, run

FLAG = "--session"
HOLD = {"guide", "start"}               # PS and Options, or XBOX and Menu
HELD = 1.0                              # s both are down
POLL = 0.25                             # s between two looks at the buttons
LIGHT = "SDL_JOYSTICK_WGI"             # one of SDL's ways to find controllers: it took 4% of a thread all the time
AGAIN = 3.0                             # s between two looks at what a launcher left running


def pack(game: Game, paused: bool = False) -> str:
    """The game as one argument of a command."""
    return json.dumps({"title": game.title, "source": game.source, "program": str(game.program),
                       "arguments": game.arguments, "folder": str(game.starts_in), "root": str(game.root or ""),
                       "build": game.build, "file": str(game.file or ""), "paused": paused})


def unpack(text: str) -> tuple[Game, bool]:
    data = json.loads(text)
    return (Game("game", data["title"], data["source"], Path(data["program"]), data["arguments"], Path(data["folder"]),
                 Path(data["root"]) if data["root"] else None, data["build"],
                 file=Path(data["file"]) if data.get("file") else None), bool(data.get("paused")))


class Chord:
    """Since when both buttons are down. It counts once, until one of them is let go."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock, self.down, self.since = clock, set(), 0.0

    def feed(self, events: list[tuple[str, str, float | bool]]) -> None:
        for kind, name, value in events:
            if kind == "removed":
                self.down.clear()
            elif kind == "button" and name in HOLD:
                (self.down.add if value else self.down.discard)(name)
                self.since = self.clock() if value and self.down == HOLD else 0.0

    def held(self) -> bool:
        if not self.since or self.clock() - self.since < HELD:
            return False
        self.since = 0.0
        return True


def toggle(game: Game) -> None:
    """Holds the game, or lets it go on."""
    for found in pc_games.running([game]).values():
        hold = not pc_games.paused(found)
        applog.action(f"{'Pause' if hold else 'Go on'}: {game.title} (PS + Options)")
        pc_games.pause(found, hold)


def _start(game: Game) -> subprocess.Popen:
    with outside_bundle():                  # the game does not see what the app set up for itself
        return subprocess.Popen(game.command, cwd=game.starts_in, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _pad():
    """The controllers, without WGI. The other ways find them too (measured 19-12-2026 with a DualSense Edge)."""
    os.environ[LIGHT] = "0"
    try:
        from bc250_core.gamepad import PygameSource
        return PygameSource()
    except Exception as error:  # noqa: BLE001  (no controller library, or no SDL: the game runs without the two buttons)
        applog.once(f"PS + Options does not pause this game. The app could not read the controllers: {error}")
        return None
    finally:
        del os.environ[LIGHT]           # the game starts without it


def _record(game: Game):
    """The recording keys of this game. An emulator's play mode holds them itself."""
    return None if play.FLAG in game.arguments else recorder.Recorder(APP_ID, game.title, log=applog.result)


def watch(game: Game, process, pad, sleep: Callable[[float], None] = time.sleep,
          clock: Callable[[], float] = time.monotonic, running: Callable[[list[Game]], dict] = pc_games.running,
          change: Callable[[Game], None] = toggle, warning=None, record=None) -> int:
    """Until the game has ended, also when its program was a launcher that started the game and left. Its exit code.
    *record*: the recording keys (core's recorder.Recorder), looked at with the process whose window is the game's."""
    chord, look, pid = Chord(clock), 0.0, getattr(process, "pid", 0)
    while True:
        if process.poll() is not None and clock() >= look:
            alive = running([game])
            if not alive:
                return process.returncode
            if record is not None:          # the launcher left: the game's own process has the window
                pid = next((getattr(one, "pid", pid) for found in alive.values() for one in found), pid)
            look = clock() + AGAIN
        if pad is not None:
            chord.feed(pad.events())
            if chord.held():
                change(game)
        if warning is not None:
            warning.tick(clock())
        if record is not None:
            record.tick(pid, clock())
        sleep(POLL)


def main(text: str) -> int:
    applog.setup(APP_ID, private=True)
    game, paused = unpack(text)
    pad = _pad()
    # An emulator's play mode says it itself, and holds the recording keys itself
    own = play.FLAG not in game.arguments
    warning = notice.NoController(pad, applog.result) if own else None
    record = _record(game)
    log = GameLog(run.log_file(), game.title, program=game.program.name, title="",
                  build=" ".join(part for part in (game.source, game.build) if part))
    try:
        log.begin(game.command, pad.described() if pad else None)
        try:
            process = _start(game)
        except OSError as error:
            failed = f"{game.title} did not start: {error.strerror or error}."
            log.note("ERROR", failed)
            applog.result(failed, logging.ERROR)
            return 1
        applog.result(f"{game.title} started.")
        began = time.monotonic()
        if record is not None:
            record.begin()
        status = watch(game, process, pad, warning=warning, record=record)
        level, how = exit_text(status)
        applog.result(f"{game.title} ended ({how}) after {time.monotonic() - began:.0f} s.", getattr(logging, level))
        log.end(status)
        return status
    finally:
        if record is not None:
            record.close()
        if warning is not None:
            warning.close()
        if pad is not None:
            pad.close()
        if paused:
            pauses.Pauses(app_data(APP_ID)).back()
