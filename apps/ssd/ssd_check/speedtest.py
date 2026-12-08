# SPDX-License-Identifier: GPL-3.0-or-later
"""The drive's read and write speed as measured in this board (owner, 05-11-2026): a test file of up to SIZE bytes
written to a folder on the drive and read back, both past Windows' file cache (FILE_FLAG_NO_BUFFERING, whole blocks
from a page-aligned buffer), then deleted. Without administrator rights SSD Check cannot read the drive itself, so the
file goes where the user may write: the app's own data folder when it is on the drive, else the first mount path of
the drive that is writable (a second drive's D:\\). Random data, so a file system that compresses cannot make it look
faster.

A slow drive stops at LIMIT_S seconds of writing; the speed is what it wrote in that time."""

from __future__ import annotations

import ctypes
import mmap
import os
import shutil
import time
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

SIZE = 1 << 30                  # 1 GiB
BLOCK = 8 << 20                 # written and read in blocks of 8 MiB
LIMIT_S = 10.0                  # the most it writes for
NAME = ".win-ssd-check-speed-test"

GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
CREATE_ALWAYS, OPEN_EXISTING = 2, 3
NO_BUFFERING, WRITE_THROUGH = 0x20000000, 0x80000000


class SpeedError(RuntimeError):
    pass


def folder_for(mounts: list[str], data: Path | None = None) -> Path | None:
    """Where the test file goes on a drive mounted at *mounts*: the app's data folder (*data*) when it is on the
    drive, else the first writable mount path; None when there is none (the drive has no mounted volume)."""
    if data is None:
        from bc250_core.platform import app_data

        from . import APP_ID
        data = app_data(APP_ID)
    data = Path(os.path.abspath(data))
    points = sorted((Path(os.path.abspath(m)) for m in mounts), key=lambda p: len(p.parts), reverse=True)
    if any(data == p or p in data.parents for p in points):
        return data
    return next((p for p in points if os.access(p, os.W_OK)), None)


class _File:
    """A file opened past the cache with kernel32, read and written in whole blocks."""

    def __init__(self, path: Path, write: bool):
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k.CreateFileW.restype = wintypes.HANDLE
        self.k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        for name in ("WriteFile", "ReadFile"):
            getattr(self.k, name).argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                                              ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self.k.FlushFileBuffers.argtypes = [wintypes.HANDLE]
        self.k.CloseHandle.argtypes = [wintypes.HANDLE]
        flags = NO_BUFFERING | (WRITE_THROUGH if write else 0)
        self.handle = self.k.CreateFileW(str(path), GENERIC_WRITE if write else GENERIC_READ, 0, None,
                                         CREATE_ALWAYS if write else OPEN_EXISTING, flags, None)
        if self.handle in (None, wintypes.HANDLE(-1).value):
            self._fail()

    def _fail(self) -> None:
        error = ctypes.get_last_error()
        raise OSError(error, ctypes.FormatError(error).strip())

    def write(self, address: int, size: int) -> int:
        done = wintypes.DWORD()
        if not self.k.WriteFile(self.handle, address, size, ctypes.byref(done), None):
            self._fail()
        return done.value

    def read(self, address: int, size: int) -> int:
        done = wintypes.DWORD()
        if not self.k.ReadFile(self.handle, address, size, ctypes.byref(done), None):
            self._fail()
        return done.value

    def flush(self) -> None:
        if not self.k.FlushFileBuffers(self.handle):
            self._fail()

    def close(self) -> None:
        self.k.CloseHandle(self.handle)


def measure(folder: Path, size: int = SIZE, block: int = BLOCK, limit: float = LIMIT_S,
            clock: Callable[[], float] = time.monotonic) -> tuple[float, float]:
    """(read, write) in MB/s. SpeedError when the folder cannot take the file."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(folder).free
    except OSError as exc:
        raise SpeedError(f"The test folder cannot be used: {exc.strerror or exc}") from exc
    if free < 2 * size:
        raise SpeedError(f"Not enough free space on the drive. The test needs {2 * size / 1e9:.1f} GB")
    path = folder / NAME
    buffer = mmap.mmap(-1, block)               # page aligned, as an unbuffered file needs
    buffer.write(os.urandom(block))
    anchor = ctypes.c_char.from_buffer(buffer)
    address = ctypes.addressof(anchor)
    try:
        file = _File(path, write=True)
        written, start = 0, clock()
        try:
            while written < size and clock() - start < limit:
                written += file.write(address, block)
            file.flush()
            write_s = clock() - start
        finally:
            file.close()
        file = _File(path, write=False)
        read, start = 0, clock()
        try:
            while read < written:
                got = file.read(address, block)
                if not got:
                    break
                read += got
            read_s = clock() - start
        finally:
            file.close()
    except OSError as exc:
        raise SpeedError(f"The test could not write or read its file: {exc.strerror or exc}") from exc
    finally:
        del anchor                              # the buffer closes only once nothing points into it
        buffer.close()
        path.unlink(missing_ok=True)
    return read / 1e6 / max(read_s, 1e-6), written / 1e6 / max(write_s, 1e-6)
