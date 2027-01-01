# SPDX-License-Identifier: GPL-3.0-or-later
"""The Driver page's runs: our own scenes for the GPU driver (bc250bench.exe, native/bc250bench) and the well-known tests
(well_known.py), six times each, kept by driver build (owner, 28-12-2026). The scenes take turns, so what Windows does for a
moment does not hit all runs of one.
The first run of each warms up. The average of the other five counts, as no single run is the truth (owner, 29-12-2026).

A scene that hangs the GPU ends in a blue screen on this driver, so bc250bench writes a marker before a scene and removes
it after. A marker that is there when the app starts names the scene the board went down in."""

from __future__ import annotations

import json
import logging
import os
import re
import statistics
import subprocess
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from bc250_core import applog, kmd, processes
from bc250_core.platform import NO_WINDOW

from . import ROOT, board, frames, history, well_known
from .warm_up_logs import WarmUpLogs

PROGRAM = "bc250bench.exe"
BUILT = Path("native") / "bc250bench" / "target" / "Release"     # where CMake puts it in a checkout
FOLDER = "driver"                       # in the runs folder: a file for each result
MARKER, FRAMES = "running.txt", "frames.txt"
TESTING = "testing.txt"                 # there while a test runs: Logwatch Service does no log check then (recorder.DRIVER_TEST)
RUNS, FIRST = 6, 1                      # runs of a scene, and how many of them warm up first and do not count (owner, 29-12-2026)
SECONDS, WARM_UP = 20, 2                # of a run: the seconds that count, and those before them
EXTRA = 60                              # s a run may take beside its scene before it is ended
CHANGED = 1.0                           # % from which a scene counts as faster or slower, when the scene has no other number
AUTOMATIC = 2                           # a service's Start in the registry: 3 is by hand, 4 is off
BUCKET = 0.1                            # s: the graph has the slowest frame of each
BC250 = ("1002", "13FE")                # the BC-250's GPU, as the probe names it
# Settings that log every call or every draw: a run with one of them is no result
TRACES = ("AMDGPU_WDDM_DDI_TRACE", "BC250_DRAW_STATS", "BC250_DEFERRED_LOG")
# Programs that take memory and time from a run: their processes, and the service of each. The service of 3DMark stays when
# 3DMark closes (Windows on BC-250, 28-12-2026). An update can let Windows start one by itself again (owner, 29-12-2026)
OTHERS = {"Steam": (re.compile(r"steam(webhelper)?\.exe"), "steamservice.exe", "Steam Client Service"),
          "3DMark": (re.compile(r"3dmark.*\.exe"), "fmsisvc.exe", "Futuremark SystemInfo Service")}
OURS = "scenes"                         # our own six, beside the keys of well_known.TESTS
ALL = (OURS, well_known.GEEKBENCH, well_known.STEEL)      # in this order: 3DMark leaves a service behind, which slows our scenes
MOVES = {"budget_mb"}                   # what the probe says differently from one moment to the next
MEASURED = {"clock": "mhz", "load": "busy_avg", "temp": "temperature", "power": "chip_watts"}     # the governor's value of each
TRACE_EVERY = 0.5                       # s between two questions to the GPU driver during a scene
Trace = list[tuple[int, kmd.Governor]]  # the ms since the trace began, and the governor's answer then


@dataclass(frozen=True)
class Scene:
    key: str                            # as bc250bench knows it
    name: str
    what: str
    size: tuple[str, int]               # bc250bench's own setting for how heavy it is
    load: int = 0                       # s before it draws
    clear: float = CHANGED              # % from which it counts as faster or slower

    @property
    def length(self) -> int:
        """The seconds one run takes."""
        return self.load + WARM_UP + SECONDS + 1


SCENES = (Scene("fill", "Heavy pixels", "Light, shadow and reflections", ("iterations", 2048)),
          # The same driver gave 171 to 189 FPS at different moments, cause unknown (Windows on BC-250, 29-12-2026). The wiki
          # has the measurements: docs/apps/benchmark.md, "Why Small draws has a limit of 10%"
          Scene("draws", "Small draws", "Many separate objects, costs the processor", ("draws", 20000), clear=10.0),
          Scene("shapes", "Shapes", "Millions of triangles", ("triangles", 150_000_000)),
          # Five runs differed by 1.5% (Windows on BC-250, 28-12-2026), more than those of the others
          Scene("textures", "Textures", "More than fits in the video memory", ("megabytes", 9600), load=5, clear=2.0),
          Scene("smoke", "Calculations", "Smoke and water, worked out by the GPU", ("steps", 160)),
          Scene("effects", "New effects", "The first time a game shows something", ("effects", 1500), load=13))


