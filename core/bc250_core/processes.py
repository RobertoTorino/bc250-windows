# SPDX-License-Identifier: GPL-3.0-or-later
"""The processes of a program, as Windows lists them, and their end (owner, 22-11-2026: Exit <emulator> in the game
managers ends the emulator at once, without a question; a game that runs ends without saving).

find() gives the processes whose program name ("xenia_canary.exe") a test accepts. end() ends them and every process
they started. start() starts a game directly, without Steam (owner, 29-11-2026: Start game in every game manager).

The list comes from Windows' own snapshot of its processes (CreateToolhelp32Snapshot: each process's number, its
parent's and its program's name), which any program may take. Ending a process is TerminateProcess, which works on
the user's own processes without an administrator. Standard library only; the list is a function of its own
(snapshot), so the rest is tested without Windows.

details() is the fuller list (NtQuerySystemInformation): each process's memory too, and whether it is held. hold()
holds processes where they are and lets them go on. program() and command_line() say what a process runs."""

from __future__ import annotations

import logging
import struct
import subprocess
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from . import applog
from .platform import outside_bundle

Process = tuple[int, int, str]          # a process's number, its parent's and its program's name
Snapshot = Callable[[], list[Process]]
Match = Callable[[str, int], bool]      # (the program's name, the process's number) -> whether it is the program's

TH32CS_SNAPPROCESS = 0x00000002
PROCESS_TERMINATE = 0x0001
PROCESS_SUSPEND_RESUME = 0x0800
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYSTEM_PROCESSES = 5                    # NtQuerySystemInformation's class of every process with its threads
COMMAND_LINE = 60                       # NtQueryInformationProcess's class of a process's command line
TOO_SMALL = 0xC0000004                  # STATUS_INFO_LENGTH_MISMATCH: the list needs more room
WAITING, SUSPENDED = 5, 5               # a thread's state, and why it waits
MAX_PATH = 260
# A game started without a console and outside the app's own group of processes, so it stays when the app closes.
DETACHED = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
NEW_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)


