# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the lines come from, each a class with poll(now), which gives what is new since the call before. What it has to
remember over a restart is in *memory*, a dict the recorder keeps in its state. Nothing here changes anything on the
board. Windows' own events are in events.py and the sbl's start log in startlog.py.

A file in the user's folder is only read when it is really there: a link that leads somewhere else is left alone, since
the service may read everything and the lines can be read by the user."""

from __future__ import annotations

import ctypes
import json
import os
import re
import socket
import struct
import subprocess
import time as clock
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from bc250_core.platform import NO_WINDOW, SUITE
from bc250_core.sensors import DRIVER_CLI          # bc250kmd_cli.exe, the GPU driver's tool: its log command

from . import findings, windows
from .records import ERROR, INFO, KINDS, LEVELS, LONGEST, WARNING, Record, own

ONCE = 1 << 20                          # bytes read of one file at a time
PRINTED = 500                           # lines of an emulator's own output at a time: some print thousands a second
EMULATOR = "emulator.log"
STEPS, STEPS_OF = "win-game-benchmark-runs/steps.log", "Win Game Benchmark"      # each step of a benchmark series
DRAWN = 2000                            # lines of one program's drawing log at a time: a start gives some 350
_LINE = re.compile(r"^(\d\d-\d\d-\d{4} \d\d:\d\d:\d\d|\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3}) "
                   r"(DEBUG|INFO|WARNING|ERROR|CRITICAL) (.*)$")
# The form with the tags and the milliseconds (owner, 27-12-2026), beside the one above, which older apps still write
_TAGGED = re.compile(r"^(\d\d-\d\d-\d{4} \d\d:\d\d:\d\d\.\d{3}) Logwatch \| (DEBUG|INFO|WARNING|ERROR|CRITICAL) \| "
                     r"([^|]{1,60}) \| (.*)$")
_STEP = re.compile(r"^(\d\d-\d\d-\d{4} \d\d:\d\d:\d\d\.\d{3})  (.*)$")
_KIND = re.compile(rf"^(?:{'|'.join(KINDS)}) \| ")
_STARTED = re.compile(r"^(.{3,40}?) v?\d+\.\d+\.\d+ started\b")


def when(text: str) -> float:
    """The time in front of a line of our apps, in each of the ways they write it."""
    ours = "%d-%m-%Y %H:%M:%S.%f" if "." in text else "%d-%m-%Y %H:%M:%S"
    return datetime.strptime(text, ours if text[2] == "-" else "%Y-%m-%d %H:%M:%S,%f").timestamp()


def parts(line: str) -> tuple[float, int, str, str] | None:
    """The time, the level, the name ("" in the older form) and the text of a line's start; None for a line that goes on
    from the one before, or is no line of ours."""
    tagged = _TAGGED.match(line)
    match = tagged or _LINE.match(line)
    if not match:
        return None
    try:
        time = when(match[1])
    except ValueError:
        return None
    level = LEVELS.index(match[2]) if match[2] in LEVELS else INFO
    return (time, level, match[3].strip(), match[4]) if tagged else (time, level, "", match[3])


def name_of(app_id: str) -> str:
    """An app's name from its folder, until its own first line gives it: win-game-benchmark, Win Game Benchmark."""
    return " ".join(part.capitalize() for part in app_id.split("-"))


