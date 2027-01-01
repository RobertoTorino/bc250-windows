# SPDX-License-Identifier: GPL-3.0-or-later
"""Rescue's controller service, as BC-250 Quickfix has it: a frozen game or screen, undone from the controller. It
runs as your own user, without a window, from a shortcut in your Startup folder (Win-Quickfix.exe --rescue). It needs
no administrator and loads no Qt.

It reads each DualSense and DualSense Edge, on USB or Bluetooth, beside the game (core's hid.py). Holding PS and Create:

    5 s     ends the running game by force, whatever started it; one rumble
    15 s    keeps Windows' last events in a file, then restarts the board (shutdown /r /f); two rumbles first

It takes almost nothing from a game: it looks at each controller four times a second and drops the reports between.
A controller that comes later is found within a few seconds.

The Virtual Controller (vc.py) lives in this process too, while it is turned on. It reads every report."""

from __future__ import annotations

import ctypes
import datetime
import json
import os
import re
import struct
import subprocess
import sys
import time
from collections.abc import Callable, Iterable
from ctypes import wintypes
from pathlib import Path

from bc250_core import applog, dualsense, hid, pc_games, platform, processes, programs, sharing, steam

from . import APP_ID, APP_NAME, ROOT, vc

FLAG = "--rescue"
HOLD = {"ps", "create"}
END_GAME, RESTART = 5.0, 15.0           # s held
GRACE = 1.0                             # s a button may be let go without counting
LOOK = 0.25                             # s between two looks at the buttons
SCAN = 3.0                              # s between looks for new controllers
REPORT_MS = 60                          # a controller in use sends a report every few ms
RUMBLE, RUMBLE_S, PAUSE_S = 0xFF, 0.7, 0.3      # full strength: felt
EVENTS = 200                            # the lines kept are those of this many events
STOP = f"Local\\{APP_ID}-rescue"         # the service waits on this event of Windows; it is there while the service runs
EPIC = r"Epic\EpicGamesLauncher\Data\Manifests"
PYTHON = {"python.exe", "pythonw.exe"}   # the suite's apps run from the checkout as Python, some full screen
HIGH_PRIORITY = 0x80                    # a game that takes every thread does not keep the service waiting
EVENT_MODIFY_STATE, SYNCHRONIZE, ALREADY_EXISTS = 0x2, 0x100000, 183
NO_WINDOW = 0x08000000


# --- The running game ---------------------------------------------------------------------------------------------

def game_folders(epic: Path | None = None, steam_folder: Path | None = None) -> list[Path]:
    """The folders games are installed in: each GOG game's and Epic game's, and Steam's libraries."""
    found = [game.root for game in pc_games.gog() if game.root]
    epic = epic or Path(os.environ.get("ProgramData", r"C:\ProgramData")) / EPIC
    for manifest in sorted(epic.glob("*.item")):
        try:
            where = json.loads(manifest.read_text(encoding="utf-8", errors="replace")).get("InstallLocation")
        except (OSError, ValueError, AttributeError):
            continue
        if where:
            found.append(Path(where))
    steam_folder = steam_folder or steam.windows_steam()
    if steam_folder is not None:
        libraries = {steam_folder}
        try:
            text = (steam_folder / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace")
            libraries |= {Path(path.replace("\\\\", "\\")) for path in re.findall(r'"path"\s+"([^"]+)"', text)}
        except OSError:
            pass
        found += [library / "steamapps" / "common" for library in sorted(libraries)]
    return found


def _inside(path: str, folder: Path) -> bool:
    return os.path.normcase(path).startswith(os.path.normcase(str(folder)).rstrip("\\/") + os.sep)


def front() -> int:
    """The process whose window is in front and fills its screen; 0 without one. Windows puts a picture of its own
    over a window that hangs, so the window behind that is asked for."""
    try:
        user32 = ctypes.WinDLL("user32")  # type: ignore[attr-defined]
    except AttributeError:
        return 0
    user32.GetForegroundWindow.restype = wintypes.HWND
    window = user32.GetForegroundWindow()
    if not window:
        return 0
    try:
        user32.HungWindowFromGhostWindow.restype = wintypes.HWND
        window = user32.HungWindowFromGhostWindow(wintypes.HWND(window)) or window
    except AttributeError:
        pass
    try:
        left, top, width, height = platform.window_rect(window)
        x, y, wide, high = platform.monitor_rect(window)
    except OSError:
        return 0
    if left > x or top > y or left + width < x + wide or top + height < y + high:
        return 0
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(pid))
    return pid.value