class BenchError(RuntimeError):
    """Why there is no result, as the window says it."""


@dataclass
class Result:
    """All runs of the scenes on one driver build."""
    started: float
    board: dict[str, str]
    probe: dict[str, str]
    scenes: dict[str, list[dict[str, float]]] = field(default_factory=dict)     # the numbers of each run that counts
    warm_up: dict[str, dict[str, float]] = field(default_factory=dict)          # and of the first run; {} in an older result
    lines: dict[str, list[list[float]]] = field(default_factory=dict)           # the middle run: second, ms
    # The well-known tests, by well_known.TESTS' keys: the scores of each run that counts, those of the warm-up, and the pages with
    # the results, the warm-up's first
    known: dict[str, list[dict[str, int]]] = field(default_factory=dict)
    known_warm_up: dict[str, dict[str, int]] = field(default_factory=dict)
    pages: dict[str, list[str]] = field(default_factory=dict)
    versions: dict[str, str] = field(default_factory=dict)                      # of the programs of these tests; {} in an older one
    times: list[list[float]] = field(default_factory=list)                      # from when to when it ran; [] in an older result
    name: str = ""                                                              # its file

    @property
    def driver(self) -> str:
        return self.board.get("GPU driver", board.NONE)

    @property
    def build(self) -> str:
        """The driver's own file: two builds can have one version."""
        return self.board.get("Driver file", board.NONE)

    def value(self, scene: str, key: str) -> float | None:
        values = [run[key] for run in self.scenes.get(scene, []) if key in run]
        return statistics.fmean(values) if values else None

    def scores(self, test: str, part: str = well_known.TOTAL) -> list[int]:
        """Of each run that counts. A run whose parts could not be read has the total only."""
        return [run[part] for run in self.known.get(test, []) if part in run]

    def score(self, test: str, part: str = well_known.TOTAL) -> float | None:
        values = self.scores(test, part)
        return statistics.fmean(values) if values else None


def seconds(chosen: Iterable[str]) -> int:
    """How long a test of *chosen* takes."""
    return RUNS * sum(sum(scene.length for scene in SCENES) if key == OURS else well_known.test(key).length for key in chosen)


def program() -> Path:
    """Beside the package in a release, in CMake's folder in a checkout."""
    return next((path for path in (ROOT / PROGRAM, ROOT / BUILT / PROGRAM) if path.is_file()), ROOT / PROGRAM)


def line(text: str, kind: str) -> dict[str, str] | None:
    """The key=value pairs of the last "<kind>: ..." line of *text*, None when it has none."""
    for one in reversed(text.splitlines()):
        if one.startswith(f"{kind}: "):
            return dict(pair.split("=", 1) for pair in one[len(kind) + 2:].split() if "=" in pair)
    return None


def traced(environment=os.environ) -> str:
    """Why a run would be no result; "" when nothing stands in its way."""
    on = [name for name in TRACES if environment.get(name)]
    return f"{', '.join(on)} is set, which slows the driver down. Remove it and restart the app." if on else ""


def in_the_way(names: list[str], automatic: Callable[[str], bool], chosen: Iterable[str] = ALL) -> str:
    """What has to stop before a test of *chosen*, by the *names* of the processes that run; "" when nothing does.
    *automatic* says whether Windows starts a service by itself. Steel Nomad needs 3DMark's own service."""
    running = {name.lower() for name in names}
    said = [f"Close {program} first." for program, (match, _service, _name) in OTHERS.items()
            if any(match.fullmatch(name) for name in running)]
    for program, (_match, service, name) in OTHERS.items():
        if service in running and not (program == "3DMark" and OURS not in chosen):
            said.append(f"Windows starts the service of {program} by itself now, so it runs after a restart too." if automatic(name)
                        else f"The service of {program} still runs. Restart Windows and leave {program} closed.")
    return " ".join(said)


