# SPDX-License-Identifier: GPL-3.0-or-later
"""The recorder itself, as the window's Start, the Startup folder's shortcut and the task before sign-in run it: a
background process of the user's own, without a window (pythonw), that writes one line per second with what Windows
reports (sources.py). One file per day in %LOCALAPPDATA%\\bc250-windows-suite\\nexus-flight-recorder, the newest 7
kept. A line reaches the disk within 2 seconds, so a freeze keeps the last moments.

It runs as a script, so it needs no Qt and no PYTHONPATH: core's applog and platform come from the checkout beside
it. One recorder at a time: it holds a named mutex while it runs, which is how the window sees it, and it stops when
the window sets its named stop event. Neither needs an administrator. The task's recorder runs in another Windows
session (it starts before anyone signs in), where those names are not the window's: there the window sees it by
recorder.json and its day file, written every second, and stops it with the file recorder.stop, which it looks for
every second."""

from __future__ import annotations

import argparse
import ctypes
import datetime
import hashlib
import json
import os
import sys
from collections.abc import Callable
from dataclasses import fields
from pathlib import Path

if not __package__:                             # started as a script: core from the checkout, sources.py beside it
    sys.path.insert(1, str(Path(__file__).resolve().parents[3] / "core"))
    import sources                              # noqa: I001 (the path first)
else:
    from . import sources

from bc250_core import applog
from bc250_core.platform import app_data

APP_ID = "nexus-flight-recorder"
SCRIPT = Path(__file__).resolve()
KEEP_DAYS = 7
SYNC_S = 2
MUTEX = "Local\\nexus-flight-recorder"         # the user's own session
STOP = "Local\\nexus-flight-recorder-stop"
STATE = "recorder.json"                         # when the recorder started and its code, beside the files
LOG = "recorder.log"                            # its own log: the window writes the app's
STOP_FILE = "recorder.stop"                     # Stop for a recorder in another session
FRESH_S = 5                                     # a day file written this recently: its recorder runs
ERROR_ALREADY_EXISTS = 183
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259
COLUMNS = ("time", "boot", *(f.name for f in fields(sources.Reading)))


def out_folder() -> Path:
    return app_data(APP_ID)


def code() -> str:
    """What the checkout's recorder.py and sources.py hold now. The recorder writes it down when it starts, so the
    window sees a recorder that still runs older ones."""
    digest = hashlib.sha256()
    for name in ("recorder.py", "sources.py"):
        digest.update(SCRIPT.with_name(name).read_bytes())
    return digest.hexdigest()


def cell(value: object) -> str:
    if value is None:
        return ""
    return f"{value:.1f}" if isinstance(value, float) else str(value)


def row(reading: sources.Reading, now: datetime.datetime, boot: str) -> list[str]:
    """One line of the file."""
    return [now.strftime("%H:%M:%S"), boot, *(cell(getattr(reading, f.name)) for f in fields(sources.Reading))]


def boot_text(now: datetime.datetime, uptime: int | None) -> str:
    """When Windows started, to the minute: the lines of one start have the same."""
    return "" if uptime is None else f"{now - datetime.timedelta(seconds=uptime):%Y-%m-%d %H:%M}"


def open_day(out: Path, day: str, keep: int = KEEP_DAYS):
    """Today's file, opened for appending with its heading when new; the files older than *keep* days go."""
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{day}.csv"
    new = not path.exists()
    handle = open(path, "a", encoding="utf-8", newline="")
    if new:
        handle.write(",".join(COLUMNS) + "\n")
    for old in sorted(out.glob("????-??-??.csv"))[:-keep]:
        old.unlink()
    return handle


def record(out: Path, read: Callable[[], sources.Reading], stop: Callable[[float], bool], boot: str,
           now: Callable[[], datetime.datetime] = datetime.datetime.now, monotonic: Callable[[], float] | None = None,
           keep: int = KEEP_DAYS) -> int:
    """A line per second until stop(seconds), which waits up to that long, says to stop. Returns the lines written."""
    import time
    monotonic = monotonic or time.monotonic
    day, handle, synced, lines = "", None, 0.0, 0
    try:
        while True:
            moment = now()
            if moment.strftime("%Y-%m-%d") != day:
                day = moment.strftime("%Y-%m-%d")
                if handle:
                    handle.close()
                handle = open_day(out, day, keep)
            handle.write(",".join(row(read(), moment, boot)) + "\n")
            handle.flush()
            lines += 1
            if monotonic() - synced >= SYNC_S:
                os.fsync(handle.fileno())
                synced = monotonic()
            following = moment.replace(microsecond=0) + datetime.timedelta(seconds=1)
            if stop(max(0.0, (following - now()).total_seconds()) + 0.002):     # the next line in the next second
                return lines
    finally:
        if handle:
            handle.close()


