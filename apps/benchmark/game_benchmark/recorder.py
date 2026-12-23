# SPDX-License-Identifier: GPL-3.0-or-later
"""The frame times of a game whose own benchmark keeps none, such as Far Cry 6: PresentMon records them beside the game.
Win Quickfix installs PresentMon, and its Logging gives the user the right to record. A recording starts before the keys of
a run and stops after its report, so the run itself is cut out of it here: the report has the frame rate of each
second, and the part of the recording that fits it best is the run. No other game is recorded."""

from __future__ import annotations

import csv
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from bc250_core.platform import NO_WINDOW, outside_bundle, suite_data

from . import SUITE

TOOLS = suite_data(SUITE) / "tools"         # where Win Quickfix puts the outside tools
PROGRAM = "presentmon.exe"
SESSION = "bc250-benchmark"                 # the name of its recording in Windows, which stops it
STOP_WAIT = 10                              # s for PresentMon to write its last frames
COLUMN = "MsBetweenPresents"
MIN_SECONDS = 20                            # a report of a shorter run is not the whole benchmark
STEP = 0.1                                  # s between two places of the run that are tried
APART = 2.0                                 # FPS a second may differ from the report's, on average
MISSING = "PresentMon is not installed. Win Quickfix installs it."
NOTHING = "PresentMon recorded no frames. Logging in Win Quickfix gives you the right to record."


class RecordError(RuntimeError):
    """Why a run has no frame times, as the window says it."""


def find(tools: Path = TOOLS, which: Callable[[str], str | None] = shutil.which) -> Path | None:
    """PresentMon's console program: on PATH, else under the suite's tools folder."""
    if found := which("PresentMon.exe"):
        return Path(found)
    try:
        return next((path for path in sorted(tools.rglob("*.exe")) if path.name.lower() == PROGRAM), None)
    except OSError:
        return None


class Recorder:
    """One recording at a time. Tests pass their own program and start."""

    def __init__(self, folder: Path, program: Callable[[], Path | None] = find, popen=subprocess.Popen,
                 run=subprocess.run) -> None:
        self.output = folder / "recording.csv"
        self.program, self.popen, self.run = program, popen, run
        self.process: subprocess.Popen | None = None

    def problem(self) -> str:
        return "" if self.program() else MISSING

    def start(self, game: str) -> None:
        """Records the frames of the program *game*. A recording an earlier series left running stops for it."""
        self.stop()
        tool = self.program()
        if tool is None:
            raise RecordError(MISSING)
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.output.unlink(missing_ok=True)     # never the frames of the run before
        try:
            with outside_bundle():
                self.process = self.popen(
                    [str(tool), "--process_name", game, "--output_file", str(self.output), "--no_console_stats",
                     "--session_name", SESSION, "--stop_existing_session", "--terminate_on_proc_exit"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
        except OSError as error:
            raise RecordError(f"PresentMon did not start: {error.strerror}.") from error

    def stop(self) -> Path | None:
        """Ends the recording and gives its file; None when none was going on."""
        process, self.process = self.process, None
        if process is None:
            return None
        tool = self.program()
        if tool is not None and process.poll() is None:
            try:
                with outside_bundle():
                    self.run([str(tool), "--terminate_existing_session", "--session_name", SESSION], capture_output=True,
                             timeout=STOP_WAIT, check=False, creationflags=NO_WINDOW)
            except (OSError, subprocess.SubprocessError):
                pass
        try:
            process.wait(timeout=STOP_WAIT)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        return self.output


def read(path: Path) -> list[float]:
    """The time between every two frames, in ms."""
    try:
        with path.open(newline="", encoding="utf-8-sig", errors="replace") as fh:
            found = [row.get(COLUMN) or "" for row in csv.DictReader(fh)]
    except (OSError, csv.Error) as error:
        raise RecordError(NOTHING) from error
    times = []
    for text in found:
        try:
            times.append(float(text))
        except ValueError:                      # NA, for a first frame
            continue
    if not times:
        raise RecordError(NOTHING)
    return times


def cut(times: list[float], seconds: list[float]) -> list[float]:
    """The frames of the run whose report has the frame rates *seconds*, one a second. RecordError when no part of the
    recording fits it: frames are missing, or it is of another run."""
    if len(seconds) < MIN_SECONDS:
        raise RecordError(f"The run lasted {len(seconds)} seconds, so it is not the whole benchmark")
    ends, at = [], 0.0
    for value in times:
        at += value / 1000
        ends.append(at)
    ticks = int(at / STEP) + 1
    until, n = [], 0                            # how many frames were shown by each tick
    for tick in range(ticks + 1):
        while n < len(ends) and ends[n] <= tick * STEP:
            n += 1
        until.append(n)
    one = round(1 / STEP)
    places = range(0, ticks - one * len(seconds) + 1)

    def apart(place: int) -> float:
        return sum(abs(until[place + one * (k + 1)] - until[place + one * k] - rate)
                   for k, rate in enumerate(seconds)) / len(seconds)
    best = min(places, key=apart, default=None)
    if best is None or apart(best) > APART:
        raise RecordError("PresentMon's frames do not fit the game's report")
    return times[until[best]:until[best + one * len(seconds)]]


def write(path: Path, program: str, times: list[float], modified: float) -> None:
    """The run's own frames as PresentMon names them, with the report's time: the board's readings are found by it."""
    path.write_text(f"Application,{COLUMN}\n" + "".join(f"{program},{value:.4f}\n" for value in times), encoding="utf-8")
    os.utime(path, (modified, modified))