def left_over(folder: Path) -> str:
    """The scene the board went down in, "" when the last one ended. The marker goes, so it is said once."""
    marker = folder / MARKER
    try:
        found = line("MARK: " + marker.read_text(encoding="utf-8"), "MARK") or {}
        marker.unlink()
    except OSError:
        return ""
    return next((scene.name for scene in SCENES if scene.key == found.get("scene")), "a scene")


def measured(trace: Trace, load: int = 0) -> dict[str, float]:
    """The means of the GPU driver's answers during a scene, without the scene's *load* and the warm-up. A value the
    driver had no reading of is left out."""
    start = load + WARM_UP
    rows = [found for at, found in trace if start * 1000 < at < (start + SECONDS) * 1000]
    values = {name: [value for found in rows if (value := getattr(found, field)) is not None]
              for name, field in MEASURED.items()}
    return {name: statistics.fmean(found) for name, found in values.items() if found}


def slowest(times: list[float]) -> list[list[float]]:
    """[second, ms] of the slowest frame in each BUCKET."""
    found: dict[int, float] = {}
    at = 0.0
    for value in times:
        at += value
        bucket = int(at / 1000 / BUCKET)
        found[bucket] = max(found.get(bucket, 0.0), value)
    return [[round(bucket * BUCKET, 1), round(value, 2)] for bucket, value in found.items()]


def starts_itself(service: str) -> bool:
    """Whether Windows starts *service* by itself. False when it is not installed."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"SYSTEM\CurrentControlSet\Services\{service}") as key:  # type: ignore[attr-defined]
            return int(winreg.QueryValueEx(key, "Start")[0]) <= AUTOMATIC  # type: ignore[attr-defined]
    except (ImportError, OSError, ValueError):
        return False


class Tool:
    """bc250bench.exe and the GPU driver's readings. Tests use one of their own."""

    def __init__(self) -> None:
        self.running: subprocess.Popen | None = None
        self.desk = well_known.Desk()

    def ask(self, *arguments: str, seconds: float) -> str:
        """What bc250bench prints. BenchError with its own words when it fails."""
        try:
            self.running = subprocess.Popen([str(program()), *arguments], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                            text=True, creationflags=NO_WINDOW)
        except OSError as error:
            raise BenchError(f"{PROGRAM} did not start: {error.strerror or error}.") from error
        try:
            said, _ = self.running.communicate(timeout=seconds)
        except subprocess.TimeoutExpired as error:
            self.running.kill()
            self.running.communicate()
            raise BenchError(f"{PROGRAM} did not end in {seconds:.0f} seconds.") from error
        if self.running.returncode:
            errors = [one[7:] for one in said.splitlines() if one.startswith("ERROR: ")]
            raise BenchError(f"The driver test failed: {errors[-1]}." if errors else
                             f"{PROGRAM} ended with {self.running.returncode}.")
        return said

    def trace(self, seconds: int) -> Callable[[], Trace]:
        """The clock, the load, the temperature and the power, asked of the GPU driver itself every TRACE_EVERY seconds for
        so long, on a thread; the answer ends it and gives them."""
        found: Trace = []
        stop = threading.Event()

        def sample() -> None:
            driver, began = kmd.Driver(), time.monotonic()
            while (at := time.monotonic() - began) < seconds:
                if (now := driver.governor()) is not None:
                    found.append((round(at * 1000), now))
                if stop.wait(TRACE_EVERY):
                    break
            driver.close()
        thread = threading.Thread(target=sample, name="driver-trace", daemon=True)
        thread.start()

        def end() -> Trace:
            stop.set()
            thread.join(10)
            return list(found)
        return end

    def in_the_way(self, chosen: Iterable[str]) -> str:
        return in_the_way([detail.name for detail in processes.details()], starts_itself, chosen)

    def installed(self, key: str) -> bool:
        return key == OURS or self.desk.installed(key)

    def version_of(self, key: str) -> str:
        return self.desk.version(key)

    def known(self, key: str) -> well_known.SteelNomad | well_known.Geekbench:
        return well_known.runner(key, self.desk)

    def logs(self, folder: Path) -> WarmUpLogs:
        return WarmUpLogs(folder)

    def board(self) -> dict[str, str]:
        return board.read()