def alive(pid: int) -> bool:
    """Whether *pid* is a Python program that still runs: a recorder of this user, in this session or another."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p,
                                                  ctypes.POINTER(ctypes.c_uint32)]
    kernel.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid)
    if not handle:
        return False
    try:
        code, size = ctypes.c_uint32(), ctypes.c_uint32(1024)
        name = ctypes.create_unicode_buffer(size.value)
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != STILL_ACTIVE:
            return False
        if not kernel.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size)):
            return False
        return Path(name.value).name.lower() in ("pythonw.exe", "python.exe")
    finally:
        kernel.CloseHandle(handle)


def running_elsewhere(out: Path, own: int = 0, is_alive: Callable[[int], bool] = alive,
                      clock: Callable[[], float] | None = None) -> bool:
    """Whether the recorder that recorder.json names runs, when it is not *own* (this process): its process, or for
    one in another session, whose process Windows does not let this session open (checked 07-12-2026 with the task's
    recorder), a day file written within FRESH_S seconds; it writes a line every second."""
    import time
    try:
        pid = int(json.loads((out / STATE).read_text(encoding="utf-8"))["pid"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if pid == own:
        return False
    if is_alive(pid):
        return True
    try:
        newest = max(path.stat().st_mtime for path in out.glob("????-??-??.csv"))
    except (OSError, ValueError):
        return False
    return (clock or time.time)() - newest <= FRESH_S


class Signals:
    """The named mutex that says the recorder runs, and the stop event the window sets. Windows only."""

    def __init__(self, mutex: str = MUTEX, stop: str = STOP):
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateMutexW.restype = self.kernel.CreateEventW.restype = ctypes.c_void_p
        self.kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        self.kernel.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p]
        self.kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        self.mutex = self.kernel.CreateMutexW(None, 1, mutex)
        self.first = bool(self.mutex) and ctypes.get_last_error() != ERROR_ALREADY_EXISTS
        self.event = self.kernel.CreateEventW(None, 0, 0, stop) if self.first else None

    def wait(self, seconds: float) -> bool:
        """True when the window asked to stop within *seconds*."""
        return self.kernel.WaitForSingleObject(self.event, max(0, int(seconds * 1000))) == 0

    def close(self) -> None:
        for handle in (self.event, self.mutex):
            if handle:
                self.kernel.CloseHandle(handle)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="recorder.py", description="Nexus Flight Recorder's recording")
    parser.add_argument("--names", default="", help="another mutex and stop event (the tests')")
    args = parser.parse_args(argv)
    out = out_folder()
    out.mkdir(parents=True, exist_ok=True)
    log = applog.logger(APP_ID)
    applog.setup(APP_ID, out / LOG, private=True)
    signals = Signals(MUTEX + args.names, STOP + args.names)
    if not signals.first or running_elsewhere(out, os.getpid()):
        signals.close()
        return 0                                # one recorder at a time, in this session or another
    started = datetime.datetime.now()
    state = out / STATE
    stop_file = out / STOP_FILE
    stop_file.unlink(missing_ok=True)           # a Stop for an earlier recorder
    reader = None
    try:
        state.write_text(json.dumps({"since": started.isoformat(timespec="seconds"), "pid": os.getpid(),
                                     "code": code()}), encoding="utf-8")
        log.info("Recording started")
        reader = sources.Sources()
        lines = record(out, reader.read, lambda seconds: signals.wait(seconds) or stop_file.exists(),
                       boot_text(started, sources.uptime_s()))
        log.info("Recording stopped after %d lines", lines)
        return 0
    except Exception:  # noqa: BLE001 (logged: the process has no window to show it)
        log.exception("The recording stopped on an error")
        return 1
    finally:
        if reader:
            reader.close()
        state.unlink(missing_ok=True)
        stop_file.unlink(missing_ok=True)
        signals.close()


if __name__ == "__main__":
    sys.exit(main())
