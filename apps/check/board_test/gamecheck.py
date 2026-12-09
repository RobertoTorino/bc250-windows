# SPDX-License-Identifier: GPL-3.0-or-later
"""The verdicts of a recorded game session, for the Game details page.

The game monitor (gamemon) records a CSV of samples and, when the game ends, a small JSON beside it with what only
makes sense once per session: the memory budget, the frame times from PresentMon's log and what Windows' event logs
say about the time the game ran. This module turns both into short ok, info, warn and error lines. Plain Python, no
Qt, so the monitor uses it too.

PresentMon's console program writes a row per frame the game presented. MsBetweenPresents is the time since the
previous Present() in ms (its README); the frame rate and its lows are worked out from those times, as test 48 does
for the captures of PresentMon's own application (FrameTime, also in ms)."""

from __future__ import annotations

import csv
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

MIN_FRAMES = 100            # below this a frame log says nothing
STUTTER_FACTOR = 2.0        # a frame over twice the median is a visible hitch
SHORT_SESSION_S = 120.0     # below this the averages are mostly loading screens
FRAME_COLUMNS = ("MsBetweenPresents", "FrameTime")      # PresentMon's console program, its capture application
HOT_GPU_C, WARM_GPU_C = 95.0, 90.0
HOT_TSI_C = 90.0
LOW_RAM_MIB = 512.0


@dataclass
class Check:
    level: str              # "ok", "info", "warn" or "error"
    title: str
    text: str


@dataclass
class Frametime:
    frames: int
    seconds: float
    avg_fps: float
    low1_fps: float
    low01_fps: float
    stutter_pct: float


# --- Reading ----------------------------------------------------------------------------------------------------

def read_rows(path: Path) -> list[dict[str, str]]:
    try:
        with path.open(newline="", encoding="utf-8", errors="replace") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def column(rows: list[dict[str, str]], name: str) -> list[float]:
    """Each value of one column that is a number; an empty cell is passed over."""
    found: list[float] = []
    for row in rows:
        try:
            found.append(float(row.get(name) or ""))
        except ValueError:
            pass
    return found


def summary_path(csv_path: Path) -> Path:
    return csv_path.with_suffix(".json")


def write_summary(csv_path: Path, data: dict) -> None:
    try:
        summary_path(csv_path).write_text(json.dumps(data, indent=1), encoding="utf-8")
    except OSError:
        pass


