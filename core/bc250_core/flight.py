# SPDX-License-Identifier: GPL-3.0-or-later
"""Nexus Flight Recorder stops for a game and starts again after it. It runs as the user, so nothing asks for a
permission. A recorder that Windows started before anyone signed in runs in another session and is left alone."""

from __future__ import annotations

import ctypes
import json
import subprocess
import time
from pathlib import Path

from . import processes
from .platform import app_data

NAME = "Nexus Flight Recorder"
KEY = "nexus-flight-recorder"           # its data folder, and the name of its mutex
MUTEX, STOP = f"Local\\{KEY}", f"Local\\{KEY}-stop"
SYNCHRONIZE, EVENT_MODIFY_STATE = 0x00100000, 0x0002
WAIT = 5.0                              # s it gets to end: it looks once a second


def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only
    kernel.OpenMutexW.restype = kernel.OpenEventW.restype = ctypes.c_void_p
    kernel.OpenMutexW.argtypes = kernel.OpenEventW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
    kernel.SetEvent.argtypes = kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    return kernel


def runs() -> bool:
    try:
        kernel = _kernel()
    except AttributeError:
        return False
    handle = kernel.OpenMutexW(SYNCHRONIZE, 0, MUTEX)
    if handle:
        kernel.CloseHandle(handle)
    return bool(handle)


def command(folder: Path | None = None) -> str:
    """What the running recorder was started with; "" when that is not known."""
    try:
        pid = int(json.loads(((folder or app_data(KEY)) / "recorder.json").read_text(encoding="utf-8"))["pid"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    found = processes.command_line(pid)
    return found if "recorder.py" in found else ""          # the number can be another program's by now


def stop() -> str:
    """Stops the recorder and returns what starts it again; "" when it was left alone."""
    if not runs() or not (again := command()):
        return ""
    kernel = _kernel()
    handle = kernel.OpenEventW(EVENT_MODIFY_STATE, 0, STOP)
    if not handle:
        return ""
    kernel.SetEvent(handle)
    kernel.CloseHandle(handle)
    until = time.monotonic() + WAIT
    while runs() and time.monotonic() < until:
        time.sleep(0.2)
    return again


def start(again: str) -> None:
    subprocess.Popen(again, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True, creationflags=processes.DETACHED | processes.NEW_GROUP)
