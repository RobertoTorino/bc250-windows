# SPDX-License-Identifier: GPL-3.0-or-later
"""Reads the recordings: the days there are, the lines around a time, each value's lowest and highest in them, and
the last line before a fault. The files are the recorder's (recorder.py): one per day, a line per second."""

from __future__ import annotations

import csv
import datetime
import io
import re
from dataclasses import dataclass
from pathlib import Path

MINUTES = 5                                     # before and after the time
TAIL_BYTES = 400_000                            # the last 10 minutes of a day with room to spare
# column, what the window calls it, unit, digits
VALUES = (("cpu_load", "CPU load", "%", 0), ("cpu_mhz", "CPU clock", "MHz", 0),
          ("cpu_temp", "CPU temperature", "°C", 0), ("queue", "Threads waiting for a CPU", "", 0),
          ("gpu_load", "GPU load", "%", 0), ("gpu_temp", "GPU temperature", "°C", 0),
          ("chip_watts", "Chip power", "W", 0), ("zone_temp", "ACPI thermal zone", "°C", 1),
          ("zone_limit", "Thermal zone limit", "%", 0), ("ram_used", "Memory in use", "MiB", 0),
          ("ram_load", "Memory load", "%", 0), ("commit_used", "Committed memory", "MiB", 0),
          ("pagefile", "Page file in use", "%", 0), ("pages_in", "Pages read from disk", "/s", 0),
          ("vram_used", "GPU memory in use", "MiB", 0), ("shared_used", "Shared GPU memory in use", "MiB", 0),
          ("disk_busy", "Disk busy", "%", 0))
TIME = re.compile(r"^([01]?\d|2[0-3])[:.]([0-5]\d)$")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass
class Stat:
    name: str
    unit: str
    digits: int
    last: float | None = None
    low: float | None = None
    high: float | None = None

    def text(self, value: float | None) -> str:
        if value is None:
            return ""
        return f"{value:.{self.digits}f} {self.unit}".strip()


@dataclass
class Window:
    day: str                                    # YYYY-MM-DD
    start: str                                  # HH:MM:SS of the first line in it, "" when none
    end: str
    lines: int
    stats: list[Stat]
    busiest: list[tuple[str, int]]              # program, seconds it was the busiest, most first
    boots: int                                  # how many Windows starts the lines belong to


def days(out: Path) -> list[str]:
    """The days with a recording, newest first."""
    return sorted((p.stem for p in out.glob("*.csv") if DAY.fullmatch(p.stem)), reverse=True)


def parse_time(text: str) -> tuple[int, int] | None:
    """"00:46" or "0.46" as (hour, minute); None for anything else."""
    match = TIME.match(text.strip())
    return (int(match.group(1)), int(match.group(2))) if match else None


def rows(day: str, out: Path, tail: bool = False) -> list[dict[str, str]]:
    """The day's lines; with *tail*, only those in the file's last TAIL_BYTES (the live view reads no more)."""
    try:
        with open(out / f"{day}.csv", "rb") as handle:
            heading = handle.readline().decode("utf-8", "replace")
            if tail:
                size = handle.seek(0, io.SEEK_END)
                handle.seek(max(len(heading.encode()), size - TAIL_BYTES))
                if handle.tell() > len(heading.encode()):
                    handle.readline()           # the rest of a line cut in two
            body = handle.read().decode("utf-8", "replace")
    except OSError:
        return []
    return [r for r in csv.DictReader(io.StringIO(heading + body)) if r.get("time")]


def _seconds(text: str) -> int:
    h, m, s = (int(x) for x in text.split(":"))
    return h * 3600 + m * 60 + s


def around(day: str, at: tuple[int, int] | None, out: Path, minutes: int = MINUTES) -> Window:
    """The lines from *minutes* before to *minutes* after *at*; without a time, the last 2 x *minutes* of the day."""
    if not day:
        found = []
    elif at is None:
        found = rows(day, out, tail=True)[-2 * minutes * 60:]
    else:
        middle = at[0] * 3600 + at[1] * 60
        found = []
        for r in rows(day, out):
            try:
                if abs(_seconds(r["time"]) - middle) <= minutes * 60:
                    found.append(r)
            except ValueError:
                continue
    stats = []
    for column, name, unit, digits in VALUES:
        numbers = []
        for r in found:
            try:
                numbers.append(float(r[column]))
            except (KeyError, ValueError, TypeError):
                continue
        stats.append(Stat(name, unit, digits, *((numbers[-1], min(numbers), max(numbers)) if numbers else ())))
    busy: dict[str, int] = {}
    for r in found:
        if r.get("busiest"):
            busy[r["busiest"]] = busy.get(r["busiest"], 0) + 1
    return Window(day, found[0]["time"] if found else "", found[-1]["time"] if found else "", len(found), stats,
                  sorted(busy.items(), key=lambda item: -item[1]), len({r.get("boot", "") for r in found}))


def last_before(when: datetime.datetime, out: Path) -> tuple[str, str] | None:
    """The day and time of the last line at or before *when*, on its day or the day before; None when none."""
    for day in (when.date(), when.date() - datetime.timedelta(days=1)):
        limit = _seconds(f"{when:%H:%M:%S}") if day == when.date() else 24 * 3600
        times = []
        for r in rows(f"{day:%Y-%m-%d}", out):
            try:
                if _seconds(r["time"]) <= limit:
                    times.append(r["time"])
            except ValueError:
                continue
        if times:
            return f"{day:%Y-%m-%d}", times[-1]
    return None


def size_text(size: int) -> str:
    return f"{size / (1 << 20):.1f} MB" if size >= 1 << 20 else f"{max(size, 0) // 1024} KB"
