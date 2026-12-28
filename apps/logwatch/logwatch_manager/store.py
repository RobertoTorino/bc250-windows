# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the lines are kept, a day at a time: <day>.jsonl holds them as text, one JSON object a line, and is on the disk
before the service goes on. <day>.db is the SQLite index beside it that makes the search fast, with a word index of three
characters at a time (FTS5 trigram), so a part of a word is found too. The index knows how far into the text it is, so
what a crash left out is read again, and a broken one is made again from the text.

A day of its own keeps the rest simple: what is too old goes as two files. Only the service writes. The window opens the
indexes to read, and closes them after each question, so the service can always delete one."""

from __future__ import annotations

import heapq
import os
import re
import sqlite3
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from .records import LEVELS, SOURCES, Record, from_json, to_json

TEXT, INDEX, COUNTERS = ".jsonl", ".db", ".csv"
DAY = re.compile(r"^\d{4}-\d\d-\d\d$")
LARGEST = 2 << 30                       # bytes of all the days together: the oldest goes first
PART = 5000                             # lines in one write of the index, so a reader never waits long
BUSY = 5.0                              # s a reader waits for a write
SCHEMA = """
CREATE TABLE lines(id INTEGER PRIMARY KEY, time REAL, level INTEGER, source INTEGER, name TEXT, text TEXT, finding TEXT);
CREATE INDEX by_time ON lines(time);
CREATE INDEX by_finding ON lines(time) WHERE finding <> '';
CREATE VIRTUAL TABLE words USING fts5(text, content='lines', content_rowid='id', tokenize='trigram', columnsize=0);
CREATE TABLE counts(source INTEGER, name TEXT, level INTEGER, lines INTEGER, PRIMARY KEY(source, name, level));
CREATE TABLE done(bytes INTEGER);
INSERT INTO done VALUES(0);
PRAGMA user_version = 1;
"""
_SOURCES = list(SOURCES)


def days(folder: Path) -> list[str]:
    """The days there are lines of, the newest first."""
    try:
        return sorted({p.stem for p in folder.iterdir() if p.suffix == TEXT and DAY.match(p.stem)}, reverse=True)
    except OSError:
        return []


class Store:
    """The service's side: add() lines, tidy() what is too old, purge() everything."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)

    def add(self, records: Iterable[Record]) -> None:
        by_day: dict[str, list[Record]] = {}
        for record in records:
            by_day.setdefault(record.day, []).append(record)
        for day, found in by_day.items():
            self.write(day, found)
            self.index(day)

    def write(self, day: str, records: Sequence[Record]) -> None:
        """All of *records* on the disk, or an error and none of them: they can be given again."""
        with (self.folder / (day + TEXT)).open("ab+", buffering=0) as out:
            before = out.seek(0, os.SEEK_END)
            data = "".join(to_json(r) + "\n" for r in records).encode("utf-8")
            if before:                              # a power loss can cut the last line off
                out.seek(-1, os.SEEK_END)
                if out.read(1) != b"\n":
                    data = b"\n" + data
            try:
                if out.write(data) != len(data):
                    raise OSError("the disk did not take all of it")
                os.fsync(out.fileno())
            except OSError:
                out.truncate(before)
                raise

    def index(self, day: str) -> None:
        """The lines of *day* that its index does not have yet."""
        path = self.folder / (day + INDEX)
        try:
            self._index(day, path)
        except sqlite3.DatabaseError:
            self._remove(path, path.with_name(path.name + "-journal"))
            self._index(day, path)

    def _index(self, day: str, path: Path) -> None:
        base = sqlite3.connect(path, timeout=BUSY, isolation_level=None)
        try:
            if base.execute("PRAGMA user_version").fetchone()[0] != 1:
                base.executescript("BEGIN;" + SCHEMA + "COMMIT;")
            done = base.execute("SELECT bytes FROM done").fetchone()[0]
            text = self.folder / (day + TEXT)
            if done > text.stat().st_size:
                raise sqlite3.DatabaseError("the text is shorter than its index")
            with text.open("rb") as source:
                source.seek(done)
                while True:
                    lines = [line for _n, line in zip(range(PART), source, strict=False)]
                    if not lines:
                        return
                    if not lines[-1].endswith(b"\n"):
                        lines.pop()
                    done += sum(map(len, lines))
                    self._write(base, [r for line in lines if (r := from_json(line))], done)
                    if len(lines) < PART:
                        return
        finally:
            base.close()

    @staticmethod
    def _write(base: sqlite3.Connection, records: Sequence[Record], done: int) -> None:
        base.execute("BEGIN IMMEDIATE")
        first = base.execute("SELECT coalesce(max(id), 0) + 1 FROM lines").fetchone()[0]
        base.executemany("INSERT INTO lines VALUES(?, ?, ?, ?, ?, ?, ?)",
                         ((first + n, r.time, r.level, _SOURCES.index(r.source), r.name, r.text, r.finding)
                          for n, r in enumerate(records)))
        base.executemany("INSERT INTO words(rowid, text) VALUES(?, ?)",
                         ((first + n, r.text) for n, r in enumerate(records)))
        base.executemany("INSERT INTO counts VALUES(?, ?, ?, 1) ON CONFLICT DO UPDATE SET lines = lines + 1",
                         ((_SOURCES.index(r.source), r.name, r.level) for r in records))
        base.execute("UPDATE done SET bytes = ?", (done,))
        base.execute("COMMIT")

    def count(self, day: str, header: str, line: str) -> None:
        """A line of the counters: kept beside the day's lines, for the graphs and the zip, and not searched."""
        path = self.folder / (day + COUNTERS)
        new = not path.exists()
        with path.open("a", encoding="utf-8", newline="\n") as out:
            out.write((header + "\n" if new else "") + line + "\n")

    def tidy(self, weeks: int, today: date, largest: int = LARGEST) -> list[str]:
        """Deletes the days before the last *weeks*, and then the oldest while all of them take more than *largest*
        bytes. Today always stays. Gives the days that went."""
        first, gone = (today - timedelta(weeks=weeks)).isoformat(), []
        for day in reversed(days(self.folder)):
            if day < today.isoformat() and (day < first or size(self.folder) > largest):
                self._delete(day)
                gone.append(day)
        return gone

    def purge(self) -> None:
        for day in days(self.folder):
            self._delete(day)

    def _delete(self, day: str) -> None:
        self._remove(*(self.folder / (day + end) for end in (INDEX, INDEX + "-journal", COUNTERS, TEXT)))

    @staticmethod
    def _remove(*paths: Path) -> None:
        for path in paths:
            try:
                path.unlink(missing_ok=True)
            except OSError:                         # the window reads it now: the next tidy() takes it
                pass


