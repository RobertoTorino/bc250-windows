# SPDX-License-Identifier: GPL-3.0-or-later
"""The frame times of one log, MangoHud's (Bazzite) or PresentMon's (Windows), or the frame times a game's own benchmark
writes on either, and the same math for all."""

from __future__ import annotations

import csv
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path

BAZZITE, WINDOWS = "Bazzite", "Windows"
SYSTEMS = (BAZZITE, WINDOWS)
MIN_FRAMES = 100
STUTTER_FACTOR = 2.0            # a frame over twice the median, as BC-250 Board Test counts them
MIN_COVERED = 0.9               # the frame times of a log of every frame add up to its own clock
PRESENTMON = ("MsBetweenPresents", "FrameTime")     # its console program's column, its capture application's
HEADER_LINES = 10               # the columns' names are in the first lines or nowhere
_DATE = re.compile(r"_\d{4}-\d{2}-\d{2}.*$")       # MangoHud names a log <program>_<date>.csv
GAME = ("Frame", "Delta (ms)")                  # a game's own: Shadow of the Tomb Raider's <game>_<host>_frametimes_<date>.txt
GAME_CSV = ("Frame index", "Frame time (ms)")   # Cyberpunk 2077's frames.csv, copied as <game>_<host>_frametimes_<date>.csv
_GAME_NAME = re.compile(r"^(.+?)_.*_frametimes_")


class LogError(ValueError):
    """Why a log cannot be used, as the window says it."""


@dataclass
class Log:
    path: Path
    system: str
    game: str                                       # the game's program, without .exe
    times: list[float] = field(repr=False)          # ms, every frame
    kernel: str = ""


@dataclass(frozen=True)
class Stats:
    avg: float
    low1: float
    low01: float
    stutter: float              # % of the frames


def _number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def _program(name: str) -> str:
    return re.sub(r"\.exe$", "", name.strip(), flags=re.I)


def read(path: Path, system: str = BAZZITE) -> Log:
    """The log at *path*. A game's own log does not say its system: *system* is it. LogError says why it cannot be
    used."""
    try:
        with path.open(newline="", encoding="utf-8-sig", errors="replace") as fh:
            rows = [[cell.strip() for cell in row] for row in csv.reader(fh)]
    except (OSError, csv.Error) as error:
        raise LogError("Not readable") from error
    for n, row in enumerate(rows[:HEADER_LINES]):
        if "frametime" in row and "elapsed" in row:
            info = dict(zip(rows[0], rows[1])) if n >= 2 else {}
            times = _mangohud(rows[n + 1:], row.index("frametime"), row.index("elapsed"))
            return Log(path, BAZZITE, _program(_DATE.sub("", path.stem)), times, info.get("kernel", ""))
        if column := next((c for c in PRESENTMON if c in row), None):
            return _presentmon(path, row, rows[n + 1:], row.index(column))
        if all(name in row for name in GAME):
            return _game(path, system, rows[n + 1:], row.index(GAME[1]))
        if all(name in row for name in GAME_CSV):
            return _game(path, system, rows[n + 1:], row.index(GAME_CSV[1]))
    raise LogError("Not a log of MangoHud, PresentMon or a game's benchmark")


def _game(path: Path, system: str, rows: list[list[str]], at: int) -> Log:
    """The first frame's delta is 0: it has no frame before it."""
    times = [v for r in rows if len(r) > at and (v := _number(r[at])) is not None and v > 0]
    found = _GAME_NAME.match(path.stem)
    return Log(path, system, found[1] if found else path.stem, _enough(times))


def _presentmon(path: Path, header: list[str], rows: list[list[str]], at: int) -> Log:
    times = [v for r in rows if len(r) > at and (v := _number(r[at])) is not None and v > 0]
    program = header.index("Application") if "Application" in header else None
    game = next((r[program] for r in rows if len(r) > program), "") if program is not None else ""
    return Log(path, WINDOWS, _program(game or path.stem), _enough(times))


def _mangohud(rows: list[list[str]], at: int, clock: int) -> list[float]:
    pairs = [(v, t) for r in rows if len(r) > max(at, clock)
             and (v := _number(r[at])) is not None and v > 0 and (t := _number(r[clock])) is not None]
    if len(pairs) < 2:
        raise LogError("No frames in it")
    times = [v for v, _t in pairs]
    if statistics.median(times) > 1000:             # older builds write microseconds
        times = [v / 1000 for v in times]
    span = (pairs[-1][1] - pairs[0][1]) / 1e6       # MangoHud's clock is in ns
    if sum(times[1:]) < MIN_COVERED * span:
        raise LogError("Only some of the frames are in it")
    return _enough(times)


def _enough(times: list[float]) -> list[float]:
    if len(times) < MIN_FRAMES:
        raise LogError(f"Fewer than {MIN_FRAMES} frames")
    return times


def seconds(times: list[float]) -> float:
    return sum(times) / 1000


def cut(times: list[float], start: float, end: float) -> list[float]:
    """The frames from *start* to *end*, in seconds from the log's first frame; an *end* of 0 is the log's end."""
    kept, at = [], 0.0
    for value in times:
        if at >= start * 1000 and (end <= 0 or at < end * 1000):
            kept.append(value)
        at += value
    return kept


def stats(times: list[float]) -> Stats | None:
    """BC-250 Board Test's math: a low is the frame rate of the slowest 1% or 0.1% of the frames. None with too few."""
    if len(times) < MIN_FRAMES:
        return None
    ft = sorted(times)
    median = ft[len(ft) // 2]

    def low(part: int) -> float:
        worst = ft[-max(1, len(ft) // part):]
        return 1000 * len(worst) / sum(worst)
    return Stats(1000 * len(ft) / sum(ft), low(100), low(1000),
                 100 * sum(v > STUTTER_FACTOR * median for v in ft) / len(ft))


def difference(bazzite: list[float], windows: list[float]) -> tuple[float, bool] | None:
    """How much Windows' median differs from Bazzite's in %, and whether the runs of the two do not overlap. None
    when a system has no runs."""
    if not bazzite or not windows:
        return None
    a, b = statistics.median(bazzite), statistics.median(windows)
    return 100 * (b - a) / a, min(bazzite) > max(windows) or min(windows) > max(bazzite)


def middle(runs: list[list[float]]) -> list[float]:
    """The run whose average is in the middle, for the graph; [] without runs."""
    return sorted(runs, key=lambda times: sum(times) / len(times))[len(runs) // 2] if runs else []
