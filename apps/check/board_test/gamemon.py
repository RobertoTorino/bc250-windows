# SPDX-License-Identifier: GPL-3.0-or-later
"""The game monitor: the wrapper in a game's Steam launch options, as `<program> %command%`.

In a release the line is "<app folder>\\Win-Board-Test.exe" --gamemon %command%; in a checkout a python runs main()
with the app's and core's folders on its path (launch_line()). The Game details page shows the line with a Copy
pill.

It starts the game unchanged and, while the game or a process it started runs, samples into a CSV per session in
game-logs (gamecfg.LOG_DIR):

* the game's processes (core's processes: the game and every process under it) and their share of the CPU (their
  times from GetProcessTimes) and of the GPU (the GPU Engine counter of each of their processes)
* the CPU's load and clock, the memory free and the GPU's load as Task Manager has them (core's sensors)
* the GPU's clock, temperature, power and voltage, the fan, the TSI and board temperatures and the GPU's memory in
  use, from the driver's tool bc250kmd_cli.exe (telemetry 1 100 and dpm), as test 41 reads them
* the frame rate from PresentMon's console program, when it is there (Win Quickfix installs it): it records the
  game's own process to a CSV of its own, and the FPS of each sample comes from the frames since the one before.
  Without PresentMon, or when it records nothing, the session is recorded without FPS and the JSON says why.

When the game ends, a JSON beside the CSV holds the memory budget, the frame times' statistics (gamecheck) and what
Windows' event logs say about the time the game ran (core's gamelog.events). The length of every session goes into
games.ini, also when recording is off for the game. Nothing needs an administrator; a problem of the monitor never
stops the game. Options before the game's command: --interval=<seconds> overrides the game's setting."""

from __future__ import annotations

import csv
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from bc250_core import applog, gamelog, processes, sensors
from bc250_core.platform import NO_WINDOW, app_data, outside_bundle, private, suite_data
from bc250_core.steam import find_steam

from . import APP_ID, ROOT, SUITE, gamecfg, gamecheck, steamlines

FIELDS = ["elapsed_s", "fps", "game_cpu_pct", "game_gpu_pct", "cpu_pct", "gpu_pct", "sclk_mhz", "gpu_temp_c",
          "gpu_power_w", "vddgfx_mv", "vram_used_mib", "shared_used_mib", "fan_rpm", "tsi_c", "board_c",
          "cpu_mhz_avg", "mem_avail_mib"]
CLI = Path(os.environ.get("ProgramFiles") or r"C:\Program Files") / "amdgpu-wddm" / "tools" / "bc250kmd_cli.exe"
TOOLS = suite_data(SUITE) / "tools"         # where Win Quickfix puts the outside tools
PRESENTMON = "presentmon.exe"
PM_SESSION = "bc250-gamemon"                # PresentMon's trace session, stopped by name at the end
PM_PARTS = 4                                # PresentMon's logs of one session at most (a game that changes process)
PM_STOP_S = 5.0                             # how long PresentMon may take to end after its session is stopped
TOOL_TIMEOUT = 5
LOG_FILE = "gamemon.log"
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_PID = re.compile(r"^pid_(\d+)_")
_KV = re.compile(r"(\w+)=(\S+)")
_SMU_MV = re.compile(r"\bgfx (\d+) mV\b")        # "gfx 824 mV 500 MHz", or "gfx 824 mV no clock" at idle
_SHARED = re.compile(r"shared system (\d+)")

Run = Callable[..., subprocess.CompletedProcess]
log = applog.logger(APP_ID)


# --- The launch line --------------------------------------------------------------------------------------------

def _pythonw(python: Path) -> Path:
    """pythonw.exe beside *python*, so Steam's start opens no console window; else *python*."""
    windowless = python.with_name("pythonw.exe")
    return windowless if windowless.is_file() else python