def size(folder: Path) -> int:
    """The bytes all the days take."""
    try:
        return sum(p.stat().st_size for p in folder.iterdir() if DAY.match(p.name[:10]))
    except OSError:
        return 0


# --- The window's side ----------------------------------------------------------------------------------------------

OFF, UPPER, LOWER = "", "upper", "lower"                # the case a word must have


@dataclass(frozen=True)
class Search:
    words: str = ""
    since: float = 0.0
    until: float = 0.0                  # 0: now
    levels: frozenset[int] = frozenset(range(len(LEVELS)))
    sources: frozenset[str] = frozenset(SOURCES)
    name: str = ""                      # an app, a game or a part of Windows; "": all
    case: str = OFF
    same: tuple[str, str, str] | None = None            # only this line: its source, name and text


@dataclass
class Found:
    total: int = 0
    lines: list[Record] = field(default_factory=list)   # the newest first


@dataclass
class Group:
    """Lines that are the same but for their date and time."""
    record: Record                      # the newest
    first: float
    times: int


@dataclass
class Groups:
    total: int = 0                      # lines
    different: int = 0
    groups: list[Group] = field(default_factory=list)   # the one with the newest line first


def terms(words: str) -> list[str]:
    """What to look for: every word, or a phrase between double quotes."""
    return [a or b for a, b in re.findall(r'"([^"]+)"|([^\s"]+)', words)]


def _open(path: Path) -> sqlite3.Connection:
    base = sqlite3.connect(f"{path.absolute().as_uri()}?mode=ro", uri=True, timeout=BUSY)
    base.execute("PRAGMA query_only = 1")
    return base


def _ask(folder: Path, sql: str, values: Sequence = (), found: Iterable[str] | None = None):
    """The rows of *sql* from the index of each day, the newest first. A day whose index cannot be read is left out."""
    for day in days(folder) if found is None else found:
        path = folder / (day + INDEX)
        if not path.is_file():
            continue
        try:
            base = _open(path)
        except sqlite3.Error:
            continue
        try:
            rows = base.execute(sql, values).fetchall()
        except sqlite3.Error:
            continue
        finally:
            base.close()
        yield day, rows


def _record(row: Sequence) -> Record:
    return Record(row[0], row[1], _SOURCES[row[2]], row[3], row[4], row[5])


_COLUMNS = "time, level, source, name, text, finding"


