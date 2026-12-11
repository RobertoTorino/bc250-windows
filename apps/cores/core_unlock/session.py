# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs the test (bisect.py) inside the window, as a child process of this app with its output and input as pipes.
With BC250_GUI=1 the test prints "@@ <event> <args>" lines for the window beside its text for people. Its questions
come as "@@ ask <name>" before it reads the answer, which send() writes. The test needs no administrator, so nothing
asks for a password. stop() puts the stop file in the test's folder: the test then ends its load and records the
attempt as stopped, as Ctrl+C would."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, pyqtSignal

from . import progress


def command(args: list[str]) -> list[str]:
    """This app with --bisect: the installed program, or from a checkout Python with the package and core on its
    path. pythonw opens no console window, and its pipes still carry the output."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--bisect", *args]
    import bc250_core
    paths = [str(Path(bc250_core.__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1])]
    boot = f"import sys; sys.path[:0] = {paths!r}; from core_unlock.__main__ import main; sys.exit(main())"
    program = Path(sys.executable)
    windowless = program.with_name("pythonw.exe")
    return [str(windowless if windowless.is_file() else program), "-u", "-c", boot, "--bisect", *args]


class ScriptSession(QObject):
    line = pyqtSignal(str)          # a line for people
    notice = pyqtSignal(list)       # "@@ load 40 180 61 1500" -> ["load", "40", "180", "61", "1500"]
    finished = pyqtSignal(int)      # the exit code

    def __init__(self, parent: QObject | None = None, folder: Path | None = None):
        super().__init__(parent)
        self.folder = folder
        self.args: list[str] = []
        self._proc: QProcess | None = None
        self._buf = ""

    @property
    def busy(self) -> bool:
        return self._proc is not None

    def stop_file(self) -> Path:
        return (self.folder or progress.state_dir()) / "stop"

    def start(self, args: list[str]) -> None:
        if self.busy:
            raise RuntimeError("The test is already running.")
        self.args = list(args)
        self.stop_file().unlink(missing_ok=True)
        argv = command(self.args)
        proc = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("BC250_GUI", "1")
        env.insert("PYTHONUNBUFFERED", "1")
        env.insert("PYTHONIOENCODING", "utf-8")
        proc.setProcessEnvironment(env)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyReadStandardOutput.connect(self._read)
        proc.finished.connect(self._done)
        proc.errorOccurred.connect(self._error)
        self._proc = proc
        self._buf = ""
        proc.start(argv[0], argv[1:])
        if not proc.waitForStarted(10_000):
            self._proc = None
            raise OSError(proc.errorString())

    def send(self, text: str) -> None:
        """Writes an answer and Enter to the test's input."""
        if self._proc is not None:
            self._proc.write((text + "\n").encode())

    def stop(self) -> None:
        """Stops the test as Ctrl+C does: it records the attempt as stopped (ABORTED)."""
        if self._proc is not None:
            path = self.stop_file()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("stop\n")

    def close(self) -> None:
        """The window closes: the test stops, and its load with it."""
        if self._proc is not None:
            self.stop()
            if not self._proc.waitForFinished(15_000):
                self._proc.kill()

    def _read(self) -> None:
        if self._proc is None:
            return
        self._feed(bytes(self._proc.readAllStandardOutput()).decode("utf-8", errors="replace"))

    def _feed(self, text: str) -> None:
        """Splits the output first and emits after, so a slot that answers right away finds the buffer in order."""
        self._buf += text.replace("\r\n", "\n")
        *whole, self._buf = self._buf.split("\n")
        for raw in whole:
            line = raw.rstrip()
            if line.startswith("@@ "):
                self.notice.emit(line[3:].split())
            elif line:
                self.line.emit(line)

    def _done(self, code: int, _status) -> None:
        self._read()
        rest = self._buf.strip()
        self._buf = ""
        if rest:
            self._feed(rest + "\n")
        self._proc = None
        self.stop_file().unlink(missing_ok=True)
        self.finished.emit(code)

    def _error(self, error) -> None:
        if error == QProcess.ProcessError.FailedToStart and self._proc is not None:
            self._proc = None
            self.finished.emit(1)