def gamemon_prefix() -> str:
    """What goes before %command%: the app's program with --gamemon in a release, else a python that runs main()
    with the app's and core's folders on its path (Steam starts the line in the game's folder)."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" {steamlines.SWITCH}'
    import bc250_core
    core = Path(bc250_core.__file__).resolve().parent.parent
    code = (f"import sys; sys.path[:0] = [r'{ROOT}', r'{core}']; "
            f"from {steamlines.PACKAGE}.gamemon import main; sys.exit(main())")
    return f'"{_pythonw(Path(sys.executable))}" -c "{code}"'


def launch_line() -> str:
    return f"{gamemon_prefix()} %command%"


# --- The game's processes ---------------------------------------------------------------------------------------

class GameTree:
    """The game's process and every process under it, also one whose parent has ended (a launcher that starts the
    game and exits). Each process is known by its number and its program's name, so a reused number is not it."""

    def __init__(self, root: int, take: processes.Snapshot | None = None):
        self.take = take
        self.known: dict[int, str] = {}
        self.root = root
        self.alive: dict[int, str] = {}

    def update(self) -> dict[int, str]:
        """The game's processes now: number -> program's name."""
        try:
            listed = (self.take or processes.snapshot)()
        except OSError:
            return self.alive
        names = {pid: name for pid, _parent, name in listed}
        # An ended process stays a root: the processes it started still name it as their parent. A number another
        # program has now is not one.
        roots = [*([self.root] if self.root not in self.known else []),
                 *(pid for pid, name in self.known.items() if names.get(pid, name) == name)]
        self.alive = {}
        for pid in processes.tree(roots, lambda: listed):
            if pid in names and self.known.setdefault(pid, names[pid]) == names[pid]:
                self.alive[pid] = names[pid]
        return self.alive


def process_time(pid: int) -> int | None:
    """The CPU time of process *pid*, kernel and user, in 100 ns; None when Windows does not give it."""
    import ctypes
    from ctypes import wintypes
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only
    except AttributeError:
        return None
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        times = [wintypes.FILETIME() for _ in range(4)]     # created, exited, kernel, user
        if not kernel32.GetProcessTimes(wintypes.HANDLE(handle), *(ctypes.byref(t) for t in times)):
            return None
        return sum(t.dwHighDateTime << 32 | t.dwLowDateTime for t in times[2:])
    finally:
        kernel32.CloseHandle(wintypes.HANDLE(handle))


def engine_pid(name: str) -> int | None:
    """The process of a GPU Engine counter's instance (pid_1008_luid_..._eng_0_engtype_3D)."""
    found = _PID.match(name)
    return int(found[1]) if found else None


def gpu_by_process(engines: dict[str, float]) -> dict[int, float]:
    """Each process's busiest engine, in %."""
    per_engine: dict[int, dict[str, float]] = {}
    for name, value in engines.items():
        pid = engine_pid(name)
        if pid is not None:
            per_engine.setdefault(pid, {})[name] = value
    return {pid: float(sensors.gpu_load(values) or 0) for pid, values in per_engine.items()}


# --- The driver's tool ------------------------------------------------------------------------------------------

def kv(line: str) -> dict[str, str]:
    """The key=value pairs of one of the tool's lines."""
    return {m[1]: m[2] for m in _KV.finditer(line)}


def _float(values: dict[str, str], key: str) -> float | None:
    try:
        return float(values[key])
    except (KeyError, ValueError):
        return None