class Bench(QObject):
    """All runs of the *chosen* tests; its signals reach the window from its own thread."""

    running = pyqtSignal(str, int, int, int)    # the run that starts, how many are done, of how many, and the seconds left
    done = pyqtSignal(object, str)              # the result or None, and what to say

    def __init__(self, folder: Path, tool: Tool, chosen: Iterable[str] = ALL) -> None:
        super().__init__()
        self.folder, self.tool, self.stopping = folder, tool, False
        self.chosen = [key for key in ALL if key in set(chosen)]
        self.total = RUNS * sum(len(SCENES) if key == OURS else 1 for key in self.chosen)
        self.finished, self.left = 0, seconds(self.chosen)

    def start(self, threaded: bool = True) -> None:
        if threaded:
            threading.Thread(target=self.work, daemon=True).start()
        else:
            self.work()

    def stop(self) -> None:
        """After this run: a scene that is cut off can leave the driver with work."""
        self.stopping = True

    def work(self) -> None:
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            (self.folder / TESTING).write_text("", encoding="utf-8")
            try:
                result = self._runs()
            finally:
                (self.folder / TESTING).unlink(missing_ok=True)
        except (BenchError, well_known.KnownError, OSError) as error:
            text = str(error)
            applog.result(f"Driver: {text}", logging.ERROR)
            self.done.emit(None, text)
        else:
            self.done.emit(result, "" if result else "Stopped. Only a whole test is kept.")

    def _runs(self) -> Result | None:
        if problem := traced():
            raise BenchError(problem)
        probe = line(self.tool.ask("--probe", seconds=EXTRA), "PROBE")
        if probe is None:
            raise BenchError(f"{PROGRAM} said nothing about the GPU.")
        if (probe.get("vendor"), probe.get("device")) != BC250:
            raise BenchError(f"The GPU is {probe.get('vendor')}:{probe.get('device')}, not the BC-250's.")
        result = Result(time.time(), self.tool.board(), probe)
        logs = self.tool.logs(self.folder)
        logs.begin()
        try:
            for key in self.chosen:
                if not (self._scenes(result, logs) if key == OURS else self._known(key, result, logs)):
                    return None
                result.times = [[result.started, time.time()]]
                keep(self.folder, result)               # each whole test counts, also when a later one fails
        finally:
            logs.end()
        return result

    def _next(self, name: str, run: int, takes: int) -> str:
        """Tells which run starts, and gives its name."""
        called = "warm-up" if run < FIRST else f"run {run - FIRST + 1}"
        self.running.emit(f"{name}, {called}" + ("" if run < FIRST else f" of {RUNS - FIRST}"), self.finished, self.total, self.left)
        self.finished += 1
        self.left -= takes
        return called

    def _scenes(self, result: Result, logs: WarmUpLogs) -> bool:
        """False when the user stopped it."""
        times: dict[str, list[list[float]]] = {scene.key: [] for scene in SCENES}
        for run in range(RUNS):
            if run <= FIRST:
                logs.turn(run < FIRST)
            for scene in SCENES:
                if self.stopping:
                    return False
                called = self._next(scene.name, run, scene.length)
                numbers, each = self._run(scene)
                if run < FIRST:
                    result.warm_up[scene.key] = numbers
                else:
                    result.scenes.setdefault(scene.key, []).append(numbers)
                    times[scene.key].append(each)
                applog.result(f"Driver: {scene.name}, {called}: {numbers['avg_fps']:.1f} FPS, GPU {numbers['gpu_ms']:.2f} ms, "
                              f"processor {numbers['cpu_ms']:.2f} ms.")
        result.lines = {key: slowest(frames.middle([one for one in found if one])) for key, found in times.items()}
        return True

    def _known(self, key: str, result: Result, logs: WarmUpLogs) -> bool:
        """A test keeps nothing until all its runs are done. Its program closes after the warm-up too: one that started with
        the driver's logs on can keep writing them."""
        test, runner = well_known.test(key), self.tool.known(key)
        found: list[dict[str, int]] = []
        pages: list[str] = []
        version = self.tool.version_of(key)
        try:
            for run in range(RUNS):
                if self.stopping:
                    return False
                if (now := self.tool.version_of(key)) != version:
                    raise BenchError(f"{test.name} was updated during the test, from {version or 'an unknown version'} to "
                                     f"{now or 'an unknown version'}. Press Play again.")
                called = self._next(test.name, run, test.length)
                if run < FIRST:
                    logs.turn(True)
                scores, page = runner.run()
                if run < FIRST:
                    runner.close()
                    logs.turn(False)
                found.append(scores)
                pages += [page] * bool(page)
                applog.result(f"Driver: {test.name}, {called}: {scores[well_known.TOTAL]} points.")
        finally:
            runner.close()
        result.known_warm_up[key], result.known[key], result.pages[key] = found[0], found[FIRST:], pages
        if version:
            result.versions[key] = version
        return True

    def _run(self, scene: Scene) -> tuple[dict[str, float], list[float]]:
        each = self.folder / FRAMES
        trace = self.tool.trace(scene.load + WARM_UP + SECONDS)
        try:
            said = self.tool.ask("--scene", scene.key, f"--{scene.size[0]}", str(scene.size[1]), "--seconds", str(SECONDS),
                                 "--marker", str(self.folder / MARKER), "--frames", str(each), seconds=SECONDS + EXTRA)
        finally:
            values = measured(trace(), scene.load)
        found = line(said, "BENCH")
        if found is None:
            raise BenchError(f"{PROGRAM} gave no result for {scene.name}.")
        numbers = {key: float(value) for key, value in found.items() if key not in ("scene", "api")}
        try:
            listed = [float(one) for one in each.read_text(encoding="utf-8").split()]
            each.unlink()
        except (OSError, ValueError):
            listed = []                                 # the numbers count without the graph
        return {**numbers, **values}, listed


