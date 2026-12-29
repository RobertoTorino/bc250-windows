# SPDX-License-Identifier: GPL-3.0-or-later
"""The switch for the driver's game logs, for a benchmark or a game with a problem. The driver's libraries look at one
value of Windows' registry when a game starts: the time until which they write a log (Nagi's own switch, so either app
can turn it on). After that time nothing is logged, also when nobody turned it off.

Reading needs no administrator. Setting the value does, so the window starts a second copy of the app for it through
Windows' prompt (core's elevated.py), and that copy runs apply(). Win GPU Driver has the switch
as a button, and Win Game Benchmark turns it on for the warm-up of its driver test. No log is deleted here."""

from __future__ import annotations

import logging
import os
import stat
import sys
import time
from pathlib import Path

from bc250_core import applog

KEY, VALUE = r"SOFTWARE\amdgpu-wddm\Diagnostics", "GameLogUntil"       # HKLM, a QWORD: a FILETIME in UTC
CHOICES = (60, 30, 20, 10)              # minutes; the longest first: a benchmark series has to fit in it
OFF = 0
EPOCH, TICKS = 11_644_473_600, 10_000_000                           # a FILETIME counts 100 ns from the year 1601
DONE, BAD_REQUEST, NO_FOLDER, NO_VALUE = 0, 2, 3, 4                 # the elevated copy's exit codes
WORDS = {BAD_REQUEST: "The app was asked for a time it does not know.",
         NO_FOLDER: "The folder for the logs could not be made safe, so nothing was turned on.",
         NO_VALUE: "Windows did not take the setting."}
# Who may do what in the folder, as Nagi sets it: administrators and the system all, a game's user may add a log and
# read, and change only the logs of their own. Nothing comes from the folder above.
ACCESS = "O:BAG:BAD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;;0x1200af;;;BU)(A;OIIO;FA;;;CO)"


def folder() -> Path:
    return Path(os.environ.get("ProgramData") or r"C:\ProgramData") / "amdgpu-wddm" / "logs" / "games"


def filetime(seconds: float) -> int:
    return int((seconds + EPOCH) * TICKS)


def _read_until() -> int:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, KEY, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            value, kind = winreg.QueryValueEx(key, VALUE)
    except OSError as error:
        applog.unreadable(f"The setting {VALUE}", error)
        return 0
    return value if kind == winreg.REG_QWORD else 0


def minutes_left(until: int | None = None, now: float | None = None) -> int:
    """How many minutes, rounded up, the driver still writes logs; 0 when they are off."""
    until = _read_until() if until is None else until
    ticks = until - filetime(time.time() if now is None else now)
    return -(-ticks // (60 * TICKS)) if ticks > 0 else 0


def count(where: Path | None = None) -> int:
    """How many logs there are. Only counted, never opened."""
    try:
        with os.scandir(where or folder()) as found:
            return sum(1 for entry in found if entry.is_file(follow_symlinks=False))
    except OSError as error:
        applog.unreadable(where or folder(), error)
        return 0


# --- The elevated copy ---------------------------------------------------------------------------------------

def _is_link(path: Path) -> bool:
    """A link or junction: it could lead the logs, or our access rules, to another folder."""
    return bool(os.lstat(path).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def prepare(where: Path, access: str = ACCESS) -> None:
    """Makes the folder for the logs with its access rules, also when it is there already. OSError when that is not
    possible or a part of the path is a link."""
    import ctypes
    from ctypes import wintypes as w
    for path in (where.parent.parent, where.parent, where):
        path.mkdir(exist_ok=True)
        if _is_link(path):
            raise OSError(f"{path.name} is a link")
    advapi, kernel = ctypes.WinDLL("advapi32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
    convert = advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [w.LPCWSTR, w.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    advapi.SetKernelObjectSecurity.argtypes = [w.HANDLE, w.DWORD, ctypes.c_void_p]
    kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    kernel.CreateFileW.restype = w.HANDLE
    kernel.CloseHandle.argtypes, kernel.LocalFree.argtypes = [w.HANDLE], [ctypes.c_void_p]
    rules = ctypes.c_void_p()
    if not convert(access, 1, ctypes.byref(rules), None):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        # READ_CONTROL, WRITE_DAC and WRITE_OWNER; every share mode; OPEN_EXISTING; a folder, and never through a link
        handle = kernel.CreateFileW(str(where), 0x000E0000, 7, None, 3, 0x02200000, None)
        if handle == w.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            # the owner, the group, the access rules, and nothing from the folder above
            if not advapi.SetKernelObjectSecurity(handle, 0x80000007, rules):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            kernel.CloseHandle(handle)
    finally:
        kernel.LocalFree(rules)


def _write_until(until: int) -> None:
    """The time in the registry, or no value for 0."""
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, KEY, 0,
                            winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as key:
        if until:
            winreg.SetValueEx(key, VALUE, 0, winreg.REG_QWORD, until)
        else:
            try:
                winreg.DeleteValue(key, VALUE)
            except FileNotFoundError:
                pass


def _failed(what: str, error: OSError) -> None:
    """Nobody sees what the elevated copy prints, so the reason is in the app's log."""
    print(error, file=sys.stderr)
    applog.result(f"{what}: {error.strerror or error}.", logging.ERROR)


def apply(minutes: str, make=prepare, write=_write_until) -> int:
    """What the elevated copy does: turns the logs on for *minutes*, or off for 0. The folder comes first, so a game
    never makes it with other access rules. Returns the exit code."""
    if minutes not in {str(choice) for choice in (OFF, *CHOICES)}:
        return BAD_REQUEST
    if int(minutes):
        try:
            make(folder())
        except OSError as error:
            _failed("The folder for the driver's logs could not be made safe", error)
            return NO_FOLDER
    try:
        write(filetime(time.time() + 60 * int(minutes)) if int(minutes) else 0)
    except OSError as error:
        _failed(f"Windows did not take the setting {VALUE}", error)
        return NO_VALUE
    return DONE
