# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs beside a game, from its start to its end: the app's own program with --session and the game. It starts the game,
writes the log, and listens to the controllers. Holding PS and Options for a second holds the game where it is, and
once more lets it go on, without the window (owner, 19-12-2026). A game that starts without a controller gets a notice
over it. Without a controller library the game runs all the same.
How the game started and ended is in the app's own log too, which the window may write at the same time.

It takes almost nothing from the game: it looks at the buttons four times a second, and at the processes only when the
program it started has ended. The game goes on when this process is ended."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from bc250_core import applog, flight, notice, pauses, pc_games, play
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
STOPPED = "recorder-stopped"            # the file with what starts the recorder again, in the app's folder


def pack(game: Game, recorder: bool, paused: bool = False) -> str:
    """The game as one argument of a command."""
    return json.dumps({"title": game.title, "source": game.source, "program": str(game.program),
                       "arguments": game.arguments, "folder": str(game.starts_in), "root": str(game.root or ""),
                       "build": game.build, "file": str(game.file or ""), "recorder": recorder, "paused": paused})


def unpack(text: str) -> tuple[Game, bool, bool]:
    data = json.loads(text)
    return (Game("game", data["title"], data["source"], Path(data["program"]), data["arguments"], Path(data["folder"]),
                 Path(data["root"]) if data["root"] else None, data["build"],
                 file=Path(data["file"]) if data.get("file") else None), bool(data["recorder"]), bool(data.get("paused")))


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


def recorder_off(folder: Path) -> str:
    """Stops the recorder and returns what starts it again. That is kept in a file too, for when the session is cut off."""
    again = flight.stop()
    if again:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / STOPPED).write_text(again, encoding="utf-8")
        except OSError as error:
            applog.once(f"{flight.NAME} comes back only when this game ends normally: {error.strerror or error}")
    if flight.runs():
        applog.result(f"{flight.NAME} still runs.", logging.WARNING)
    elif again:
        applog.result(f"{flight.NAME} is stopped until the game ends.")
    return again


def recorder_back(folder: Path, again: str = "") -> None:
    """Starts the recorder that was stopped for a game. Nothing to start is fine, and so is a second time."""
    path = folder / STOPPED
    try:
        again = again or path.read_text(encoding="utf-8")
        path.unlink(missing_ok=True)
    except (OSError, ValueError):
        pass
    if again and not flight.runs():
        flight.start(again)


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
        applog.once(f"PS + Options does not pause this game. The controllers could not be read: {error}")
        return None
    finally:
        del os.environ[LIGHT]           # the game starts without it


def watch(game: Game, process, pad, sleep: Callable[[float], None] = time.sleep,
          clock: Callable[[], float] = time.monotonic, running: Callable[[list[Game]], dict] = pc_games.running,
          change: Callable[[Game], None] = toggle, warning=None) -> int:
    """Until the game has ended, also when its program was a launcher that started the game and left. Its exit code."""
    chord, look = Chord(clock), 0.0
    while True:
        if process.poll() is not None and clock() >= look:
            if not running([game]):
                return process.returncode
            look = clock() + AGAIN
        if pad is not None:
            chord.feed(pad.events())
            if chord.held():
                change(game)
        if warning is not None:
            warning.tick(clock())
        sleep(POLL)


def main(text: str) -> int:
    applog.setup(APP_ID, private=True)
    game, recorder, paused = unpack(text)
    folder = app_data(APP_ID)
    again = recorder_off(folder) if recorder else ""
    pad = _pad()
    # An emulator's play mode says it itself
    warning = None if play.FLAG in game.arguments else notice.NoController(pad, applog.result)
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
        status = watch(game, process, pad, warning=warning)
        level, how = exit_text(status)
        applog.result(f"{game.title} ended ({how}) after {time.monotonic() - began:.0f} s.", getattr(logging, level))
        recorder_back(folder, again)
        again = ""
        log.end(status)
        return status
    finally:
        if warning is not None:
            warning.close()
        if pad is not None:
            pad.close()
        recorder_back(folder, again)
        if paused:
            pauses.Pauses(folder).back()