class DriverTool:
    """bc250kmd_cli.exe, the GPU driver's tool, which a user without an administrator may run: telemetry 1 100 gives
    the dpm, fan and vram lines of test 41, dpm the SMU's own voltage of the GPU, vram the shared memory's size."""

    def __init__(self, cli: Path = CLI, run: Run = subprocess.run):
        self.cli = cli
        self.run = run

    def lines(self, *args: str) -> list[str]:
        if not self.cli.is_file():
            return []
        try:
            done = self.run([str(self.cli), *args], capture_output=True, text=True, timeout=TOOL_TIMEOUT,
                            check=False, creationflags=NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            return []
        return (done.stdout or "").splitlines() if done.returncode == 0 else []

    def read(self) -> dict[str, float | None]:
        lines = self.lines("telemetry", "1", "100")
        dpm = kv(next((ln for ln in reversed(lines) if ln.startswith("dpm ")), ""))
        fan = kv(next((ln for ln in reversed(lines) if ln.startswith("fan ")), ""))
        vram = kv(next((ln for ln in reversed(lines) if ln.startswith("vram ")), ""))
        smu = next((m for ln in self.lines("dpm") if ln.startswith("smu metrics:") and (m := _SMU_MV.search(ln))),
                   None)
        return {"sclk_mhz": _float(dpm, "gfx_mhz"), "gpu_temp_c": _float(dpm, "temperature_c"),
                "gpu_power_w": _float(dpm, "power_w"), "gpu_busy_pct": _float(dpm, "busy_pct"),
                "vddgfx_mv": float(smu[1]) if smu else None,
                "vram_used_mib": _float(vram, "local_resident_mb"),
                "shared_used_mib": _float(vram, "aperture_resident_mb"),
                "fan_rpm": _float(fan, "rpm"), "tsi_c": _float(fan, "tsi_c"), "board_c": _float(fan, "board_c")}

    def budget(self) -> dict[str, float]:
        """The limits a session is judged against: the VRAM's (local_limit_mb) and the shared memory's (vram's
        sizes line), in MiB."""
        found: dict[str, float] = {}
        vram = kv(next((ln for ln in self.lines("telemetry", "1", "100") if ln.startswith("vram ")), ""))
        if limit := _float(vram, "local_limit_mb"):
            found["vram_total_mib"] = limit
        for line in self.lines("vram"):
            if line.startswith("sizes ") and (m := _SHARED.search(line)):
                found["shared_total_mib"] = int(m[1]) / 1048576
        return found


# --- The samples ------------------------------------------------------------------------------------------------

class Sampler:
    """One sample of the board and the game's share in it. Tests pass their own readers."""

    COUNTERS = ("cpu_base", "cpu_performance", "gpu_engine")

    def __init__(self, counters: sensors.Counters | None = None, cpu: sensors.CpuLoad | None = None,
                 ram: Callable[[], tuple[int, int] | None] = sensors.memory, driver: DriverTool | None = None,
                 times: Callable[[int], int | None] = process_time, cpus: int | None = None,
                 clock: Callable[[], float] = time.monotonic):
        self.counters = counters or sensors.Counters({k: sensors.COUNTERS[k] for k in self.COUNTERS})
        self.cpu = cpu or sensors.CpuLoad()
        self.ram = ram
        self.driver = driver or DriverTool()
        self.times = times
        self.cpus = cpus or os.cpu_count() or 1
        self.clock = clock
        self._last: tuple[float, dict[int, int]] | None = None
        self.gpu_users: dict[int, float] = {}      # each process's GPU share in the newest sample

    def _game_cpu(self, pids: list[int]) -> float | None:
        now = self.clock()
        times = {pid: t for pid in pids if (t := self.times(pid)) is not None}
        last, self._last = self._last, (now, times)
        if last is None or now <= last[0]:
            return None
        used = sum(t - last[1][pid] for pid, t in times.items() if pid in last[1] and t >= last[1][pid])
        return 100 * used / 1e7 / ((now - last[0]) * self.cpus)

    def sample(self, pids: list[int]) -> dict[str, float | None]:
        values = self.counters.values()
        reading = sensors.reading_from(values, self.cpu.read(), self.ram(), (None, None, None), None, None, [])
        self.gpu_users = gpu_by_process(values.get("gpu_engine", {}))
        game_gpu = [self.gpu_users[pid] for pid in pids if pid in self.gpu_users]
        driver = self.driver.read()
        busy = driver.pop("gpu_busy_pct")
        row: dict[str, float | None] = {
            "game_cpu_pct": self._game_cpu(pids), "game_gpu_pct": max(game_gpu) if game_gpu else None,
            "cpu_pct": reading.cpu_load, "gpu_pct": reading.gpu_load if reading.gpu_load is not None else busy,
            "cpu_mhz_avg": reading.cpu_mhz,
            "mem_avail_mib": (reading.ram[1] - reading.ram[0]) / 1048576 if reading.ram else None}
        row.update(driver)
        return row

    def close(self) -> None:
        self.counters.close()


# --- PresentMon -------------------------------------------------------------------------------------------------

def find_presentmon(tools: Path = TOOLS, which: Callable[[str], str | None] = shutil.which) -> Path | None:
    """PresentMon's console program as test 48's engine finds a tool: on PATH, else anywhere under the suite's
    tools folder."""
    if found := which("PresentMon.exe"):
        return Path(found)
    try:
        return next((p for p in sorted(tools.rglob("*.exe")) if p.name.lower() == PRESENTMON), None)
    except OSError:
        return None


def presentmon_said(data: bytes) -> str:
    """The line of PresentMon's console output that says what went wrong: its "error:" line, else its last line.
    PresentMon writes UTF-16 with a byte order mark when its output goes to a file."""
    bom = data.startswith((b"\xff\xfe", b"\xfe\xff"))
    text = data.decode("utf-16", "replace") if bom else data.decode("utf-8-sig", "replace")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return next((line for line in lines if line.lower().startswith("error:")), lines[-1] if lines else "")


def presentmon_argv(exe: Path, pid: int, output: Path) -> list[str]:
    """PresentMon recording process *pid* into *output*, with a session of the monitor's own, which an earlier one
    left running is stopped for (its README's options)."""
    return [str(exe), "--process_id", str(pid), "--output_file", str(output), "--no_console_stats",
            "--session_name", PM_SESSION, "--stop_existing_session"]


def stop_argv(exe: Path) -> list[str]:
    """PresentMon stopping the monitor's session by name, which ends the PresentMon that records in it."""
    return [str(exe), "--terminate_existing_session", "--session_name", PM_SESSION]


def fps_of(times: list[float]) -> float | None:
    """The frame rate of frame times in ms."""
    total = sum(times)
    return 1000 * len(times) / total if times and total > 0 else None


class FrameLog:
    """PresentMon recording the game's process that uses the GPU most, one log per process it records, in folder
    *folder* (game-logs\\frames). fps() gives the rate of the frames written since it was asked last. *note* says
    why there are no frames."""

    def __init__(self, exe: Path | None, folder: Path, stem: str, popen: Callable[..., subprocess.Popen] | None = None,
                 run: Run = subprocess.run):
        self.exe = exe
        self.folder = folder
        self.stem = stem
        self.popen = popen or subprocess.Popen
        self.run = run
        self.parts: list[Path] = []
        self.process: subprocess.Popen | None = None
        self.pid: int | None = None             # the game's process PresentMon records
        self._read = 0                          # bytes of the newest part read by fps()
        self._rest = ""
        self._header: list[str] | None = None
        self.note: str | None = None if exe else ("PresentMon is not installed. Win Quickfix installs it.")

    def follow(self, pid: int | None) -> None:
        """Records *pid* (the game's process that uses the GPU most), once PresentMon ended on the one before."""
        if self.exe is None or pid is None or len(self.parts) >= PM_PARTS:
            return
        if self.process is not None:
            if self.process.poll() is None:
                return
            self._ended()
            if pid == self.pid:
                return
        self.folder.mkdir(parents=True, exist_ok=True)
        output = self.folder / f"{self.stem}-{len(self.parts) + 1}.csv"
        output_text = output.with_suffix(".txt")
        try:
            with outside_bundle(), output_text.open("w", encoding="utf-8") as said:
                self.process = self.popen(presentmon_argv(self.exe, pid, output), stdin=subprocess.DEVNULL,
                                          stdout=said, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        except OSError as error:
            self.note = f"PresentMon did not start: {private(error.strerror or str(error))}"
            self.exe = None
            return
        log.info("PresentMon records process %s into %s", pid, private(output))
        self.pid = pid
        self.parts.append(output)
        self._read, self._rest, self._header = 0, "", None

    def _ended(self) -> None:
        """PresentMon ended: when it wrote no frames, what it said is the note."""
        if self.process is None or not self.parts:
            return
        code = self.process.returncode
        if not gamecheck.read_frame_times(self.parts[-1:]):
            try:
                said = presentmon_said(self.parts[-1].with_suffix(".txt").read_bytes())
            except OSError:
                said = ""
            self.note = (f"PresentMon ended with code {code} and recorded no frames. It needs an administrator or "
                         "the Performance Log Users group. Win Quickfix's Performance Log Users adds you to it."
                         + (f" It said: {private(said)}" if said else ""))
            log.info("PresentMon ended with code %s without frames", code)
        self.process = None

    def fps(self) -> float | None:
        """The frame rate of the frames PresentMon wrote since the call before; None without new frames."""
        if not self.parts:
            return None
        try:
            with self.parts[-1].open("rb") as fh:
                fh.seek(self._read)
                data = fh.read()
        except OSError:
            return None
        self._read += len(data)
        text = self._rest + data.decode("utf-8", errors="replace")
        lines = text.split("\n")
        self._rest = lines.pop()                # a line PresentMon is still writing
        if self._header is None and lines:
            self._header = [lines.pop(0)]
        return fps_of(gamecheck.frame_times((self._header or []) + lines)) if self._header else None

    def stop(self) -> None:
        """PresentMon's session stopped by name, PresentMon given PM_STOP_S to end, then ended."""
        if self.process is None or self.exe is None:
            return
        if self.process.poll() is None:
            try:
                with outside_bundle():
                    self.run(stop_argv(self.exe), capture_output=True, timeout=TOOL_TIMEOUT, check=False,
                             creationflags=NO_WINDOW)
            except (OSError, subprocess.SubprocessError):
                pass
            try:
                self.process.wait(timeout=PM_STOP_S)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self._ended()

    def frametime(self) -> gamecheck.Frametime | None:
        stats = gamecheck.frametime_stats(gamecheck.read_frame_times(self.parts))
        if stats is None and self.parts and self.note is None:
            self.note = f"PresentMon recorded fewer than {gamecheck.MIN_FRAMES} frames."
        return stats


# --- The game ---------------------------------------------------------------------------------------------------

def identify(command: list[str], environ: dict[str, str], games: list[steamlines.SteamGame]) -> tuple[str | None,
                                                                                                     str]:
    """The game's Steam appid (None for another game) and its title: the Steam game whose folder holds the program,
    else the appid in Steam's variables (SteamAppId, SteamGameId) where Steam set them; else the program's name."""
    program = Path(command[0])
    if game := steamlines.game_of(program, games):
        return game.appid, game.name
    for name in ("SteamAppId", "SteamGameId"):
        value = environ.get(name, "")
        if value.isdigit() and value != "0":
            return value, next((g.name for g in games if g.appid == value), program.stem)
    return None, program.stem


def _fmt(value: float | None) -> str:
    return f"{value:.1f}" if value is not None else ""


def parse_args(argv: list[str]) -> tuple[float | None, list[str] | None]:
    """(--interval's seconds or None, the game's command); None for the command when an option is wrong."""
    interval = None
    i = 0
    while i < len(argv) and argv[i].startswith("--"):
        arg = argv[i]
        if arg == steamlines.SWITCH:
            i += 1
            continue
        if not arg.startswith("--interval"):
            log.warning("gamemon: unknown option %r", arg)
            return None, None
        value = arg.partition("=")[2]
        if not value and i + 1 < len(argv):
            i += 1
            value = argv[i]
        try:
            interval = float(value)
        except ValueError:
            log.warning("gamemon: wrong --interval value %r", value)
            return None, None
        i += 1
    return interval, argv[i:]


def game_command(command: list[str]) -> list[str] | str:
    """The game's command for Popen: its words, or a single word that is no file as the whole command line (in case
    Steam passes the game's line as one)."""
    if len(command) == 1 and " " in command[0] and not Path(command[0]).is_file():
        return command[0]
    return command


def setup_log() -> None:
    applog.setup(APP_ID, app_data(APP_ID) / LOG_FILE, private=True)


def main(argv: list[str] | None = None) -> int:
    setup_log()
    interval_arg, command = parse_args(sys.argv[1:] if argv is None else argv)
    if not command:
        log.warning("gamemon: no game to start. Usage: %s --gamemon [--interval=<s>] %%command%%",
                    private(sys.executable))
        return 2
    try:
        with outside_bundle():
            game = subprocess.Popen(game_command(command))
    except OSError as error:
        log.warning("gamemon: could not start %s: %s", private(command[0]), error.strerror or error)
        return 127
    start, start_epoch = time.monotonic(), time.time()
    key, title = gamecfg.slug(Path(command[0]).stem), Path(command[0]).stem
    try:
        appid, title = identify(command, dict(os.environ), steamlines.installed_games(find_steam()))
        key = gamecfg.game_key(appid, title)
        cfg = gamecfg.remember(key, title)
    except Exception:                               # noqa: BLE001 (the game runs whatever went wrong)
        log.exception("gamemon: the game's settings could not be read")
        cfg = gamecfg.GameConfig(key, title)
    log.info("gamemon: %s started (%s)", title, key)
    try:
        if cfg.enabled:
            record(game, key, interval_arg or cfg.interval_s, start, start_epoch, Path(command[0]).name)
        else:
            log.info("gamemon: recording is off for %s", title)
        return game.wait()
    finally:
        try:
            gamecfg.add_runtime(key, title, time.monotonic() - start)
        except Exception:                           # noqa: BLE001
            log.exception("gamemon: the session's length was not written")


def record(game: subprocess.Popen, key: str, interval: float, start: float, start_epoch: float, program: str,
           sampler: Sampler | None = None, frames: FrameLog | None = None, tree: GameTree | None = None) -> Path | None:
    """Samples until the game and every process under it have ended; returns the session's CSV. A problem of the
    monitor ends the recording, never the game."""
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(start_epoch))
    path = gamecfg.LOG_DIR / f"bc250-game-{key}-{stamp}.csv"
    try:
        sampler = sampler or Sampler()
        frames = frames or FrameLog(find_presentmon(), gamecfg.LOG_DIR / "frames", path.stem)
        tree = tree or GameTree(game.pid)
        gamecfg.LOG_DIR.mkdir(parents=True, exist_ok=True)
        out = path.open("w", newline="", encoding="utf-8")
    except Exception:                               # noqa: BLE001
        log.exception("gamemon: monitoring is off; the game runs unmonitored")
        return None
    log.info("gamemon: recording to %s", private(path))
    try:
        writer = csv.DictWriter(out, fieldnames=FIELDS)
        writer.writeheader()
        out.flush()
        while True:
            if game.poll() is None:
                try:
                    game.wait(timeout=interval)
                except subprocess.TimeoutExpired:
                    pass
            else:
                time.sleep(interval)            # the game's own process ended, a process it started runs on
            pids = list(tree.update())
            if game.poll() is not None and not [pid for pid in pids if pid != game.pid]:
                break
            try:
                row = sampler.sample(pids)
                users = {pid: share for pid, share in sampler.gpu_users.items() if pid in pids and share > 0}
                frames.follow(max(users, key=users.get) if users else None)
                row["fps"] = frames.fps()
                row["elapsed_s"] = time.monotonic() - start
                writer.writerow({name: _fmt(row.get(name)) for name in FIELDS})
                out.flush()
            except Exception:                       # noqa: BLE001 (monitoring never stops the game)
                log.exception("gamemon: a sample failed")
    finally:
        out.close()
        try:
            frames.stop()
            write_summary(path, sampler, frames, start_epoch, program)
        except Exception:                           # noqa: BLE001 (the summary never breaks the end)
            log.exception("gamemon: no session summary")
        sampler.close()
    return path


def write_summary(path: Path, sampler: Sampler, frames: FrameLog, start_epoch: float, program: str,
                  events: Callable[..., list[str] | None] | None = None) -> dict:
    """The session's JSON: the limits, the frame times' statistics, why there are none, and the event logs."""
    end_epoch = time.time()
    budget = sampler.driver.budget()
    if ram := sampler.ram():
        budget["mem_total_mib"] = ram[1] / 1048576
    frametime = frames.frametime()
    summary: dict = {"start_epoch": start_epoch, "end_epoch": end_epoch, "duration_s": end_epoch - start_epoch,
                     "budget": budget, "frametime": asdict(frametime) if frametime else None,
                     "frame_logs": [p.name for p in frames.parts], "fps_note": None if frametime else frames.note,
                     "events": (events or gamelog.events)(start_epoch, end_epoch + gamelog.EVENTS_WAIT, program)}
    gamecheck.write_summary(path, summary)
    log.info("gamemon: session checks written to %s", private(gamecheck.summary_path(path)))
    return summary


if __name__ == "__main__":
    sys.exit(main())
