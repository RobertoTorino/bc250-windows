# SPDX-License-Identifier: GPL-3.0-or-later
"""A series of runs of a game's own benchmark, with nobody at the keys (owner, 17-12-2026). The agreed settings are
written first. The board is read before every run and must stay as it was at the start. The first run builds the
shaders and warms the board, so it does not count. The game's results file must show the agreed settings, or the
series stops. The frame times of the runs that count are copied to the app's runs folder, where Compare finds them.
When the keys do not reach the benchmark, the series waits for it to be started by hand.

The series watches every run (owner, 17-12-2026: a frozen board meant starting all over again). A run that does not
end in time, or whose game stops using the CPU, hung: the game is ended by force. The series keeps its state in
series.json in the runs folder after every step. After a hang, a stop or a restart of the whole board, Resume starts
the game again, with a new warm-up, and goes on with the runs that are left (owner, 19-12-2026: back again)."""

from __future__ import annotations

import ctypes
import datetime
import json
import os
import shutil
import socket
import threading
import time
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from bc250_core import processes
from bc250_core.platform import open_path

from . import board, games, gpu, keys, measures, presentmon
from .profiles import POINTER, Profile

RUNS, WARM_UP = 5, 1                    # owner, 17-12-2026: one warm-up and four that count, on every game
COUNTED = RUNS - WARM_UP
STATE = "series.json"                   # in the runs folder
STEPS = "steps.log"                     # in the runs folder: every step of the series, with its time (owner, 18-12-2026)
STALL = 60                              # s without CPU time for the game: it hung
POLL = 1.0                              # s between two looks at the game
WINDOW_WAIT = 180                       # s for the launcher
START_WAIT = 30                         # s for a run to start after its keys
RUN_WAIT = 900                          # s for a run to end
RESULTS_WAIT = 30                       # s for its results file
SHOWN_WAIT = 60                         # s for the results screen
SETTLE = 3                              # s after it shows, before a key
QUIET = 15                              # s without a freeze in the game's log before keys go in
CALM_WAIT = 240                         # s at most for that quiet
RETRY = 15                              # s before the keys of a run that did not start are pressed once more
QUIT_WAIT = 60                          # s for the game to end
MIN_FRAMES = 100                        # frames PresentMon records of a warm-up at least: a run lasts a minute or more
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class Stopped(Exception):
    """Why the series stopped, as the window says it."""


def _text(path: Path) -> str:
    try:
        return path.read_bytes().replace(b"\0", b" ").decode("utf-8", errors="replace")
    except OSError:
        return ""


def _game(program: str) -> processes.Match:
    return lambda name, _pid: name.lower() == program.lower()


