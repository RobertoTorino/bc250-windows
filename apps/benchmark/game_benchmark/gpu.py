# SPDX-License-Identifier: GPL-3.0-or-later
"""The GPU's power, clock and temperature during a run on Windows, as MangoHud logs them on Bazzite (owner, 18-12-2026:
both boards as equal as possible). The board's GPU driver tool answers dpm with a line of its readings, for example
"dpm  500 MHz  820 mV (SMU  500 MHz VID 116)  45.4 C busy ... power  34.1 W avg  34.2 W (gfx  7.8 W soc  1.1 W)".

Measured 18-12-2026 on Bazzite: MangoHud's gpu_power is the graphics power, 14 W where the whole chip took 41 to 46 W.
So the power here is the line's gfx part, not its whole-chip power. The clock is the one the driver set. The
temperature is the SMU's graphics temperature from the smu metrics line: the dpm line's own is the governor's
sensor (Tctl, upstream's docs/design/dpm.md), while Linux's edge sensor is the SMU's GfxTemperature (measured
18-12-2026: edge 43 °C, GfxTemperature 43.25 to 43.5 °C). A reading a second, kept per start of the game and written beside PresentMon's log."""

from __future__ import annotations

import csv
import re
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path

from bc250_core.sensors import DRIVER_CLI

from . import board, measures

INTERVAL = 1.0                          # s between two readings
TIMEOUT = 5                             # s for the tool's answer, as core's DRIVER_TIMEOUT
CREATE_NO_WINDOW = 0x08000000
LINE = re.compile(r"\bdpm\s+(\d+) MHz.*?\(gfx\s+([\d.]+) W")
SMU = re.compile(r"^smu metrics:.*?\bgfx \d+ mV (?:no clock|\d+ MHz) ([\d.]+) C")     # the SMU's GfxTemperature
NAMES = ("GPU power", "GPU clock", "GPU temp")      # measures.COLUMNS, in the order of a reading


def reading(lines: list[str]) -> tuple[float, float, float] | None:
    """(gfx watts, MHz, °C) from the tool's dpm answer; None without its dpm line or its smu metrics line."""
    dpm = next((match for line in reversed(lines) if (match := LINE.search(line))), None)
    smu = next((match for line in lines if (match := SMU.search(line))), None)
    if dpm is None or smu is None:
        return None
    mhz, watts = dpm.groups()
    return float(watts), float(mhz), float(smu.group(1))


def means(samples: list[tuple[float, float, float, float]], start: float, end: float) -> dict[str, str]:
    """The means between *start* and *end*, as measures.measure gives them; a dash without readings."""
    inside = [sample[1:] for sample in samples if start <= sample[0] <= end]
    if not inside:
        return {name: board.NONE for name in measures.COLUMNS}
    return {name: f"{sum(values) / len(values):.0f} {measures.COLUMNS[name][1]}"
            for name, values in zip(NAMES, zip(*inside))}


class Sampler:
    """The tool, asked every second on a thread of its own while a run goes on."""

    def __init__(self, cli: Path = DRIVER_CLI, run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
                 clock: Callable[[], float] = time.time, interval: float = INTERVAL) -> None:
        self.cli, self.run, self.clock, self.interval = cli, run, clock, interval
        self.samples: list[tuple[float, float, float, float]] = []     # time, watts, MHz, °C
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._log: Path | None = None
        self._first = 0

    def read(self) -> None:
        try:
            done = self.run([str(self.cli), "dpm"], capture_output=True, text=True, timeout=TIMEOUT, check=False,
                            creationflags=CREATE_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            return
        if done.returncode == 0 and (found := reading((done.stdout or "").splitlines())):
            self.samples.append((self.clock(), *found))

    def _loop(self) -> None:
        while not self._stop.is_set():
            self.read()
            self._stop.wait(self.interval)

    def start(self, log: Path | None = None) -> None:
        """Readings from now on; *log* gets them when stop() comes."""
        self.stop()
        self._log, self._first = log, len(self.samples)
        if not self.cli.is_file():
            return
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="gpu-readings", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._thread is not None:
            self._stop.set()
            self._thread.join(TIMEOUT + self.interval)
            self._thread = None
        if self._log is not None:
            self._log.parent.mkdir(parents=True, exist_ok=True)
            with self._log.open("w", newline="", encoding="utf-8") as fh:
                rows = csv.writer(fh)
                rows.writerow(["time", "gpu_power_w", "gpu_clock_mhz", "gpu_temp_c"])
                rows.writerows(self.samples[self._first:])
            self._log = None
