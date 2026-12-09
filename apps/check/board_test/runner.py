# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs board-test.ps1 and turns its output into per-test events.

The engine runs as administrator, with one Windows prompt per run (owner, 07-12-2026). An elevated program gives its
output to no one, so the engine writes its report line by line and the runner follows the file. Stop makes the
engine's stop file: the run ends before the next test."""

from __future__ import annotations

import codecs
import os
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from bc250_core.platform import app_data

from . import APP_ID
from .elevated import Declined, ElevatedProcess, PlainProcess

# Severity order; a test ends up with the worst level it logged.
SUCCESS, INFO, WARNING, ERROR = "success", "info", "warning", "error"
RUNNING, IDLE = "running", "idle"
_RANK = {INFO: 0, SUCCESS: 1, WARNING: 2, ERROR: 3}

_TS_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - ")
_HEADER = re.compile(r"^\[TEST (\d{2})\]")
_TAG = re.compile(r"^(SUCCESS|INFO|WARNING|ERROR|FAILURE|HINT|NOTE):\s*")
_TAG_LEVEL = {"SUCCESS": SUCCESS, "INFO": INFO, "WARNING": WARNING,
              "ERROR": ERROR, "FAILURE": ERROR, "HINT": "hint", "NOTE": "note"}

POLL_MS = 200                       # how often the report and the engine are read during a run


def line_level(raw: str) -> str:
    """The color level of a stored log line, as in the live terminal: "header", a result level, "hint",
    "note" or ""."""
    body = _TS_PREFIX.sub("", raw)
    if _HEADER.match(body):
        return "header"
    m = _TAG.match(body)
    return _TAG_LEVEL[m.group(1)] if m else ""


def reports_dir() -> Path:
    """The engine's reports, one per run: %LOCALAPPDATA%\\bc250-windows-suite\\win-check\\reports."""
    path = app_data(APP_ID) / "reports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def powershell() -> str:
    """Windows PowerShell, which every Windows has, from the system folder: not a powershell.exe found on PATH."""
    return str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0"
               / "powershell.exe")


@dataclass
class RunRequest:
    scope: str                      # "all", a category key or "test-NN"; used for the report's name
    test_ids: list[str] | None      # None = every test the engine knows
    stress: int = 0                 # test 41: seconds of load, 0 = skipped
    interval: int = 2               # test 41: seconds between samples
    bench: int = 0                  # test 42: seconds per CPU phase, 0 = skipped
    save_baseline: bool = False     # test 42: this run is the 100 mark
    disk: bool = False              # test 43: read speed
    disk_write: int = 0             # test 43: GiB to write, 0 = none
    speedtest: bool = False         # test 44
    copy_desktop: bool = False      # the engine's copy of the report and its files on the Desktop


def engine_argv(script: str, report: Path, stop: Path, req: RunRequest) -> list[str]:
    """The engine's command line for *req*, writing to *report* and stopping once *stop* exists."""
    argv = [powershell(), "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-WindowStyle", "Hidden", "-File", script, "-LogFile", str(report), "-StopFile", str(stop),
            "-Gui"]
    if not req.copy_desktop:
        argv.append("-NoDesktop")
    if req.test_ids:
        argv += ["-Only", ",".join(req.test_ids)]
    if req.stress:
        argv += ["-Stress", str(req.stress), "-Interval", str(req.interval)]
    if req.bench:
        argv += ["-Bench", str(req.bench)] + (["-SaveBaseline"] if req.save_baseline else [])
    if req.disk:
        argv.append("-DiskBench")
    if req.disk_write:
        argv += ["-DiskWrite", str(req.disk_write)]
    if req.speedtest:
        argv.append("-SpeedTest")
    return argv


