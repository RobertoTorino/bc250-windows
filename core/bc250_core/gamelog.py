# SPDX-License-Identifier: GPL-3.0-or-later
"""The emulator log of a game manager's play mode (owner, 28-11-2026: everything needed for debugging, in one
place). What the emulator writes to its own log goes to the app's emulator
log (applog.EMULATOR_LOG), which the View logs tab shows beside the app's own. Lines of the play mode's own stand
before it, what the game ran with, and after it, how it ended. Every line has the time and a level (INFO, WARNING or
ERROR), as the app's own log, and the user's folders written as Windows writes them for anyone (platform.private),
so no user name is in it. No serial number or network address is read. The file turns over at 1 MB with three older
ones kept, as the app's own log does.

The emulators on Windows write their own log file, anew each time they start (Xenia's --log_file, shadPS4's
log/shad_log.txt). feed() copies what is new in it while the game runs, and once more at the end.

What is read before the game, all from what Windows reports: the computer's name, the board and its BIOS (the
registry's HARDWARE\\DESCRIPTION\\System\\BIOS, read only), the processor and the version of Windows, the
controllers SDL sees, every monitor with its mode, and the memory left. After the game: the exit code, the time it
ran, the memory left and what Windows' event logs say about the time it ran: a display driver that stopped and
recovered, memory that ran out, and a crash of the emulator's program. A start without an end line was ended from
outside, with the play mode (the out-of-memory case): the next start says so first, with the event logs of that time.
It says nothing while the emulator's program still runs from that start. Standard library only."""

from __future__ import annotations

import os
import platform as python_platform
import re
import subprocess
import time
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path

from . import processes
from .applog import DATE, KEPT, MAX_BYTES
from .platform import Screen, private, screens
from .processes import Snapshot

RUNNING = "emulator.running"            # beside the log while a game runs: when it started
EVENTS_MAX = 30                         # lines of the event logs at most
TIMEOUT = 10                            # s for one question to the event logs
EVENTS_WAIT = 1.0                       # s after the end before the event logs are read
NO_WINDOW = 0x08000000                  # CREATE_NO_WINDOW
# What the event logs say when a game is ended from outside, by log: (the provider, its event IDs). Display 4101:
# a display driver stopped responding and recovered (a GPU hang); Resource-Exhaustion-Detector 2004: Windows ran low
# on virtual memory. Application Error 1000 and Windows Error Reporting 1001 are asked for the emulator's program.
SYSTEM_EVENTS = (("Display", (4101,)), ("Microsoft-Windows-Resource-Exhaustion-Detector", (2004,)))
CRASH_EVENTS = (("Application Error", (1000,)), ("Windows Error Reporting", (1001,)))
_ERROR = re.compile(r"^(error|fatal|critical)[: ]|segmentation fault|core dumped|assertion .*failed|abort(ed)?[: ]"
                    r"|terminate called|^!>|<(error|critical)>")
_WARNING = re.compile(r"^warn(ing)?[: ]|failed|cannot |could not|unable to|^w>|<warning>")
# An error report as KytyPS5-Native prints it: the line that opens it, and the " in <source file>:<line>" that ends it.
_REPORT, _REPORT_END = "--- error ---", re.compile(r"^ in .+:[0-9]+$")

Run = Callable[..., subprocess.CompletedProcess]


def level(line: str) -> tuple[str, str]:
    """(the level, the line) of what the emulator wrote: ERROR for a line that starts with error, fatal or critical
    or tells of a crash, WARNING for one that starts with warning or tells of something that failed, INFO for the
    rest. Xenia's own marks (!> and w>) and shadPS4's (<Error>, <Critical>, <Warning>) count too. Its own "ERROR:"
    or "WARNING:" in front goes."""
    lower = line.lower().strip()
    found = "ERROR" if _ERROR.search(lower) else "WARNING" if _WARNING.search(lower) else "INFO"
    if re.match(r"^(error|fatal|critical|warn|warning): *", lower):
        line = re.sub(r"^[A-Za-z]+: *", "", line.strip())
    return found, line


def exit_text(status: int, stopped: bool = False) -> tuple[str, str]:
    """(the level, how it ended): INFO for 0 or a game the play mode closed, ERROR for one of Windows' error codes
    (0xC0000005 and the like: a crash), WARNING for any other code."""
    code = status & 0xFFFFFFFF
    if code >= 0xC0000000:
        return "ERROR", f"exit code 0x{code:08X}"
    return ("INFO" if status == 0 or stopped else "WARNING"), f"exit code {status}"