def is_game(path: str) -> bool:
    """Whether the program in front can be a game: not Windows' own, not the suite's, no browser and no launcher."""
    name = Path(path).name.lower()
    if not path or name in programs.BROWSERS or name in programs.LAUNCHERS or name in programs.NEVER | PYTHON:
        return False
    if _inside(path, Path(os.environ.get("SystemRoot", r"C:\Windows"))):
        return False
    own = platform.app_data(APP_ID).parent
    return not (_inside(path, own) and "app" in Path(os.path.relpath(path, own)).parts[1:2])


def game_processes(folders: Iterable[Path] | None = None, take: Callable[[], list] = processes.snapshot,
                   program: Callable[[int], str] = processes.program, fills: Callable[[], int] = front) -> list[int]:
    """The running games' processes: those of a program in a game's folder. Without one, the program in front that
    fills the screen, such as an emulator or a game from elsewhere."""
    folders = list(game_folders() if folders is None else folders)
    try:
        listed = [pid for pid, _parent, _name in take() if pid and pid != os.getpid()]
    except OSError:
        listed = []
    paths = {pid: program(pid) for pid in listed}
    found = [pid for pid, path in paths.items() if path and any(_inside(path, folder) for folder in folders)]
    if not found:
        pid = fills()
        if pid and pid != os.getpid() and is_game(program(pid)):
            found = [pid]
    return found


def end_game(log=print, find: Callable[[], list[int]] = game_processes,
             end: Callable[[list[int]], list[int]] = processes.end,
             program: Callable[[int], str] = processes.program) -> int:
    pids = find()
    names = sorted({Path(path).name for pid in pids if (path := program(pid))})
    ended = end(pids) if pids else []
    log(f"Ended {len(ended)} of the game's processes: {', '.join(names)}." if ended else
        "No game that could be ended was running.")
    return len(ended)


# --- The restart --------------------------------------------------------------------------------------------------

def folder() -> Path:
    return platform.app_data(APP_ID)


