# SPDX-License-Identifier: GPL-3.0-or-later
"""The driver's logs, a file for each program, during the warm-up runs of the driver test only (owner, 29-12-2026): writing
them takes time, so the runs that count have none.

The switch is core's driver_logs.py and needs an administrator. Windows asks once, at the start of a test. One copy of the
app then waits as administrator for the word "on" or "off" in a file, and knows no other. It ends, with the logs off, when
the file is gone or the app is. The logs also end by themselves, MINUTES after each "on"."""

from __future__ import annotations

import os
import time
from pathlib import Path

from bc250_core import applog, driver_logs, elevated

from . import ROOT

FLAG = "driver-logs.txt"                # in the folder of the driver results
ON, OFF = "on", "off"
MINUTES = "10"                          # one of driver_logs.CHOICES: longer than the longest warm-up
SYNCHRONIZE, WAIT_TIMEOUT = 0x00100000, 0x102
LOOK = 500                              # ms between two looks at the file
TAKES = 10.0                            # s for the other copy to do it


def hold(app: int, flag: Path, apply=driver_logs.apply, alive=None) -> int:
    """What the copy as administrator does while the program with the id *app* runs. Returns the exit code."""
    alive = alive or _alive(app)
    now, code = OFF, driver_logs.DONE
    try:
        while alive():
            try:
                asked = flag.read_text(encoding="utf-8")[:8].strip()
            except OSError:
                break
            if asked != now and asked in (ON, OFF):
                now, code = asked, apply(MINUTES if asked == ON else "0")
                if code != driver_logs.DONE:
                    break
    finally:
        if now == ON:
            apply("0")
    return code


def _alive(app: int):
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype, kernel.WaitForSingleObject.argtypes = wintypes.HANDLE, [wintypes.HANDLE, wintypes.DWORD]
    handle = kernel.OpenProcess(SYNCHRONIZE, False, app)
    return lambda: bool(handle) and kernel.WaitForSingleObject(handle, LOOK) == WAIT_TIMEOUT


class WarmUpLogs:
    """The app's side. Without an administrator the test goes on without these logs."""

    def __init__(self, folder: Path, launch=elevated.ElevatedProcess, left=driver_logs.minutes_left, sleep=time.sleep) -> None:
        self.flag, self.launch, self.left, self.sleep = folder / FLAG, launch, left, sleep
        self.ready = False

    def begin(self) -> bool:
        """Windows' question comes here."""
        try:
            self.flag.write_text(OFF, encoding="utf-8")
            self.launch(elevated.command("game_benchmark", ROOT, "--driver-logs", str(os.getpid()), str(self.flag)))
            self.ready = True
        except (elevated.Declined, OSError):
            self.end()
            applog.result("The driver test goes on without the driver's logs for each program. It has no administrator rights.")
        return self.ready

    def turn(self, on: bool) -> bool:
        """On before a warm-up, off after it. False when that did not work. The time runs on for as long as it takes."""
        if not self.ready:
            return False
        try:
            self.flag.write_text(ON if on else OFF, encoding="utf-8")
        except OSError:
            return False
        for _ in range(int(TAKES / 0.25)):
            if bool(self.left()) == on:
                return True
            self.sleep(0.25)
        applog.result(f"The driver's logs did not turn {'on' if on else 'off'}.")
        self.end()
        return False

    def end(self) -> None:
        self.ready = False
        self.flag.unlink(missing_ok=True)
