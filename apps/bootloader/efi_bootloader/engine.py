# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine: board/install.ps1, a copy of bc250-acpi-efi's script, with bc250acpi.efi and its checksum beside it.

Every action of the script needs an administrator (bcdedit for the boot entries, mountvol for the EFI partition, the
firmware's variables), so each one runs through Windows' prompt, once per action (owner, 08-12-2026). An elevated program gives its output to no one:
the elevated program is a copy of this app (--engine), which runs the script and writes its output to a file. The
window's copy waits for it and reads the file.

Without an administrator the app reads one thing: the names of the ACPI tables Windows loaded at this start."""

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
PROGRAM = BOARD / "bc250acpi.efi"
ACTIONS = ("status", "test", "persist", "remove")       # install.ps1's; cores-on and cores-off are Core Unlock's
LABEL = "BC-250 ACPI fix"                                # install.ps1's boot entries
TEST_LABEL = "BC-250 ACPI fix (test)"
OUTPUT = "engine-output.txt"                            # in the app's data folder, replaced by every action
TABLE_OEM = "BC250_"                                    # the OEM ID of the tables bc250acpi.efi installs
GPU_ID = "VEN_1002&DEV_13FE"                            # the BC-250's GPU, as Windows names its PCI device
BAD_REQUEST = 2                                         # the elevated copy's exit code for a wrong command line

POLL_MS = 200


def powershell() -> str:
    """Windows PowerShell, which every Windows has, from the system folder: not a powershell.exe found on PATH."""
    return str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0"
               / "powershell.exe")


def output_path() -> Path:
    """Where the elevated copy writes the script's output: %LOCALAPPDATA%\\bc250-windows-suite\\<app id>."""
    return app_data(APP_ID) / OUTPUT


def program_hash() -> str:
    """The SHA-256 of the bundled bc250acpi.efi, from its .sha256 file; "" without the file."""
    try:
        return (PROGRAM.parent / f"{PROGRAM.name}.sha256").read_text(encoding="ascii").split()[0].lower()
    except (OSError, IndexError, UnicodeDecodeError):
        return ""


# --- The elevated copy ---------------------------------------------------------------------------------------

def script_argv(action: str) -> list[str]:
    return [powershell(), "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-File", str(SCRIPT), action]


def run_request(action: str, output: Path, run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> int:
    """The elevated copy: runs the script's *action* and writes what it prints to *output*. Its exit code is the
    script's. It takes only the script's own actions and only the app's own output file."""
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
    boot = f"import sys; sys.path[:0] = {paths!r}; from efi_bootloader.__main__ import main; sys.exit(main())"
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

@dataclass(frozen=True)
class Start:
    """One start in the log bc250acpi.efi keeps: a line of install.ps1's Format-StartLog."""
    number: str
    time: str                                           # the BIOS clock's, "2026-12-11 01:20:00"
    reached: str                                        # the last step it reached: "started Windows"
    cores: str                                          # the core unlock's word: "already", "off", "applied", ...
    line: str                                           # the whole line

    @property
    def windows(self) -> bool:
        return self.reached == "started Windows"

    @property
    def stuck(self) -> bool:
        """It went no further than a step before Windows. A restart of the program's own is no such start."""
        return not self.windows and not self.reached.startswith("restarted the board itself")


@dataclass
class Status:
    """install.ps1 status, read: the boot order, the files on the EFI partition and this start."""
    order: list[str] = field(default_factory=list)      # the boot order's lines, the first entry first
    next_only: str = ""                                 # the entry of the next start only, "" when not set
    files: dict[str, str] = field(default_factory=dict)  # \EFI\bc250: file name -> SHA-256
    entry: str = ""                                     # the boot entry this start went through
    line: str = ""                                      # bc250acpi.efi's status line of this start, "" without one
    fields: dict[str, str] = field(default_factory=dict)  # the status line's name=value pairs
    starts: list[Start] = field(default_factory=list)   # the start log, the oldest first
    hung: list[str] | None = None                       # the restarts that hung before the program, None when unknown

    @property
    def kept(self) -> bool:
        """The fix is the first boot entry and its file is on the EFI partition: every start goes through it."""
        return bool(self.order) and _is_entry(self.order[0], LABEL) and "bc250acpi.efi" in self.files

    @property
    def test_set(self) -> bool:
        """The test file is on the EFI partition, with or without its entry set for the next start."""
        return "bc250acpi-test.efi" in self.files

    @property
    def installed(self) -> bool:
        """Something of the fix is on the board: an entry or the folder's files."""
        return bool(self.files) or any(_is_entry(line, LABEL) or _is_entry(line, TEST_LABEL) for line in self.order)

    @property
    def through_test(self) -> bool:
        """This start went through the test entry: what install.ps1 persist asks for."""
        return self.entry == TEST_LABEL

    @property
    def steps(self) -> str:
        """The number of frequency steps bc250acpi.efi published at this start, "" when it did not run."""
        return self.fields.get("pstates", "")

    @property
    def idle_states(self) -> str:
        """The number of idle states bc250acpi.efi published at this start: C1, and C2 when it has a port for it."""
        if not self.steps or "c2" not in self.fields:
            return ""
        try:
            return "2" if int(self.fields["c2"], 16) else "1"
        except ValueError:
            return ""

    def same_program(self, name: str) -> bool | None:
        """Whether *name* on the EFI partition is the bundled bc250acpi.efi; None when either is unknown."""
        ours, theirs = program_hash(), self.files.get(name, "")
        return ours == theirs if ours and theirs else None


def _is_entry(line: str, label: str) -> bool:
    """Whether a boot order line names the entry *label*: its parts are separated by two spaces."""
    return label in (part.strip() for part in re.split(r"\s{2,}", line.strip()))


_START = re.compile(r"^\s+#(\d+)\s+(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s+(.+?)\s+cores=(\S+)\s")
_FILE = re.compile(r"^\s+(\S+)\s+\d+\s+([0-9a-f]{64})\s*$")


def parse_status(text: str) -> Status | None:
    """The script's status output as a Status; None when the text is not one (the script stopped before it)."""
    status = Status()
    section, seen = "", False
    for raw in text.splitlines():
        if raw.startswith("boot order:"):
            section, seen = "order", True
        elif raw.startswith("next start only: "):
            section = ""
            value = raw[len("next start only: "):].strip()
            status.next_only = "" if value == "not set" else value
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
        elif raw.startswith("start log, "):
            section = "log"
        elif raw.startswith("restarts that hung before the program, "):
            section, status.hung = "hung", []
        elif raw.startswith("restarts that hung before the program: "):
            section = ""
            status.hung = [] if raw.split(": ", 1)[1].startswith("none") else None
        elif section == "log" and (found := _START.match(raw)):
            status.starts.append(Start(*found.groups(), raw.strip()))
        elif section == "hung" and raw.startswith("  "):
            status.hung.append(raw.strip())
        elif section == "order" and raw.startswith("  ") and raw.strip():
            status.order.append(raw.strip())
        elif section == "files" and (found := _FILE.match(raw)):
            status.files[found[1].lower()] = found[2]
        elif not raw.startswith(" "):
            section = ""
    return status if seen else None


# --- Without an administrator --------------------------------------------------------------------------------

def _acpi_tables() -> list[str]:
    """The SSDTs Windows loaded at this start, as the registry names them: "SSD1\\BC250_\\BC250PM_". Read only."""
    import winreg
    names: list[str] = []

    def subkeys(key) -> list[str]:
        out, index = [], 0
        while True:
            try:
                out.append(winreg.EnumKey(key, index))
            except OSError:
                return out
            index += 1

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\ACPI") as acpi:
            for table in subkeys(acpi):
                if not table.upper().startswith("SSD"):
                    continue
                with winreg.OpenKey(acpi, table) as table_key:
                    for oem in subkeys(table_key):
                        with winreg.OpenKey(table_key, oem) as oem_key:
                            names += [f"{table}\\{oem}\\{name}" for name in subkeys(oem_key)]
    except OSError:
        return names
    return names


def fix_tables(read: Callable[[], list[str]] = _acpi_tables) -> list[str]:
    """The tables of bc250acpi.efi among the SSDTs Windows loaded at this start; empty when it did not run."""
    return [name for name in read() if name.split("\\")[1:2] == [TABLE_OEM]]


def _pci_devices() -> list[str]:
    """The PCI devices Windows knows, as the registry names them: "VEN_1002&DEV_13FE&SUBSYS_...". Read only."""
    import winreg
    names, index = [], 0
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Enum\PCI") as pci:
            while True:
                try:
                    names.append(winreg.EnumKey(pci, index))
                except OSError:
                    return names
                index += 1
    except OSError:
        return names


def _bios_version() -> str:
    """The BIOS version Windows read at this start. Read only."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS") as bios:
            return str(winreg.QueryValueEx(bios, "BIOSVersion")[0])
    except OSError:
        return ""


def modded_bios(read: Callable[[], str] = _bios_version) -> str:
    """The BIOS version when its name looks modded, else "": such a BIOS may bring its own ACPI fixes. The same names
    as BC-250 Persistent ACPI's."""
    version = read().strip()
    return version if re.search("mei|dxe|mod|unlock", version, re.IGNORECASE) else ""


def has_bc250_gpu(read: Callable[[], list[str]] = _pci_devices) -> bool:
    """Whether Windows lists the BC-250's GPU (PCI 1002:13FE) among its devices."""
    return any(name.upper().startswith(GPU_ID) for name in read())
