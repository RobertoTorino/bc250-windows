# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine: board/install.ps1, a copy of bc250-acpi-efi's script, with its actions cores-on, cores-off and status.

The unlock itself is bc250acpi.efi's, EFI Bootloader's program: at a start that goes through it, it sends the
unlock when \\EFI\\bc250\\cores.on exists (bc250-acpi-efi/docs/process.md, section 11). This app only creates and
deletes that file and reads what the program reported.

Every action of the script needs an administrator (mountvol for the EFI partition, the firmware's variables), so
each one runs through Windows' prompt, once per action. An elevated program gives its output to no one: the elevated
program is a copy of this app (--engine), which runs the script and writes its output to a file. The window's copy
waits for it and reads the file. EFI Bootloader's engine, with this app's actions.

The window uses them for the scan (status: the core presence mask), the unlock and Install (cores-on), the removal
of the switch after the unlock's start and Uninstall (cores-off), and Status. The core test itself needs no
administrator (bisect.py)."""

from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from bc250_core import applog
from bc250_core.platform import app_data, powershell_env

from . import APP_ID
from .elevated import Declined, ElevatedProcess

BOARD = Path(__file__).resolve().parent / "board"
SCRIPT = BOARD / "install.ps1"
ACTIONS = ("status", "cores-on", "cores-off")           # install.ps1's; the others are EFI Bootloader's
LABEL = "BC-250 ACPI fix"                                # install.ps1's boot entry of bc250acpi.efi
PROGRAM = "bc250acpi.efi"
SWITCH = "cores.on"                                     # the switch in \EFI\bc250
OUTPUT = "engine-output.txt"                            # in the app's data folder, replaced by every action
BAD_REQUEST = 2                                         # the elevated copy's exit code for a wrong command line

POLL_MS = 200


def powershell() -> str:
    """Windows PowerShell, which every Windows has, from the system folder: not a powershell.exe found on PATH."""
    return str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0"
               / "powershell.exe")


def output_path() -> Path:
    """Where the elevated copy writes the script's output: %LOCALAPPDATA%\\bc250-windows-suite\\<app id>."""
    return app_data(APP_ID) / OUTPUT


# --- The elevated copy ---------------------------------------------------------------------------------------

def script_argv(action: str) -> list[str]:
    return [powershell(), "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-File", str(SCRIPT), action]


def run_request(action: str, output: Path, run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> int:
    """The elevated copy: runs the script's *action* and writes what it prints to *output*. Its exit code is the
    script's. It takes only this app's actions and only the app's own output file."""
    if action not in ACTIONS or output.name != OUTPUT:
        return BAD_REQUEST
    try:
        with output.open("wb") as out:
            done = run(script_argv(action), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env=powershell_env())
    except OSError as error:
        applog.result(f"install.ps1 {action} did not run: {error.strerror or error}.", logging.ERROR)
        return BAD_REQUEST
    return done.returncode


def elevated_command(action: str, output: Path) -> list[str]:
    """This app with --engine: the installed program, or from a checkout Python with the package and core on its
    path (an elevated process gets the user's environment, not this one's PYTHONPATH)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--engine", action, str(output)]
    import bc250_core
    paths = [str(Path(bc250_core.__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1])]
    boot = f"import sys; sys.path[:0] = {paths!r}; from core_unlock.__main__ import main; sys.exit(main())"
    program = Path(sys.executable)
    windowless = program.with_name("pythonw.exe")
    return [str(windowless if windowless.is_file() else program), "-c", boot, "--engine", action, str(output)]


def read_output(path: Path) -> str:
    """What the script printed. Windows PowerShell writes a redirected output in the console's code page."""
    try:
        data = path.read_bytes()
    except OSError:
        return ""
    for encoding in ("utf-8-sig", "oem" if sys.platform == "win32" else "latin-1"):
        try:
            return data.decode(encoding).replace("\r\n", "\n")
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("latin-1").replace("\r\n", "\n")


class EngineRunner(QObject):
    """Runs one action of the script as administrator and gives its output when it ended."""

    finished = pyqtSignal(str, int, str)        # action, exit code, output
    declined = pyqtSignal(str)                  # action: Windows' prompt was declined
    failed = pyqtSignal(str, str)               # action, why Windows did not start it
    _launched = pyqtSignal(object, str)         # the process or None, an error; from the launching thread

    def __init__(self, parent: QObject | None = None, launch: Callable[[list[str]], object] = ElevatedProcess,
                 output: Path | None = None):
        super().__init__(parent)
        self._launch = launch
        self._output = output
        self._output_now = output or Path()
        self._proc = None
        self._starting = False
        self.action = ""
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self._poll)
        self._launched.connect(self._on_launched)

    @property
    def busy(self) -> bool:
        return self._starting or self._proc is not None

    def start(self, action: str) -> None:
        if self.busy:
            raise RuntimeError("An action is already in progress")
        if action not in ACTIONS:
            raise ValueError(action)
        self.action = action
        output = self._output or output_path()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.unlink(missing_ok=True)
        self._output_now = output
        self._starting = True
        applog.action(f"As administrator: install.ps1 {action}")
        # The prompt keeps ShellExecuteExW waiting: a thread waits for it, so the window keeps drawing.
        threading.Thread(target=self._launch_in_thread, args=(elevated_command(action, output),), name="engine",
                         daemon=True).start()

    def _launch_in_thread(self, argv: list[str]) -> None:
        try:
            self._launched.emit(self._launch(argv), "")
        except Declined:
            self._launched.emit(None, "declined")
        except OSError as error:
            self._launched.emit(None, f"Windows did not start the action: {error.strerror or error}.")

    def _on_launched(self, proc, error: str) -> None:
        self._starting = False
        if proc is None:
            if error == "declined":
                applog.result("As administrator: not allowed at Windows' question.", logging.WARNING)
                self.declined.emit(self.action)
            else:
                applog.result(f"As administrator: {error}", logging.ERROR)
                self.failed.emit(self.action, error)
            return
        self._proc = proc
        self._timer.start()

    def _poll(self) -> None:
        if self._proc is None:
            return
        code = self._proc.poll()
        if code is None:
            return
        self._timer.stop()
        self._proc = None
        text = read_output(self._output_now)
        self._output_now.unlink(missing_ok=True)
        lines = text.strip().splitlines()
        said = f" Its last line: {lines[-1].strip()}" if code and lines else ""
        applog.result(f"As administrator: install.ps1 {self.action} ended with exit code {code}.{said}",
                      logging.ERROR if code else logging.INFO)
        self.finished.emit(self.action, code, text)


# --- What the script's status says ---------------------------------------------------------------------------

# bc250acpi.efi's word for this start's unlock (the status line's cores=, bc250_cores.h), as the window says it
VERDICTS = {
    "off": ("Switch off", "The file cores.on was not there at this start, so the program sent nothing."),
    "already": ("Unlocked", "All 8 cores were up at this start. The program had nothing to do."),
    "applied": ("Restarting", "The program sent the core unlock and restarts the board once."),
    "restart": ("Restarting", "The cores were unlocked but not up yet. The program restarts the board once."),
    "guard": ("Stopped", "The start before restarted for the core unlock, and the cores were still not up. The "
                         "program sent nothing, and the board runs 6 cores."),
    "refused": ("Refused", "The core mask was neither 6 nor 8 cores. Such cores were very likely switched off for a "
                           "defect, so the program never unlocks them."),
    "readfail": ("Not read", "The program could not read the core mask."),
    "timeout": ("No answer", "The CPU did not answer the core unlock within 5 seconds."),
    "smuerr": ("Refused", "The CPU answered the core unlock with an error."),
    "notset": ("Not taken", "The CPU accepted the core unlock, but the core mask did not change."),
}


@dataclass
class Status:
    """install.ps1 status, read: the boot order, the files on the EFI partition, this start and the guard."""
    order: list[str] = field(default_factory=list)      # the boot order's lines, the first entry first
    files: dict[str, str] = field(default_factory=dict)  # \EFI\bc250: file name -> SHA-256
    entry: str = ""                                     # the boot entry this start went through
    line: str = ""                                      # bc250acpi.efi's status line of this start, "" without one
    fields: dict[str, str] = field(default_factory=dict)  # the status line's name=value pairs
    guard: bool = False                                 # the unlock's guard is stored in the firmware's variables

    @property
    def kept(self) -> bool:
        """bc250acpi.efi is the first boot entry and its file is on the EFI partition: every start goes through it."""
        return bool(self.order) and _is_entry(self.order[0], LABEL) and PROGRAM in self.files

    @property
    def switch(self) -> bool:
        """cores.on is on the EFI partition: starts through the program unlock."""
        return SWITCH in self.files

    @property
    def verdict(self) -> str:
        """bc250acpi.efi's word for this start's unlock; "" when this start did not go through it or it is older."""
        return self.fields.get("cores", "")

    @property
    def mask(self) -> str:
        """The core presence mask bc250acpi.efi read at this start, before it did anything: "0x77", "0xff". "" when
        it read none: no status line, an older program, or 0x100, its value for not read."""
        before = self.fields.get("mask", "").partition(">")[0].lower()
        return "" if not re.fullmatch(r"0x[0-9a-f]{1,2}", before) else before


def _is_entry(line: str, label: str) -> bool:
    """Whether a boot order line names the entry *label*: its parts are separated by two spaces."""
    return label in (part.strip() for part in re.split(r"\s{2,}", line.strip()))


_FILE = re.compile(r"^\s+(\S+)\s+\d+\s+([0-9a-f]{64})\s*$")


def parse_status(text: str) -> Status | None:
    """The script's status output as a Status; None when the text is not one (the script stopped before it)."""
    status = Status()
    section, seen = "", False
    for raw in text.splitlines():
        if raw.startswith("boot order:"):
            section, seen = "order", True
        elif raw.startswith("EFI partition, "):
            section = "files"
        elif raw.startswith("this start went through: "):
            section = ""
            status.entry = raw[len("this start went through: "):].strip()
        elif raw.startswith("status of this start: "):
            section = ""
            value = raw[len("status of this start: "):].strip()
            if not value.startswith("none"):
                status.line = value
                status.fields = dict(pair.split("=", 1) for pair in value.split() if "=" in pair)
        elif raw.startswith("core unlock guard: "):
            section = ""
            status.guard = raw[len("core unlock guard: "):].strip() == "SET"
        elif section == "order" and raw.startswith("  ") and raw.strip():
            status.order.append(raw.strip())
        elif section == "files" and (found := _FILE.match(raw)):
            status.files[found[1].lower()] = found[2]
        elif not raw.startswith(" "):
            section = ""
    return status if seen else None


def explain(status: Status | None) -> str:
    """What bc250acpi.efi did at this start, in one line for the window; "" without a status line of its own."""
    if status is None or not status.verdict:
        return ""
    word, text = VERDICTS.get(status.verdict, (status.verdict, ""))
    return f"bc250acpi.efi: {word}. {text}".strip()
