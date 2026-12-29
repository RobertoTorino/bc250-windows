# SPDX-License-Identifier: GPL-3.0-or-later
"""The log check: the board itself says which logs there are, and each needs a decision in known_logs.py, read or left out
with the reason. One without a decision is reported, so a log that a new driver, a Windows update or a new program brings
cannot go by unseen. It looks in three places: Windows' list of its event logs, the log settings inside the GPU driver's
files, and the log files on the drive that changed in the last weeks.

The service runs it in the background when something new was installed, and once a week. By hand, from a checkout and as an
administrator: python -m logwatch_manager --check-logs, which shows every log with its decision and ends with 1 when one has
none. A program that writes nothing at all stays invisible to it."""

from __future__ import annotations

import os
import re
import sys
import threading
import time as clock
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from .known_logs import DRIVER, FILES, WINDOWS, Known
from .records import INFO, SERVICE, WARNING, Record, own

KINDS = {WINDOWS: "event logs of Windows", DRIVER: "log settings of the GPU driver", FILES: "places with log files"}
RECENT = 30 * 86400                     # s: a file that did not change since is of a program that no longer writes it
AGAIN = 7 * 86400                       # s between two checks when nothing new was installed
SETTLED = 300                           # s after the start of the service before the first one: Windows is busy then
MOST = 25                               # lines of one check: the rest is counted
_LOG = re.compile(r"\.(?:log|etl|dmp|mdmp|hdmp|wer|trace|trc|err)(?:\.\d+)?$|"
                  r"(?:logs?|crash|error|trace|debug)(?:[-_.\d][^\\]*)?\.(?:txt|csv|jsonl?|xml)$", re.IGNORECASE)
# What differs from run to run: a GUID, a hash, a date with a time, a long number
_ID = re.compile(r"\{?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{12,}\}?|(?<![a-z0-9])(?=[a-z]*\d)[0-9a-f]{8,}(?![a-z0-9])|"
                 r"\d{4}-\d\d-\d\d(?:[T_ -][\d-]+)?|\d{4,}", re.IGNORECASE)
_SETTING = re.compile(rb"\b(?:[A-Z][A-Z0-9]*_)+(?:[A-Z0-9]+_)*?(?:LOG|GAMELOG|DEBUG|DDEBUG|TRACE|TRACES|TRACEFILE)(?:_[A-Z0-9]+)*\b|"
                      rb"\b[A-Z][A-Za-z]*Log(?:Until|Path|Level|File)\b|\b[\w-]+\\logs(?:\\\w+)*")
_OURS = re.compile(r"\\bc250-windows-suite(?:\\|$)", re.IGNORECASE)
REPARSE = 0x400


@dataclass(frozen=True, slots=True)
class Found:
    kind: str
    name: str                           # what the decision is about: a log's name, a setting, or a folder with *.log
    known: Known | None

    def __str__(self) -> str:
        return f"{self.name}: " + (f"{'read' if self.known.read else 'left out'}, {self.known.why}" if self.known else
                                   "NO DECISION")


def decide(kind: str, names: Iterable[str]) -> list[Found]:
    from .known_logs import KNOWN
    rules = [known for known in KNOWN if known.kind == kind]
    return [Found(kind, name, next((known for known in rules if known.fits(name)), None)) for name in sorted(set(names))]


# --- Windows' event logs ----------------------------------------------------------------------------------------------

def event_logs() -> list[Found]:
    """What events.py reads comes from events.py itself. The rest: its state in front, off or tracing, then its name."""
    import winreg

    from . import events
    reads = set(events.channels())
    names = []
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, events.CHANNELS) as top:
        for place in range(winreg.QueryInfoKey(top)[0]):
            name = winreg.EnumKey(top, place)
            if name in reads:
                continue
            try:
                with winreg.OpenKey(top, name) as key:
                    on, kind = winreg.QueryValueEx(key, "Enabled")[0], winreg.QueryValueEx(key, "Type")[0]
            except OSError:
                continue
            names.append(f"{'tracing' if kind not in (0, 1) else 'on' if on else 'off'} {name}")
    read = Known(WINDOWS, "", True, "the service subscribes to it")
    return [Found(WINDOWS, name, read) for name in sorted(reads)] + decide(WINDOWS, names)


