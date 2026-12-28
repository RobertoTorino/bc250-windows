# SPDX-License-Identifier: GPL-3.0-or-later
"""The Driver page's runs: our own scenes for the GPU driver (bc250bench.exe, native/bc250bench), five times each, kept by
driver build (owner, 28-12-2026). The scenes take turns, so what Windows does for a moment does not hit all runs of one.
The middle run counts: one of five was 3% slower for no reason we know (Windows on BC-250, 28-12-2026).

A scene that hangs the GPU ends in a blue screen on this driver, so bc250bench writes a marker before a scene and removes
it after. A marker that is there when the app starts names the scene the board went down in."""

from __future__ import annotations

import json
import logging
import os
import statistics
import subprocess
import threading
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from bc250_core import applog
from bc250_core.platform import NO_WINDOW
from bc250_core.sensors import DRIVER_CLI

from . import ROOT, board, frames, history

PROGRAM = "bc250bench.exe"
BUILT = Path("native") / "bc250bench" / "target" / "Release"     # where CMake puts it in a checkout
FOLDER = "driver"                       # in the runs folder: a file for each result
MARKER, FRAMES = "running.txt", "frames.txt"
RUNS, SECONDS, WARM_UP = 5, 20, 2       # runs of a scene, the seconds that count, and those before them
EXTRA = 60                              # s a run may take beside its scene before it is ended
CHANGED = 1.0                           # % from which a scene counts as faster or slower: five runs differ by less than 0.1%
BUCKET = 0.1                            # s: the graph has the slowest frame of each
BC250 = ("1002", "13FE")                # the BC-250's GPU, as the probe names it
# Settings that log every call or every draw: a run with one of them is no result
TRACES = ("AMDGPU_WDDM_DDI_TRACE", "BC250_DRAW_STATS", "BC250_DEFERRED_LOG")
MOVES = {"budget_mb"}                   # what the probe says differently from one moment to the next
MEASURED = {"clock": (4, 1), "load": (12, 10), "temp": (16, 1000), "power": (27, 1000)}     # the trace's column, and its unit


@dataclass(frozen=True)
class Scene:
    key: str                            # as bc250bench knows it
    name: str
    what: str
    size: tuple[str, int]               # bc250bench's own setting for how heavy it is


SCENES = (Scene("fill", "Heavy pixels", "Light, shadow and reflections", ("iterations", 2048)),
          Scene("draws", "Small draws", "Many separate objects, costs the processor", ("draws", 20000)))


class BenchError(RuntimeError):
    """Why there is no result, as the window says it."""


@dataclass
class Result:
    """All runs of the scenes on one driver build."""
    started: float
    board: dict[str, str]
    probe: dict[str, str]
    scenes: dict[str, list[dict[str, float]]] = field(default_factory=dict)     # each run's numbers
    lines: dict[str, list[list[float]]] = field(default_factory=dict)           # the middle run: second, ms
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
        return statistics.median(values) if values else None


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


def left_over(folder: Path) -> str:
    """The scene the board went down in, "" when the last one ended. The marker goes, so it is said once."""
    marker = folder / MARKER
    try:
        found = line("MARK: " + marker.read_text(encoding="utf-8"), "MARK") or {}
        marker.unlink()
    except OSError:
        return ""
    return next((scene.name for scene in SCENES if scene.key == found.get("scene")), "a scene")


def measured(trace: str) -> dict[str, float]:
    """The means of the driver tool's dpm trace, without the warm-up."""
    rows = [row.split(",") for row in trace.splitlines() if row[:1].isdigit()]
    rows = [row for row in rows if len(row) > 27 and WARM_UP * 1000 < int(row[0]) < (WARM_UP + SECONDS) * 1000]
    return {name: statistics.fmean(int(row[column]) / unit for row in rows) for name, (column, unit) in MEASURED.items()} if rows else {}


def slowest(times: list[float]) -> list[list[float]]:
    """[second, ms] of the slowest frame in each BUCKET."""
    found: dict[int, float] = {}
    at = 0.0
    for value in times:
        at += value
        bucket = int(at / 1000 / BUCKET)
        found[bucket] = max(found.get(bucket, 0.0), value)
    return [[round(bucket * BUCKET, 1), round(value, 2)] for bucket, value in found.items()]


class Tool:
    """bc250bench.exe and the driver's own tool. Tests use one of their own."""

    def __init__(self) -> None:
        self.running: subprocess.Popen | None = None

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

    def trace(self, seconds: int) -> Callable[[], str]:
        """The driver's tool writes the clock, the temperature and the power down for so long; the answer gives them."""
        try:
            started = subprocess.Popen([str(DRIVER_CLI), "dpm", "trace", str(seconds), "500"], stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, text=True, creationflags=NO_WINDOW)
        except OSError:
            return lambda: ""

        def end() -> str:
            try:
                return started.communicate(timeout=10)[0]
            except subprocess.TimeoutExpired:
                started.kill()
                return started.communicate()[0]
        return end

    def board(self) -> dict[str, str]:
        return board.read()