def snapshot() -> list[Process]:
    """Every process Windows has now: (number, parent's number, program's name). OSError off Windows, and when
    Windows gives no snapshot."""
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * MAX_PATH)]

    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only
    except AttributeError as error:
        raise OSError("Only Windows has this list of processes.") from error
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.Process32FirstW.argtypes = kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if handle in (None, wintypes.HANDLE(-1).value):
        raise OSError(ctypes.get_last_error(), "Windows gave no list of processes.")  # type: ignore[attr-defined]
    found = []
    try:
        entry = Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        more = kernel32.Process32FirstW(handle, ctypes.byref(entry))
        while more:
            found.append((int(entry.th32ProcessID), int(entry.th32ParentProcessID), str(entry.szExeFile)))
            more = kernel32.Process32NextW(handle, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(handle)
    return found


def terminate(pid: int) -> None:
    """Ends process *pid* at once (TerminateProcess). ProcessLookupError when it is gone, PermissionError when it is
    not ours to end."""
    import ctypes
    from ctypes import wintypes
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only
    except AttributeError as error:
        raise OSError("Only Windows can end a process this way.") from error
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
    if not handle:
        code = ctypes.get_last_error()  # type: ignore[attr-defined]
        raise (PermissionError if code == 5 else ProcessLookupError)(code, f"Process {pid} cannot be opened.")
    try:
        if not kernel32.TerminateProcess(handle, 1):
            raise PermissionError(ctypes.get_last_error(), f"Process {pid} cannot be ended.")  # type: ignore[attr-defined]
    finally:
        kernel32.CloseHandle(handle)


@dataclass(frozen=True)
class Detail:
    pid: int
    parent: int
    name: str
    created: int                        # Windows' time, so a parent that came later is another program's old number
    memory: int                         # bytes of its own in the memory
    held: bool                          # every thread of it is held


def parse_details(data: bytes, base: int = 0) -> list[Detail]:
    """Windows' list of every process and its threads (SYSTEM_PROCESS_INFORMATION, 64-bit), read at address *base*."""
    found, at = [], 0
    while at + 256 <= len(data):
        step, threads, memory = struct.unpack_from("<IIq", data, at)
        created, = struct.unpack_from("<q", data, at + 32)
        length, _room, name_at = struct.unpack_from("<HH4xQ", data, at + 56)
        pid, parent = struct.unpack_from("<QQ", data, at + 80)
        start = name_at - base
        name = data[start:start + length].decode("utf-16-le", errors="replace") if name_at else ""
        states = [struct.unpack_from("<II", data, at + 256 + 80 * n + 68) for n in range(threads)]
        found.append(Detail(pid, parent, name, created, memory,
                            bool(states) and all(state == (WAITING, SUSPENDED) for state in states)))
        if not step:
            break
        at += step
    return found


def details() -> list[Detail]:
    """Every process Windows has now, with its memory and whether it is held. Empty when Windows gives no list."""
    import ctypes
    try:
        ntdll = ctypes.WinDLL("ntdll")  # type: ignore[attr-defined]  # Windows only
    except AttributeError:
        return []
    size = 1 << 20
    for _try in range(6):
        buffer, needed = ctypes.create_string_buffer(size), ctypes.c_ulong()
        status = ntdll.NtQuerySystemInformation(SYSTEM_PROCESSES, buffer, size, ctypes.byref(needed)) & 0xFFFFFFFF
        if status == 0:
            return parse_details(buffer.raw[:needed.value or size], ctypes.addressof(buffer))
        if status != TOO_SMALL:
            break
        size = max(size * 2, needed.value + (1 << 16))
    return []


def _opened(pid: int, access: int, use: Callable[[object, object], object]) -> object:
    """What *use* makes of process *pid*, given the kernel and its handle; None when Windows does not open it."""
    import ctypes
    from ctypes import wintypes
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only
    except AttributeError:
        return None
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(access, False, pid)
    if not handle:
        return None
    try:
        return use(kernel32, wintypes.HANDLE(handle))
    finally:
        kernel32.CloseHandle(handle)


def program(pid: int) -> str:
    """The full path of the program process *pid* runs; "" when it is gone or not ours to ask."""
    import ctypes

    def read(kernel32, handle) -> str:
        text, size = ctypes.create_unicode_buffer(32768), ctypes.c_ulong(32768)
        return text.value if kernel32.QueryFullProcessImageNameW(handle, 0, text, ctypes.byref(size)) else ""
    return str(_opened(pid, PROCESS_QUERY_LIMITED_INFORMATION, read) or "")


def command_line(pid: int) -> str:
    """What process *pid* was started with, as Windows keeps it; "" when it is gone or not ours to ask."""
    import ctypes

    def read(_kernel32, handle) -> str:
        data = ctypes.create_string_buffer(1 << 16)
        if ctypes.WinDLL("ntdll").NtQueryInformationProcess(  # type: ignore[attr-defined]
                handle, COMMAND_LINE, data, len(data), None):
            return ""
        length, _room, address = struct.unpack_from("<HH4xQ", data.raw)
        return ctypes.wstring_at(address, length // 2) if address else ""
    return str(_opened(pid, PROCESS_QUERY_LIMITED_INFORMATION, read) or "")


def hold(pids: Iterable[int], on: bool) -> None:
    """Holds each of *pids* where it is, or lets it go on. A held process keeps its memory. Windows counts the holds, so
    ask held first. One that is gone, or not ours, is passed over."""
    import ctypes

    def change(_kernel32, handle) -> None:
        ntdll = ctypes.WinDLL("ntdll")  # type: ignore[attr-defined]
        (ntdll.NtSuspendProcess if on else ntdll.NtResumeProcess)(handle)
    for pid in pids:
        _opened(pid, PROCESS_SUSPEND_RESUME, change)


def _listed(take: Snapshot | None) -> list[Process]:
    try:
        return (take or snapshot)()
    except OSError:
        return []


def find(match: Match, take: Snapshot | None = None) -> list[int]:
    """The numbers of the running processes *match* accepts. None when Windows gives no list."""
    return [pid for pid, _parent, name in _listed(take) if match(name, pid)]


def tree(pids: Iterable[int], take: Snapshot | None = None) -> list[int]:
    """*pids* and every process under them, the children before their parents."""
    children: dict[int, list[int]] = {}
    for pid, parent, _name in _listed(take):
        if pid != parent:                               # Windows' idle process names itself as its parent
            children.setdefault(parent, []).append(pid)
    order: list[int] = []
    seen: set[int] = set()

    def walk(pid: int) -> None:
        if pid in seen:
            return
        seen.add(pid)
        for child in children.get(pid, []):
            walk(child)
        order.append(pid)

    for pid in pids:
        walk(pid)
    return order


def end(pids: Iterable[int], take: Snapshot | None = None, kill: Callable[[int], None] = terminate) -> list[int]:
    """Ends *pids* and every process under them at once; returns the numbers that were ended. A process that is gone
    already, or not ours, is passed over."""
    ended = []
    for pid in tree(pids, take):
        try:
            kill(pid)
        except ProcessLookupError:
            continue
        except PermissionError:
            applog.result(f"Windows did not let process {pid} be ended.", logging.WARNING)
            continue
        ended.append(pid)
    return ended


def start(command: Sequence[str], popen: Callable[..., object] | None = None, cwd: object = None) -> None:
    """*command* started by itself, with nothing as its input and no console: it stays when the app closes, as a game
    started from Steam does. It does not see what the app set up for itself (platform.outside_bundle). *cwd*: the
    folder it starts in (None: the app's own)."""
    command = [str(part) for part in command]
    popen = popen or subprocess.Popen
    with outside_bundle():
        where = {} if cwd is None else {"cwd": str(cwd)}
        popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
              creationflags=DETACHED | NEW_GROUP, **where)
