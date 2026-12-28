# SPDX-License-Identifier: GPL-3.0-or-later
"""A program started as administrator through Windows' prompt (ShellExecuteExW with "runas"), one prompt per run. The
app itself keeps its user's rights: command() gives a second copy of it with other arguments, which does the one thing
that needs an administrator, and Runner starts that and says how it ended. The elevated copy gives its output to no one,
so its exit code is its answer."""

from __future__ import annotations

import ctypes
import logging
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from ctypes import wintypes as w
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from . import applog

SEE_MASK_NOCLOSEPROCESS = 0x00000040
SEE_MASK_NOASYNC = 0x00000100
ERROR_CANCELLED = 1223              # the prompt was declined
STILL_ACTIVE = 259
SW_HIDE = 0
POLL_MS = 200                       # between two looks at whether the program ended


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
    declined, OSError when Windows did not start the program. *arguments* go to it as they are, for cmd.exe, which has
    quotes of its own."""

    def __init__(self, argv: list[str], arguments: str = "") -> None:
        shell = ctypes.WinDLL("shell32", use_last_error=True)
        shell.ShellExecuteExW.argtypes = [ctypes.POINTER(_ShellExecuteInfo)]
        info = _ShellExecuteInfo(cbSize=ctypes.sizeof(_ShellExecuteInfo),
                                 fMask=SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC, lpVerb="runas", lpFile=argv[0],
                                 lpParameters=arguments or subprocess.list2cmdline(argv[1:]), nShow=SW_HIDE)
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


def command(package: str, root: Path, *arguments: str) -> list[str]:
    """The app again with *arguments*: the installed program, or from a checkout Python with the app's folder *root* and
    core on its path (an elevated process gets the user's environment, not this one's PYTHONPATH)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *arguments]
    paths = [str(Path(__file__).resolve().parents[1]), str(root)]
    boot = f"import sys; sys.path[:0] = {paths!r}; from {package}.__main__ import main; sys.exit(main())"
    program = Path(sys.executable)
    windowless = program.with_name("pythonw.exe")
    return [str(windowless if windowless.is_file() else program), "-c", boot, *arguments]


def words(argv: list[str]) -> str:
    """What a command is asked to do, for the log: its plain words. A path, a number or a name can be the user's."""
    return " ".join(a for a in argv[1:] if a != "-c" and re.fullmatch(r"-{0,2}[a-z]+(-[a-z]+)*", a))


class Runner(QObject):
    """Runs one command as administrator at a time, and the window keeps drawing. The app's log has each run and how it
    ended."""

    ended = pyqtSignal(int)                     # its exit code
    declined = pyqtSignal()                     # Windows' prompt was declined
    failed = pyqtSignal(str)                    # why Windows did not start it
    _launched = pyqtSignal(object, str)         # the process or None, an error; from the launching thread

    def __init__(self, parent: QObject | None = None, launch: Callable[[list[str]], object] = ElevatedProcess) -> None:
        super().__init__(parent)
        self._launch = launch
        self._process = None
        self._starting = False
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self._poll)
        self._launched.connect(self._on_launched)

    @property
    def busy(self) -> bool:
        return self._starting or self._process is not None

    def start(self, argv: list[str]) -> None:
        if self.busy:
            raise RuntimeError("A command is already running")
        self._starting = True
        applog.action(f"As administrator: {words(argv) or 'one step'}")
        # The prompt keeps ShellExecuteExW waiting: a thread waits for it.
        threading.Thread(target=self._launch_in_thread, args=(argv,), name="elevated", daemon=True).start()

    def _launch_in_thread(self, argv: list[str]) -> None:
        try:
            self._launched.emit(self._launch(argv), "")
        except Declined:
            self._launched.emit(None, "")
        except OSError as error:
            self._launched.emit(None, str(error.strerror or error))

    def _on_launched(self, process, error: str) -> None:
        self._starting = False
        if process is not None:
            self._process = process
            self._timer.start()
        elif error:
            applog.result(f"As administrator: Windows did not start it: {error}.", logging.ERROR)
            self.failed.emit(error)
        else:
            applog.result("As administrator: not allowed at Windows' question.", logging.WARNING)
            self.declined.emit()

    def _poll(self) -> None:
        code = self._process.poll()
        if code is not None:
            self._timer.stop()
            self._process = None
            applog.result(f"As administrator: ended with exit code {code}.", logging.WARNING if code else logging.INFO)
            self.ended.emit(code)
