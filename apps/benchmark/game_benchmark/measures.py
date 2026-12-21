# SPDX-License-Identifier: GPL-3.0-or-later
"""What the board does during a run, read by the app itself once a second (owner, 19-12-2026: the same readings as on
Bazzite, and nothing beside the game). The GPU's come every GPU_EVERY seconds (a test of the owner's, 20-12-2026: does a
question to the driver hold a frame up?), and a reading between has none. One answer of the board's GPU driver tool has the GPU's load, clock and temperature,
its own power and the whole chip's. The CPU, the memory and the drive the game is on come from Windows.

Measured 18-12-2026: Bazzite's GPU power is the graphics part, 14 W where the whole chip took 41 to 46 W, so here it is the
answer's gfx part. Bazzite's edge sensor is the SMU's graphics temperature, so here it is the smu metrics line's, not the
dpm line's own sensor. The load is the driver's running average of the GPU's busy share."""

from __future__ import annotations

import csv
import ctypes
import re
import sys
from collections.abc import Callable
from pathlib import Path

from bc250_core.sensors import Counters, CpuLoad, DriverTool, memory, nvme_temperatures

from . import board

COLUMNS = {"GPU load": "%", "GPU clock": "MHz", "GPU temp": "°C", "GPU memory": "GB",
           "CPU load": "%", "CPU temp": "°C", "GPU power": "W", "Chip power": "W", "RAM": "GB", "Swap": "GB",
           "SSD read": "MB/s", "SSD write": "MB/s", "SSD busy": "%", "SSD temp": "°C"}
GROUPS = (("GPU", ("GPU load", "GPU clock", "GPU temp", "GPU memory")), ("CPU", ("CPU load", "CPU temp")),
          ("Power", ("GPU power", "Chip power")), ("Memory", ("RAM", "Swap")),
          ("SSD", ("SSD read", "SSD write", "SSD busy", "SSD temp")))
READINGS, FRAMETIMES = "_readings_", "_frametimes_"      # in the name of a run's readings, and of its frame times
GB = 1024 ** 3
PAGE = 4096                                         # bytes in a page of Windows on this processor
GPU_EVERY = 5                                       # s between two questions to the driver's tool, which Windows starts each time
TEMP_EVERY = 10                                     # s between two looks at the CPU's and the drive's temperature
NEEDED = ("GPU power", "GPU clock", "GPU temp")     # no run counts without them; a drive may give no temperature
Sample = tuple[float | None, ...]                   # the time, then COLUMNS' values
_DPM = re.compile(r"\bdpm\s+(\d+) MHz")
_LOAD = re.compile(r"\bbusy\s+[\d.]+% avg\s+([\d.]+)%")
_CHIP = re.compile(r"\bpower\s+([\d.]+) W")
_GFX = re.compile(r"\(gfx\s+([\d.]+) W")
_TEMP = re.compile(r"^smu metrics:.*?\bgfx \d+ mV (?:no clock|\d+ MHz) ([\d.]+) C")
_CPU_TEMP = re.compile(r"\btsi_c=([\d.]+)")


def drive(place: Path) -> str:
    """The letter of the drive *place* is on, as Windows' counters name it: C:. "" for a place on no drive."""
    return place.drive if re.fullmatch(r"[A-Za-z]:", place.drive) else ""


def gpu(lines: list[str]) -> tuple[float | None, float | None, float | None, float | None, float | None]:
    """(load, MHz, °C, the GPU's watts, the chip's watts) from the driver tool's dpm answer."""
    line = next((line for line in reversed(lines) if _DPM.search(line)), "")
    smu = next((line for line in lines if _TEMP.search(line)), "")
    found = (_LOAD.search(line), _DPM.search(line), _TEMP.search(smu), _GFX.search(line), _CHIP.search(line))
    return tuple(float(match[1]) if match else None for match in found)      # type: ignore[return-value]


class _PageFile(ctypes.Structure):                  # ENUM_PAGE_FILE_INFORMATION, in pages
    _fields_ = [("size", ctypes.c_uint32), ("reserved", ctypes.c_uint32), ("total", ctypes.c_size_t),
                ("used", ctypes.c_size_t), ("peak", ctypes.c_size_t)]


def page_files() -> int | None:
    """The bytes in use in Windows' page files, which are its swap (EnumPageFilesW); None off Windows."""
    if sys.platform != "win32":
        return None
    pages = []
    kind = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(_PageFile), ctypes.c_wchar_p)
    each = kind(lambda _context, found, _name: pages.append(found.contents.used) or 1)
    if not ctypes.WinDLL("psapi").EnumPageFilesW(each, None):
        return None
    return sum(pages) * PAGE