def load_summary(csv_path: Path) -> dict:
    try:
        data = json.loads(summary_path(csv_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


# --- Frame times ------------------------------------------------------------------------------------------------

def frame_times(lines: Iterable[str]) -> list[float]:
    """The frame times in ms of a PresentMon CSV's lines (its header first); [] without a frame time column."""
    col: int | None = None
    found: list[float] = []
    for n, row in enumerate(csv.reader(lines)):
        if col is None:
            names = [name.strip().strip('"') for name in row]
            col = next((names.index(c) for c in FRAME_COLUMNS if c in names), None)
            if col is None and n > 10:          # the header is in the first lines or nowhere
                return []
            continue
        if len(row) > col:
            try:
                value = float(row[col])
            except ValueError:
                continue
            if value > 0:
                found.append(value)
    return found


def read_frame_times(paths: Iterable[Path]) -> list[float]:
    """The frame times of PresentMon's logs, one after the other (a game that changed its process has two)."""
    found: list[float] = []
    for path in paths:
        try:
            with path.open(newline="", encoding="utf-8", errors="replace") as fh:
                found += frame_times(fh)
        except OSError:
            continue
    return found


def frametime_stats(times: list[float]) -> Frametime | None:
    """The average, the 1% and 0.1% lows and the share of hitches of frame times in ms (test 48's math). None with
    fewer than MIN_FRAMES frames."""
    if len(times) < MIN_FRAMES:
        return None
    ft = sorted(times)
    total = sum(ft)
    if total <= 0:
        return None
    median = ft[len(ft) // 2]
    stutter = sum(1 for v in ft if v > STUTTER_FACTOR * median)
    worst1 = ft[-max(1, len(ft) // 100):]
    worst01 = ft[-max(1, len(ft) // 1000):]
    return Frametime(frames=len(ft), seconds=total / 1000, avg_fps=1000 * len(ft) / total,
                     low1_fps=1000 * len(worst1) / sum(worst1), low01_fps=1000 * len(worst01) / sum(worst01),
                     stutter_pct=100 * stutter / len(ft))


# --- Verdicts ---------------------------------------------------------------------------------------------------

def _avg(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _frametime_check(rows: list[dict[str, str]], summary: dict) -> Check:
    ft = summary.get("frametime")
    if isinstance(ft, dict) and ft.get("frames", 0) >= MIN_FRAMES and ft.get("avg_fps"):
        ratio = 100 * ft["low1_fps"] / ft["avg_fps"]
        text = (f"{ft['avg_fps']:.0f} FPS on average, 1% low {ft['low1_fps']:.0f}, 0.1% low {ft['low01_fps']:.0f}. "
                f"{ft['stutter_pct']:.1f}% of {ft['frames']} frames took over twice the median.")
        if ratio < 50:
            return Check("warn", f"Stutter: the 1% low is {ratio:.0f}% of the average",
                         text + " Shaders compiled on the first run or a full VRAM (test 37) are the usual causes. "
                                "A second session with the same ratio points at the memory.")
        return Check("ok", f"Frame times are even, the 1% low is {ratio:.0f}% of the average", text)
    if column(rows, "fps"):
        return Check("info", "Smoothness not judged",
                     f"PresentMon's log of this session has fewer than {MIN_FRAMES} frames.")
    note = summary.get("fps_note") or "PresentMon recorded no frames."
    return Check("info", "No FPS recorded", str(note))


def _limit_check(rows: list[dict[str, str]]) -> Check | None:
    gpu = _avg(column(rows, "game_gpu_pct")) or _avg(column(rows, "gpu_pct"))
    if gpu is None:
        return None
    cpu = _avg(column(rows, "game_cpu_pct"))
    detail = f"GPU {gpu:.0f}% on average."
    if cpu is not None:
        detail += f" The game used {cpu:.0f}% of all cores together."
    if gpu >= 85:
        return Check("ok", "GPU-bound", detail + " Lower the resolution or the settings to gain FPS.")
    if gpu >= 60:
        return Check("info", "Mixed limit", detail + " Neither side is full, as in a session with long loading.")
    return Check("info", "Not GPU-bound",
                 detail + " The CPU, an FPS cap or vsync holds the frame rate back. Lower settings would not help.")


def _memory_checks(rows: list[dict[str, str]], budget: dict) -> list[Check]:
    found: list[Check] = []
    for col, total_key, label, hint in (
            ("vram_used_mib", "vram_total_mib", "VRAM", " The VRAM split is the game's limit (test 37)."),
            ("shared_used_mib", "shared_total_mib", "Shared memory",
             " Shared memory is system RAM the GPU borrows. A full one makes the game slow down.")):
        used = column(rows, col)
        total = budget.get(total_key)
        if not used or not total:
            continue
        pct = 100 * max(used) / total
        text = f"Peak {max(used):.0f} MiB of {total:.0f} MiB ({pct:.0f}%)."
        if pct >= 95:
            found.append(Check("error", f"{label} ran out", text + hint))
        elif pct >= 85:
            found.append(Check("warn", f"{label} nearly full", text + hint))
        else:
            found.append(Check("ok", f"{label} has room", text))
    free = column(rows, "mem_avail_mib")
    if free:
        if min(free) < LOW_RAM_MIB:
            found.append(Check("warn", "System memory ran low",
                               f"Only {min(free):.0f} MiB of RAM was free at the lowest point. "
                               "Windows may close programs when it runs out."))
        else:
            found.append(Check("ok", "System memory has room", f"At least {min(free):.0f} MiB of RAM stayed free."))
    return found


def _thermal_checks(rows: list[dict[str, str]], duration: float) -> list[Check]:
    found: list[Check] = []
    temp = column(rows, "gpu_temp_c")
    if temp:
        peak = max(temp)
        if peak >= HOT_GPU_C:
            found.append(Check("error", "GPU too hot",
                               f"Peak {peak:.0f} °C. The stress test (test 41) stops its load at {HOT_GPU_C:.0f} °C."))
        elif peak >= WARM_GPU_C:
            found.append(Check("warn", "GPU running hot", f"Peak {peak:.0f} °C, close to the stress test's limit."))
        else:
            found.append(Check("ok", "GPU temperature is fine",
                               f"Peak {peak:.0f} °C, {_avg(temp) or 0:.0f} °C on average."))
    tsi = column(rows, "tsi_c")
    if tsi and max(tsi) >= HOT_TSI_C:
        found.append(Check("warn", "TSI running hot", f"The hardware monitor's TSI peaked at {max(tsi):.0f} °C."))
    clk = column(rows, "sclk_mhz")
    if len(clk) >= 10 and duration >= 300:
        q = max(1, len(clk) // 5)
        first, last = _avg(clk[:q]) or 0.0, _avg(clk[-q:]) or 0.0
        if first and last < 0.85 * first:
            found.append(Check("warn", "Clocks dropped over the session",
                               f"The GPU averaged {first:.0f} MHz in the first fifth and {last:.0f} MHz in the last. "
                               "Heat or the governor holds the clock back (test 40)."))
        elif first:
            found.append(Check("ok", "Clocks held up", f"{first:.0f} MHz at the start and {last:.0f} MHz at the end."))
    fan = column(rows, "fan_rpm")
    if fan and temp and max(fan) == 0 and max(temp) >= 70:
        found.append(Check("warn", "No fan speed reported",
                           "The fan never reported a speed while the GPU passed 70 °C. Test 22 reads the fan."))
    return found


def _event_check(summary: dict) -> Check | None:
    events = summary.get("events")
    if not isinstance(events, list):
        return None             # the event logs could not be read
    if events:
        more = "" if len(events) == 1 else f" And {len(events) - 1} more."
        return Check("error", f"{len(events)} event(s) in Windows' logs during this session", str(events[0]) + more)
    return Check("ok", "Nothing in Windows' event logs",
                 "No display driver reset, no memory exhaustion and no crash of the game while it ran.")


def session_checks(rows: list[dict[str, str]], summary: dict) -> list[Check]:
    """The verdicts on the Game details page, in reading order."""
    if not rows:
        return [Check("info", "No samples", "This session has no samples.")]
    budget = summary.get("budget") or {}
    elapsed = column(rows, "elapsed_s")
    duration = elapsed[-1] if elapsed else 0.0
    checks = [_frametime_check(rows, summary)]
    if (limit := _limit_check(rows)) is not None:
        checks.append(limit)
    checks += _memory_checks(rows, budget)
    checks += _thermal_checks(rows, duration)
    if (event := _event_check(summary)) is not None:
        checks.append(event)
    if 0 < duration < SHORT_SESSION_S:
        checks.append(Check("info", "Short session",
                            f"Only {duration:.0f} s of play. Play longer for a verdict that means something."))
    return checks
