# SPDX-License-Identifier: GPL-3.0-or-later
"""The minutes around a moment, from the counters that Logwatch Service writes each second: each value at the end, its
lowest and its highest, and the busiest program. It is what is left to read after a freeze. Without Qt.

A day has 86400 lines. They stand in the order of time, so a moment is found with a few looks into the file."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .records import CRITICAL, CUT_OFF, SERVICE, Record
from .sources import Counters
from .store import COUNTERS, days

MINUTES = 10                            # how many the page shows
GAP = 5                                 # s without a line: the board or the service had stopped
SAME = 120                              # s: Windows tells of one stop more than once
FAULTS = 8                              # the newest of them, in the menu
STAMP, SIZE = "%Y-%m-%d %H:%M:%S", 19
COLUMNS = {name: place for place, name in enumerate(Counters.HEADER.split(","))}
MIB = 1 << 20
# Column, name and what a unit of it is in the file
GROUPS = (
    ("CPU and memory", (("cpu_load", "Load, %", 1), ("cpu_mhz", "Clock, MHz", 1), ("cpu_temp", "Temperature, °C", 1),
                        ("queue", "Threads waiting", 1), ("ram_mib", "Memory in use, MiB", 1),
                        ("commit_mib", "Committed, MiB", 1), ("pagefile", "Page file in use, %", 1),
                        ("pages_in", "Pages read, /s", 1))),
    ("GPU", (("gpu_load", "Load, %", 1), ("gpu_mhz", "Clock, MHz", 1), ("gpu_mv", "Voltage, mV", 1),
             ("gpu_temp", "Temperature, °C", 1), ("vram_mib", "Its own memory, MiB", 1),
             ("shared_mib", "Shared memory, MiB", 1), ("chip_watts", "Whole chip, W", 1), ("fan_rpm", "Fan, rpm", 1))),
    ("Drive and network", (("nvme_temp", "Drive temperature, °C", 1), ("disk_busy", "Drive busy, %", 1),
                           ("read_bytes", "Read, MB/s", 1e6), ("written_bytes", "Written, MB/s", 1e6),
                           ("down_bytes", "Received, MB/s", 1e6), ("up_bytes", "Sent, MB/s", 1e6))))


@dataclass(frozen=True)
class Stat:
    last: str = ""
    lowest: str = ""
    highest: str = ""


@dataclass
class Window:
    since: str = ""                     # the first and the last line that is there, as in the file
    until: str = ""
    stats: dict[str, Stat] = field(default_factory=dict)
    busiest: list[tuple[str, int]] = field(default_factory=list)        # program, and in how many of the seconds in percent


@dataclass(frozen=True)
class Fault:
    time: float
    text: str


def _seek(file, stamp: str) -> None:
    """To the first line of *stamp* or later."""
    low, high = 0, file.seek(0, 2)
    while low < high:
        middle = (low + high) // 2
        file.seek(middle)
        if middle:
            file.readline()                             # the rest of the line that *middle* is in
        line = file.readline(200)
        if line and line[:SIZE].decode("ascii", "replace") < stamp or line.startswith(b"time"):
            low = middle + 1
        else:
            high = middle
    file.seek(low)
    if low:
        file.readline()


def between(folder: Path, since: datetime, until: datetime) -> list[list[str]]:
    """The lines from *since* to *until*. A line from before the columns that came later is shorter."""
    first, last, found, day = since.strftime(STAMP), until.strftime(STAMP), [], since.date()
    while day <= until.date():
        try:
            with (folder / f"{day}{COUNTERS}").open("rb") as file:
                _seek(file, first)
                for raw in file:
                    line = raw.decode("utf-8", "replace").rstrip("\r\n")
                    if line[:SIZE] > last:
                        break
                    if line[:SIZE] >= first and not line.startswith("time"):
                        found.append(line.split(","))
        except OSError:                                 # nothing was counted on that day
            pass
        day += timedelta(days=1)
    return found


def _number(value: float) -> str:
    text = f"{value:,.1f}" if value % 1 else f"{value:,.0f}"
    return text.replace(",", " ")


def stat(rows: Sequence[Sequence[str]], column: str, unit: float) -> Stat:
    place, numbers = COLUMNS[column], []
    for row in rows:
        try:
            numbers.append(round(float(row[place]) / unit, 1))
        except (IndexError, ValueError):                # not reported in that second
            continue
    return Stat(*map(_number, (numbers[-1], min(numbers), max(numbers)))) if numbers else Stat()


def window(rows: Sequence[Sequence[str]]) -> Window:
    if not rows:
        return Window()
    place = COLUMNS["busiest"]
    programs = Counter(row[place] for row in rows if len(row) > place and row[place])
    return Window(rows[0][0], rows[-1][0],
                  {column: stat(rows, column, unit) for _name, values in GROUPS for column, _what, unit in values},
                  [(name, round(100 * times / len(rows))) for name, times in programs.most_common()])


def latest(folder: Path, now: datetime) -> Window:
    return window(between(folder, now - timedelta(minutes=MINUTES), now))


def around(folder: Path, when: datetime) -> Window:
    """Half of the minutes before *when* and half of them after it."""
    half = timedelta(minutes=MINUTES / 2)
    return window(between(folder, when - half, when + half))


def before(folder: Path, when: datetime) -> Window:
    """The minutes up to the last line before a fault. The fault itself is often told after the next start, so what comes
    after the last gap in the lines is left out."""
    rows = between(folder, when - timedelta(minutes=2 * MINUTES), when)
    times = [datetime.strptime(row[0], STAMP) for row in rows]
    for place in range(len(rows) - 1, 0, -1):
        if (times[place] - times[place - 1]).total_seconds() > GAP:
            rows, times = rows[:place], times[:place]
            break
    if not rows:
        return Window()
    first = times[-1] - timedelta(minutes=MINUTES)
    return window([row for row, time in zip(rows, times) if time > first])


def counted(folder: Path) -> list[str]:
    """The days with counters, the newest first."""
    return [day for day in days(folder) if (folder / f"{day}{COUNTERS}").is_file()]


def faults(findings: Sequence[Record], since: str) -> list[Fault]:
    """The stops, blue screens and other CRITICAL findings from the day *since* on, the newest first. One stop is there
    once."""
    found: list[Fault] = []
    for record in findings:
        if record.day < since or not (record.level == CRITICAL or record.name == SERVICE and record.finding == CUT_OFF):
            continue
        if found and found[-1].time - record.time <= SAME:
            found[-1] = Fault(record.time, record.finding if record.level == CRITICAL else found[-1].text)
        else:
            found.append(Fault(record.time, record.finding))
    return found[:FAULTS]