# --- The results, a file each ---------------------------------------------------------------------------------------

def keep(folder: Path, result: Result) -> None:
    result.name = time.strftime("%Y-%m-%d_%H.%M.%S", time.localtime(result.started)) + ".json"
    record = asdict(result)
    del record["name"]
    (folder / result.name).write_text(json.dumps(record), encoding="utf-8", newline="\n")


def load(folder: Path) -> list[Result]:
    """Every result, the newest last."""
    found = []
    for path in sorted(folder.glob("*.json")):
        try:
            found.append(Result(**json.loads(path.read_text(encoding="utf-8")), name=path.name))
        except (OSError, ValueError, TypeError) as error:
            applog.once(f"The driver result {path.name} could not be read: {error}")
    return found


def filled(one: Result | None, results: list[Result]) -> Result | None:
    """*one*, with the tests it does not have from the newest of *results* on the same driver build: a user can run one test at a
    time. Their times go along, to find the logs of that time."""
    if one is None:
        return None
    whole = replace(one, times=list(one.times or [[one.started, one.started + seconds([OURS])]]))
    for before in reversed(results):
        if before is one or (before.driver, before.build) != (one.driver, one.build):
            continue
        used = False
        if before.scenes and not whole.scenes:
            whole.scenes, whole.warm_up, whole.lines, used = before.scenes, before.warm_up, before.lines, True
        for key in before.known.keys() - whole.known.keys():
            whole.known = {**whole.known, key: before.known[key]}
            whole.known_warm_up = {**whole.known_warm_up, key: before.known_warm_up.get(key, {})}
            whole.pages = {**whole.pages, key: before.pages.get(key, [])}
            whole.versions = {**whole.versions, **({key: before.versions[key]} if key in before.versions else {})}
            used = True
        if used:
            whole.times += before.times or [[before.started, before.started + seconds([OURS])]]
    return whole


def pair(results: list[Result], baseline: str) -> tuple[Result | None, Result | None]:
    """The newest result and the one it is compared with, each with every test of its driver build. With two tests of one
    build, a test that was not run again is not compared with itself."""
    old = other(results, baseline)
    if not results or old is None:
        return filled(results[-1] if results else None, results), None
    new, at = results[-1], results.index(old)
    same = (new.driver, new.build) == (old.driver, old.build)
    return filled(new, results[at + 1:] if same else results), filled(old, results[:at + 1] if same else results)


def other(results: list[Result], baseline: str) -> Result | None:
    """What the newest result is compared with: the baseline, else the newest one of another driver build."""
    if not results:
        return None
    new = results[-1]
    if chosen := next((one for one in results[:-1] if one.name == baseline), None):
        return chosen
    return next((one for one in reversed(results[:-1]) if (one.driver, one.build) != (new.driver, new.build)), None)


# --- The comparison -------------------------------------------------------------------------------------------------

