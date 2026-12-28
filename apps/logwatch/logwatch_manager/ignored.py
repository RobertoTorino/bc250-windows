# SPDX-License-Identifier: GPL-3.0-or-later
"""The lines the user does not want recorded: a known issue that cannot be fixed, or a false positive. The window keeps the
list beside the settings, in the user's folder, and the service leaves out every line that is exactly the same, but for its
date and time. How many it left out is the service's to write, in a file beside its state."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

from bc250_core import applog

from .records import LEVELS, LONGEST, SOURCES, Record

KNOWN, FALSE = "Known issue", "False positive"
WHY = (KNOWN, FALSE)
MOST = 200                              # entries
LARGEST = 4 << 20                       # bytes of the list: a larger file is not ours

Same = tuple[str, str, str]


def same(record: Record) -> Same:
    """What makes two lines the same: all but the time."""
    return record.source, record.name, record.text[:LONGEST]


@dataclass(frozen=True)
class Entry:
    since: float
    why: str
    level: int
    source: str
    name: str
    text: str

    @property
    def same(self) -> Same:
        return self.source, self.name, self.text

    @property
    def key(self) -> str:
        """Its name in the service's file. A line that is ignored again later counts from 0."""
        return hashlib.sha256(json.dumps([self.since, *self.same]).encode()).hexdigest()[:32]


def entry(record: Record, why: str, now: float) -> Entry:
    return Entry(now, why, record.level, *same(record))


def beside(settings: Path) -> Path:
    return settings.with_name(settings.stem + "-ignored.json")


def _entry(found: object) -> Entry | None:
    try:
        made = Entry(float(found["since"]), found["why"], found["level"], found["source"], found["name"], found["text"])
    except (KeyError, TypeError, ValueError):
        return None
    fine = (made.why in WHY and made.level in range(len(LEVELS)) and made.source in SOURCES
            and isinstance(made.name, str) and isinstance(made.text, str))
    return made if fine else None


def read(path: Path) -> list[Entry]:
    """The entries, the newest first; none without a file, or with one that is not a list of ours."""
    try:
        if path.stat().st_size > LARGEST:
            return []
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        applog.unreadable(path, error)
        return []
    return [made for one in found[:MOST] if (made := _entry(one))] if isinstance(found, list) else []


def write(path: Path, entries: Sequence[Entry]) -> None:
    _replace(path, [asdict(one) for one in entries])


def read_skipped(path: Path) -> dict[str, int]:
    """How often each entry was left out, by its key."""
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        applog.unreadable(path, error)
        return {}
    return {key: times for key, times in found.items() if isinstance(times, int)} if isinstance(found, dict) else {}


def _replace(path: Path, found: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")
    new.write_text(json.dumps(found), encoding="utf-8")
    os.replace(new, path)


class Skipper:
    """The service's side: whether a line is left out, and the count of it."""

    def __init__(self, listed: Path, counted: Path) -> None:
        self.listed, self.counted = listed, counted
        self.times = read_skipped(counted)
        self.changed = False
        self.reread()

    def reread(self) -> None:
        self.keys = {one.same: one.key for one in read(self.listed)}
        kept = {key: self.times.get(key, 0) for key in self.keys.values()}
        self.changed = self.changed or kept != self.times
        self.times = kept

    def skips(self, record: Record) -> bool:
        if not self.keys or (key := self.keys.get(same(record))) is None:
            return False
        self.times[key] += 1
        self.changed = True
        return True

    def save(self) -> None:
        if self.changed:
            try:
                _replace(self.counted, self.times)
                self.changed = False
            except OSError:             # the window reads it now: the next time
                pass

    def __str__(self) -> str:
        count = len(self.keys)
        return f"{count} line{'' if count == 1 else 's'} ignored"