# --- The GPU driver ---------------------------------------------------------------------------------------------------

def driver_folder() -> Path | None:
    """The folder of the GPU driver in use, from the paths Windows starts its libraries by."""
    import winreg
    display = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    for number in range(8):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{display}\{number:04d}") as key:
                paths = winreg.QueryValueEx(key, "UserModeDriverName")[0]
        except OSError:
            continue
        for path in paths if isinstance(paths, list) else [paths]:
            parts = Path(path).parts
            if "FileRepository" in parts[:-2]:
                return Path(*parts[:parts.index("FileRepository") + 2])
    return None


def settings_in(data: bytes) -> set[str]:
    """The names of log settings and log folders in a program's file, as plain text and as Windows' own."""
    found = {match.decode("ascii") for match in _SETTING.findall(data)}
    for start in (0, 1):                                # Windows' text has a zero after each letter
        wide = data[start:]
        found |= {name for name in (match.decode("ascii") for match in _SETTING.findall(wide[::2]))
                  if name.encode("utf-16-le") in wide}
    return found


def driver_settings(folder: Path | None, stop: Callable[[], bool] = lambda: False) -> list[Found]:
    names: set[str] = set()
    for path in sorted(folder.rglob("*")) if folder else ():
        if stop():
            break
        if path.suffix.lower() in (".dll", ".sys", ".exe"):
            try:
                names |= settings_in(path.read_bytes())
            except OSError:
                continue
    return decide(DRIVER, names)


# --- The log files on the drive ---------------------------------------------------------------------------------------

def log_files(top: str, since: float, stop: Callable[[], bool] = lambda: False) -> Iterator[str]:
    """The folder and the ending of each log that changed after *since*. A link or junction is not followed: Windows has
    ones that lead back to themselves."""
    waiting = [top]
    while waiting and not stop():
        folder = waiting.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if not getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0) & REPARSE:
                                waiting.append(entry.path)
                        elif _LOG.search(entry.name) and entry.stat(follow_symlinks=False).st_mtime > since:
                            yield place_of(folder, entry.name)
                    except OSError:
                        continue
        except OSError:
            continue


def place_of(folder: str, name: str) -> str:
    """A log's folder without the numbers of one run, the user's name and the drive, and its ending. A log of the suite's
    own keeps its name: one the service does not read has to show."""
    name = re.sub(r"\.\d+$", "", name)
    last = name if _OURS.search(folder) else "*." + name.rpartition(".")[2].lower()     # ours are each their own decision
    place = re.sub(r"^[A-Za-z]:", "", folder).replace("/", "\\")
    place = re.sub(r"^\\Users\\[^\\]+", r"\\Users\\*", place)
    return _ID.sub("#", place.rstrip("\\") + "\\" + last)


# --- The check --------------------------------------------------------------------------------------------------------

def check(stop: Callable[[], bool] = lambda: False, now: float | None = None) -> list[Found]:
    since = (clock.time() if now is None else now) - RECENT
    drive = os.environ.get("SystemDrive", "C:") + "\\"
    return event_logs() + driver_settings(driver_folder(), stop) + decide(FILES, log_files(drive, since, stop))


