# SPDX-License-Identifier: GPL-3.0-or-later
"""The logs of programs that are not ours. 3DMark's is read as it grows. A game's, a store's or an installer's is only of use
when that program fails, so its last lines are read at that moment, and not before. Windows' own file about the drivers it
installs, and the log of the GPU driver's installer, are read as they grow (owner, 29-12-2026)."""

from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from pathlib import Path

from .records import ERROR, INFO, LONGEST, WARNING, Record

ONCE = 4 << 20                          # bytes of one file at a time
LAST, FILES = 40, 3                     # lines of a file, and files, after a program failed
FRESH = 600                             # s: a file that did not change since says nothing about this failure
AGAIN = 60                              # s before the same program's logs are read once more


def _new(path: Path, places: dict[str, int], key: str, until: bytes = b"") -> str:
    """The whole lines that came since the last look. A file that is shorter now has begun again. With *until* only up to
    the last line that has it: what follows is still being written."""
    try:
        size = path.stat().st_size
        start = places.get(key, 0)
        start = 0 if size < start else start
        if size == start:
            return ""
        with path.open("rb") as source:
            source.seek(start)
            data = source.read(ONCE)
    except OSError:
        return ""
    whole = data.rfind(b"\n") + 1 if not until else data.find(b"\n", data.rfind(until)) + 1 if until in data else 0
    places[key] = start + whole
    return data[:whole].decode("utf-8", errors="replace")


def _inside(path: Path, folder: Path) -> bool:
    """A link that leads out of the user's folder is left alone: the service may read everything."""
    return os.path.realpath(path).startswith(os.path.realpath(folder) + os.sep)


class ThreeDMark:
    """3DMark's log has the time of a line and no date. The newest line is as old as the file, and going back a time that is
    later than the one after it is of the day before."""

    NAME = "3DMark"
    _LINE = re.compile(r"^(\d\d:\d\d:\d\d\.\d{3})\s+([A-Z]+)\s(.*)$")
    _REASON = re.compile(r"Message: (.+)")
    LEVELS = {"WARN": WARNING, "ERROR": ERROR}

    def __init__(self, user: Path, memory: dict) -> None:
        self.user, self.path = user, user / "Documents" / "3DMark" / "3DMark.log"
        self.places: dict[str, int] = memory.setdefault("programs", {})

    def poll(self, _now: float) -> list[Record]:
        try:
            changed = datetime.fromtimestamp(self.path.stat().st_mtime)
        except OSError:
            return []
        if not _inside(self.path, self.user):
            return []
        entries: list[tuple[str, int, str]] = []
        for line in _new(self.path, self.places, "3dmark").splitlines():
            if match := self._LINE.match(line):
                entries.append((match[1], self.LEVELS.get(match[2], INFO), match[3].strip()))
            elif line.strip() and entries:
                time, level, text = entries.pop()
                entries.append((time, level, f"{text}\n{line.strip()}"[:LONGEST]))
        found, day, after = [], changed.date(), changed + timedelta(seconds=5)
        reason = ""
        for _time, _level, text in entries:
            if text.startswith("workload:") and (match := self._REASON.search(text)):
                reason = match[1].strip()
        for time, level, text in reversed(entries):
            at = datetime.combine(day, datetime.strptime(time, "%H:%M:%S.%f").time())
            if at > after:
                day -= timedelta(days=1)
                at -= timedelta(days=1)
            after = at
            failed = level == ERROR and "BenchmarkRunError" in text
            if level == ERROR and not failed:               # it could not ask UL's website, or the user closed it: no test failed
                level = WARNING
            said = self._REASON.search(text.replace("\\n", "\n"))
            why = reason or (said[1].strip() if said else "")
            found.append(Record(at.timestamp(), level, "games", self.NAME, text,
                                f"A test failed: {why.partition('. ')[0] or 'no reason given'}"[:160] if failed else ""))
        return found[::-1]


