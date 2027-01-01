# SPDX-License-Identifier: GPL-3.0-or-later
"""The one thing the app changes, done by the copy of it that Windows starts as administrator: the file vram.mb in \\EFI\\bc250
on the EFI partition, with the split in MB.

No program can write the split while Windows runs. EFI Bootloader's program starts before Windows. When it finds vram.mb,
it deletes the file, writes the split into the CMOS and restarts the board once. The app writes the file only when this
start went through that program and the program knows the file, or the request would wait forever. Secure Boot needs no
question of its own: a start that went through the program proves that the firmware starts it."""

from __future__ import annotations

import ctypes
import logging
import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from ctypes import wintypes as w
from pathlib import Path

from bc250_core import applog

from .board import LARGEST, SMALLEST

CANCEL = "cancel"
FILE = "vram.mb"
PROGRAMS = ("bc250acpi.efi", "bc250-sbl.efi")          # EFI Bootloader's program, and its name in the GPU driver's bundle
FOLDER = Path("EFI", "bc250")
UNIT = 16                                               # MB, the steps of the split
STATUS = ("Bc250AcpiFix", "{bc250acf-1f1e-4c0d-9a51-0b0c250acf01}")     # what the program says of this start
LETTERS = "STUVWRQ"
SECONDS = 30
# The exit codes: the elevated copy gives its output to no one
DONE, BAD_REQUEST, NO_PROGRAM, NOT_WRITTEN = 0, 3, 4, 5
WORDS = {BAD_REQUEST: "The app asked for a split the board does not have.",
         NO_PROGRAM: "This start did not go through EFI Bootloader's program, or the program is too old to change the split.",
         NOT_WRITTEN: "The EFI partition did not take the request. The app's log says why."}


def status() -> str:
    """What the program stored in the firmware's variables at this start, "" when it did not run."""
    class Privilege(ctypes.Structure):
        _pack_ = 1
        _fields_ = [("count", w.DWORD), ("luid", ctypes.c_int64), ("attributes", w.DWORD)]
    kernel, advapi = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("advapi32", use_last_error=True)
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    advapi.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    advapi.LookupPrivilegeValueW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.POINTER(ctypes.c_int64)]
    advapi.AdjustTokenPrivileges.argtypes = [w.HANDLE, w.BOOL, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    kernel.GetFirmwareEnvironmentVariableW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p, w.DWORD]
    token, luid = w.HANDLE(), ctypes.c_int64()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 0x28, ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not advapi.LookupPrivilegeValueW(None, "SeSystemEnvironmentPrivilege", ctypes.byref(luid)):
            raise ctypes.WinError(ctypes.get_last_error())
        advapi.AdjustTokenPrivileges(token, False, ctypes.byref(Privilege(1, luid.value, 2)), 0, None, None)
        data = ctypes.create_string_buffer(4096)
        size = kernel.GetFirmwareEnvironmentVariableW(*STATUS, data, len(data))
        return data.raw[:size].decode("ascii", "replace")
    finally:
        kernel.CloseHandle(token)


@contextmanager
def efi_partition() -> Iterator[Path]:
    """The EFI partition under a drive letter that is free, for as long as it is needed."""
    letter = next((one for one in LETTERS if not os.path.exists(f"{one}:\\")), None)
    if letter is None:
        raise OSError("no drive letter is free for the EFI partition")
    tool = Path(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "mountvol.exe")

    def mountvol(option: str) -> int:
        return subprocess.run([str(tool), f"{letter}:", option], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=SECONDS,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode
    if mountvol("/s"):
        raise OSError("Windows did not open the EFI partition")
    try:
        yield Path(f"{letter}:\\")
    finally:
        if mountvol("/d"):
            applog.result(f"The EFI partition kept the drive letter {letter} until the next restart.", logging.WARNING)


def valid(value: str) -> bool:
    return bool(re.fullmatch(r"\d{3,5}", value)) and SMALLEST <= int(value) <= LARGEST and not int(value) % UNIT


def ready(line: str) -> bool:
    """The program ran at this start, found a BC-250 and read the split, so it knows vram.mb."""
    split = re.search(r"\buma=(\d+)", line)
    return "bc250=1 " in line and split is not None and int(split[1]) > 0


def knows(program: Path) -> bool:
    return program.is_file() and FILE.encode("utf-16-le") in program.read_bytes()


def apply(value: str, says: Callable[[], str] = status, partition=efi_partition) -> int:
    """Asks for the split of *value* MB, or takes the request away with CANCEL. Returns the exit code."""
    if value != CANCEL and not valid(value):
        return BAD_REQUEST
    try:
        if value != CANCEL and not ready(says()):
            return NO_PROGRAM
        with partition() as root:
            folder = root / FOLDER
            wish = folder / FILE
            if value == CANCEL:
                wish.unlink(missing_ok=True)
                return DONE
            if not any(knows(folder / name) for name in PROGRAMS):
                return NO_PROGRAM
            try:
                wish.write_bytes(value.encode("ascii"))
                if wish.read_bytes() != value.encode("ascii"):
                    raise OSError("the file does not hold what was written")
            except OSError:
                wish.unlink(missing_ok=True)        # half a request is no request
                raise
    except (OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        applog.result(f"The app could not ask for the VRAM split: {getattr(error, 'strerror', None) or error}.", logging.ERROR)
        return NOT_WRITTEN
    return DONE
