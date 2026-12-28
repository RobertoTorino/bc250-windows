# SPDX-License-Identifier: GPL-3.0-or-later
"""The sbl's start log: the last 16 starts, which the sbl (bc250acpi.efi) keeps in the board's own memory in the UEFI
variable Bc250StartLog. It survives a crash and a power loss. A start that went wrong shows the last step it reached.
EFI Bootloader's board/install.ps1 reads the same bytes; this only reads them, once at each start of the service."""

from __future__ import annotations

import ctypes
import re
import struct
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from bc250_core.platform import NO_WINDOW

from . import events
from .records import ERROR, INFO, Record

VARIABLE, VENDOR = "Bc250StartLog", "{bc250acf-1f1e-4c0d-9a51-0b0c250acf01}"
SIZE, KEPT, ROW = 392, 16, 24
STEPS = {1: "began and went no further", 2: "stopped after the cores", 3: "restarted the board itself", 4: "started Windows"}
CORES = ("already on", "switched on", "need a restart", "left off by the guard", "refused", "could not be read",
         "did not answer in time", "gave an error", "not set")
OTHER = {0xF0: "off", 0xF1: "not this board"}
LATE = 120                              # s from Windows' end to the next start: a restart takes about 15


@dataclass(frozen=True)
class Start:
    number: int
    time: datetime                      # the BIOS clock's, which can be in another time zone
    step: int
    cores: str


def parse(data: bytes) -> list[Start]:
    """The starts in the variable, the oldest first; none when it is something else."""
    if len(data) != SIZE or data[:4] != b"B25L" or data[4] != 1:
        return []
    found, count, following = [], data[5], data[6]
    for place in range(count):
        at = 8 + ROW * ((following + KEPT - count + place) % KEPT)
        verdict = data[at + 5]
        try:
            time = datetime(struct.unpack_from("<H", data, at + 14)[0], *data[at + 16:at + 21])
        except ValueError:
            continue
        found.append(Start(struct.unpack_from("<I", data, at)[0], time, data[at + 4],
                           OTHER.get(verdict) or (CORES[verdict] if verdict < len(CORES) else f"0x{verdict:02X}")))
    return found


def lines(starts: list[Start], booted: float, closed: float, last: int) -> list[Record]:
    """A line for each start after number *last*, in Windows' time. *booted* is when this Windows started, which the newest
    start in the log belongs to. *closed*: when Windows closed for a restart, 0 when it did not."""
    if not starts:
        return []
    # The BIOS clock can run in another time zone: the newest start tells how many quarters of an hour it is off
    off = 900 * round((starts[-1].time.timestamp() - booted) / 900)
    if abs(starts[-1].time.timestamp() - off - booted) > 120:
        off = 0
    found = []
    for start in starts:
        if start.number <= last:
            continue
        time = start.time.timestamp() - off
        wrong = start.step not in (3, 4)
        text = f"sbl start {start.number}: {STEPS.get(start.step, f'step {start.step}')}. Cores: {start.cores}."
        found.append(Record(time, ERROR if wrong else INFO, "sbl", "sbl", text,
                            f"The start {STEPS.get(start.step, 'stopped')}" if wrong else ""))
    following = [s.time.timestamp() - off for s in starts if closed and s.time.timestamp() - off >= closed - 5]
    if following and following[0] - closed > LATE:
        minutes = round((following[0] - closed) / 60)
        found.append(Record(closed, ERROR, "sbl", "sbl",
                            f"Windows closed for a restart, and the next start came {minutes} minutes later.",
                            "The restart hung before the sbl, or waited in the BIOS"))
    return found


def read() -> bytes:
    """The variable's bytes; none without the right for it, which the service has."""
    if sys.platform != "win32":
        return b""
    from ctypes import wintypes as w
    advapi, kernel = ctypes.WinDLL("advapi32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)

    class Privilege(ctypes.Structure):          # TOKEN_PRIVILEGES with one of them
        _pack_, _layout_ = 4, "ms"
        _fields_ = [("count", w.DWORD), ("luid", ctypes.c_int64), ("attributes", w.DWORD)]
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.GetFirmwareEnvironmentVariableW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p, w.DWORD]
    advapi.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    advapi.LookupPrivilegeValueW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p]
    advapi.AdjustTokenPrivileges.argtypes = [w.HANDLE, w.BOOL, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    token, luid = w.HANDLE(), ctypes.c_int64()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 0x28, ctypes.byref(token)):      # adjust and query
        return b""
    try:
        if not advapi.LookupPrivilegeValueW(None, "SeSystemEnvironmentPrivilege", ctypes.byref(luid)):
            return b""
        wanted = Privilege(1, luid.value, 2)                                                    # enabled
        advapi.AdjustTokenPrivileges(token, False, ctypes.byref(wanted), 0, None, None)
        buffer = ctypes.create_string_buffer(1024)
        length = kernel.GetFirmwareEnvironmentVariableW(VARIABLE, VENDOR, buffer, len(buffer))
        return buffer.raw[:length]
    finally:
        kernel.CloseHandle(token)


def closed_for_restart(run=subprocess.run) -> float:
    """When Windows last closed, if that was for a restart, else 0: event 109 of Kernel-Power, whose first value is the
    kind of ending, 5 for a restart (as EFI Bootloader reads it)."""
    what = "*[System[Provider[@Name='Microsoft-Windows-Kernel-Power'] and EventID=109]]"
    try:
        done = run(["wevtutil.exe", "qe", "System", f"/q:{what}", "/c:1", "/rd:true", "/f:xml"], capture_output=True, text=True,
                   errors="replace", timeout=20, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return 0.0
    read = events.parse((done.stdout or "").strip())
    kind = re.search(r"<Data[^>]*>(\d+)</Data>", done.stdout or "")
    return read[0].time if read and kind and kind[1] == "5" else 0.0


class StartLog:
    """The source: asked once at each start of the service."""

    def __init__(self, memory: dict, booted: Callable[[], float], read: Callable[[], bytes] = read,
                 closed: Callable[[], float] = closed_for_restart) -> None:
        self.memory, self.booted, self.read, self.closed = memory, booted, read, closed

    def poll(self, _now: float) -> list[Record]:
        starts = parse(self.read())
        if not starts:
            return []
        closed = self.closed()
        found = lines(starts, self.booted(), 0.0 if closed == self.memory.get("closed") else closed,
                      self.memory.get("sbl start", 0))
        self.memory.update({"sbl start": starts[-1].number, "closed": closed})
        return found
