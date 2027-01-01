# SPDX-License-Identifier: GPL-3.0-or-later
"""What the service does: it asks each source for its new lines when it is their turn, and puts them on the disk. It is
standard library only, without Qt, and step() has no clock of its own, so the tests run it without Windows.

The state is written with every look: how far each source was read, and that the recorder was alive. After a freeze or a
power loss the first line says until when it ran.

While Win Game Benchmark runs a series, only the driver's log, Windows' events and the windows are read, and the driver's once a
minute: a series measures the board, not the service."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from bc250_core.platform import SUITE

from . import __version__, ignored, options
from .records import CRITICAL, CUT_OFF, INFO, SERVICE, WARNING, Record, own
from .store import Store

# Seconds between two looks at a source
EVERY = {"system": 2, "apps": 5, "driver": 10, "drawing": 10, "network": 10, "reports": 60, "log check": 60, "counters": 1, "windows": 5, "programs": 5,
         "last lines": 60, "installs": 60}
DRIVER_IN_A_SERIES = 60
ALIVE = 10                              # s between two times the state is written without a new line
TIDY = 3600
SERIES = ("ready.json", "services-stopped")             # Win Game Benchmark's files while a series runs
# And its file while a driver test runs. The baseline was measured with everything recorded, so only the log check waits
DRIVER_TEST = ("win-game-benchmark-runs", "driver", "testing.txt")
SERIES_AT_MOST = 12 * 3600              # s: a file from before a crash does not count
NEWS = 900                              # s: a CRITICAL line from longer ago gets no message
MESSAGE = 4000                          # lines at most in one write


class Recorder:
    """*sources*: name to a function that makes the source from (memory, options), or None for one the board has not."""

    def __init__(self, folder: Path, state: Path, home: Path, settings: Path, sources: dict[str, Callable],
                 versions: Callable[[Path], dict[str, str]], notify: Callable[[], None] = lambda: None) -> None:
        self.store, self.state_file, self.home, self.settings = Store(folder), state, home, settings
        self.makers, self.versions, self.notify = sources, versions, notify
        self.memory = self._load()
        self.options = options.read(settings)
        self.skipper = ignored.Skipper(ignored.beside(settings), state.with_name("skipped.json"))
        self.waiting: dict[str, list[Record]] = {}      # by day: the lines that are not on the disk yet
        self.behind: set[str] = set()                   # the days whose index misses lines
        self.news = False
        self.open: dict[str, object] = {}
        self.due: dict[str, float] = {}
        self.saved = self.tidied = self.counted = 0.0
        self.series = self.testing = False

    def _load(self) -> dict:
        try:
            found = json.loads(self.state_file.read_text(encoding="utf-8"))
            return found if isinstance(found, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save(self, now: float) -> None:
        self.memory["alive"] = now
        new = self.state_file.with_suffix(".new")
        with new.open("w", encoding="utf-8") as out:
            json.dump(self.memory, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(new, self.state_file)
        self.saved = now

    def say(self, now: float, text: str, level: int = INFO, finding: str = "") -> Record:
        return own(SERVICE, level, text, now, finding)

    # --- The recording ------------------------------------------------------------------------------------------

    def start(self, now: float) -> None:
        lines = [self.say(now, f"Recording started. {SERVICE} {__version__}, "
                               + ("Logging: Full" if self.options.full else "from WARNING up")
                               + (f", {self.skipper}." if self.skipper.keys else "."))]
        alive = self.memory.get("alive", 0)
        if alive and not self.memory.get("stopped"):
            until = datetime.fromtimestamp(alive).strftime("%d-%m-%Y %H:%M:%S")
            lines.append(self.say(now, f"The recording before this one was cut off. Its last sign was at {until}.", WARNING,
                                  CUT_OFF))
        now_there, before = self.versions(self.home), self.memory.get("versions", {})
        lines.append(self.say(now, "The board runs " + ", ".join(f"{k} {v}" for k, v in now_there.items()) + "."))
        if before:
            changed = [f"{k} {before.get(k, 'not there')} became {now_there.get(k, 'not there')}"
                       for k in sorted(before.keys() | now_there.keys()) if before.get(k) != now_there.get(k)]
            if changed:
                lines.append(self.say(now, "Changed since the last start: " + ", ".join(changed) + "."))
        self.memory.update(versions=now_there, stopped=False)
        self._add(lines, now)
        self._save(now)

    def _wanted(self) -> list[str]:
        chosen = self.options.sources
        found = [key for key in ("driver", "sbl", "system", "apps") if key in chosen]
        if "games" in chosen and "apps" not in found:
            found.append("apps")                        # one reader has both: the emulators' output is beside the apps' logs
        if "driver" in chosen:
            found.append("drawing")
        if "system" in chosen:
            found += ["reports", "windows", "installs"]
        if "games" in chosen:
            found += ["programs", "last lines"]
        if not self.testing:
            found.append("log check")                   # whatever is chosen: it is about what could be read
        if self.options.full:
            found += [key for key in ("counters", "network") if key in chosen]
        if self.series:
            found = [key for key in found if key in ("driver", "system", "reports", "windows")]
        return [key for key in found if key in self.makers]

    def in_series(self, now: float) -> bool:
        return any(self._there(now, "win-game-benchmark", name) for name in SERIES)

    def _there(self, now: float, *place: str) -> bool:
        try:
            return now - self.home.joinpath(SUITE, *place).stat().st_mtime < SERIES_AT_MOST
        except OSError:
            return False

    def step(self, now: float) -> float:
        """One look at every source whose turn it is. Gives the seconds until the next one."""
        lines: list[Record] = []
        failed: OSError | None = None
        if self.due.get("series", 0) <= now:
            self.due["series"] = now + 5
            self.testing = self._there(now, *DRIVER_TEST)
            if self.in_series(now) != self.series:
                self.series = not self.series
                lines.append(self.say(now, "A benchmark series runs. The service records only the driver's log, Windows' events, "
                                           "the crash reports, the windows, the screen and the devices."
                                      if self.series else "The benchmark series is over. The service records everything again."))
        wanted = self._wanted()
        for key in list(self.open):
            if key not in wanted:
                self._close(key)
        for key in wanted:
            if self.due.get(key, 0) > now:
                continue
            if key not in self.open:
                self.open[key] = self.makers[key](self.memory, self.options)
            self.due[key] = now + (DRIVER_IN_A_SERIES if self.series and key == "driver" else EVERY.get(key, 1e9))
            if key == "counters":
                try:
                    self.store.count(datetime.fromtimestamp(now).strftime("%Y-%m-%d"), self.open[key].HEADER,
                                     self.open[key].line(now))
                    lines += self.open[key].news()
                except OSError as error:                # after the other sources' lines, which are read by now
                    failed = error
            else:
                lines += self._read(key, now)
        for source in list(self.open.values()):         # a program that failed: what its own log says
            if lines and hasattr(source, "told"):
                lines += source.told(lines, now)
        self._add(lines, now)
        if failed:
            raise failed
        if lines or now - self.saved >= ALIVE:
            self._save(now)
        if now - self.counted >= ALIVE:
            self.counted = now
            self.skipper.save()
        if now - self.tidied >= TIDY:
            self.tidied = now
            if gone := self.store.tidy(self.options.weeks, datetime.fromtimestamp(now).date()):
                self._add([self.say(now, f"Deleted {len(gone)} old days, the last one {gone[-1]}.")], now)
        return max(0.05, min([self.due.get(key, now) for key in wanted] + [now + 5]) - now)

    def _read(self, key: str, now: float) -> list[Record]:
        """A source that fails says so once, and the others go on."""
        try:
            found = self.open[key].poll(now)
            self.memory.pop(f"failed {key}", None)
            return found
        except Exception as error:  # noqa: BLE001 (one source must never end the recording)
            self._close(key)
            self.due[key] = now + 60
            if self.memory.get(f"failed {key}") == type(error).__name__:
                return []
            self.memory[f"failed {key}"] = type(error).__name__
            return [self.say(now, f"The source {key} could not be read: {type(error).__name__}: {error}", WARNING)]

    def _keep(self, record: Record, now: float) -> bool:
        if record.source not in self.options.sources and record.name != SERVICE:
            return False
        if record.time < now - self.options.weeks * 7 * 86400:
            return False
        if not (self.options.full or record.level >= WARNING or record.name == SERVICE):
            return False
        return not self.skipper.skips(record)

    def _add(self, lines: list[Record], now: float) -> None:
        """What the disk does not take now waits for the next look, which begins with it."""
        for record in lines:
            if self._keep(record, now):
                self.waiting.setdefault(record.day, []).append(record)
                self.news = self.news or (record.level == CRITICAL and record.time > now - NEWS)
        for day in list(self.waiting):
            while self.waiting[day]:
                self.store.write(day, self.waiting[day][:MESSAGE])
                self.behind.add(day)
                del self.waiting[day][:MESSAGE]
            del self.waiting[day]
        for day in sorted(self.behind):
            self.store.index(day)
            self.behind.discard(day)
        if self.news:
            self.news = False
            if self.options.notify:
                self.notify()

    def _close(self, key: str) -> None:
        source = self.open.pop(key, None)
        if source is not None and hasattr(source, "close"):
            source.close()

    # --- What the window asks -----------------------------------------------------------------------------------

    def changed(self, now: float) -> None:
        """The settings changed: the sources are opened again as they are now."""
        self.options = options.read(self.settings)
        self.skipper.reread()
        self.skipper.save()
        for key in list(self.open):
            self._close(key)
        self.due.clear()
        self.tidied = 0.0
        self._add([self.say(now, "The settings changed: " + ("Logging: Full" if self.options.full else "from WARNING up")
                            + f", {len(self.options.sources)} of 7 logs, retention {self.options.weeks} weeks, {self.skipper}.")], now)

    def purge(self, now: float) -> None:
        self.store.purge()
        self.waiting.clear()
        self.behind.clear()
        self._add([self.say(now, "All logs were purged.")], now)
        self._save(now)

    def stop(self, now: float, why: str) -> None:
        for key in list(self.open):
            self._close(key)
        self._add([self.say(now, f"Recording stopped: {why}.")], now)
        self.skipper.save()
        self.memory["stopped"] = now
        self._save(now)
