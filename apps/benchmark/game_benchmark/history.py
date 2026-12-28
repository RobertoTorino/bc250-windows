# SPDX-License-Identifier: GPL-3.0-or-later
"""Every series, kept in SQLite in the runs folder (owner, 17-12-2026): the board at its start with the kernel and the
driver, how it ended, and its runs with what the board did in each. series.json is only for Resume. A series recorded
before this has only its files: put_together() groups them by their times."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core import applog

from . import board, frames

NAME = "history.db"
GAP = 6 * 60                            # s: runs further apart are of two series; a run and its keys take 2 to 4 minutes
COUNTED = 4                             # runs that count in a whole series, after its warm-up
LOW = "1% low"                          # the frame rate beside the average, with a run's values
_TABLES = """
CREATE TABLE IF NOT EXISTS series (id TEXT PRIMARY KEY, game TEXT, system TEXT, started REAL, ended REAL, outcome TEXT,
                                   board TEXT);
CREATE TABLE IF NOT EXISTS runs (series TEXT, run INTEGER, state TEXT, average TEXT, note TEXT, counts INTEGER, file TEXT,
                                 readings TEXT, PRIMARY KEY (series, run));
"""


@dataclass
class Series:
    id: str
    game: str
    system: str
    started: float
    outcome: str = ""
    board: dict[str, str] = field(default_factory=dict)
    runs: list[dict] = field(default_factory=list)      # as series.json has them


@dataclass
class Run:
    """A run that only has its files."""
    file: str
    game: str
    system: str
    recorded: float
    average: str
    values: dict[str, str]


def kernel(values: dict[str, str]) -> str:
    """The kernel of a board, or Windows' version and build."""
    return values.get("Kernel") or values.get("Windows") or board.NONE


def driver(values: dict[str, str]) -> str:
    return values.get("Mesa") or values.get("GPU driver") or board.NONE


def store(folder: Path, state: dict, system: str = frames.WINDOWS) -> bool:
    """The series as it is now. False when it could not be saved: a series goes on without its history."""
    if not state.get("id") or not state.get("runs"):
        return True
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(folder / NAME)) as db, db:
            db.executescript(_TABLES)
            _put(db, (state["id"], state["game"], system, state.get("started"), state.get("ended"),
                      state.get("outcome", ""), json.dumps(state.get("board", {}))),
                 [(state["id"], number, run["state"], run["average"], run["note"], int(run["counts"]), run["file"],
                   json.dumps(run.get("gpu", {}))) for number, run in enumerate(state["runs"])])
    except (OSError, sqlite3.Error) as error:
        applog.once(f"The history could not be saved: {error}")
        return False
    return True


def _put(db: sqlite3.Connection, series: tuple, runs: list[tuple]) -> None:
    db.execute("INSERT OR REPLACE INTO series VALUES (?, ?, ?, ?, ?, ?, ?)", series)
    db.executemany("INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)", runs)


def _rows(path: Path) -> tuple[list[tuple], list[tuple]]:
    """The two tables of a history, opened to read only; empty without one, or with one of another kind."""
    if not path.is_file():
        return [], []
    try:
        with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
            return (db.execute("SELECT id, game, system, started, ended, outcome, board FROM series").fetchall(),
                    db.execute("SELECT series, run, state, average, note, counts, file, readings FROM runs "
                               "ORDER BY series, run").fetchall())
    except sqlite3.Error as error:
        applog.once(f"The history {path.name} could not be read: {error}")
        return [], []


def _values(text: str) -> dict[str, str]:
    try:
        found = json.loads(text or "{}")
    except (TypeError, ValueError):
        return {}
    return {str(name): str(value) for name, value in found.items()} if isinstance(found, dict) else {}


def load(folder: Path) -> list[Series]:
    series, runs = _rows(folder / NAME)
    found = {row[0]: Series(row[0], row[1], row[2], row[3] or 0.0, row[5] or "", _values(row[6])) for row in series}
    for key, _number, state, average, note, counts, file, readings in runs:
        if key in found:
            found[key].runs.append({"state": state, "average": average, "note": note, "counts": bool(counts), "file": file,
                                    "gpu": _values(readings)})
    return list(found.values())


def merge(source: Path, folder: Path, system: str) -> int:
    """Copies *system*'s series of the history *source* into the one in *folder*, and returns how many are new."""
    series, runs = _rows(source)
    known = {row[0] for row in _rows(folder / NAME)[0]}
    chosen = [row for row in series if row[2] == system]
    if not chosen:
        return 0
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(folder / NAME)) as db, db:
            db.executescript(_TABLES)
            for row in chosen:
                _put(db, row, [run for run in runs if run[0] == row[0]])
    except (OSError, sqlite3.Error) as error:
        applog.once(f"The history could not be saved: {error}")
        return 0
    return sum(row[0] not in known for row in chosen)


def put_together(runs: Iterable[Run]) -> list[Series]:
    """The series of runs without a history: those of a game on a system that follow each other. The warm-up's values
    were not kept."""
    found: list[Series] = []
    last: Run | None = None
    for run in sorted(runs, key=lambda run: (run.game, run.system, run.recorded)):
        if (last is None or (run.game, run.system) != (last.game, last.system) or run.recorded - last.recorded > GAP
                or len(found[-1].runs) > COUNTED):
            found.append(Series(f"files:{run.file}", run.game, run.system, run.recorded, runs=[
                {"state": "Done", "average": board.NONE, "note": "Warm-up, does not count", "counts": False, "file": ""}]))
        found[-1].runs.append({"state": "Done", "average": run.average, "note": "", "counts": True, "file": run.file,
                               "gpu": run.values})
        last = run
    return found