class Bench(QObject):
    """All runs of the scenes; its signals reach the window from its own thread."""

    running = pyqtSignal(str, int, int)         # the run that starts, how many are done, and of how many
    done = pyqtSignal(object, str)              # the result or None, and what to say

    def __init__(self, folder: Path, tool: Tool) -> None:
        super().__init__()
        self.folder, self.tool, self.stopping = folder, tool, False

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
            result = self._runs()
        except (BenchError, OSError) as error:
            text = str(error)
            applog.result(f"Driver: {text}", logging.ERROR)
            self.done.emit(None, text)
        else:
            self.done.emit(result, "" if result else "Stopped. Only a whole test is kept.")

    def _runs(self) -> Result | None:
        if problem := traced():
            raise BenchError(problem)
        self.folder.mkdir(parents=True, exist_ok=True)
        probe = line(self.tool.ask("--probe", seconds=EXTRA), "PROBE")
        if probe is None:
            raise BenchError(f"{PROGRAM} said nothing about the GPU.")
        if (probe.get("vendor"), probe.get("device")) != BC250:
            raise BenchError(f"The GPU is {probe.get('vendor')}:{probe.get('device')}, not the BC-250's.")
        result = Result(time.time(), self.tool.board(), probe)
        times: dict[str, list[list[float]]] = {scene.key: [] for scene in SCENES}
        for run in range(1, RUNS + 1):
            for scene in SCENES:
                if self.stopping:
                    return None
                self.running.emit(f"{scene.name}, run {run} of {RUNS}", sum(len(found) for found in times.values()), RUNS * len(SCENES))
                numbers, each = self._run(scene)
                result.scenes.setdefault(scene.key, []).append(numbers)
                times[scene.key].append(each)
                applog.result(f"Driver: {scene.name}, run {run}: {numbers['avg_fps']:.1f} FPS, GPU {numbers['gpu_ms']:.2f} ms, "
                              f"processor {numbers['cpu_ms']:.2f} ms.")
        result.lines = {key: slowest(frames.middle([one for one in found if one])) for key, found in times.items()}
        keep(self.folder, result)
        return result

    def _run(self, scene: Scene) -> tuple[dict[str, float], list[float]]:
        each = self.folder / FRAMES
        trace = self.tool.trace(SECONDS + WARM_UP)
        try:
            said = self.tool.ask("--scene", scene.key, f"--{scene.size[0]}", str(scene.size[1]), "--seconds", str(SECONDS),
                                 "--marker", str(self.folder / MARKER), "--frames", str(each), seconds=SECONDS + EXTRA)
        finally:
            values = measured(trace())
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


def verdict(changes: list[float | None]) -> str:
    """What it comes to, in one sentence."""
    known = [value for value in changes if value is not None]
    slower, faster = sum(value <= -CHANGED for value in known), sum(value >= CHANGED for value in known)
    if not known:
        return "The first result of this driver test"
    if not slower and not faster:
        return "The new driver is as fast as the other one"
    parts = [f"{word} in {count}" for word, count in (("slower", slower), ("faster", faster),
                                                      ("the same", len(known) - slower - faster)) if count]
    return f"Of {len(known)} parts, the new driver is " + " and ".join([", ".join(parts[:-1]), parts[-1]] if parts[1:] else parts)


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
    now = {key: new.value(scene.key, key) or 0.0 for key in ("frame_ms", "cpu_ms", "gpu_ms", "clock")}
    was = {key: old.value(scene.key, key) or 0.0 for key in now}
    cpu, gpu = now["cpu_ms"] - was["cpu_ms"], now["gpu_ms"] - was["gpu_ms"]
    rest = now["frame_ms"] - was["frame_ms"] - cpu - gpu
    most = max((cpu, gpu, rest), key=abs)
    if most == cpu:
        return (f"{scene.name}: the processor needs {now['cpu_ms']:.2f} ms for each picture, and it needed {was['cpu_ms']:.2f} ms. "
                "This points to the driver's Direct3D 12 part, not to the GPU's work.")
    if most == gpu:
        text = f"{scene.name}: the GPU needs {now['gpu_ms']:.2f} ms for each picture, and it needed {was['gpu_ms']:.2f} ms. "
        if now["clock"] and was["clock"] and abs(now["clock"] - was["clock"]) >= was["clock"] / 100:
            return text + f"Its clock was {now['clock']:.0f} MHz, and {was['clock']:.0f} MHz before. This points to the clock."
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
                   if (value := change(new, old, scene)) is not None and abs(value) >= CHANGED)
    if clear:
        lines.append(cause(new, old, clear[-1][2]))
        hit = [title for title, value in found.items() if value and value[1] and (value[0] < 0) == (clear[-1][3] < 0)]
        word = "slower" if clear[-1][3] < 0 else "faster"
        if hit:
            lines.append(f"{' and '.join(hit)} {'is' if len(hit) == 1 else 'are'} {word} too.")
        elif any(found.values()):
            lines.append(f"None of your games is clearly {word}.")
    else:
        lines.append("No part of the driver is clearly slower or faster.")
    if told := features(new, old):
        lines.append(f"The driver says something else about itself: {'; '.join(told)}.")
    return lines