def keep_events(where: Path, run=subprocess.run) -> Path:
    """Windows' last events in a file, newest first, without your name, the PC's name and the like."""
    where.mkdir(parents=True, exist_ok=True)
    report = where / f"rescue-{datetime.datetime.now():%Y-%m-%d_%H.%M.%S}.txt"
    try:
        lines = run(["wevtutil", "qe", "System", f"/c:{EVENTS}", "/rd:true", "/f:text"], capture_output=True,
                    text=True, errors="replace", timeout=10, creationflags=NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        lines = ""
    with report.open("w", encoding="utf-8") as out:
        out.write(sharing.mask(lines) if lines else "Windows gave no events.\n")
        out.flush()
        os.fsync(out.fileno())
    return report


def restart(run=subprocess.run) -> bool:
    """A restart at once. /f closes every program without asking, so a frozen one cannot stop it."""
    try:
        return run(["shutdown", "/r", "/f", "/t", "0"], capture_output=True, creationflags=NO_WINDOW).returncode == 0
    except OSError:
        return False


# --- The controllers ----------------------------------------------------------------------------------------------

class Pad:
    """A controller, opened beside the game. held() looks at the newest report only."""

    def __init__(self, found: dualsense.Controller, open_device=hid.Device) -> None:
        self.found, self.device = found, open_device(found.info)
        info = None
        try:
            info = dualsense.read_info(self.device)         # on Bluetooth it turns on the full input reports
        except (OSError, ValueError):
            pass
        self.v2, self.sequence = dualsense.vibration_v2(found, info), 0

    def held(self) -> bool:
        data = self.device.latest(REPORT_MS)
        reading = dualsense.parse(data) if data else None
        return reading is not None and HOLD <= reading.pressed

    def _motors(self, strength: int) -> None:
        self.sequence = (self.sequence + 1) % 16
        self.device.write(dualsense.rumble_report(self.found.bus, strength, strength, self.v2, self.sequence))

    def rumble(self, times: int, sleep: Callable[[float], None] = time.sleep) -> None:
        try:
            for _ in range(times):
                self._motors(RUMBLE)
                sleep(RUMBLE_S)
                self._motors(0)
                sleep(PAUSE_S)
        except OSError:                                     # it left: its motors stopped with it
            pass

    def close(self) -> None:
        self.device.close()


class Watch:
    """Both buttons held on one controller: how long, and what was done. A release shorter than GRACE does not count,
    so a slipping thumb does not start the count over."""

    def __init__(self, log=print) -> None:
        self.log = log
        self.since: dict[str, float] = {}
        self.released: dict[str, float] = {}
        self.done: dict[str, float] = {}

    def see(self, node: str, held: bool, now: float) -> None:
        if held:
            if node not in self.since:
                self.log("PS and Create held.")
                self.since[node] = now
            self.released.pop(node, None)
        elif node in self.since:
            self.released.setdefault(node, now)

    def due(self, node: str, now: float) -> str:
        """"end", "restart" or "" for what holding the buttons asks now."""
        start = self.since.get(node)
        if start is None:
            return ""
        if node in self.released:
            if now - self.released[node] >= GRACE:
                self.log(f"Released after {self.released.pop(node) - start:.1f} s.")
                self.since.pop(node)
                self.done.pop(node, None)
            return ""
        held, done = now - start, self.done.get(node, 0.0)
        if held >= RESTART and done < RESTART:
            self.done[node] = RESTART
            return "restart"
        if held >= END_GAME and done < END_GAME:
            self.done[node] = END_GAME
            return "end"
        return ""


class Service:
    """The controllers Windows lists and what holding the buttons asks. step() is one look: call it every LOOK."""

    def __init__(self, where: Path, log=print, paths=hid.paths, find=dualsense.find, open_pad=Pad,
                 clock: Callable[[], float] = time.monotonic, end: Callable[..., int] = end_game,
                 keep: Callable[[Path], Path] = keep_events, again: Callable[[], bool] = restart,
                 virtuals=vc.Virtuals) -> None:
        self.where, self.log, self.paths, self.find, self.open_pad = where, log, paths, find, open_pad
        self.clock, self.end, self.keep, self.again = clock, end, keep, again
        self.pads: dict[str, Pad] = {}
        self.watch, self.virtuals = Watch(log), virtuals(where, log)
        self.listed: list[str] | None = None
        self.looked = float("-inf")

    def _scan(self) -> None:
        """Opens what came. Windows is asked for the list alone first; the devices are read only when it changed."""
        listed = self.paths()
        if listed == self.listed:
            return
        self.listed = listed
        present = {found.node: found for found in self.find()}
        for node in [node for node in self.pads if node not in present]:
            self._gone(node)
        for node, found in present.items():
            if node not in self.pads:
                try:
                    self.pads[node] = self.open_pad(found)
                except OSError as error:
                    self.log(f"{found.name} on {found.connection} could not be read: {error.strerror or error}")
                    self.listed = None                      # tried again at the next look for controllers
                    continue
                self.log(f"Controller found: {found.name} on {found.connection}.")

    def _gone(self, node: str) -> None:
        self.virtuals.gone(node)
        self.pads.pop(node).close()
        self.watch.see(node, False, self.clock())
        self.log("Controller gone.")

    def step(self) -> None:
        if self.clock() - self.looked >= SCAN:
            self.looked = self.clock()
            self._scan()
            self.virtuals.look({node: pad.found for node, pad in self.pads.items()})
        for node, pad in list(self.pads.items()):
            try:
                held = pad.held()
            except OSError:                                 # unplugged or out of range
                self._gone(node)
                self.listed = None
                continue
            self.watch.see(node, held, self.clock())
        for node in list(self.watch.since):
            due, pad = self.watch.due(node, self.clock()), self.pads.get(node)
            if not due or pad is None:
                continue
            rumbles = "One rumble" if due == "end" else "Two rumbles"
            self.log(f"Held for {self.clock() - self.watch.since[node]:.1f} s. {rumbles}.")
            if due == "end":
                pad.rumble(1)
                self.end(self.log)
            else:
                pad.rumble(2)
                self.log(f"Restarting the board. Windows' last events are in {self.keep(self.where).name}.")
                if not self.again():
                    self.log("Windows refused the restart.")

    def close(self) -> None:
        self.virtuals.close()
        for pad in self.pads.values():
            pad.close()
        self.pads.clear()


# --- The process --------------------------------------------------------------------------------------------------

def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
    kernel.CreateEventW.restype = kernel.OpenEventW.restype = wintypes.HANDLE
    kernel.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.SetEvent.argtypes = kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    return kernel


def run() -> int:
    """The process the Startup shortcut starts: one per user, no window, until sign-out or Turn off."""
    kernel = _kernel()
    stop = kernel.CreateEventW(None, True, False, STOP)
    if not stop or ctypes.get_last_error() == ALREADY_EXISTS:
        return 0                                            # it runs already
    applog.setup(APP_ID, path=folder() / "rescue.log", private=True)
    log = applog.logger(APP_ID).info
    kernel.SetPriorityClass(kernel.GetCurrentProcess(), HIGH_PRIORITY)
    service = Service(folder(), log)
    log("Rescue watches the controllers. Hold PS and Create.")
    try:
        while kernel.WaitForSingleObject(stop, round(LOOK * 1000)):         # 0: Turn off set the event
            service.step()
        log("Rescue stopped.")
        return 0
    finally:
        service.close()
        kernel.CloseHandle(stop)


def running() -> bool:
    """Whether the service runs: its event is there."""
    try:
        kernel = _kernel()
    except AttributeError:
        return False
    event = kernel.OpenEventW(SYNCHRONIZE, False, STOP)
    if event:
        kernel.CloseHandle(event)
    return bool(event)


def _wait(wanted: bool, seconds: float = 10.0) -> bool:
    end = time.monotonic() + seconds
    while running() != wanted and time.monotonic() < end:
        time.sleep(0.1)
    return running() == wanted


def link(startup: Path | None = None) -> Path:
    """The shortcut in your Startup folder; install.ps1 knows its name too."""
    if startup is None:
        from bc250_core.hourly import startup_folder
        startup = startup_folder()
    return startup / f"{APP_NAME} Rescue.lnk"


def target(frozen: bool | None = None) -> tuple[Path, str]:
    """(the program the shortcut starts, its arguments): the app's own program in a release, the checkout's Python
    without a console otherwise. Windows Terminal shows a PowerShell window that is asked to be hidden."""
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if frozen:
        return Path(sys.executable), FLAG
    repo = ROOT.parents[1]
    code = (f"import sys; sys.path[:0] = {[str(repo / 'core'), str(ROOT)]!r}; "
            "from quickfix.__main__ import main; sys.exit(main())")
    return repo / ".venv-windows" / "Scripts" / "pythonw.exe", subprocess.list2cmdline(["-c", code, FLAG])


def shortcut_program(path: Path) -> Path | None:
    """The program a shortcut starts, read from the .lnk file itself, without a PowerShell; None when it names none."""
    try:
        data = path.read_bytes()
        flags, at = struct.unpack_from("<I", data, 20)[0], 76
        if flags & 1:                                       # the list of folders before the names
            at += 2 + struct.unpack_from("<H", data, at)[0]
        _size, header, has, _volume, base = struct.unpack_from("<5I", data, at)
        if not flags & 2 or not has & 1:                    # no path on a disk of this PC
            return None
        if header >= 0x24:
            text = data[at + struct.unpack_from("<I", data, at + 28)[0]:]
            return Path(text[:len(text) & ~1].decode("utf-16-le", "replace").split("\0", 1)[0])
        return Path(data[at + base:].split(b"\0", 1)[0].decode("mbcs" if os.name == "nt" else "utf-8", "replace"))
    except (OSError, struct.error):
        return None


def problem(shortcut: Path | None = None, own: Path | None = None) -> str:
    """Why the Startup shortcut does not start this app's Rescue; "" when it does, or when there is none. *own*: the
    installed program, which the shortcut must start."""
    program = shortcut_program(shortcut or link())
    if program is None:
        return ""
    if own is None and getattr(sys, "frozen", False):
        own = target()[0]
    if not program.is_file():
        return "Rescue's shortcut cannot start, because its program is gone. Turn on writes it again."
    try:                                                    # a checkout's Python can outlive the one it was made from
        made_from = re.search(r"(?m)^home\s*=\s*(.+?)\s*$", (program.parent.parent / "pyvenv.cfg").read_text("utf-8"))
    except (OSError, UnicodeDecodeError):
        made_from = None
    if made_from and not Path(made_from[1]).is_dir():
        return "Rescue's shortcut cannot start, because its Python is gone. Turn on writes it again."
    if own is not None and program != own:
        return "Rescue's shortcut starts another copy of the app. Turn on writes it again."
    return ""


def turn_on() -> bool:
    """The service, started now and at every sign-in; False when it did not start. Raises RuntimeError or OSError when
    Windows did not write the shortcut."""
    program, arguments = target()
    platform.make_shortcut(link(), program, arguments, description=f"{APP_NAME}, Rescue's controller service")
    with platform.outside_bundle():
        subprocess.Popen(f'"{program}" {arguments}', cwd=program.parent, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=processes.NEW_GROUP | NO_WINDOW)
    return _wait(True)


def turn_off() -> bool:
    """Removes the shortcut and stops the service; False when it still runs."""
    link().unlink(missing_ok=True)
    kernel = _kernel()
    event = kernel.OpenEventW(EVENT_MODIFY_STATE, False, STOP)
    if event:
        kernel.SetEvent(event)
        kernel.CloseHandle(event)
    return _wait(False)