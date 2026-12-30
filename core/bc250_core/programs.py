# SPDX-License-Identifier: GPL-3.0-or-later
"""The open programs that hold memory a game could have, and closing them (from Win Game Loader; Win Game Benchmark asks
about them too, owner 20-12-2026). A program is every process of it together, such as a browser's. Closing asks its
windows, as Alt+F4 does, so a program can still ask to save. Steam gets its own command. Another launcher only hides
when its window closes, so it is ended when it is still there after a while.

sizes() and services() only list what runs, for a log."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field

from . import processes
from .processes import Detail
from .steam import shutdown_command

LARGE = 200                             # MB: a smaller program is not worth closing
STEAM = "steam.exe"
# They keep what they have open, so they can close without a loss
BROWSERS = {"msedge.exe": "Microsoft Edge", "chrome.exe": "Google Chrome", "firefox.exe": "Firefox", "brave.exe": "Brave",
            "opera.exe": "Opera", "vivaldi.exe": "Vivaldi"}
LAUNCHERS = {STEAM: "Steam", "galaxyclient.exe": "GOG Galaxy", "epicgameslauncher.exe": "Epic Games Launcher",
             "heroic.exe": "Heroic", "playnite.desktopapp.exe": "Playnite", "playnite.fullscreenapp.exe": "Playnite",
             "eadesktop.exe": "EA app", "upc.exe": "Ubisoft Connect", "battle.net.exe": "Battle.net",
             "xdm-app.exe": "XDM, its downloads stop"}              # no launcher, but it only hides too
NEVER = {"explorer.exe"}                # Windows' own desktop and taskbar
WM_CLOSE = 0x0010
ENUMERATE_SERVICE = 0x0004
SERVICE_WIN32, SERVICE_ACTIVE, RUNNING = 0x30, 1, 4


@dataclass
class Program:
    key: str                            # its program's file name in lower case
    name: str
    closes: bool                        # a browser or a launcher
    megabytes: int = 0
    pids: list[int] = field(default_factory=list)
    note: str = ""                      # what the question says beside it, in place of its size


def windows() -> dict[int, list[int]]:
    """The windows a person sees, by the process that owns them: no tool windows, and none that Windows hides."""
    import ctypes
    from ctypes import wintypes
    try:
        user32, dwmapi = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi")  # type: ignore[attr-defined]
    except AttributeError:              # not on Windows
        return {}
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindow.restype = wintypes.HWND
    user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    found: dict[int, list[int]] = {}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)  # type: ignore[attr-defined]
    def visit(window, _parameter):
        if not user32.IsWindowVisible(window) or user32.GetWindow(window, 4):       # GW_OWNER
            return True
        if user32.GetWindowLongPtrW(window, -20) & 0x80:                            # WS_EX_TOOLWINDOW
            return True
        hidden, pid = wintypes.DWORD(), wintypes.DWORD()
        dwmapi.DwmGetWindowAttribute(wintypes.HWND(window), 14, ctypes.byref(hidden), 4)        # DWMWA_CLOAKED
        if not hidden.value:
            user32.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(pid))
            found.setdefault(pid.value, []).append(window)
        return True
    user32.EnumWindows(visit, 0)
    return found


def description(pid: int) -> str:
    """What the program's file calls itself, such as Notepad; "" without it."""
    import ctypes
    path = processes.program(pid)
    try:
        version = ctypes.WinDLL("version")  # type: ignore[attr-defined]
    except AttributeError:
        return ""
    size = version.GetFileVersionInfoSizeW(path, None) if path else 0
    if not size:
        return ""
    data, value, length = ctypes.create_string_buffer(size), ctypes.c_void_p(), ctypes.c_uint()
    if not version.GetFileVersionInfoW(path, 0, size, data):
        return ""
    if not version.VerQueryValueW(data, r"\VarFileInfo\Translation", ctypes.byref(value), ctypes.byref(length)) or length.value < 4:
        return ""
    language, page = (ctypes.c_ushort * 2).from_address(value.value)
    if not version.VerQueryValueW(data, rf"\StringFileInfo\{language:04x}{page:04x}\FileDescription",
                                  ctypes.byref(value), ctypes.byref(length)) or not length.value:
        return ""
    return ctypes.wstring_at(value.value).strip()