def _where(search: Search) -> tuple[str, list]:
    parts, values = [], []
    looked = terms(search.words)
    # The word index has every three characters in a row; a shorter term is looked for in the lines themselves
    long = [t for t in looked if len(t) >= 3]
    if long:
        parts.append("id IN (SELECT rowid FROM words WHERE words MATCH ?)")
        values.append(" AND ".join('"' + t.replace('"', '""') + '"' for t in long))
    for term in looked:
        if search.case in (UPPER, LOWER):
            parts.append("instr(text, ?) > 0")
            values.append(term.upper() if search.case == UPPER else term.lower())
        elif len(term) < 3:
            parts.append("instr(lower(text), ?) > 0")
            values.append(term.lower())
    if search.since:
        parts.append("time >= ?")
        values.append(search.since)
    if search.until:
        parts.append("time <= ?")
        values.append(search.until)
    if len(search.levels) < len(LEVELS):
        parts.append(f"level IN ({','.join('?' * len(search.levels))})")
        values += sorted(search.levels)
    if len(search.sources) < len(SOURCES):
        parts.append(f"source IN ({','.join('?' * len(search.sources))})")
        values += sorted(_SOURCES.index(s) for s in search.sources)
    if search.name:
        parts.append("name = ?")
        values.append(search.name)
    if search.same:
        parts.append("source = ? AND name = ? AND text = ?")
        values += [_SOURCES.index(search.same[0]), *search.same[1:]]
    return " AND ".join(parts) or "1", values


def _between(folder: Path, since: float, until: float) -> list[str]:
    first = datetime.fromtimestamp(since).strftime("%Y-%m-%d") if since else ""
    last = datetime.fromtimestamp(until).strftime("%Y-%m-%d") if until else "9"
    return [day for day in days(folder) if first <= day <= last]


def search(folder: Path, asked: Search, most: int = 500) -> Found:
    """How many lines match, and the newest *most* of them."""
    where, values = _where(asked)
    found, chosen = Found(), _between(folder, asked.since, asked.until)
    for day, rows in _ask(folder, f"SELECT count(*) FROM lines WHERE {where}", values, chosen):
        found.total += rows[0][0]
        left = most - len(found.lines)
        if rows[0][0] and left > 0:
            for _day, lines in _ask(folder, f"SELECT {_COLUMNS} FROM lines WHERE {where} ORDER BY time DESC, id DESC "
                                            f"LIMIT {left}", values, [day]):
                found.lines += map(_record, lines)
    return found


def grouped(folder: Path, asked: Search, most: int = 500) -> Groups:
    """The lines that match, each different one once: the newest *most* of them."""
    where, values = _where(asked)
    found, met = Groups(), {}
    for _day, rows in _ask(folder, "SELECT max(time), max(level), source, name, text, max(finding), min(time), count(*) "
                                   f"FROM lines WHERE {where} GROUP BY source, name, text", values,
                           _between(folder, asked.since, asked.until)):
        for row in rows:
            found.total += row[7]
            group = met.get(same := (row[2], row[3], row[4]))
            if group is None:
                met[same] = [row, row[6], row[7]]
            else:                                       # an older day
                group[1], group[2] = min(group[1], row[6]), group[2] + row[7]
    found.different = len(met)
    newest = heapq.nlargest(most, met.values(), key=lambda group: group[0][0])
    found.groups = [Group(_record(row), first, times) for row, first, times in newest]
    return found


def last(folder: Path, most: int = 25) -> list[Record]:
    """The newest lines, whatever they are."""
    found: list[Record] = []
    for _day, rows in _ask(folder, f"SELECT {_COLUMNS} FROM lines ORDER BY time DESC, id DESC LIMIT {most}"):
        found += map(_record, rows)
        if len(found) >= most:
            break
    return found[:most]


def findings(folder: Path) -> list[Record]:
    """Every line with a finding, the newest first."""
    return [_record(row) for _day, rows in _ask(
        folder, f"SELECT {_COLUMNS} FROM lines WHERE finding <> '' ORDER BY time DESC, id DESC") for row in rows]


@dataclass
class Totals:
    levels: list[int] = field(default_factory=lambda: [0] * len(LEVELS))
    names: set[str] = field(default_factory=set)
    size: int = 0

    @property
    def lines(self) -> int:
        return sum(self.levels)


def totals(folder: Path) -> Totals:
    found = Totals(size=size(folder))
    for _day, rows in _ask(folder, "SELECT name, level, sum(lines) FROM counts GROUP BY name, level"):
        for name, level, lines in rows:
            found.levels[level] += lines
            found.names.add(name)
    return found


__all__ = ["COUNTERS", "Found", "Group", "Groups", "INDEX", "LOWER", "OFF", "Search", "Store", "TEXT", "Totals", "UPPER", "days", "findings",
           "grouped", "last", "search", "size", "terms", "totals"]