def change(new: Result, old: Result | None, scene: Scene) -> float | None:
    """How much faster the scene is in %, minus for slower. None without an old result of the same scene."""
    if old is None or any(new.value(scene.key, key) != old.value(scene.key, key) for key in ("version", scene.size[0])):
        return None
    a, b = old.value(scene.key, "avg_fps"), new.value(scene.key, "avg_fps")
    return 100 * (b - a) / a if a and b else None


def updated(new: Result, old: Result, test: str) -> bool:
    """Whether two versions of a well-known test made the scores. An older result does not say its version."""
    return bool(new.versions.get(test) and old.versions.get(test)) and new.versions[test] != old.versions[test]


def score_change(new: Result | None, old: Result | None, test: str, part: str = well_known.TOTAL) -> float | None:
    """How much higher the score of a well-known test is in %, minus for lower. None without it on both, and when the test itself
    was updated between them."""
    if new is None or old is None or updated(new, old, test):
        return None
    a, b = old.score(test, part), new.score(test, part)
    return 100 * (b - a) / a if a and b else None


def told(value: float) -> str:
    return f"{abs(value):.1f}% {'faster' if value > 0 else 'slower'}"


def from_known(new: Result, old: Result) -> list[str]:
    """What the well-known tests say, for Where to look: the clear changes of their totals, and Geekbench's largest two parts."""
    said = [f"{test.name} is {told(value)}." for test in well_known.TESTS
            if (value := score_change(new, old, test.key)) is not None and abs(value) >= test.clear]
    hits = sorted(((abs(value) / part.clear, f"{part.name} is {told(value)}") for test in well_known.TESTS for part in test.parts
                   if (value := score_change(new, old, test.key, part.name)) is not None and abs(value) >= part.clear), reverse=True)
    if hits:
        said.append(f"In Geekbench, {' and '.join(text for _much, text in hits[:2])}.")
    return said


def verdict(changes: dict[Scene, float | None], scores: dict[well_known.Known, float | None] | None = None) -> str:
    """What it comes to, in one sentence. The well-known tests have it when our own scenes cannot be compared."""
    seen = {scene: value for scene, value in changes.items() if value is not None}
    slower = sum(value <= -scene.clear for scene, value in seen.items())
    faster = sum(value >= scene.clear for scene, value in seen.items())
    if not seen:
        found = [f"{told(value) if abs(value) >= test.clear else 'the same'} in {test.name}"
                 for test, value in (scores or {}).items() if value is not None]
        return f"The new driver is {' and '.join(found)}" if found else "The first result of this driver test"
    if not slower and not faster:
        return "The new driver is as fast as the other one"
    parts = [f"{word} in {count}" for word, count in (("slower", slower), ("faster", faster),
                                                      ("the same", len(seen) - slower - faster)) if count]
    return f"Of {len(seen)} parts, the new driver is " + " and ".join([", ".join(parts[:-1]), parts[-1]] if parts[1:] else parts)


def features(new: Result, old: Result) -> list[str]:
    """What the driver says differently about itself."""
    return [f"{key.replace('_', ' ')} {old.probe.get(key, 'not there')}, now {new.probe.get(key, 'not there')}"
            for key in sorted((old.probe.keys() | new.probe.keys()) - MOVES) if old.probe.get(key) != new.probe.get(key)]


def moved(new: Result, old: Result) -> list[str]:
    """What else of the board changed. Then a difference need not be the driver's."""
    return [f"{name} {old.board[name]}, now {new.board[name]}" for name in old.board
            if name not in ("GPU driver", "Driver file", *board.UNCHANGING) and name in new.board and old.board[name] != new.board[name]]