def counters(letter: str) -> Counters:
    paths = {"gpu_memory": r"\GPU Adapter Memory(*)\Dedicated Usage"}
    if letter:
        paths.update({"read": rf"\LogicalDisk({letter})\Disk Read Bytes/sec",
                      "write": rf"\LogicalDisk({letter})\Disk Write Bytes/sec",
                      "idle": rf"\LogicalDisk({letter})\% Idle Time"})
    return Counters(paths)


class Reader:
    """One run's readings, opened for it and closed after it. Tests pass their own sources."""

    def __init__(self, tool: DriverTool, letter: str, opened: Callable[[str], Counters] = counters,
                 cpu: Callable[[], int | None] | None = None, ram: Callable[[], tuple[int, int] | None] = memory,
                 swap: Callable[[], int | None] = page_files, nvme: Callable[[], list[int]] = nvme_temperatures) -> None:
        self.tool, self.counters = tool, opened(letter)
        self.cpu = cpu or CpuLoad().read                    # counts from now, not from the run before
        self.ram, self.swap, self.nvme = ram, swap, nvme
        self.asked: float | None = None                     # when the driver's tool gave the GPU's
        self.warm: tuple[float, float | None, float | None] | None = None      # the CPU's and the drive's, and when

    def read(self, time: float) -> Sample:
        due = self.asked is None or time - self.asked >= GPU_EVERY
        self.asked = time if due else self.asked
        load, mhz, temp, watts, chip = gpu(self.tool.lines("dpm") if due else [])
        values = self.counters.values()
        ram, swap = self.ram(), self.swap()
        cpu_temp, ssd_temp = self._temps(time)
        idle = _sum(values, "idle")
        return (time, load, mhz, temp, _gb(_sum(values, "gpu_memory")), self.cpu(), cpu_temp, watts, chip,
                _gb(ram and ram[0]), _gb(swap), _mb(_sum(values, "read")), _mb(_sum(values, "write")),
                None if idle is None else min(100.0, max(0.0, 100 - idle)), ssd_temp)

    def _temps(self, time: float) -> tuple[float | None, float | None]:
        """The CPU's own sensor from the driver's fan line, and the warmest NVMe drive: each a question of its own, so not
        every second."""
        if self.warm is None or time - self.warm[0] >= TEMP_EVERY:
            cpu = next((match for line in self.tool.lines("telemetry", "1", "1")
                        if line.startswith("fan ") and (match := _CPU_TEMP.search(line))), None)
            self.warm = time, float(cpu[1]) if cpu else None, max(self.nvme(), default=None)
        return self.warm[1:]

    def close(self) -> None:
        self.counters.close()


def _sum(values: dict[str, dict[str, float]], key: str) -> float | None:
    return sum(values[key].values()) if values.get(key) else None


def _gb(size: float | None) -> float | None:
    return None if size is None else size / GB


def _mb(size: float | None) -> float | None:
    return None if size is None else size / 1e6


def during(samples: list[Sample], end: float, seconds: float) -> list[Sample]:
    """The readings of the benchmark itself, its last *seconds* up to *end*, without the loading before it; all of them
    when none is in it."""
    return [sample for sample in samples if end - seconds <= sample[0] <= end] or samples


def means(samples: list[Sample]) -> dict[str, str]:
    """The means over the run, as text; a dash for what the board does not give."""
    found = {}
    for column, (name, unit) in enumerate(COLUMNS.items(), 1):
        values = [row[column] for row in samples if row[column] is not None]
        mean = sum(values) / len(values) if values else 0
        digits = 1 if unit == "GB" or mean < 10 and name.startswith("SSD") else 0
        found[name] = f"{mean:.{digits}f} {unit}" if values else board.NONE
    return found


def beside(frametimes: Path) -> Path:
    """The readings' file of a run, beside its frame times."""
    return frametimes.with_name(frametimes.stem.replace(FRAMETIMES, READINGS) + ".csv")


def read(path: Path) -> list[Sample]:
    """The readings write() left, or [] without them. A column the file does not have gives no value."""
    try:
        with path.open(newline="", encoding="utf-8", errors="replace") as fh:
            rows = list(csv.reader(fh))
    except (OSError, csv.Error):
        return []
    names = [name.partition(" (")[0] for name in rows[0]] if rows else []
    places = [names.index(name) if name in names else None for name in ("Time", *COLUMNS)]
    samples = []
    for row in rows[1:]:
        values = [_float(row[at]) if at is not None and at < len(row) else None for at in places]
        if values[0] is not None:
            samples.append(tuple(values))
    return samples


def _float(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def write(path: Path, samples: list[Sample]) -> None:
    """Every reading of a run, its loading too, beside its frame times."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        rows = csv.writer(fh)
        rows.writerow(["Time (s)", *(f"{name} ({unit})" for name, unit in COLUMNS.items())])
        rows.writerows([f"{row[0]:.1f}", *("" if value is None else round(value, 2) for value in row[1:])]
                       for row in samples)