class TestRunner(QObject):
    run_started = pyqtSignal(object)            # RunRequest
    line = pyqtSignal(str, str, object)         # text, level ("" for plain output), test id or None
    hint = pyqtSignal(str, str, str)            # test id, text, severity ("note" or the test's status so far)
    test_started = pyqtSignal(str)
    test_finished = pyqtSignal(str, str)        # test id, final status
    run_finished = pyqtSignal(int, bool)        # exit code, canceled
    auth_failed = pyqtSignal(str)               # Windows' prompt was declined
    _launched = pyqtSignal(object, str)         # the process or None, an error; from the launching thread

    def __init__(self, script: str, elevate: bool = True, parent: QObject | None = None,
                 launch: Callable[[list[str]], object] | None = None, reports: Path | None = None):
        super().__init__(parent)
        self.script = os.path.realpath(script) if script else ""    # the file that is checked is the file that runs
        self.elevate = elevate
        self._own_launch = launch is None
        self._launch = launch or (ElevatedProcess if elevate else PlainProcess)
        self._reports = reports
        self._proc = None
        self._starting = False
        self._buf = ""
        self._decoder = codecs.getincrementaldecoder("utf-8-sig")(errors="replace")
        self._offset = 0
        self._current: str | None = None
        self._status: dict[str, str] = {}
        self._skipped: set[str] = set()
        self._saw_test = False
        self._cancelled = False
        self._pending_hint: tuple[str, str, list[str]] | None = None   # test id, severity, lines
        self.request: RunRequest | None = None
        self.report: Path | None = None
        self._stop: Path | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self._poll)
        self._launched.connect(self._on_launched)

    # ----------------------------------------------------------------- state
    @property
    def busy(self) -> bool:
        return self._starting or self._proc is not None

    def set_elevate(self, on: bool) -> None:
        """Settings' administrator's rights: the next run starts elevated, or as the user."""
        self.elevate = on
        if self._own_launch:
            self._launch = ElevatedProcess if on else PlainProcess

    # --------------------------------------------------------------- control
    def start(self, req: RunRequest) -> None:
        if self.busy:
            raise RuntimeError("A run is already in progress")
        self.request = req
        self._buf, self._current, self._status = "", None, {}
        self._skipped = set()
        self._decoder.reset()
        self._offset = 0
        self._saw_test = self._cancelled = False
        self._pending_hint = None
        folder = self._reports or reports_dir()
        folder.mkdir(parents=True, exist_ok=True)
        self.report = folder / f"{datetime.now():%Y%m%d-%H%M%S}_{req.scope}.log"
        self._stop = self.report.with_suffix(".stop")
        self._stop.unlink(missing_ok=True)
        argv = engine_argv(self.script, self.report, self._stop, req)
        self._starting = True
        self.run_started.emit(req)
        # The prompt keeps ShellExecuteExW waiting: a thread waits for it, so the window keeps drawing.
        threading.Thread(target=self._launch_in_thread, args=(argv,), name="engine", daemon=True).start()

    def _launch_in_thread(self, argv: list[str]) -> None:
        try:
            self._launched.emit(self._launch(argv), "")
        except Declined:
            self._launched.emit(None, "declined")
        except OSError as error:
            self._launched.emit(None, f"Windows did not start the test engine: {error.strerror or error}.")

    def _on_launched(self, proc, error: str) -> None:
        self._starting = False
        if proc is None:
            if error == "declined":
                self.auth_failed.emit("Windows' prompt was declined. No test ran.")
            else:
                self.line.emit(error, ERROR, None)
            self.run_finished.emit(-1, False)
            return
        self._proc = proc
        if self._cancelled and self._stop is not None:      # Stop came while the prompt was open
            self._stop.touch()
        self._timer.start()

    def cancel(self) -> None:
        """Ask the engine to stop: it ends the run before the next test."""
        if self.busy:
            self._cancelled = True
            if self._proc is not None and self._stop is not None:
                try:
                    self._stop.touch()
                except OSError:
                    pass

    def kill(self) -> None:
        """Last resort when the engine does not stop after cancel()."""
        if self._proc is not None:
            self._cancelled = True
            try:
                self._proc.kill()
            except OSError:
                pass

    def shutdown(self, timeout_ms: int = 15000) -> None:
        """Stop a run synchronously, for when the app is quitting and the event loop is ending."""
        if self._proc is None:
            return
        self.cancel()
        waited = 0
        while self._proc.poll() is None and waited < timeout_ms:
            threading.Event().wait(0.1)
            waited += 100
        if self._proc.poll() is None:
            self.kill()
        self._poll()

    # --------------------------------------------------------------- reading
    def _read_report(self) -> None:
        if self.report is None:
            return
        try:
            with self.report.open("rb") as fh:
                fh.seek(self._offset)
                data = fh.read()
        except OSError:                 # not made yet, or the engine is writing it
            return
        self._offset += len(data)
        self._buf += self._decoder.decode(data)
        *lines, self._buf = self._buf.split("\n")
        for raw in lines:
            self._handle_line(raw.rstrip("\r"))

    def _poll(self) -> None:
        if self._proc is None:
            return
        code = self._proc.poll()
        self._read_report()
        if code is not None:
            self._on_finished(code)

    # --------------------------------------------------------------- parsing
    def _handle_line(self, raw: str) -> None:
        body = _TS_PREFIX.sub("", raw)
        if m := _HEADER.match(body):
            self._close_current()
            self._current = m.group(1)
            self._saw_test = True
            self._status[self._current] = INFO
            self.test_started.emit(self._current)
            self.line.emit(raw, "header", self._current)
            return
        if body.startswith("[SUMMARY]") or body.startswith("All tests completed"):
            self._close_current()

        level = ""
        if m := _TAG.match(body):
            level = _TAG_LEVEL[m.group(1)]
            if level == INFO and body[m.end():].startswith("Skipped.") and self._current:
                self._skipped.add(self._current)       # an opt-in test without its option: not run
        if level in ("hint", "note") and self._current:
            self._add_hint_line(level, body[m.end():])
        else:
            self._flush_hint()
            if self._current and level in _RANK and _RANK[level] > _RANK[self._status[self._current]]:
                self._status[self._current] = level
        self.line.emit(raw, level, self._current)

    def _add_hint_line(self, kind: str, text: str) -> None:
        # The engine may wrap a long hint over several HINT/NOTE lines; a line that does not end a sentence continues
        # on the next one, so those are joined into a single hint.
        severity = "note" if kind == "note" else self._status[self._current]
        pending = self._pending_hint
        if (pending and pending[0] == self._current and (pending[1] == "note") == (kind == "note")
                and not pending[2][-1].rstrip().endswith((".", "!", "?", ":"))):
            pending[2].append(text)
        else:
            self._flush_hint()
            self._pending_hint = (self._current, severity, [text])

    def _flush_hint(self) -> None:
        if self._pending_hint:
            test_id, severity, lines = self._pending_hint
            self._pending_hint = None
            self.hint.emit(test_id, " ".join(lines), severity)

    def _close_current(self) -> None:
        self._flush_hint()
        if self._current is not None:
            if self._current in self._skipped and self._status[self._current] == INFO:
                self._status[self._current] = IDLE
            self.test_finished.emit(self._current, self._status[self._current])
            self._current = None

    def _on_finished(self, code: int) -> None:
        self._timer.stop()
        if self._buf:
            self._handle_line(self._buf)
            self._buf = ""
        if self._current is not None and self._cancelled:
            # A canceled test never reached a verdict.
            self._status[self._current] = IDLE
        self._close_current()
        self._proc = None
        if self._stop is not None:
            self._stop.unlink(missing_ok=True)
        self.run_finished.emit(code, self._cancelled)


def parse_report(lines: list[str]) -> tuple[dict[str, str], dict[str, int]]:
    """Statuses and hint counts of a saved report, parsed exactly like a live run."""
    parser = TestRunner("", elevate=False)
    statuses: dict[str, str] = {}
    hints: dict[str, int] = {}
    parser.test_finished.connect(lambda tid, status: statuses.__setitem__(tid, status))
    parser.hint.connect(lambda tid, _text, _sev: hints.__setitem__(tid, hints.get(tid, 0) + 1))
    for raw in lines:
        parser._handle_line(raw.rstrip("\r"))
    parser._close_current()
    parser.deleteLater()
    return {t: s for t, s in statuses.items() if s != IDLE}, hints