def cause(new: Result, old: Result, scene: Scene) -> str:
    """Where the time of a scene went that is clearly slower or faster. It points to a place and proves nothing."""
    now = {key: new.value(scene.key, key) or 0.0 for key in ("frame_ms", "cpu_ms", "gpu_ms", "move_ms", "make_ms", "clock")}
    was = {key: old.value(scene.key, key) or 0.0 for key in now}
    cpu, gpu = now["cpu_ms"] - was["cpu_ms"], now["gpu_ms"] - was["gpu_ms"]
    move = now["move_ms"] - was["move_ms"]
    make = now["make_ms"] - was["make_ms"]
    rest = now["frame_ms"] - was["frame_ms"] - cpu - gpu - move - make
    most = max((cpu, gpu, move, make, rest), key=abs)
    if scene.key == "effects" and most in (cpu, make):          # a driver translates in either: as it is made, or at its first use
        return (f"{scene.name}: the driver needs {now['cpu_ms'] + now['make_ms']:.1f} ms to translate a new effect, and it needed "
                f"{was['cpu_ms'] + was['make_ms']:.1f} ms. This points to how the driver translates shaders.")
    if most == cpu:
        return (f"{scene.name}: the processor needs {now['cpu_ms']:.2f} ms for each picture, and it needed {was['cpu_ms']:.2f} ms. "
                "This points to the driver's Direct3D 12 part, not to the GPU's work.")
    if most == move:
        return (f"{scene.name}: the driver needs {now['move_ms']:.2f} ms for each picture to make the next textures ready, and it "
                f"needed {was['move_ms']:.2f} ms. This points to how the driver manages the video memory.")
    if most == gpu:
        text = f"{scene.name}: the GPU needs {now['gpu_ms']:.2f} ms for each picture, and it needed {was['gpu_ms']:.2f} ms. "
        if now["clock"] and was["clock"] and abs(now["clock"] - was["clock"]) >= was["clock"] / 100:
            return text + f"Its clock was {now['clock']:.0f} MHz, and {was['clock']:.0f} MHz before. This points to the clock."
        if scene.key == "textures":
            return text + "Its clock is the same. This points to where the driver keeps the textures that do not fit."
        return text + "Its clock is the same. This points to the code the driver makes for the GPU."
    return (f"{scene.name}: the processor and the GPU need about the same time as before. The difference is in the wait between them. "
            "This points to how the driver hands over the work.")


def games(new: Result, old: Result | None, series: list[history.Series]) -> dict[str, tuple[float, bool] | None]:
    """How much each game's newest series on the new driver differs in % from its newest on the old one, and whether that is
    more than its runs differ. None without a series on both."""
    def averages(title: str, result: Result) -> list[float]:
        found = [one for one in series if one.game == title and one.system == frames.WINDOWS and _same(one.board, result)]
        for one in sorted(found, key=lambda one: one.started, reverse=True):
            values = [float(run["average"]) for run in one.runs if run["counts"] and _number(run["average"])]
            if values:
                return values
        return []

    def _same(values: dict[str, str], result: Result) -> bool:
        if values.get("Driver file") and result.build != board.NONE:
            return values["Driver file"] == result.build
        return values.get("GPU driver") == result.driver and (old is None or old.driver != new.driver)
    titles = dict.fromkeys(one.game for one in series if one.system == frames.WINDOWS)
    return {title: frames.difference(averages(title, old), averages(title, new)) if old else None for title in titles}


def _number(text: str) -> bool:
    try:
        return float(text) > 0
    except ValueError:
        return False


def look(new: Result, old: Result | None, found: dict[str, tuple[float, bool] | None]) -> list[str]:
    """The text of Where to look."""
    if old is None:
        return ["There is nothing to compare with yet. After a new driver, press Play again. This page then shows what became "
                "faster or slower."]
    lines = [f"The board was not the same: {'; '.join(changed)}. So a difference need not come from the driver."
             for changed in [moved(new, old)] if changed]
    clear = sorted((abs(value), scene.name, scene, value) for scene in SCENES
                   if (value := change(new, old, scene)) is not None and abs(value) >= scene.clear)
    if clear:
        lines.append(cause(new, old, clear[-1][2]))
        hit = [title for title, value in found.items() if value and value[1] and (value[0] < 0) == (clear[-1][3] < 0)]
        word = "slower" if clear[-1][3] < 0 else "faster"
        if hit:
            lines.append(f"{' and '.join(hit)} {'is' if len(hit) == 1 else 'are'} {word} too.")
        elif any(found.values()):
            lines.append(f"None of your games is clearly {word}.")
    elif new.scenes and old.scenes:
        lines.append("No part of the driver is clearly slower or faster.")
    lines += from_known(new, old)
    lines += [f"{test.name} was updated from {old.versions[test.key]} to {new.versions[test.key]}, so its scores are not compared."
              for test in well_known.TESTS if updated(new, old, test.key)]
    if said := features(new, old):
        lines.append(f"The driver says something else about itself: {'; '.join(said)}.")
    return lines
