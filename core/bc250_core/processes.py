# SPDX-License-Identifier: GPL-3.0-or-later
"""The processes of a program, as Windows lists them, and their end (owner, 22-11-2026: Exit <emulator> in the game
managers ends the emulator at once, without a question; a game that runs ends without saving).

find() gives the processes whose program name ("xenia_canary.exe") a test accepts. end() ends them and every process
they started. start() starts a game directly, without Steam (owner, 29-11-2026: Start game in every game manager).

The list comes from Windows' own snapshot of its processes (CreateToolhelp32Snapshot: each process's number, its
parent's and its program's name), which any program may take. Ending a process is TerminateProcess, which works on
the user's own processes without an administrator. Standard library only; the list is a function of its own
(snapshot), so the rest is tested without Windows."""

from __future__ import annotations

import subprocess
from collections.abc import Callable, Iterable, Sequence

from .platform import outside_bundle

Process = tuple[int, int, str]          # a process's number, its parent's and its program's name
Snapshot = Callable[[], list[Process]]
Match = Callable[[str, int], bool]      # (the program's name, the process's number) -> whether it is the program's

TH32CS_SNAPPROCESS = 0x00000002
PROCESS_TERMINATE = 0x0001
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
        raise OSError("The list of processes is Windows'.") from error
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
        raise OSError("Ending a process this way is Windows'.") from error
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
        except (ProcessLookupError, PermissionError):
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