def lines(found: list[Found], told: set[str], now: float) -> list[Record]:
    """What the service writes about a check: a line per new log without a decision, and one with the totals. A log is
    told once. Another program's files are no fault of the board, so they are INFO."""
    open_now = [f for f in found if f.known is None]
    new = [f for f in open_now if f.name not in told]
    result = [own(SERVICE, INFO if f.kind == FILES else WARNING, f"Log check: nobody decided about {f.name} "
                  f"({KINDS[f.kind]}). Logwatch does not read it.", now, "" if f.kind == FILES else "A new log is not read")
              for f in new[:MOST]]
    if len(new) > MOST:
        result.append(own(SERVICE, WARNING, f"Log check: {len(new) - MOST} more logs without a decision.", now))
    totals = ", ".join(f"{sum(f.kind == kind for f in found)} {what}" for kind, what in KINDS.items())
    read = sum(bool(f.known and f.known.read) for f in found)
    left = len(found) - read - len(open_now)
    result.append(own(SERVICE, INFO, f"Log check: {totals}. {read} read, {left} left out with a reason, "
                      f"{len(open_now)} without a decision.", now))
    return result


def installed() -> str:
    """What tells that a program came, went or was updated: the names and versions in Windows' list, and Windows itself."""
    import winreg
    found = []
    for base in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                 r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as top:
                names = [winreg.EnumKey(top, place) for place in range(winreg.QueryInfoKey(top)[0])]
        except OSError:
            continue
        for name in names:
            version = ""
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{base}\{name}") as key:
                    version = str(winreg.QueryValueEx(key, "DisplayVersion")[0])
            except OSError:
                pass
            found.append(f"{name} {version}")
    import hashlib
    return hashlib.sha256("\n".join(sorted(found)).encode()).hexdigest()[:16]


class LogCheck:
    """The check as one of the service's sources. It takes some twenty seconds of reading, so it runs beside the
    recording and at the lowest priority, and poll() gives its lines when it is done."""

    def __init__(self, memory: dict, run: Callable[..., list[Found]] = check, signature: Callable[[], str] = installed) -> None:
        self.memory, self.run, self.signature = memory.setdefault("log check", {}), run, signature
        self.versions = memory.get("versions", {})
        self.first: float | None = None
        self.stop = threading.Event()
        self.thread: threading.Thread | None = None
        self.found: list[Found] | Exception | None = None

    def poll(self, now: float) -> list[Record]:
        if self.thread is not None:
            if self.thread.is_alive():
                return []
            self.thread, found, self.found = None, self.found, None
            self.memory.update(self.asked, time=now)    # a check that fails is not tried again every minute
            if isinstance(found, Exception) or found is None:
                raise found or RuntimeError("the log check gave nothing")
            told = lines(found, set(self.memory.get("told", ())), now)
            self.memory["told"] = sorted(f.name for f in found if f.known is None)
            return told
        self.first = now if self.first is None else self.first
        if now - self.first < SETTLED:
            return []
        self.asked = {"installed": self.signature(), "versions": self.versions}
        if all(self.memory.get(key) == value for key, value in self.asked.items()) and now - self.memory.get("time", 0) < AGAIN:
            return []
        self.thread = threading.Thread(target=self._work, name="log check", daemon=True)
        self.thread.start()
        return []

    def _work(self) -> None:
        if sys.platform == "win32":
            import ctypes
            kernel = ctypes.WinDLL("kernel32")
            kernel.GetCurrentThread.restype = ctypes.c_void_p
            kernel.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
            kernel.SetThreadPriority(kernel.GetCurrentThread(), 0x10000)        # THREAD_MODE_BACKGROUND_BEGIN: the drive too
        try:
            self.found = self.run(self.stop.is_set)
        except Exception as error:  # noqa: BLE001 (told by poll(), in the recorder's own thread)
            self.found = error

    def close(self) -> None:
        """A series starts or the service stops: the check ends, and begins again later."""
        self.stop.set()


def main() -> int:
    """--check-logs: every log with its decision, the ones without one last."""
    found = check()
    for one in sorted(found, key=lambda f: (f.known is None, f.kind, f.name)):
        print(one)
    missing = sum(f.known is None for f in found)
    print(lines(found, {f.name for f in found}, clock.time())[-1].text.rpartition(" | ")[2])
    return 1 if missing else 0