class AppLogs:
    """The logs of the suite's own apps, the portal and the dev apps (core's applog.py), and beside them what an emulator
    printed. *home*: the user's %LOCALAPPDATA%."""

    def __init__(self, home: Path, memory: dict) -> None:
        self.folder = home / SUITE
        self.places: dict[str, int] = memory.setdefault("places", {})       # how far each file was read
        self.names: dict[str, str] = memory.setdefault("names", {})         # an app's folder: its name

    def poll(self, now: float) -> list[Record]:
        found: list[Record] = []
        root = os.path.realpath(self.folder)
        try:
            folders = [entry for entry in os.scandir(self.folder) if entry.is_dir(follow_symlinks=False)]
        except OSError:
            return found
        for folder in folders:
            for file in (f"{folder.name}.log", EMULATOR, "rescue.log", "steps.log"):
                path = Path(folder.path, file)
                key = f"{folder.name}/{file}"
                if file == "steps.log" and key != STEPS:
                    continue
                try:
                    size = path.stat().st_size
                    if size == self.places.get(key, 0) or not os.path.realpath(path).startswith(root + os.sep):
                        continue
                    text = self._new(path, key, size)
                except OSError:
                    continue
                read = self._printed if file == EMULATOR else self._steps if key == STEPS else self._lines
                found += read(folder.name, text, now)
        return found

    def _new(self, path: Path, key: str, size: int) -> str:
        """What was written since the last look. A file that is shorter now has turned over: the rest is in <file>.1."""
        start, rest = self.places.get(key, 0), b""
        if size < start:
            older = path.with_name(path.name + ".1")
            if older.is_file() and older.stat().st_size >= start:
                with older.open("rb") as source:
                    source.seek(start)
                    rest = source.read(ONCE)
            start = 0
        with path.open("rb") as source:
            source.seek(start)
            data = source.read(ONCE)
        whole = data.rfind(b"\n") + 1                    # the last line can still be in the making
        self.places[key] = start + whole
        return (rest + data[:whole]).decode("utf-8", errors="replace")

    def _name(self, app_id: str) -> str:
        return self.names.get(app_id) or name_of(app_id)

    def _lines(self, app_id: str, text: str, now: float) -> list[Record]:
        entries: list[tuple[float, int, str, str]] = []
        for line in text.splitlines():
            if found := parts(line):
                entries.append(found)
                if started := _STARTED.match(_KIND.sub("", found[3])):
                    self.names[app_id] = started[1]
            elif line.strip():
                time, level, name, before = entries.pop() if entries else (now, INFO, "", "")
                entries.append((time, level, name, f"{before}\n{line}".strip("\n")[:LONGEST]))      # a traceback is one line
        return [own(name or self._name(app_id), level, body, time, findings.of_app(level, _KIND.sub("", body)))
                for time, level, name, body in entries]

    def _steps(self, _app_id: str, text: str, now: float) -> list[Record]:
        found = []
        for line in text.splitlines():
            if step := _STEP.match(line):
                try:
                    found.append(own(STEPS_OF, INFO, step[2], when(step[1])))
                except ValueError:
                    continue
        return found

    def _printed(self, app_id: str, text: str, now: float) -> list[Record]:
        name, lines = self._name(app_id), [line for line in text.splitlines() if line.strip()]
        found = []
        for line in lines[:PRINTED]:
            time, level, _name, body = parts(line) or (now, INFO, "", line)
            found.append(Record(time, level, "games", name, body))
        if len(lines) > PRINTED:
            found.append(Record(now, WARNING, "games", name, f"{len(lines) - PRINTED} more lines were printed at once and "
                                                             "are only in the emulator's own log."))
        return found


class WindowLines(AppLogs):
    """What the helper in the user's session writes about the windows (windows.py). *helper* starts it, and once more when it
    ended. The user can write in that file too, so nothing is taken from it but a time, a level and texts."""

    KEY = "windows"

    def __init__(self, home: Path, memory: dict, helper) -> None:
        super().__init__(home, memory)
        self.path, self.helper = windows.file(home), helper

    def poll(self, now: float) -> list[Record]:
        self.helper.keep(now)
        try:
            size = self.path.stat().st_size
            if size == self.places.get(self.KEY, 0) or not os.path.realpath(self.path).startswith(
                    os.path.realpath(self.folder) + os.sep):
                return []
            text = self._new(self.path, self.KEY, size)
        except OSError:
            return []
        found = []
        for line in text.splitlines():
            try:
                one = json.loads(line)
                time, level = float(one["time"]), int(one["level"])
                if 0 <= level < len(LEVELS) and 0 < time < now + 60:
                    found.append(Record(time, level, "system", str(one["name"])[:200], str(one["text"])[:LONGEST],
                                        str(one["finding"])[:160]))
            except (ValueError, KeyError, TypeError):
                continue
        return found

    def close(self) -> None:
        self.helper.stop()