def programs(listed: list[Detail] | None = None, seen: set[int] | None = None,
             describe: Callable[[int], str] = description, own: int | None = None) -> list[Program]:
    """The open programs to look at before a game: every browser and launcher, and each other program with a window that
    uses a lot. The largest first. The program this app was started from is left out: closing it could close the app."""
    listed = processes.details() if listed is None else listed
    seen = set(windows()) if seen is None else seen
    by_pid = {detail.pid: detail for detail in listed}

    def parent(detail: Detail) -> Detail | None:
        found = by_pid.get(detail.parent)
        return found if found and found.pid != detail.pid and found.created <= detail.created else None

    def root(detail: Detail) -> Detail | None:
        """The program a process belongs to: the nearest process above it, itself included, that is one."""
        steps, at = 0, detail
        while at and steps < 50:
            name = at.name.lower()
            if name in BROWSERS or name in LAUNCHERS or (at.pid in seen and name not in NEVER):
                return at
            at, steps = parent(at), steps + 1
        return None

    mine, at = set(), by_pid.get(os.getpid() if own is None else own)
    while at and at.pid not in mine:
        mine.add(at.pid)
        at = parent(at)
    found: dict[str, Program] = {}
    for detail in listed:
        top = root(detail)
        if top is None:
            continue
        key = top.name.lower()
        if key not in found:
            found[key] = Program(key, BROWSERS.get(key) or LAUNCHERS.get(key) or "", key in BROWSERS or key in LAUNCHERS)
        found[key].megabytes += detail.memory >> 20
        found[key].pids.append(detail.pid)
    kept = [program for program in found.values()
            if (program.closes or program.megabytes >= LARGE) and not mine & set(program.pids)]
    for program in kept:
        if not program.name:
            tops = [pid for pid in program.pids if by_pid[pid].name.lower() == program.key]
            program.name = describe(tops[0]) or program.key.removesuffix(".exe").capitalize()
    return sorted(kept, key=lambda program: -program.megabytes)


def size(program: Program) -> str:
    return f"{program.megabytes / 1024:.1f} GB"


def text(found: list[Program]) -> str:
    """The line under the games: what to close before a game. The free memory itself is in the line under the title."""
    found = [program for program in found if program.megabytes >= LARGE]
    return "Uses memory now: " + ", ".join(f"{program.name} {size(program)}" for program in found[:3]) + "." if found else ""


def close(chosen: list[Program], run: Callable[[list[str]], object] = processes.start) -> None:
    """Asks the windows of each program to close. *run* starts Steam's own command."""
    import ctypes
    open_now = windows()
    for program in chosen:
        if program.key == STEAM:
            run(shutdown_command())
            continue
        for pid in program.pids:
            for window in open_now.get(pid, []):
                ctypes.WinDLL("user32").PostMessageW(ctypes.c_void_p(window), WM_CLOSE, 0, 0)  # type: ignore[attr-defined]


def still_open(chosen: list[Program], listed: list[Detail] | None = None) -> list[Program]:
    now = {(detail.pid, detail.name.lower()) for detail in (processes.details() if listed is None else listed)}
    return [program for program in chosen if any((pid, program.key) in now for pid in program.pids)]


def end_launchers(chosen: list[Program], end: Callable[[list[int]], object] = processes.end) -> None:
    """Ends the launchers among *chosen*. Steam ends itself, and a browser may still ask something."""
    for program in chosen:
        if program.key in LAUNCHERS and program.key != STEAM:
            end(program.pids)


def sizes(listed: list[Detail] | None = None, least: int = 20) -> list[tuple[str, int]]:
    """Every program that runs and the MB of all its processes together, from *least* MB, the largest first."""
    found: dict[str, int] = {}
    for detail in processes.details() if listed is None else listed:
        found[detail.name] = found.get(detail.name, 0) + detail.memory
    return sorted(((name, memory >> 20) for name, memory in found.items() if memory >> 20 >= least),
                  key=lambda one: (-one[1], one[0].lower()))


def services() -> list[str]:
    """The names of Windows' services that run now. It only reads them, which needs no administrator."""
    import ctypes
    from ctypes import wintypes

    class Status(ctypes.Structure):
        _fields_ = [("name", wintypes.LPWSTR), ("shown", wintypes.LPWSTR), ("kind", wintypes.DWORD),
                    ("state", wintypes.DWORD), ("rest", wintypes.DWORD * 5)]
    try:
        advapi = ctypes.WinDLL("advapi32", use_last_error=True)  # type: ignore[attr-defined]
    except AttributeError:              # not on Windows
        return []
    advapi.OpenSCManagerW.restype = ctypes.c_void_p
    advapi.OpenSCManagerW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
    advapi.CloseServiceHandle.argtypes = [ctypes.c_void_p]
    advapi.EnumServicesStatusW.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                           ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    manager = advapi.OpenSCManagerW(None, None, ENUMERATE_SERVICE)
    if not manager:
        return []
    try:
        data = ctypes.create_string_buffer(256 * 1024)          # the most Windows fills in one call
        needed, count, again = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
        if not advapi.EnumServicesStatusW(manager, SERVICE_WIN32, SERVICE_ACTIVE, data, len(data), ctypes.byref(needed),
                                          ctypes.byref(count), ctypes.byref(again)):
            return []
        listed = (Status * count.value).from_buffer(data)
        return sorted((one.name for one in listed if one.state == RUNNING), key=str.lower)
    finally:
        advapi.CloseServiceHandle(manager)
