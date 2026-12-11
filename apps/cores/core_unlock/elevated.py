# SPDX-License-Identifier: GPL-3.0-or-later
"""A program started as administrator through Windows' prompt (ShellExecuteExW with "runas"), one prompt per run
(owner, 08-12-2026). The elevated program gives its output to no one, so the elevated copy of this app writes the
engine's output to a file (engine.py). A copy of Win Persistent ACPI's module, which is Win Board Test's."""

from __future__ import annotations

import ctypes
import subprocess
from ctypes import wintypes as w

SEE_MASK_NOCLOSEPROCESS = 0x00000040
SEE_MASK_NOASYNC = 0x00000100
ERROR_CANCELLED = 1223              # the prompt was declined
STILL_ACTIVE = 259
SW_HIDE = 0
PROCESS_TERMINATE = 0x0001


class Declined(Exception):
    """Windows' prompt was declined."""


class _ShellExecuteInfo(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("fMask", w.ULONG), ("hwnd", w.HWND), ("lpVerb", w.LPCWSTR),
                ("lpFile", w.LPCWSTR), ("lpParameters", w.LPCWSTR), ("lpDirectory", w.LPCWSTR), ("nShow", ctypes.c_int),
                ("hInstApp", w.HINSTANCE), ("lpIDList", ctypes.c_void_p), ("lpClass", w.LPCWSTR),
                ("hkeyClass", w.HKEY), ("dwHotKey", w.DWORD), ("hIcon", w.HANDLE), ("hProcess", w.HANDLE)]


def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    return kernel


class ElevatedProcess:
    """*argv* as administrator, with no window. The constructor waits for Windows' prompt: Declined when it was
    declined, OSError when Windows did not start the program."""

    def __init__(self, argv: list[str]) -> None:
        shell = ctypes.WinDLL("shell32", use_last_error=True)
        shell.ShellExecuteExW.argtypes = [ctypes.POINTER(_ShellExecuteInfo)]
        info = _ShellExecuteInfo(cbSize=ctypes.sizeof(_ShellExecuteInfo),
                                 fMask=SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC, lpVerb="runas", lpFile=argv[0],
                                 lpParameters=subprocess.list2cmdline(argv[1:]), nShow=SW_HIDE)
        if not shell.ShellExecuteExW(ctypes.byref(info)):
            error = ctypes.get_last_error()
            if error == ERROR_CANCELLED:
                raise Declined()
            raise ctypes.WinError(error)
        self._handle = info.hProcess
        self._kernel = _kernel()
        self.returncode: int | None = None

    def poll(self) -> int | None:
        """The exit code once the program ended, else None."""
        if self.returncode is None and self._handle:
            code = w.DWORD()
            if self._kernel.GetExitCodeProcess(self._handle, ctypes.byref(code)) and code.value != STILL_ACTIVE:
                self.returncode = code.value
                self._kernel.CloseHandle(self._handle)
                self._handle = None
        return self.returncode

    def kill(self) -> None:
        """The last resort. Windows may refuse it for an elevated program."""
        if self._handle:
            self._kernel.TerminateProcess(self._handle, 1)


class PlainProcess:
    """*argv* with this app's rights and no window: for the tests."""

    def __init__(self, argv: list[str]) -> None:
        self._process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    @property
    def returncode(self) -> int | None:
        return self._process.returncode

    def poll(self) -> int | None:
        return self._process.poll()

    def kill(self) -> None:
        self._process.kill()