def _cpu_time(pid: int) -> int | None:
    """The CPU time process *pid* used, in units of 100 ns (GetProcessTimes); None when it cannot be read."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel32.GetProcessTimes(handle, *(ctypes.byref(time_) for time_ in times)):
            return None
        return sum(time_.dwHighDateTime << 32 | time_.dwLowDateTime for time_ in times[2:])     # kernel and user
    finally:
        kernel32.CloseHandle(handle)


class Machine:
    """What a series does on the board. Tests use one of their own."""

    def __init__(self, home: Path) -> None:
        self.home, self.keys = home, keys.Keys()
        self.recorder: presentmon.Recorder | None = None
        self.gpu = gpu.Sampler()

    def missing(self) -> list[str]:
        return keys.missing()

    def board(self) -> dict[str, str]:
        return board.read()

    def running(self, program: str) -> bool:
        return bool(processes.find(_game(program)))

    def installed(self, profile: Profile) -> bool:
        return games.installed(self.home, profile)

    def documents(self, profile: Profile) -> Path:
        return games.documents(self.home, profile)

    def write_settings(self, profile: Profile) -> None:
        """The agreed settings: into the game's settings file, or into its key in the registry."""
        if profile.settings:
            games.write_settings(self.home / profile.settings, profile)
        else:
            games.write_values(profile)

    def launch(self, profile: Profile) -> bool:
        return open_path(games.launch_address(profile))

    def window(self, title: str) -> tuple[int, int] | None:
        return keys.window(title)

    def focus(self, title: str) -> str:
        return keys.focus(title)

    def start_keys(self) -> bool:
        return self.keys.start()

    def press(self, name: str) -> bool:
        return self.keys.press(name)

    def stop_keys(self) -> None:
        self.keys.stop()

    def cpu_time(self, program: str) -> float | None:
        """The CPU time of the game's processes; None when none runs."""
        used = [_cpu_time(pid) for pid in processes.find(_game(program))]
        found = [value for value in used if value is not None]
        return sum(found) if found else None

    def kill(self, profile: Profile) -> None:
        """Ends the game by force, and every process it started."""
        processes.end(processes.find(_game(profile.program)))

    def boot(self) -> str:
        """When Windows started, to the minute: it differs after a restart."""
        try:
            ticks = ctypes.windll.kernel32.GetTickCount64  # type: ignore[attr-defined]
            ticks.restype = ctypes.c_ulonglong
            return str(int((time.time() - ticks() / 1000) // 60))
        except (AttributeError, OSError):
            return ""

    def last_boot_kernel(self) -> str:
        return ""

    def pointer_away(self) -> None:
        self.keys.pointer_away()

    def record(self, program: str, seconds: int = 0) -> Path | None:
        """PresentMon records the game, for *seconds* when given: its log; None when PresentMon is missing."""
        if self.recorder is None:
            exe = presentmon.find()
            if exe is None:
                return None
            self.recorder = presentmon.Recorder(exe, presentmon.folder())
        log = self.recorder.start(program, time.time(), seconds)
        if not seconds:
            self.gpu.start(log.with_name(f"{log.stem}_gpu.csv"))
        return log

    def end_recording(self, seconds: float = 0) -> str:
        """Ends PresentMon, after up to *seconds* for one that ends by itself: what it said."""
        self.gpu.stop()
        if self.recorder is None:
            return ""
        if seconds:
            self.recorder.wait(seconds)
        self.recorder.stop()
        return self.recorder.said()

    def frames(self, log: Path) -> int:
        return presentmon.rows(log)

    def measure(self, _program: str, start: float, end: float) -> dict[str, str]:
        """The GPU's power, clock and temperature over a run, from the GPU driver's tool (gpu.py)."""
        return gpu.means(self.gpu.samples, start, end)

    def wall(self) -> float:
        return time.time()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def now(self) -> float:
        return time.time()


class Series(QObject):
    """One series; its signals reach the window from the series' own thread."""

    checked = pyqtSignal(object, object)        # the board at the start, and now
    ran = pyqtSignal(int, str, str, str)        # run (0 is the first), state, average, note
    said = pyqtSignal(str)
    hand = pyqtSignal(str)                  # the series needs the owner's hand: what to do
    measured = pyqtSignal(int, dict)        # a run's GPU power, clock and temperature, from the GPU driver's tool
    done = pyqtSignal(bool, str)                # all runs done, and what to say

    def __init__(self, profile: Profile, machine: Machine, runs: Path, saved: dict | None = None) -> None:
        super().__init__()
        self.profile, self.machine, self.runs = profile, machine, runs
        self.stopping = False                   # Stop: no run after this one
        self.cancelled = False                  # the window closes: leave the game as it is
        self.abandoned = False                  # Stop while the series waits for a hand: end the game
        self.copied: list[Path] = []
        self.saved = saved                      # a series to resume
        self.state: dict = dict(saved) if saved else {"game": profile.title, "runs": []}
        self.seen: tuple[int, int] | None = None   # the runs begun and ended the last time they were counted
        self.said.connect(self._log)

    def start(self, threaded: bool = True) -> None:
        if threaded:
            threading.Thread(target=self.work, daemon=True).start()
        else:
            self.work()

    def stop_after_this_run(self) -> None:
        self.stopping = True

    def abandon(self) -> None:
        self.abandoned = True

    # --- The series ----------------------------------------------------------------------------------------------

    def _log(self, text: str) -> None:
        """A line in the runs folder's steps.log: what the series does or sees, and when."""
        stamp = datetime.datetime.now().strftime("%d-%m-%Y %H:%M:%S.%f")[:-3]
        try:
            self.runs.mkdir(parents=True, exist_ok=True)
            with (self.runs / STEPS).open("a", encoding="utf-8") as fh:
                fh.write(f"{stamp}  {text}\n")
        except OSError:
            pass

    def work(self) -> None:
        self._log(f"{'Resume' if self.saved else 'Start'}: {self.profile.title}")
        try:
            counted = self._series()
        except Stopped as error:
            self._log(f"Stopped: {error}")
            if "board" in self.state:               # a series that began: Resume goes on with it
                self._save(busy=False)
            self.done.emit(False, str(error))
        else:
            finished = sum(run["counts"] for run in self.state["runs"]) >= COUNTED
            if finished:
                forget(self.runs)
            else:
                self._save(busy=False)
            self._log(f"Done: {counted} counted")
            self.done.emit(True, f"{counted} {'run counts' if counted == 1 else 'runs count'}. Compare shows them.")
        finally:
            self.machine.stop_keys()
            self.machine.end_recording()

    def _save(self, busy: bool) -> None:
        self.state["busy"] = busy
        save(self.runs, self.state)

    def _record(self, row: int, state: str, average: str, note: str, counts: bool = False, file: str = "") -> None:
        runs = self.state["runs"]
        while len(runs) <= row:
            runs.append({"state": "Waiting", "average": "—", "note": "", "counts": False, "file": ""})
        runs[row] = {**runs[row], "state": state, "average": average, "note": note, "counts": counts, "file": file}
        self._log(f"Row {row + 1}: {state}, {average}, {note or '-'}")
        self._save(busy=True)
        self.ran.emit(row, state, average, note)

    def _series(self) -> int:
        m, profile = self.machine, self.profile
        if missing := m.missing():
            raise Stopped(f"Not installed: {', '.join(missing)}")
        if m.running(profile.program):
            raise Stopped(f"{profile.title} is running. Quit it first.")
        start = m.board()
        if start.get("Update waiting") not in ("No", board.NONE, None):
            raise Stopped(f"A system update waits for a restart ({start['Update waiting']}). Restart the board first, "
                          "so the series runs on the system it keeps.")
        now = start
        if self.saved:
            start = self.saved.get("board") or start
            if changed := board.changed(start, now):
                self.checked.emit(start, now)
                raise Stopped(f"The board differs from the start of the series: {', '.join(changed)}. "
                              "Discard it and start a new one.")
        self.state.update(board=start, boot=m.boot())
        self._save(busy=True)
        self.checked.emit(start, now)
        if not m.installed(profile):
            raise Stopped(f"Install {profile.title} in Steam first.")
        try:
            m.write_settings(profile)
        except games.GameError as error:
            raise Stopped(str(error)) from error
        if not m.start_keys():
            raise Stopped("The keys cannot be sent.")
        self.said.emit(f"Starting {profile.title}")
        if not m.launch(profile):
            raise Stopped("Steam did not open the game. Start Steam first.")
        self._wait(lambda: m.window(profile.window) is not None, WINDOW_WAIT, "Waiting for the game's launcher",
                   "The game's launcher did not open.", game=False)
        opened = m.now()                                        # the game's window: first_key counts from here
        m.sleep(2)
        self._keys(profile.launcher)
        m.pointer_away()                                        # owner, 17-12-2026: no pointer over the game
        self.said.emit("Waiting for the main menu")
        self._pause(profile.menu_wait)
        folder = m.documents(profile)
        log = folder / profile.log if profile.log else folder / ".no-log"
        self._calm(log)
        text = _text(log)
        if profile.desktop and profile.desktop not in text:
            raise Stopped(f"The game did not see a desktop of {profile.desktop.replace('Resolution: ', '')}.")
        self._presentmon()
        counted = 0
        first = len(self.state["runs"])                         # the rows of the series so far
        need = COUNTED - sum(run["counts"] for run in self.state["runs"])
        plan = [False] * WARM_UP + [True] * need                # every start of the game warms up first
        for step, counts in enumerate(plan):
            run = first + step
            if step:
                now = m.board()
                self.checked.emit(start, now)
                if changed := board.changed(start, now):
                    raise Stopped(f"The board changed: {', '.join(changed)}.")
            began = m.now()
            starts, stops = self._counts(folder, log)
            warm = "" if counts else "Warm-up, does not count"
            m.pointer_away()
            self._record(run, "Running", "—", warm)
            self._calm(log)
            recording = m.record(profile.program)
            if not step and profile.first_key:
                self._pause(max(0.0, opened + profile.first_key - m.now()))
            route = (profile.to_benchmark if step == 0 else          # table 1 after the game's start
                     profile.again if step == 1 or not profile.later else profile.later)
            self._keys(route)
            if not self._started(folder, log, starts, route):
                self._record(run, "Waiting", "—", "Start the benchmark by hand")
                todo = f"The keys did not start the benchmark. {profile.by_hand or 'Start it in the game by hand.'}"
                self.hand.emit(todo)
                self._wait(lambda: self._counts(folder, log)[0] > starts, None, todo, "")    # as long as it takes
                self._record(run, "Running", "—", warm)
            self.said.emit(f"Run {run + 1}")
            span = [m.wall()]
            self._watch(run, lambda: self._counts(folder, log)[1] > stops)
            span.append(m.wall())
            m.end_recording()
            self.state["runs"][run].update(span=span, presentmon=recording.name if recording else "",
                                           frames=m.frames(recording) if recording else 0)
            shown = len(_text(log))
            result = self._result(folder, began)
            self._shown(log, shown)
            if wrong := games.differences(result, profile):
                self._record(run, "Refused", f"{result.average:.1f}", "Other settings")
                raise Stopped(f"The run had other settings: {', '.join(wrong)}.")
            if not counts:
                self._record(run, "Done", f"{result.average:.1f}", warm)
                if (frames := self.state["runs"][run]["frames"]) < MIN_FRAMES:
                    raise Stopped(f"PresentMon recorded {frames} frames of the warm-up. No run counts without its log.")
                values = m.measure(profile.program, *span)
                if missing := [name for name, value in values.items() if value == board.NONE]:
                    raise Stopped(f"The GPU driver's tool measured no {', '.join(missing)} in the warm-up. No run counts "
                                  "without them.")
            elif result.frametimes is None:
                self._record(run, "Done", f"{result.average:.1f}", "No frame times")
            else:
                copied = self._copy(result.frametimes)
                self.copied.append(copied)
                counted += 1
                self._record(run, "Done", f"{result.average:.1f}", "", counts=True, file=copied.name)
            if self.stopping:
                break
        self._quit()
        self._measure(first)
        return counted

    def _presentmon(self) -> None:
        """PresentMon records the game before a run starts (owner, 18-12-2026: Bazzite runs MangoHud beside the game,
        so Windows runs PresentMon). It records the main menu for a moment first."""
        m, profile = self.machine, self.profile
        self.said.emit("Checking PresentMon")
        log = m.record(profile.program, presentmon.MENU_SECONDS)
        if log is None:
            raise Stopped("PresentMon is missing. Install it with Win Quickfix's tools.")
        said = m.end_recording(presentmon.MENU_SECONDS + presentmon.STOP_WAIT)
        if m.frames(log) == 0:
            if presentmon.NO_RIGHTS in said:
                raise Stopped("PresentMon may not record. Turn on Performance Log Users in Win Quickfix, then sign out "
                              "and in again.")
            raise Stopped(f"PresentMon recorded no frames of {profile.title} at its main menu.")

    def _measure(self, first: int) -> None:
        """The GPU of each run of this game session, from the GPU driver's tool."""
        for row, run in enumerate(self.state["runs"][first:], first):
            if "span" in run:
                run["gpu"] = self.machine.measure(self.profile.program, *run["span"])
                self.measured.emit(row, run["gpu"])
        self._save(busy=True)

    def _watch(self, run: int, ended: Callable[[], bool]) -> None:
        """Until the run ends. It hung when it takes too long, or when the game uses no CPU time for a while."""
        m = self.machine
        ends = m.now() + RUN_WAIT
        used, since = m.cpu_time(self.profile.program), m.now()
        while not ended():
            self._check()
            now, cpu = m.now(), m.cpu_time(self.profile.program)
            if cpu is None:
                self._record(run, "Closed", "—", "The game closed")
                raise Stopped(f"{self.profile.title} closed during run {run + 1}. Resume goes on from here.")
            if cpu != used:
                used, since = cpu, now
            elif now - since >= STALL:
                self._hung(run, f"the game stood still for {STALL} s")
            if now >= ends:
                self._hung(run, f"it did not end in {RUN_WAIT // 60} minutes")
            m.sleep(POLL)

    def _hung(self, run: int, why: str) -> None:
        self.machine.kill(self.profile)
        self._record(run, "Hung", "—", why[0].upper() + why[1:])
        raise Stopped(f"Run {run + 1} hung: {why}. The game was ended. Resume goes on from here.")

    def _keys(self, steps) -> None:
        found = self.machine.focus(self.profile.window)
        if found:
            self._log(found)
        for name, wait in steps:
            self._check()
            if name == POINTER:
                self.machine.pointer_away()
                self._log("Pointer to the corner")
            else:
                sent = self.machine.press(name)
                self._log(f"Key {name}: {'sent' if sent else 'NOT sent'}, then {wait:g} s")
            self.machine.sleep(wait)

    def _counts(self, folder: Path, log: Path) -> tuple[int, int]:
        """How many runs began and ended: by the game's folder per run, or by its log's lines."""
        if self.profile.results:
            found = games.run_folders(folder / self.profile.results)
        else:
            text = _text(log)
            found = text.count(self.profile.started), text.count(self.profile.stopped)
        if found != self.seen:
            self._log(f"Runs begun {found[0]}, ended {found[1]}")
            self.seen = found
        return found

    def _started(self, folder: Path, log: Path, starts: int, keys) -> bool:
        """Whether the run started; its keys are pressed once more when it did not start soon. The second round gets a
        full START_WAIT of its own: it lasts longer than the first one's rest, so a run it started was never seen
        (18-12-2026)."""
        again = self.machine.now() + RETRY
        ends = self.machine.now() + START_WAIT
        while self.machine.now() < ends:
            if self._counts(folder, log)[0] > starts:
                return True
            self._alive()
            if again is not None and self.machine.now() >= again:
                again = None
                self._keys(keys)
                ends = self.machine.now() + START_WAIT
            self.machine.sleep(POLL)
        return False

    def _shown(self, log: Path, mark: int) -> None:
        """Until the results are on screen (17-12-2026: an R pressed before them was lost), and a moment more."""
        if self.profile.shown:
            ends = self.machine.now() + SHOWN_WAIT
            while self.profile.shown not in _text(log)[mark:] and self.machine.now() < ends:
                self._alive()
                self.machine.sleep(POLL)
        self.machine.sleep(self.profile.settle or SETTLE)

    def _result(self, folder: Path, began: float) -> games.Result:
        ends = self.machine.now() + RESULTS_WAIT
        per_run = bool(self.profile.results)
        while True:
            found = games.results(folder / self.profile.results if per_run else folder, began, per_run)
            if found:
                try:
                    return games.read_result(found[-1])
                except games.GameError:
                    pass                        # still being written
            if self.machine.now() >= ends:
                raise Stopped("The game wrote no results.")
            self.machine.sleep(POLL)

    def _copy(self, frametimes: Path) -> Path:
        """A frames.csv in a folder per run gets the name of a results file's twin, which Compare reads the game from:
        <program>_<host>_frametimes_<the folder's date>.csv."""
        self.runs.mkdir(parents=True, exist_ok=True)
        name = frametimes.name
        if self.profile.results:
            stamp = frametimes.parent.name.removeprefix("benchmark_")
            name = f"{Path(self.profile.program).stem}_{socket.gethostname()}{games.FRAMETIMES}{stamp}{frametimes.suffix}"
        target = self.runs / name
        shutil.copy2(frametimes, target)
        return target

    def _quit(self) -> None:
        self.said.emit(f"Quitting {self.profile.title}")
        self._keys(self.profile.quit)
        ends = self.machine.now() + QUIT_WAIT
        while self.machine.running(self.profile.program) and self.machine.now() < ends:
            self.machine.sleep(POLL)
        if self.machine.running(self.profile.program):
            self.said.emit(f"Quit {self.profile.title} yourself.")

    def _calm(self, log: Path) -> None:
        """Until the game's log shows no freeze for QUIET seconds (17-12-2026: keys pressed while the game stood
        still were lost), CALM_WAIT at most."""
        if not self.profile.frozen:
            return
        m = self.machine
        count, since, ends = _text(log).count(self.profile.frozen), m.now(), m.now() + CALM_WAIT
        while m.now() - since < QUIET and m.now() < ends:
            self._alive()
            now = _text(log).count(self.profile.frozen)
            if now != count:
                count, since = now, m.now()
                self.said.emit("Waiting for the game to stop freezing")
            m.sleep(POLL)

    def _check(self) -> None:
        if self.abandoned:
            self.machine.kill(self.profile)
            raise Stopped("Stopped by hand. The game was ended.")
        if self.cancelled:
            raise Stopped("Canceled.")

    def _pause(self, seconds: float) -> None:
        self._log(f"Wait {seconds:.1f} s")
        ends = self.machine.now() + seconds
        while self.machine.now() < ends:
            self._alive()
            self.machine.sleep(POLL)

    def _alive(self) -> None:
        self._check()
        if not self.machine.running(self.profile.program):
            raise Stopped(f"{self.profile.title} closed.")

    def _wait(self, ready: Callable[[], bool], seconds: float | None, doing: str, failed: str, game: bool = True) -> None:
        """Until *ready*, without an end when *seconds* is None; with *game* the game must run all the while."""
        self.said.emit(doing)
        ends = None if seconds is None else self.machine.now() + seconds
        while not ready():
            if ends is not None and self.machine.now() >= ends:
                raise Stopped(failed)
            if game:
                self._alive()
            else:
                self._check()
            self.machine.sleep(POLL)


# --- The saved series --------------------------------------------------------------------------------------------

def load(runs: Path) -> dict | None:
    try:
        state = json.loads((runs / STATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) and isinstance(state.get("runs"), list) else None


def save(runs: Path, state: dict) -> None:
    runs.mkdir(parents=True, exist_ok=True)
    temporary = runs / f".{STATE}"
    temporary.write_text(json.dumps(state, indent=1), encoding="utf-8")
    os.replace(temporary, runs / STATE)


def forget(runs: Path) -> None:
    (runs / STATE).unlink(missing_ok=True)


def left(state: dict) -> int:
    """The runs that count and are still to do."""
    return max(0, COUNTED - sum(run.get("counts", False) for run in state["runs"]))


def after_restart(runs: Path, machine: Machine) -> dict | None:
    """A series that was busy when the board restarted: its run is marked hung, and the kernel's last lines before
    the restart go to a file in the runs folder. The state with "restarted" naming that file; None otherwise."""
    state = load(runs)
    if not state or not state.get("busy") or state.get("boot") == machine.boot():
        return None
    for run in state["runs"]:
        if run["state"] in ("Running", "Waiting"):
            run.update(state="Hung", average="—", note="The board restarted")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H.%M.%S")
    report = runs / f"restart-{stamp}.txt"
    report.write_text(machine.last_boot_kernel() or "Windows keeps no lines of the boot before for this.\n",
                      encoding="utf-8")
    state.update(busy=False, restarted=report.name)
    save(runs, state)
    return state