class DriverLog:
    """The GPU driver's own log. It is in the memory only, 8192 lines, so it is gone after a crash: the lines are read
    through the driver's tool, which wants an administrator. A read takes about 55 ms."""

    _ROW = re.compile(r"^\s*(\d+)\s+(\d+\.\d+) (.*)$")

    def __init__(self, memory: dict, booted: Callable[[], float], cli: Path = DRIVER_CLI, run=subprocess.run) -> None:
        self.memory, self.booted, self.cli, self.run = memory, booted, cli, run

    def poll(self, now: float) -> list[Record]:
        if not self.cli.is_file():
            return []
        try:
            done = self.run([str(self.cli), "log"], capture_output=True, text=True, errors="replace", timeout=10,
                            creationflags=NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            return []
        rows = [(int(m[1]), float(m[2]), m[3].strip()) for line in (done.stdout or "").splitlines()
                if (m := self._ROW.match(line))]
        if done.returncode or not rows:
            return []
        number, seconds, _text = rows[-1]
        booted = self.booted()
        same = abs(self.memory.get("booted", 0) - booted) < 90 and number >= self.memory.get("last", -1)
        # The driver counts from its own start, a moment after Windows'. A line is never from later than now, so each
        # look brings that start closer.
        start = min(self.memory["start"], now - seconds) if same else now - seconds
        if start - booted < 130:                        # it writes at least every two minutes
            start = min(start, booted + 5)
        first = self.memory["last"] + 1 if same else 0
        self.memory.update(booted=booted, last=number, start=start)
        found = []
        before = first - 1
        for row, at, text in rows:
            if row < first:
                continue
            if row > before + 1 and same:
                found.append(Record(start + at, WARNING, "driver", findings.GPU,
                                    f"{row - before - 1} lines of the driver were lost: it wrote faster than they were read."))
            before = row
            level, finding = findings.of_driver(text)
            found.append(Record(start + at, level, "driver", findings.GPU, text, finding))
        return found


class DrawingLogs:
    """What the driver writes about each program that draws, while Record in Win GPU Driver is on: a file per program in
    amdgpu-wddm\\logs\\games. The driver's own log above says nothing about it (a white window on Windows on BC-250,
    29-12-2026). Its lines have no time: the ones of a program's start get the time in the file's name.

    While the program runs, the folder gives 0 bytes for its file, so the size comes from the open file."""

    _NAME = re.compile(r"^(.+)-(\d+)-(\d{8}T\d{6})Z\.log$")

    def __init__(self, folder: Path, memory: dict) -> None:
        self.folder = folder                            # %ProgramData%\amdgpu-wddm\logs\games
        self.places: dict[str, int] = memory.setdefault("drawing", {})

    def poll(self, now: float) -> list[Record]:
        found: list[Record] = []
        try:
            names = sorted(entry.name for entry in os.scandir(self.folder) if entry.is_file(follow_symlinks=False))
        except OSError:
            names = []
        for name in names:
            if match := self._NAME.match(name):
                try:
                    found += self._lines(name, match, now)
                except (OSError, ValueError):           # the driver has it closed off for a moment, or a name of another form
                    continue
        for gone in self.places.keys() - set(names):
            del self.places[gone]
        return found

    def _lines(self, name: str, match: re.Match, now: float) -> list[Record]:
        start = self.places.get(name, 0)
        with (self.folder / name).open("rb") as source:
            if source.seek(0, os.SEEK_END) <= start:
                return []
            source.seek(start)
            data = source.read(ONCE)
        whole = data.rfind(b"\n") + 1 or (len(data) if len(data) == ONCE else 0)
        self.places[name] = start + whole
        opened = datetime.strptime(match[3], "%Y%m%dT%H%M%S").replace(tzinfo=UTC).timestamp()
        time = now if start else opened
        lines = [line.rstrip() for line in data[:whole].decode("utf-8", errors="replace").splitlines() if line.strip()]
        found = [Record(time, findings.of_drawing(line), "driver", match[1], line[:LONGEST]) for line in lines[:DRAWN]]
        if len(lines) > DRAWN:
            found.append(Record(time, WARNING, "driver", match[1], f"{len(lines) - DRAWN} more lines were written at once and "
                                                                   "are only in the driver's own file."))
        return found


class CrashReports:
    """Windows Error Reporting's reports of the kernel: the blue screens and what Windows survived. Windows writes an event
    about the same old report every few hours, so the reports themselves are read, each once and with its own time."""

    FOLDERS = ("ReportQueue", "ReportArchive")

    def __init__(self, folder: Path, memory: dict) -> None:
        self.folder = folder                            # %ProgramData%\Microsoft\Windows\WER
        self.seen: list[str] = memory.setdefault("reports", [])

    def poll(self, _now: float) -> list[Record]:
        found, there = [], []
        for part in self.FOLDERS:
            try:
                names = os.listdir(self.folder / part)
            except OSError:
                continue
            for name in names:
                report = self.folder / part / name / "Report.wer"
                if not name.startswith("Kernel_") or name not in self.seen and not report.is_file():
                    continue                            # an app's crash is in the events; one in the making comes later
                there.append(name)
                if name not in self.seen and (record := self._report(report)):
                    found.append(record)
        self.seen[:] = there
        return found

    @staticmethod
    def _report(path: Path) -> Record | None:
        try:
            raw = path.read_bytes()
        except OSError:
            return None
        text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", errors="replace")
        values = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
        kind = values.get("EventType", "")
        if kind not in ("BlueScreen", "LiveKernelEvent"):
            return None
        try:
            code = int(values["Sig[0].Value"], 16)
            time = int(values["EventTime"]) / 1e7 - 11644473600         # Windows counts from 1601
        except (KeyError, ValueError):
            return None
        finding = findings.of_code(code, blue=kind == "BlueScreen")
        rest = " ".join(values.get(f"Sig[{n}].Value", "") for n in range(1, 5)).strip()
        return Record(time, finding.level, "system", finding.name, f"{kind} 0x{code:X} {rest}".strip(), finding.text)


class Limits:
    """What the counters say when something stays wrong for a while. Each is told once, and again after it was over."""

    HOT, FULL = 90, 0.95                # degrees, and the part of the memory in use
    BUSY, SLOW = 95, 1000               # % load of the GPU, and the MHz below which its clock is too low for that
    LASTS = {"hot": 10, "slow": 30, "full": 10}         # s
    FINDINGS = {"hot": "The chip is too hot", "slow": "The GPU clock stays low under load", "full": "The memory is almost full"}

    def __init__(self) -> None:
        self.since: dict[str, float] = {}
        self.told: set[str] = set()
        self.news: list[Record] = []

    def look(self, r, now: float) -> None:
        hottest = max((t for t in (r.cpu_temp, r.gpu_temp) if t is not None), default=0)
        wrong = {"hot": (hottest >= self.HOT, f"The chip is {hottest:.0f} degrees"),
                 "slow": (r.gpu_load is not None and r.gpu_mhz is not None and r.gpu_load >= self.BUSY and r.gpu_mhz < self.SLOW,
                          f"The GPU runs at {r.gpu_mhz} MHz with a load of {r.gpu_load or 0:.0f}%"),
                 "full": (bool(r.ram and r.ram[1]) and r.ram[0] >= self.FULL * r.ram[1],
                          "More than 95% of the memory is in use")}
        for key, (now_wrong, text) in wrong.items():
            if not now_wrong:
                self.since.pop(key, None)
                self.told.discard(key)
            elif now - self.since.setdefault(key, now) >= self.LASTS[key] and key not in self.told:
                self.told.add(key)
                self.news.append(Record(now, WARNING, "system", findings.BOARD, f"{text}, for {self.LASTS[key]} seconds already.",
                                        self.FINDINGS[key]))


# What Windows counts beside core's sensors, by the English names (any Windows language)
MORE = {
    "queue": r"\System\Processor Queue Length",         # threads ready to run, waiting for a CPU
    "commit": r"\Memory\Committed Bytes",
    "pagefile": r"\Paging File(_Total)\% Usage",
    "pages_in": r"\Memory\Pages Input/sec",             # pages read from the disk
    "gpu_shared": r"\GPU Adapter Memory(*)\Shared Usage",
    "disk_idle": r"\PhysicalDisk(_Total)\% Idle Time",
    "process": r"\Process(*)\% Processor Time",         # of one CPU, so above 100 for a program on several
}
NO_PROGRAM = {"_Total", "Idle"}


def busiest(programs: dict[str, float]) -> str:
    """The program with the most CPU time: its name only, without Windows' "#2" for a second copy."""
    found = [(value, name) for name, value in programs.items() if name not in NO_PROGRAM and value > 0]
    return re.sub(r"#\d+$", "", max(found)[1]).replace(",", " ") if found else ""


class Counters:
    """The load, the clocks, the temperatures, the memory, the drives and the busiest program, a line a second beside the
    day's lines. They are kept beside the lines, and not searched. New columns come at the end only: a day can have lines
    from before them (minutes.py)."""

    FIELDS = ("cpu_load", "cpu_mhz", "cpu_temp", "gpu_load", "gpu_mhz", "gpu_mv", "gpu_temp", "chip_watts", "nvme_temp")
    HEADER = "time," + ",".join(FIELDS) + ",vram_mib,ram_mib,read_bytes,written_bytes,down_bytes,up_bytes,fan_rpm"
    HEADER += ",queue,commit_mib,pagefile,pages_in,shared_mib,disk_busy,busiest"

    def __init__(self, sensors: Callable[[], object], more: Callable[[], object] | None = None) -> None:
        """*more* opens a reader of MORE's counters: core's Counters, or a test's."""
        self.open, self.sensors = sensors, None
        self.open_more, self.more = more, None
        self.limits = Limits()

    def line(self, now: float) -> str:
        if self.sensors is None:
            self.sensors = self.open()
            self.more = self.open_more() if self.open_more else None
        r = self.sensors.read()
        m = self.more.values() if self.more else {}
        self.limits.look(r, now)

        def pair(values, part: int, unit: int = 1):
            return None if not values or values[part] is None else round(values[part] / unit)
        values = [getattr(r, f) for f in self.FIELDS]
        values += [pair(r.vram, 0, 1 << 20), pair(r.ram, 0, 1 << 20), pair(r.disk, 0), pair(r.disk, 1), pair(r.net, 0),
                   pair(r.net, 1), r.fan.rpm if r.fan else None]

        def one(key: str) -> float | None:
            return next(iter(m[key].values()), None) if m.get(key) else None

        def whole(value: float | None, unit: int = 1) -> int | None:
            return None if value is None else round(value / unit)
        idle = one("disk_idle")
        values += [whole(one("queue")), whole(one("commit"), 1 << 20), whole(one("pagefile")), whole(one("pages_in")),
                   whole(sum(m["gpu_shared"].values()), 1 << 20) if m.get("gpu_shared") else None,
                   None if idle is None else round(max(0.0, min(100.0, 100 - idle))), busiest(m.get("process", {}))]
        stamp = datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S")
        return ",".join([stamp, *("" if v is None else str(v) for v in values)])

    def news(self) -> list[Record]:
        found, self.limits.news = self.limits.news, []
        return found

    def close(self) -> None:
        if self.sensors is not None:
            self.sensors.close()
            self.sensors = None
        if self.more is not None:
            self.more.close()
            self.more = None


class Network:
    """The connections of every program, a line when one opens and one when it is gone."""

    def __init__(self, connections: Callable[[], set[tuple]] | None = None, names: Callable[[], dict[int, str]] | None = None):
        self.connections, self.names = connections or tcp, names or programs
        self.before: dict[tuple, str] | None = None

    def poll(self, now: float) -> list[Record]:
        open_now = self.connections()
        known = self.before or {}
        names = self.names() if open_now - known.keys() else {}
        after = {c: known.get(c) or names.get(c[0], "an ended program") for c in open_now}
        found = [Record(now, INFO, "network", after[c], f"{after[c]} connected to {c[1]} port {c[2]}")
                 for c in sorted(after.keys() - known.keys())]
        found += [Record(now, INFO, "network", known[c], f"{known[c]} closed the connection to {c[1]} port {c[2]}")
                  for c in sorted(known.keys() - after.keys())]
        self.before = after
        return found


def programs() -> dict[int, str]:
    from bc250_core.processes import snapshot
    return {pid: name for pid, _parent, name in snapshot()}


def tcp() -> set[tuple]:
    """(process, address, port) of every open TCP connection that goes somewhere else (GetExtendedTcpTable)."""
    found: set[tuple] = set()
    api = ctypes.WinDLL("iphlpapi")
    for family, size, state_at, address_at, length, port_at, pid_at in (
            (socket.AF_INET, 24, 0, 12, 4, 16, 20), (socket.AF_INET6, 56, 48, 24, 16, 44, 52)):
        room = ctypes.c_ulong(0)
        api.GetExtendedTcpTable(None, ctypes.byref(room), False, int(family), 5, 0)     # TCP_TABLE_OWNER_PID_ALL
        buffer = ctypes.create_string_buffer(room.value + 4096)
        room.value = len(buffer)
        if api.GetExtendedTcpTable(buffer, ctypes.byref(room), False, int(family), 5, 0):
            continue
        data = buffer.raw
        for row in range(struct.unpack_from("<I", data)[0]):
            at = 4 + row * size
            if struct.unpack_from("<I", data, at + state_at)[0] != 5:                   # ESTABLISHED
                continue
            address = socket.inet_ntop(family, data[at + address_at:at + address_at + length])
            if address.startswith("127.") or address == "::1":
                continue
            port = struct.unpack_from(">H", data, at + port_at)[0]
            found.add((struct.unpack_from("<I", data, at + pid_at)[0], address, port))
    return found


def versions(home: Path) -> dict[str, str]:
    """What the board runs now: Windows, the GPU driver, the BIOS and the suite's apps."""
    import json
    import winreg

    def value(key: str, name: str) -> str:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as opened:
                return str(winreg.QueryValueEx(opened, name)[0]).strip()
        except OSError:
            return ""
    nt = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    found = {"Windows": f"{value(nt, 'CurrentBuild')}.{value(nt, 'UBR')}",
             "BIOS": value(r"HARDWARE\DESCRIPTION\System\BIOS", "BIOSVersion")}
    display = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    for number in range(8):
        if (version := value(rf"{display}\{number:04d}", "DriverVersion")) and value(rf"{display}\{number:04d}", "MatchingDeviceId"):
            found["GPU driver"] = f"{value(rf'{display}\{number:04d}', 'DriverDesc')} {version}"
            break
    try:
        apps = json.loads((home / SUITE / "portal" / "installed.json").read_text(encoding="utf-8"))
        found |= {str(key): str(tag) for key, tag in apps.items()}
    except (OSError, ValueError, AttributeError):
        pass
    return {key: text for key, text in found.items() if text.strip(". ")}


def booted() -> float:
    """When Windows started."""
    ticks = ctypes.windll.kernel32.GetTickCount64  # type: ignore[attr-defined]
    ticks.restype = ctypes.c_uint64
    return clock.time() - ticks() / 1000


__all__ = ["AppLogs", "Counters", "CrashReports", "DrawingLogs", "DriverLog", "ERROR", "Network", "WindowLines", "booted", "name_of", "programs", "tcp",
           "versions", "when"]
