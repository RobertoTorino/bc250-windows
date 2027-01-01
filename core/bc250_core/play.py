# SPDX-License-Identifier: GPL-3.0-or-later
"""A game played through an app's play mode (the game managers; from the Windows Portable Suite, Nexus's core, taken
over by the owner on 03-12-2026; there owner, 30-10-2026: one way
out of every game, "Hold View + Menu, everywhere"; then View + LB + RB, the same day: View + Menu is Windows' and
Steam's guide button, which opened their overlays over the game): the app's own program, started by the game's Steam
shortcut (or by the app itself on a device without Steam) as <program> --play <the emulator's arguments>, starts the emulator
outside the app's bundle, watches the controller while it runs, and when View, LB and RB are held together for HOLD
seconds asks the emulator's windows to close, as Alt+F4 does, so it saves and ends as on any close; one still
running GRACE seconds later is ended. It ends with the emulator, with its exit code, so Steam sees the game end.

The emulators had five ways out (PCSX2's quit chord, shadPS4's and RPCS3's menus, PPSSPP's pause menu, Steam's
overlay for Vita3K and Xenia, which have none of their own), and none was on the screen. A press shorter than HOLD
still does what the emulator does with it.

A game that is no longer there (missing(): renamed, moved or deleted) is not started: the
app's play mode shows core's gone screen instead (owner, 01-11-2026).

launcher() is what a shortcut starts: the app's program in a release, tools\\start.pyw from the
checkout (checkout_start(): no terminal, and Steam cannot set PYTHONPATH). Windows only; the standard library, core's gamepad reader and its notice."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from .platform import outside_bundle

HOLD = 2.0                      # s View, LB and RB are held together before the game is closed
GRACE = 10.0                    # s an emulator asked to close has before it is ended
ASK = 1.0                       # s after the close before an emulator's own quit question is answered
POLL = 0.05                     # s between two looks at the controller and the emulator
WINDOWS_EVERY = 0.5             # s between two looks at the emulator's windows, for run(windows=)
CHORD = ("back", "leftshoulder", "rightshoulder")    # SDL's names of View, LB and RB
FLAG = "--play"                 # the app's argument for its play mode
QUIT_HINT = "In the game, hold View, LB and RB together to quit."
# The notice over the game once the chord is held (owner, 05-11-2026: show that the game is being quit), and the
# least time it shows: an emulator that closes at once would take it away before it could be read
CLOSING = ("Closing the game", "View, LB and RB were held.")
SHOWN = 1.0


def checkout_start(app_root: Path, wait: bool = False) -> tuple[str, list[str]]:
    """(the program, its arguments) that starts the app in *app_root* from the checkout without a terminal: the venv's
    pythonw with tools\\start.pyw. *wait*: it ends when the app ends, for Steam."""
    repo = next((folder for folder in app_root.parents if (folder / "tools" / "start.pyw").is_file()), app_root.parent)
    return str(Path(sys.executable).with_name("pythonw.exe")), [str(repo / "tools" / "start.pyw"),
                                                                *(["--wait"] if wait else []), str(app_root)]


def launcher(app_root: Path, frozen: bool | None = None, program: str | None = None) -> tuple[str, list[str]]:
    """(the program a shortcut starts, the arguments before the emulator's): the app's own program with --play in a
    release (*frozen*: built with PyInstaller), checkout_start() from the checkout."""
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if frozen:
        return program or sys.executable, [FLAG]
    program, before = checkout_start(app_root, wait=True)
    return program, [*before, FLAG]


def launch_options(before: Sequence[str], options: str) -> str:
    """A shortcut's launch options: the launcher's arguments, then the emulator's, as Steam passes them on."""
    return f"{subprocess.list2cmdline(list(before))} {options}"


def programs(exe_name: str) -> set[str]:
    """The program names (in lower case) a shortcut of the app's play mode starts: the app's own, or the
    checkout's pythonw (PowerShell in a shortcut made before)."""
    return {f"{exe_name}.exe".lower(), "pythonw.exe", "powershell.exe"}


def played(exe: str, options: str, app_root: Path) -> bool:
    """Whether a shortcut starts the game through the play mode as launcher() says now: its program, and its launch
    options beginning with the launcher's arguments (False: one made before, which starts the emulator itself)."""
    program, before = launcher(app_root)
    return (os.path.normcase(exe.strip('"')) == os.path.normcase(program)
            and options.startswith(subprocess.list2cmdline(before)))


def missing(game: str | Path) -> bool:
    """Whether the game a shortcut starts is no longer there: its file or folder renamed, moved or deleted, or on an
    SD card that is not in. The play mode then shows core's gone screen instead of starting the emulator (owner,
    01-11-2026: Xenia opened without the game, with an error the controller could not close)."""
    try:
        return not Path(game).exists()
    except OSError:                                     # a drive letter without a card makes Windows raise
        return True


def _process_tree(pid: int) -> set[int]:
    """*pid* and every process it started, and theirs (an emulator that runs its game in a child)."""
    import ctypes

    class Entry(ctypes.Structure):               # PROCESSENTRY32W
        _fields_ = [("size", ctypes.c_ulong), ("usage", ctypes.c_ulong), ("pid", ctypes.c_ulong),
                    ("heap", ctypes.c_size_t), ("module", ctypes.c_ulong), ("threads", ctypes.c_ulong),
                    ("parent", ctypes.c_ulong), ("priority", ctypes.c_long), ("flags", ctypes.c_ulong),
                    ("exe", ctypes.c_wchar * 260)]
    k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snapshot = k32.CreateToolhelp32Snapshot(0x2, 0)    # TH32CS_SNAPPROCESS
    parents: dict[int, int] = {}
    if snapshot and snapshot != ctypes.c_void_p(-1).value:
        try:
            entry = Entry()
            entry.size = ctypes.sizeof(Entry)
            more = k32.Process32FirstW(ctypes.c_void_p(snapshot), ctypes.byref(entry))
            while more:
                parents[entry.pid] = entry.parent
                more = k32.Process32NextW(ctypes.c_void_p(snapshot), ctypes.byref(entry))
        finally:
            k32.CloseHandle(ctypes.c_void_p(snapshot))
    tree = {pid}
    grown = True
    while grown:
        grown = False
        for child, parent in parents.items():
            if parent in tree and child not in tree:
                tree.add(child)
                grown = True
    return tree


def main_windows(pid: int) -> list[int]:
    """The main windows of *pid* and the processes it started: visible, top-level, without an owner and not a tool
    window. Steam's overlay lives in the game's process too, with windows of its own: a close sent to every window
    opened it over the game (the owner's Ally, 30-10-2026, shadPS4 with Galaga)."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    tree = _process_tree(pid)
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _param):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if (owner.value in tree and user32.IsWindowVisible(hwnd) and not user32.GetWindow(hwnd, 4)  # GW_OWNER
                and not user32.GetWindowLongPtrW(hwnd, -20) & 0x80):                               # WS_EX_TOOLWINDOW
            found.append(hwnd)
        return True
    user32.EnumWindows(visit, 0)
    return found


def close_windows(pid: int) -> int:
    """WM_CLOSE to the main windows of *pid* and the processes it started, as Alt+F4 sends; how many were asked."""
    import ctypes
    windows = main_windows(pid)
    for hwnd in windows:
        ctypes.windll.user32.PostMessageW(hwnd, 0x0010, 0, 0)  # type: ignore[attr-defined]  # WM_CLOSE
    return len(windows)


def press_enter(pid: int) -> int:
    """Enter pressed in the main windows of *pid*: the answer to an emulator's own "Are you sure you want to quit?"
    after a close (shadPS4's: "Press Enter or Cross/A button to quit"); how many got it."""
    import ctypes
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    windows = main_windows(pid)
    for hwnd in windows:
        user32.PostMessageW(hwnd, 0x0100, 0x0D, 0x001C0001)    # WM_KEYDOWN, VK_RETURN, its scan code
        user32.PostMessageW(hwnd, 0x0101, 0x0D, 0xC01C0001)    # WM_KEYUP
    return len(windows)


def _start(command: Sequence[str], cwd: Path) -> subprocess.Popen:
    with outside_bundle():
        return subprocess.Popen(list(command), cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)


def _pad():
    from .gamepad import PygameSource
    return PygameSource()


def _notice():
    from .notice import Banner
    return Banner(seconds=GRACE + SHOWN)                # up until the play mode ends, which takes it down


def _no_controller(source, log: Callable[[str], None]):
    from .notice import NoController
    return NoController(source, lambda line: log(f"Play: {line}"))


def _show_notice(make: Callable[[], object], now: float, log: Callable[[str], None]):
    """The CLOSING notice put up, or None when it cannot show (logged; the game closes all the same)."""
    try:
        banner = make()
        if banner is not None:
            banner.show(now, *CLOSING)
        return banner
    except Exception as error:  # noqa: BLE001
        log(f"Play: the closing notice cannot show ({error}). The game closes all the same.")
        return None


def _tick_notice(banner, now: float, log: Callable[[str], None]):
    """Lets Qt draw the notice; None from then on when it fails."""
    if banner is None:
        return None
    try:
        banner.tick(now)
        return banner
    except Exception as error:  # noqa: BLE001
        log(f"Play: the closing notice cannot show ({error}). The game closes all the same.")
        return None


def run(command: Sequence[str], cwd: Path, log: Callable[[str], None] = lambda line: None,
        start: Callable[[Sequence[str], Path], subprocess.Popen] = _start, pad: Callable[[], object] = _pad,
        close: Callable[[int], int] = close_windows, clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep, hold: float = HOLD, grace: float = GRACE,
        confirm: Callable[[int], int] | None = None,
        notice: Callable[[], object] | None = None, windows: Callable[[int], str] | None = None,
        gamelog=None, recorder=None) -> int:
    """The emulator *command* run in *cwd* to its end, closed on View, LB and RB held for *hold* seconds; its exit
    code. *confirm*: for an emulator that asks before it quits (shadPS4), what answers yes (press_enter), ASK seconds
    after the close while it still runs. *notice*: makes the banner that says CLOSING over the game
    once the chord is held (core's notice.Banner), up for at least SHOWN seconds; one that cannot show is logged and
    the game closes all the same. *windows*: what an emulator's windows need while the game runs (owner, 05-11-2026:
    Vita3K's library window minimized beside its game), called every WINDOWS_EVERY seconds with its process until the
    quit; what it says it did is logged, each line once, and one that fails is logged and not called again. Without a
    controller reader (no pygame-ce, no SDL) the game still runs, only without the chord and the rumble. A game that
    starts without a controller gets a notice over it (core's notice.NoController). *gamelog*:
    the emulator log of the run (core's gamelog.GameLog), begun with the controllers SDL sees, fed while the game
    runs and ended with the exit code. *recorder*: the recording keys (core's recorder.Recorder), held while the
    game runs and let go, with a recording saved, when it ends. OSError when the emulator cannot start."""
    process = start(command, cwd)
    log(f"Play: {Path(command[0]).name} started. Hold View, LB and RB for {hold:g} s to close it.")
    try:
        source = pad()
    except Exception as error:  # noqa: BLE001  (no controller reader: the game runs, without the chord)
        source = None
        log(f"Play: no controller reader ({error}). The game runs without the quit chord.")
    if gamelog is not None:
        names = None
        try:
            names = getattr(source, "described", source.names)() if source is not None else None
        except Exception as error:  # noqa: BLE001  (the controllers then not read)
            log(f"Play: the names of the controllers could not be read ({error}).")
        gamelog.begin(command, names, game=str(command[-1]) if len(command) > 1 else "", started=process.pid)
    if recorder is not None:
        recorder.begin()
    warning = _no_controller(source, log)
    pressed: set[str] = set()
    since = asked = banner = looked = None
    told: set[str] = set()
    try:
        while process.poll() is None:
            for kind, name, value in (source.events() if source is not None else []):
                if kind == "button":
                    (pressed.add if value else pressed.discard)(name)
                elif kind == "removed":
                    pressed.clear()
            now = clock()
            warning.tick(now)
            since = (since if since is not None else now) if all(b in pressed for b in CHORD) else None
            if asked is None and since is not None and now - since >= hold:
                asked = now
                banner = _show_notice(notice or _notice, now, log)     # first, so it is drawn before the close
                log(f"Play: View, LB and RB were held. Asked {close(process.pid)} window(s) of the emulator to close.")
            elif asked is not None and confirm is not None and now - asked >= ASK:
                log(f"Play: the emulator asks before it quits. Answered in {confirm(process.pid)} window(s).")
                confirm = None
            elif asked is not None and now - asked >= grace:
                log(f"Play: the emulator did not close within {grace:g} s. The app ended it.")
                process.terminate()
                process.wait()
                break
            if windows is not None and asked is None and (looked is None or now - looked >= WINDOWS_EVERY):
                looked = now
                try:
                    if (said := windows(process.pid)) and said not in told:
                        told.add(said)
                        log(f"Play: {said}")
                except Exception as error:  # noqa: BLE001  (the game runs on, its windows as they are)
                    log(f"Play: the app cannot handle the emulator's windows ({error}).")
                    windows = None
            if gamelog is not None:
                gamelog.feed()
            if recorder is not None and asked is None:
                recorder.tick(process.pid, now)
            banner = _tick_notice(banner, now, log)
            sleep(POLL)
        while banner is not None and clock() - asked < SHOWN:      # the emulator went at once: the notice stays
            banner = _tick_notice(banner, clock(), log)
            sleep(POLL)
    finally:
        for done in (warning.close, recorder and recorder.close, banner and banner.hide, source and source.close):
            try:
                if done:
                    done()
            except Exception as error:  # noqa: BLE001  (closing never fails the play mode)
                log(f"Play: a part of the play mode did not close ({error}).")
    log(f"Play: the emulator ended (exit code {process.returncode}).")
    if gamelog is not None:
        gamelog.end(process.returncode or 0, stopped=asked is not None)
    return process.returncode or 0