class LastLines:
    """What a program wrote last, once it failed. *told* gets the lines of the other sources."""

    def __init__(self, user: Path, store: Path = Path(r"C:\Program Files (x86)")) -> None:
        documents = user / "Documents"
        steam, ubisoft = store / "Steam" / "logs", store / "Ubisoft" / "Ubisoft Game Launcher" / "logs"
        self.user, self.store = user, store
        self.places: dict[str, tuple[tuple[Path, str], ...]] = {
            "farcry6.exe": ((documents / "My Games" / "Far Cry 6", "*.txt"), (ubisoft, "*.txt")),
            "sottr.exe": ((documents / "Shadow of the Tomb Raider", "*.log"),),
            "rottr.exe": ((documents / "Rise of the Tomb Raider", "*.log"),),
            "steam.exe": ((steam, "*.txt"),),
            "upc.exe": ((ubisoft, "*.txt"),), "ubisoftconnect.exe": ((ubisoft, "*.txt"),)}
        self.temp = user / "AppData" / "Local" / "Temp"
        self.read: dict[str, float] = {}

    def poll(self, _now: float) -> list[Record]:
        return []

    FAILED = re.compile(r"^(?:Crashed|Stopped responding|Ended with error|Missing DLL|A runtime)")
    _SETUP = re.compile(r"(?:setup|install)", re.IGNORECASE)
    _CODE = re.compile(r" ended with code (\w+)\.$")
    FINE = {"0", "1223", "1602", "1641", "3010"}            # done, refused by the user, or done after a restart

    def told(self, lines: list[Record], now: float) -> list[Record]:
        found: list[Record] = []
        for record in lines:
            if now - record.time > FRESH:
                continue
            program, places = record.name.lower(), ()
            if self.FAILED.match(record.finding):
                places = self.places.get(program, ())
            code = self._CODE.search(record.text)
            if code and self._SETUP.search(program) and code[1] not in self.FINE:
                places = ((self.temp, "*.log"), (self.temp, "*.txt"))
                found.append(Record(record.time, ERROR, "system", record.name, f"The installer ended with code {code[1]}.",
                                    f"An installer failed with code {code[1]}"))
            if places and now - self.read.get(program, 0) >= AGAIN:
                self.read[program] = now
                found += self._last(record, places, now)
        return found

    def _last(self, record: Record, places, now: float) -> list[Record]:
        files = []
        for folder, pattern in places:
            try:
                files += [(path.stat().st_mtime, path) for path in folder.glob(pattern) if path.is_file()]
            except OSError:
                continue
        found = []
        for changed, path in sorted(files, reverse=True)[:FILES]:
            if now - changed > FRESH or not (_inside(path, self.user) or _inside(path, self.store)):
                continue
            try:
                with path.open("rb") as source:
                    source.seek(max(0, path.stat().st_size - (64 << 10)))
                    text = source.read().decode("utf-8", errors="replace")
            except OSError:
                continue
            lines = [line.strip() for line in text.splitlines() if line.strip()][-LAST:]
            found.append(Record(changed, INFO, "games", record.name, f"The last lines of {path.name}:\n" + "\n".join(lines)[-LONGEST + 200:]))
        return found


class DriverInstalls:
    """What Windows did to install a driver (setupapi.dev.log): a part for each. The parts about the GPU driver are kept
    whole, of another device only the ones that failed."""

    OURS = re.compile(r"bc250kmd|amdgpu", re.IGNORECASE)
    _PART = re.compile(r"^>>>  \[(.+?)\]\s*$(.*?)^<<<  \[Exit status: (.+?)\]", re.MULTILINE | re.DOTALL)
    _TIME = re.compile(r"Section start (\d{4}/\d\d/\d\d \d\d:\d\d:\d\d\.\d{3})")
    _OWN = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d) (.*)$")
    INSTALLER = "GPU driver installer"

    def __init__(self, windows: Path, everyone: Path, memory: dict) -> None:
        self.file, self.own = windows / "INF" / "setupapi.dev.log", everyone / "bc250-windows-driver" / "install.log"
        self.places: dict[str, int] = memory.setdefault("installs", {})

    def poll(self, _now: float) -> list[Record]:
        return self._windows() + self._installer()

    def _windows(self) -> list[Record]:
        found = []
        for match in self._PART.finditer(_new(self.file, self.places, "windows", b"[Exit status:").replace("\r\n", "\n")):
            when = self._TIME.search(match[2])
            good = match[3].upper().startswith("SUCCESS")
            if when is None or good and not self.OURS.search(match[1] + match[2]):
                continue
            time = datetime.strptime(when[1], "%Y/%m/%d %H:%M:%S.%f").timestamp()
            steps = "\n".join(line.strip() for line in match[2].splitlines() if line.strip())
            found.append(Record(time, INFO if good else ERROR, "system", "Driver install", f"{match[1]}: {match[3]}\n{steps}"[:LONGEST],
                                "" if good else f"Windows did not install a driver: {match[1]}"[:160]))
        return found

    def _installer(self) -> list[Record]:
        found = []
        for line in _new(self.own, self.places, "installer").splitlines():
            if (match := self._OWN.match(line)) and match[2].strip():
                bad = re.search(r"^\s*(?:error|failed|stopped)\b", match[2], re.IGNORECASE)
                found.append(Record(datetime.strptime(match[1], "%Y-%m-%dT%H:%M:%S").timestamp(), ERROR if bad else INFO, "system",
                                    self.INSTALLER, match[2].strip(), match[2].strip()[:160] if bad else ""))
        return found