# --- What Windows reports -----------------------------------------------------------------------------------------

def _registry(path: str, *names: str) -> list[str]:
    """Values under HKEY_LOCAL_MACHINE\\*path*, read only, "" for one that is not there."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            found = []
            for name in names:
                try:
                    found.append(str(winreg.QueryValueEx(key, name)[0]).strip())
                except OSError:
                    found.append("")
            return found
    except (ImportError, OSError):
        return [""] * len(names)


def board() -> str:
    """The computer's name, its board and its BIOS, as Windows has them (no serial number)."""
    vendor, product, bios, date = _registry(r"HARDWARE\DESCRIPTION\System\BIOS", "BaseBoardManufacturer",
                                            "BaseBoardProduct", "BIOSVersion", "BIOSReleaseDate")
    name = os.environ.get("COMPUTERNAME", "") or python_platform.node()
    given = " ".join(part for part in (vendor, product) if part) or "not given"
    return f"{name or 'no name'}, {given}, BIOS {bios or 'not given'} of {date or 'not given'}."


def processor() -> str:
    """The processor Windows names, its threads and the version of Windows."""
    name = _registry(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")[0]
    version = python_platform.version() or "not known"
    return f"{name or 'not given'}, {os.cpu_count() or '?'} threads, Windows {version}."


def memory() -> tuple[int, int, int, int] | None:
    """(MiB available, MiB in all, MiB of the page file free, MiB of it in all), None off Windows."""
    try:
        import ctypes

        class Status(ctypes.Structure):          # MEMORYSTATUSEX
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                        ("available", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                        ("page_free", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                        ("virtual_free", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]
        status = Status()
        status.length = ctypes.sizeof(Status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]
            return None
    except (AttributeError, OSError):
        return None
    mib = 1 << 20
    swap_total = max(0, status.page_total - status.total) // mib    # the commit limit holds the memory too
    swap_free = min(swap_total, max(0, status.page_free - status.available) // mib)
    return status.available // mib, status.total // mib, swap_free, swap_total


def memory_line(when: str, read: Callable[[], tuple[int, int, int, int] | None] = memory) -> str:
    found = read()
    if found is None:
        return ""
    free, total, swap_free, swap = found
    return f"Memory {when}: {free} MiB of {total} MiB available, page file {swap_free} MiB of {swap} MiB free."


def own_mode(screen: Screen | None) -> str:
    """What a monitor says of itself, after its line: ", the name (MAK), preferred mode 3840x2160 at 60 Hz"."""
    if screen is None:
        return ""
    name = f"{screen.name} ({screen.maker})" if screen.name and screen.maker else screen.name or screen.maker
    mode = f"preferred mode {screen.width}x{screen.height}" if screen.width and screen.height else ""
    if mode and screen.hz:
        mode += f" at {screen.hz:.2f}".rstrip("0").rstrip(".") + " Hz"
    return "".join(f", {part}" for part in (name, mode) if part)


def monitors() -> list[str]:
    """Every monitor Windows shows the desktop on, by its adapter's output, with the graphics card's name and the
    mode: "\\\\.\\DISPLAY1 (the card): 1920x1080 at 60 Hz". Then its own name, maker and preferred mode, where Windows
    gives them."""
    try:
        import ctypes
        from ctypes import wintypes

        class Device(ctypes.Structure):          # DISPLAY_DEVICEW
            _fields_ = [("cb", wintypes.DWORD), ("name", wintypes.WCHAR * 32), ("string", wintypes.WCHAR * 128),
                        ("flags", wintypes.DWORD), ("id", wintypes.WCHAR * 128), ("key", wintypes.WCHAR * 128)]

        class Mode(ctypes.Structure):            # DEVMODEW, the display fields
            _fields_ = [("name", wintypes.WCHAR * 32), ("spec", wintypes.WORD), ("driver", wintypes.WORD),
                        ("size", wintypes.WORD), ("extra", wintypes.WORD), ("fields", wintypes.DWORD),
                        ("x", ctypes.c_long), ("y", ctypes.c_long), ("orientation", wintypes.DWORD),
                        ("fixed", wintypes.DWORD), ("color", ctypes.c_short), ("duplex", ctypes.c_short),
                        ("y_res", ctypes.c_short), ("tt", ctypes.c_short), ("collate", ctypes.c_short),
                        ("form", wintypes.WCHAR * 32), ("logpixels", wintypes.WORD), ("bits", wintypes.DWORD),
                        ("width", wintypes.DWORD), ("height", wintypes.DWORD), ("dflags", wintypes.DWORD),
                        ("frequency", wintypes.DWORD), ("rest", wintypes.DWORD * 8)]
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return []
    try:
        known = {screen.device: screen for screen in screens()}
    except (AttributeError, OSError):
        known = {}
    found = []
    index = 0
    device = Device()
    device.cb = ctypes.sizeof(Device)
    while user32.EnumDisplayDevicesW(None, index, ctypes.byref(device), 0):
        index += 1
        if not device.flags & 0x1:               # DISPLAY_DEVICE_ATTACHED_TO_DESKTOP
            continue
        mode = Mode()
        mode.size = ctypes.sizeof(Mode)
        if user32.EnumDisplaySettingsW(device.name, -1, ctypes.byref(mode)):     # ENUM_CURRENT_SETTINGS
            found.append(f"{device.name} ({device.string}): {mode.width}x{mode.height} at {mode.frequency} Hz"
                         + own_mode(known.get(device.name)))
        device = Device()
        device.cb = ctypes.sizeof(Device)
    return found


def _when(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def event_query(providers: Sequence[tuple[str, Sequence[int]]], since: float, until: float,
                program: str = "") -> str:
    """The event logs' XPath for *providers* between two times; with *program*, only events that name it."""
    names = " or ".join(f"(Provider[@Name='{name}'] and ({' or '.join(f'EventID={n}' for n in ids)}))"
                        for name, ids in providers)
    query = (f"*[System[({names}) and TimeCreated[@SystemTime>='{_when(since)}' and "
             f"@SystemTime<='{_when(until)}']]")
    return query + (f" and EventData[Data='{program}']]" if program else "]")


def parse_events(xml: str) -> list[str]:
    """Each event of wevtutil's XML as one line: when (local time), its provider and ID, and its data. Words, not
    Windows' own message, which is in the language Windows has."""
    lines = []
    for match in re.finditer(r"<Event\b.*?</Event>", xml, re.DOTALL):
        try:
            event = ElementTree.fromstring(match.group(0))
        except ElementTree.ParseError:
            continue
        space = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}
        provider = event.find("e:System/e:Provider", space)
        number = event.findtext("e:System/e:EventID", "", space)
        created = event.find("e:System/e:TimeCreated", space)
        data = [d.text.strip() for d in event.findall("e:EventData/e:Data", space) if d.text and d.text.strip()]
        stamp = ""
        if created is not None:
            try:
                stamp = datetime.fromisoformat(created.get("SystemTime", "").replace("Z", "+00:00")[:26]
                                               + "+00:00").astimezone().strftime(DATE)
            except ValueError:
                stamp = ""
        name = provider.get("Name", "") if provider is not None else ""
        if (name, number) == ("User32", "1074"):        # who asked for a restart. The rest has the user's account and the PC's name
            asked = re.search(r"([^\\/]+\.exe)\b", data[0], re.IGNORECASE) if data else None
            data = [f"{asked[1]} asked for it" if asked else "asked for by a program"]
        lines.append(f"{stamp} {name} event {number}: {', '.join(data[:8])}".strip())
    return lines


def events(since: float, until: float, program: str = "", run: Run = subprocess.run) -> list[str] | None:
    """The event logs' lines about the time a game ran, at most EVENTS_MAX: the System log's (SYSTEM_EVENTS) and
    the Application log's crashes of *program*. None when the event logs cannot be read."""
    asked = [("System", event_query(SYSTEM_EVENTS, since, until))]
    if program:
        asked.append(("Application", event_query(CRASH_EVENTS, since, until, program)))
    found: list[str] = []
    for log, query in asked:
        try:
            done = run(["wevtutil", "qe", log, f"/q:{query}", "/f:xml", f"/c:{EVENTS_MAX}"], capture_output=True,
                       text=True, timeout=TIMEOUT, check=False, creationflags=NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            return None
        if done.returncode != 0:
            return None
        found += parse_events(done.stdout or "")
    return found[:EVENTS_MAX]


# --- The log ------------------------------------------------------------------------------------------------------

# What Steam passes on to a game it starts about controllers (SDL's hints): the controllers SDL leaves out, and its
# virtual controller (vendor 28DE) allowed or not. The emulator log names them, so a start from Steam shows what Steam
# on Windows does (owner, 07-12-2026: Steam's virtual controller must not stand in for our own).
STEAM_PAD_VARIABLES = ("SDL_GAMECONTROLLER_IGNORE_DEVICES", "SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT",
                       "SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD")


def steam_line(environ: dict[str, str]) -> str:
    """One line: whether Steam started the game (it sets SteamGameId) and its controller variables, or none."""
    if not environ.get("SteamGameId"):
        return "Steam: not started from Steam."
    found = [f"{name}={environ[name]}" for name in STEAM_PAD_VARIABLES if environ.get(name)]
    return "Steam: started from Steam. " + (f"Controllers: {', '.join(found)}." if found
                                             else "It set no controller variables.")


class GameLog:
    """The emulator log *path* of one game in the play mode. *name*: the emulator's name; *own_log*: the file the
    emulator writes its log to; *own_logs*: in its place, the files it may write its log to (shadPS4's log per game):
    the newest written since the start is copied in, and kept; *program*: its program's file name, as the event logs
    name a crash of it; *build*: the build in use; *title*: the game's title. begin() before the start, feed() while
    it runs, end() after."""

    def __init__(self, path: Path, name: str, own_log: Path | None = None, program: str = "", build: str = "",
                 title: str = "", clock: Callable[[], float] = time.time,
                 facts: Callable[[], list[tuple[str, str]]] | None = None,
                 read_events: Callable[[float, float, str], list[str] | None] | None = None,
                 read_memory: Callable[[], tuple[int, int, int, int] | None] = memory,
                 sleep: Callable[[float], None] = time.sleep,
                 own_logs: Callable[[], Sequence[Path]] | None = None, environ: dict[str, str] | None = None,
                 take: Snapshot | None = None):
        self.path, self.name, self.own_log, self.program = path, name, own_log, program
        self.own_logs = own_logs
        self.environ = os.environ if environ is None else environ
        self.build, self.title, self.clock = build, title, clock
        self.facts = facts or (lambda: [("INFO", f"Board: {board()}"), ("INFO", f"Processor: {processor()}")]
                               + [("INFO", f"Display {line}.") for line in monitors()])
        self.read_events = read_events or (lambda since, until, program: events(since, until, program))
        self.read_memory = read_memory
        self.sleep = sleep
        self.take = take                # Windows' list of processes, or the one a test gives
        self.started = 0.0
        self.position = 0
        self.partial = ""
        self.report = False             # inside an error report of the emulator
        self.ok = True                  # False when the log cannot be written: the game runs all the same

    def note(self, kind: str, text: str) -> None:
        """One line in the app's form, the user's folders hidden."""
        self._write([f"{time.strftime(DATE)} {kind} {private(text)}"])

    def _write(self, lines: list[str]) -> None:
        if not self.ok or not lines:
            return
        try:
            with self.path.open("a", encoding="utf-8") as file:
                file.write("".join(line + "\n" for line in lines))
        except OSError:
            self.ok = False

    def _turn_over(self) -> None:
        """At 1 MB the file goes to emulator.log.1, with three older ones kept."""
        try:
            if self.path.stat().st_size < MAX_BYTES:
                return
        except OSError:
            return
        try:
            self.path.with_name(f"{self.path.name}.{KEPT}").unlink(missing_ok=True)
            for n in range(KEPT - 1, 0, -1):
                older = self.path.with_name(f"{self.path.name}.{n}")
                if older.exists():
                    older.replace(self.path.with_name(f"{self.path.name}.{n + 1}"))
            self.path.replace(self.path.with_name(f"{self.path.name}.1"))
        except OSError:
            pass

    def events_note(self, since: float, until: float) -> None:
        found = self.read_events(since, until, self.program)
        if found is None:
            self.note("INFO", "Event logs: not read. It is not known whether the display driver reset or the "
                              "emulator crashed.")
        elif not found:
            self.note("INFO", "Event logs: no display driver reset, low memory or crash of the emulator.")
        for line in found or []:
            self.note("WARNING", f"Event log: {line}")

    def _still_runs(self, started: int | None) -> bool:
        """Whether the emulator's program runs from a start before this one. *started* and every process under it
        are of this start."""
        if not self.program:
            return False
        own = set(processes.tree([started], self.take)) if started is not None else set()
        return bool(processes.find(lambda name, pid: name.lower() == self.program.lower() and pid not in own,
                                   self.take))

    def begin(self, args: Sequence[str], controllers: Sequence[str] | None = None, game: str = "",
              started: int | None = None) -> None:
        """The lines before the game: a start before it that has no end line, then what it runs on and with.
        *started*: the emulator's process when it runs already, which is not the game before. A game before that
        still runs was not ended from outside."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            self.ok = False
            return
        self._turn_over()
        self.started = self.clock()
        running = self.path.with_name(RUNNING)
        try:
            before = float(running.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            before = None
        if before is not None and not self._still_runs(started):
            self.note("WARNING", f"The start at {time.strftime(DATE, time.localtime(before))} has no end line. "
                                 "The emulator was ended from outside.")
            self.events_note(before, self.started)
        try:
            running.write_text(f"{self.started:.0f}\n", encoding="utf-8")
        except OSError:
            pass
        self.note("INFO", f"{self.name} started: {subprocess.list2cmdline(list(args))}")
        self.note("INFO", f"Build: {self.build or 'not known'}.")
        for kind, text in self.facts():
            self.note(kind, text)
        if game and not game.startswith("-") and Path(game).exists():     # the last argument can be an option
            self.note("INFO", f"Game: {self.title or Path(game).name}, from {game}.")
        elif self.title:
            self.note("INFO", f"Game: {self.title}.")
        if controllers is None:
            self.note("WARNING", "Controller: not read.")
        elif not controllers:
            self.note("WARNING", "Controller: none connected.")
        for controller in controllers or []:
            self.note("INFO", f"Controller: {controller or 'a controller'}.")
        self.note("INFO", steam_line(self.environ))
        if line := memory_line("at the start", self.read_memory):
            self.note("INFO", line)

    def feed(self, final: bool = False) -> None:
        """What is new in the emulator's own log, each line with the time and its level. A file older than the
        start is the last game's, and is left. *final*: a last line without its end too."""
        if self.own_log is None and self.own_logs is not None:
            self.own_log = self._written_since_start()
        if self.own_log is None or not self.ok:
            return
        try:
            info = self.own_log.stat()
            if info.st_mtime < self.started - 1:
                return
            if info.st_size < self.position:            # written anew
                self.position, self.partial, self.report = 0, "", False
            with self.own_log.open("rb") as file:
                file.seek(self.position)
                data = file.read()
                self.position = file.tell()
        except OSError:
            return
        text = self.partial + data.decode("utf-8", errors="replace").replace("\r\n", "\n")
        lines = text.split("\n")
        self.partial = "" if final else lines.pop()
        stamp = time.strftime(DATE)
        out = []
        for line in lines:
            if line.strip():
                kind, line = self._level(line.rstrip())
                out.append(f"{stamp} {kind} {private(line)}")
        self._write(out)

    def _level(self, line: str) -> tuple[str, str]:
        """level() of *line*. An error report as KytyPS5-Native prints it is ERROR as a whole. That is its
        "--- Error ---" line and what follows, up to the next "--- " line or the " in <source file>:<line>" that
        ends it."""
        lower = line.lower()
        if lower.strip() == _REPORT:
            self.report = True
        elif self.report and lower.startswith("--- "):
            self.report = False
        kind, text = level(line)
        if self.report:
            kind = "ERROR"
            if _REPORT_END.match(line):
                self.report = False
        return kind, text

    def _written_since_start(self) -> Path | None:
        """Of the files *own_logs* names, the newest written since the start; None while there is none."""
        found = []
        for path in self.own_logs():
            try:
                found.append((path.stat().st_mtime, path))
            except OSError:
                continue
        found = [(when, path) for when, path in found if when >= self.started - 1]
        return max(found)[1] if found else None

    def end(self, status: int, stopped: bool = False) -> None:
        """The lines after the game: how it ended, the memory and what the event logs say of the time it ran."""
        self.feed(final=True)
        ended = self.clock()
        kind, how = exit_text(status, stopped)
        self.note(kind, f"{self.name} ended ({how}) after {ended - self.started:.0f} s.")
        if line := memory_line("at the end", self.read_memory):
            self.note("INFO", line)
        self.sleep(EVENTS_WAIT)                         # Windows takes a moment to log a crash
        self.events_note(self.started, self.clock())
        try:
            self.path.with_name(RUNNING).unlink(missing_ok=True)
        except OSError:
            pass
