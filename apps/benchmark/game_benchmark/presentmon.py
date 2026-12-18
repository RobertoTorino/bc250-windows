# SPDX-License-Identifier: GPL-3.0-or-later
"""PresentMon during a series (owner, 18-12-2026): it records the game's frames during each run, as MangoHud does on
Bazzite, so both boards run a recorder beside the game. A log per run, and a short one at the main menu, in the app's
PresentMon folder, named <program>_<date>_<time>.csv as MangoHud names its logs.

PresentMon writes its log when its session ends and keeps the file locked until then, so a run's log is read after
the run. Its session is ended by name, which writes the log: a PresentMon without administrator rights does not see
the game end by itself (tested 18-12-2026). It traces events, so it needs an administrator or a user in Performance
Log Users, which Win Quickfix turns on. Win Quickfix's tools install PresentMon."""

from __future__ import annotations

import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from bc250_core.platform import suite_data

from . import APP_ID, SUITE

SESSION = "WinGameBenchmark"            # the name of its trace session
CREATE_NO_WINDOW = 0x08000000           # no console window over the game
STOP_WAIT = 15                          # s for PresentMon to write its log and end
MENU_SECONDS = 3                        # s of the main menu it records first
NO_RIGHTS = "Performance Log Users"     # in PresentMon's message when it may not trace


def find(tools: Path | None = None) -> Path | None:
    """PresentMon.exe, anywhere under the suite's tools folder; None when it is not there."""
    folder = tools or suite_data(SUITE) / "tools"
    found = sorted(folder.rglob("PresentMon.exe")) if folder.is_dir() else []
    return next((path for path in found if path.is_file()), None)


def folder() -> Path:
    """Beside the app's own folder, as the runs folder."""
    return suite_data(SUITE) / f"{APP_ID}-presentmon"


def log_name(program: str, at: float) -> str:
    return f"{Path(program).stem}_{time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(at))}.csv"


def command(exe: Path, program: str, log: Path, seconds: int = 0) -> list[str]:
    """PresentMon for *program*'s frames into *log*; for *seconds* only when given."""
    timed = ["--timed", str(seconds), "--terminate_after_timed"] if seconds else []
    return [str(exe), "--process_name", program, "--output_file", str(log), "--no_console_stats",
            "--session_name", SESSION, "--stop_existing_session", *timed]


def rows(log: Path) -> int:
    """The frames in a log: its lines after the header; 0 when it cannot be read."""
    try:
        with log.open("rb") as fh:
            return max(0, sum(chunk.count(b"\n") for chunk in iter(lambda: fh.read(1 << 20), b"")) - 1)
    except OSError:
        return 0


class Recorder:
    """One PresentMon at a time, started and ended by the series."""

    def __init__(self, exe: Path, logs: Path, popen: Callable[..., subprocess.Popen] = subprocess.Popen,
                 run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> None:
        self.exe, self.logs, self.popen, self.run = exe, logs, popen, run
        self.process: subprocess.Popen | None = None
        self.output = logs / "presentmon.txt"           # what PresentMon said, of the last start

    def start(self, program: str, at: float, seconds: int = 0) -> Path:
        self.stop()
        self.logs.mkdir(parents=True, exist_ok=True)
        log = self.logs / log_name(program, at)
        while log.exists():                             # two starts in one second
            at += 1
            log = self.logs / log_name(program, at)
        with self.output.open("wb") as out:
            self.process = self.popen(command(self.exe, program, log, seconds), stdout=out, stderr=subprocess.STDOUT,
                                      creationflags=CREATE_NO_WINDOW)
        return log

    def said(self) -> str:
        """Its messages; it writes UTF-16 into a file (18-12-2026)."""
        try:
            data = self.output.read_bytes()
        except OSError:
            return ""
        return data.decode("utf-16-le" if b"\0" in data else "utf-8", errors="replace").lstrip("\ufeff")

    def wait(self, seconds: float) -> bool:
        """Whether PresentMon ended within *seconds*."""
        if self.process is None:
            return True
        try:
            self.process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            return False
        return True

    def stop(self) -> None:
        """Ends its session, so it writes its log, and waits for it; by force when it does not end."""
        if self.process is None or self.process.poll() is not None:
            self.process = None
            return
        try:
            self.run([str(self.exe), "--terminate_existing_session", "--session_name", SESSION],
                     capture_output=True, timeout=STOP_WAIT, creationflags=CREATE_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            pass
        if not self.wait(STOP_WAIT):
            self.process.kill()
        self.process = None
