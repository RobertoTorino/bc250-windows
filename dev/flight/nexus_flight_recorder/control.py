# SPDX-License-Identifier: GPL-3.0-or-later
"""The recorder seen from the window: whether it runs and since when, Start and Stop, Log on and Log off.
Nothing goes in the registry.

Start runs recorder.py with the checkout's pythonw (no window), as a process of the user's own that outlives the
window. Stop sets the recorder's stop event, or writes recorder.stop for one in another session; it ends at its next
second. Log on is a shortcut in the user's own Startup folder that does the same as Start, as Windows Portable
Suite's Smart Screen starts with Windows. Neither needs an administrator.

Log off is a task of Windows' Task Scheduler that starts the same recorder when Windows starts, as the user
without a password (S4U) and with the user's own rights, so a freeze before anyone signs in is recorded too. Only an
administrator can register such a task or remove it (checked 07-12-2026: refused without one, at start-up and at
sign-in alike), so turning it on or off asks Windows once, for schtasks only (owner, 07-12-2026)."""

from __future__ import annotations

import ctypes
import datetime
import json
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from bc250_core import platform

from .recorder import MUTEX, SCRIPT, STATE, STOP, STOP_FILE, code, out_folder, running_elsewhere

SYNCHRONIZE = 0x00100000
EVENT_MODIFY_STATE = 0x0002
DETACHED_PROCESS = 0x00000008
SHORTCUT = "Nexus Flight Recorder.lnk"
TASK = "\\bc250-windows-suite\\Nexus Flight Recorder"      # the task before sign-in, in the suite's own folder
TASK_FILE = "task.xml"                                    # written for schtasks, removed after
ERROR_CANCELLED = 1223                                    # No to Windows' question
SEE_MASK_NOCLOSEPROCESS = 0x00000040
INFINITE = 0xFFFFFFFF

Run = Callable[..., subprocess.CompletedProcess]
Elevate = Callable[[str, str], int]


@dataclass(frozen=True)
class State:
    running: bool = False
    since: str = ""                             # HH:MM today, DD-MM HH:MM before
    at_sign_in: bool = False
    before_sign_in: bool = False
    current: bool = True                        # the running recorder is this checkout's code


def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenMutexW.restype = kernel.OpenEventW.restype = ctypes.c_void_p
    kernel.OpenMutexW.argtypes = kernel.OpenEventW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
    kernel.SetEvent.argtypes = kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    return kernel


def running(names: str = "", out: Path | None = None) -> bool:
    """Whether a recorder holds its mutex in this session, or the one recorder.json names runs in another."""
    if not platform.WINDOWS:
        return False
    kernel = _kernel()
    handle = kernel.OpenMutexW(SYNCHRONIZE, 0, MUTEX + names)
    if handle:
        kernel.CloseHandle(handle)
        return True
    return not names and running_elsewhere(out or out_folder())


def stop(names: str = "", out: Path | None = None) -> bool:
    """The running recorder told to stop; False when there was none to tell."""
    if not platform.WINDOWS:
        return False
    kernel = _kernel()
    handle = kernel.OpenEventW(EVENT_MODIFY_STATE, 0, STOP + names)
    if handle:
        try:
            return bool(kernel.SetEvent(handle))
        finally:
            kernel.CloseHandle(handle)
    out = out or out_folder()
    if names or not running_elsewhere(out):
        return False
    (out / STOP_FILE).write_text("stop\n", encoding="utf-8")      # the task's recorder, in another session
    return True


def pythonw() -> Path:
    """The checkout venv's pythonw.exe beside the window's python (no console window); the window's own without one."""
    found = Path(sys.executable).with_name("pythonw.exe")
    return found if found.is_file() else Path(sys.executable)


def argv(names: str = "") -> list[str]:
    """The recorder's command: -E and -s keep the user's PYTHON* variables and site packages out of it."""
    return [str(pythonw()), "-E", "-s", str(SCRIPT), *([f"--names={names}"] if names else [])]


def start(names: str = "", popen: Callable[..., object] = subprocess.Popen) -> None:
    """The recorder started on its own, outliving the window. OSError when it cannot start."""
    popen(argv(names), cwd=SCRIPT.parent, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL, close_fds=True,
          creationflags=DETACHED_PROCESS | platform.NEW_PROCESS_GROUP)


def since(out: Path | None = None, today: datetime.date | None = None) -> str:
    """When the running recorder started, from the file it writes; "" without one."""
    try:
        started = datetime.datetime.fromisoformat(
            json.loads(((out or out_folder()) / STATE).read_text(encoding="utf-8"))["since"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    return f"{started:%H:%M}" if started.date() == (today or datetime.date.today()) else f"{started:%d-%m %H:%M}"


def current(out: Path | None = None) -> bool:
    """Whether the running recorder started with the code the checkout has now, from the file it writes. True when
    that file cannot be read: then nothing is known."""
    try:
        found = json.loads(((out or out_folder()) / STATE).read_text(encoding="utf-8"))
        return found.get("code") == code()
    except (OSError, ValueError, AttributeError):
        return True


def startup_folder() -> Path:
    """The user's Startup folder: what Windows starts at sign-in."""
    return platform.start_menu() / "Startup"


def shortcut(folder: Path | None = None) -> Path:
    return (folder or startup_folder()) / SHORTCUT


def at_sign_in(folder: Path | None = None) -> bool:
    return shortcut(folder).is_file()


def set_at_sign_in(on: bool, folder: Path | None = None, make: Callable[..., None] | None = None) -> None:
    """The Startup shortcut written (by *make*, default core's make_shortcut) or removed. RuntimeError when it
    cannot be written."""
    path = shortcut(folder)
    if not on:
        path.unlink(missing_ok=True)
        return
    command = argv()
    (make or platform.make_shortcut)(path, Path(command[0]), subprocess.list2cmdline(command[1:]),
                                     workdir=SCRIPT.parent, description="Nexus Flight Recorder: the recording")


def user_sid() -> str:
    """This user's security identifier (S-1-5-21-…): the task's user, without the user's name in its file."""
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    advapi.OpenProcessToken.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    advapi.GetTokenInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32,
                                           ctypes.POINTER(ctypes.c_uint32)]
    advapi.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_wchar_p)]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    token = ctypes.c_void_p()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 0x0008, ctypes.byref(token)):      # TOKEN_QUERY
        raise OSError(ctypes.get_last_error(), "the user's token cannot be read")
    try:
        size = ctypes.c_uint32()
        advapi.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))                         # TokenUser
        buffer = ctypes.create_string_buffer(size.value)
        if not advapi.GetTokenInformation(token, 1, buffer, size, ctypes.byref(size)):
            raise OSError(ctypes.get_last_error(), "the user's token cannot be read")
        text = ctypes.c_wchar_p()
        if not advapi.ConvertSidToStringSidW(ctypes.c_void_p.from_buffer(buffer).value, ctypes.byref(text)):
            raise OSError(ctypes.get_last_error(), "the user's SID cannot be read")
        try:
            return text.value or ""
        finally:
            kernel.LocalFree(text)
    finally:
        kernel.CloseHandle(token)


def task_xml(command: list[str], workdir: Path, sid: str) -> str:
    """The task before sign-in: at Windows' start, as *sid* without a password (S4U) and with the user's own rights
    (LeastPrivilege), on battery too, without a time limit, never a second one beside it."""
    program, arguments = command[0], subprocess.list2cmdline(command[1:])
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Nexus Flight Recorder: records how this machine runs from Windows' start on.</Description>
  </RegistrationInfo>
  <Triggers>
    <BootTrigger>
      <Enabled>true</Enabled>
    </BootTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>{escape(sid)}</UserId>
      <LogonType>S4U</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <StartWhenAvailable>true</StartWhenAvailable>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{escape(program)}</Command>
      <Arguments>{escape(arguments)}</Arguments>
      <WorkingDirectory>{escape(str(workdir))}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"""


def before_sign_in(run: Run = subprocess.run) -> bool:
    """Whether the task before sign-in is there: schtasks /Query, which needs no administrator."""
    if not platform.WINDOWS:
        return False
    try:
        return run(["schtasks.exe", "/Query", "/TN", TASK], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, creationflags=platform.NO_WINDOW).returncode == 0
    except OSError:
        return False


def elevated(program: str, parameters: str) -> int:
    """*program* run as an administrator, after Windows' question; its exit code, ERROR_CANCELLED for No."""
    from ctypes import wintypes

    class Info(ctypes.Structure):           # SHELLEXECUTEINFOW
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    info = Info(cbSize=ctypes.sizeof(Info), fMask=SEE_MASK_NOCLOSEPROCESS, lpVerb="runas", lpFile=program,
                lpParameters=parameters, nShow=0)                                        # SW_HIDE
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        return ctypes.get_last_error() or ERROR_CANCELLED
    try:
        kernel.WaitForSingleObject(info.hProcess, INFINITE)
        code = wintypes.DWORD()
        kernel.GetExitCodeProcess(info.hProcess, ctypes.byref(code))
        return code.value
    finally:
        kernel.CloseHandle(info.hProcess)


def set_before_sign_in(on: bool, out: Path | None = None, elevate: Elevate = elevated,
                       sid: Callable[[], str] = user_sid) -> None:
    """The task before sign-in registered or removed, by schtasks as an administrator after Windows' question.
    RuntimeError when it was not done, with why."""
    if not on:
        code = elevate("schtasks.exe", subprocess.list2cmdline(["/Delete", "/TN", TASK, "/F"]))
    else:
        out = out or out_folder()
        out.mkdir(parents=True, exist_ok=True)
        path = out / TASK_FILE
        path.write_text(task_xml(argv(), SCRIPT.parent, sid()), encoding="utf-16")    # schtasks reads UTF-16
        try:
            code = elevate("schtasks.exe", subprocess.list2cmdline(["/Create", "/TN", TASK, "/XML", str(path),
                                                                     "/F"]))
        finally:
            path.unlink(missing_ok=True)
    if code == ERROR_CANCELLED:
        raise RuntimeError("Windows' question was answered with No")
    if code:
        raise RuntimeError(f"schtasks ended with exit code {code}")


def state(out: Path | None = None, folder: Path | None = None, task: Callable[[], bool] = before_sign_in) -> State:
    now = running(out=out)
    return State(now, since(out) if now else "", at_sign_in(folder), task(), current(out) if now else True)


__all__ = ["State", "argv", "at_sign_in", "before_sign_in", "current", "elevated", "running",
           "set_at_sign_in", "set_before_sign_in", "shortcut", "since", "start", "startup_folder", "state", "stop",
           "task_xml", "user_sid"]
