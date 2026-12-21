# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the logs are. The Benchmark page copies the frame times of a game's own benchmark into the runs folder: these are the
Windows runs. Add copies the Bazzite runs into a folder of their own: BC-250 Game Benchmark's copies of a game's own
benchmark, and MangoHud's logs."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core.platform import suite_data

from . import APP_ID, SUITE, frames, history, measures, names, profiles

GAME_LOGS = "*_frametimes_*.txt"                    # a game's own benchmark's, as Shadow of the Tomb Raider names them
COPIED_LOGS = (GAME_LOGS, "*_frametimes_*.csv")     # the Benchmark page's copies: these, and Cyberpunk 2077's frames.csv


@dataclass
class Entry:
    """A file of the list: its log and the game it is of (names.py), or why it cannot be used."""
    path: Path
    log: frames.Log | None
    problem: str = ""
    game: str = ""
    values: dict[str, str] = field(default_factory=dict)    # what the board did, from the readings beside it


def bazzite_folder() -> Path:
    """Beside the app's own folder, which the installer removes: a recording stays when the app goes."""
    return suite_data(SUITE) / f"{APP_ID}-bazzite-logs"


def runs_folder() -> Path:
    """The Benchmark page's frame times, beside the app's own folder as the Bazzite logs."""
    return suite_data(SUITE) / f"{APP_ID}-runs"


def files(bazzite: Path, runs: Path | None = None) -> list[Path]:
    """Every log file, the newest first; MangoHud's summaries and the readings beside a log left out."""
    found = [path for path in bazzite.glob("*.csv") if not path.name.endswith("_summary.csv")
             and measures.READINGS not in path.name] if bazzite.is_dir() else []
    found += [path for path in bazzite.glob(GAME_LOGS)] if bazzite.is_dir() else []
    found += [path for pattern in COPIED_LOGS for path in runs.glob(pattern)] if runs and runs.is_dir() else []
    return sorted(set(found), key=lambda path: path.stat().st_mtime, reverse=True)


def read(paths: list[Path], known: names.Titles | None = None, bazzite: Path | None = None) -> list[Entry]:
    """The logs at *paths*, each with its game's title. *known*: the installed games. A game's own log in *bazzite* is
    of Bazzite, any other of Windows."""
    entries = []
    for path in paths:
        system = frames.BAZZITE if bazzite and path.parent == bazzite else frames.WINDOWS
        try:
            log = frames.read(path, system)
            entries.append(Entry(path, log, values=_values(path, log.times)))
        except frames.LogError as error:
            entries.append(Entry(path, None, str(error)))
    known = known or names.Titles()
    for profile in profiles.PROFILES:               # the Benchmark page's games, whether installed here or not
        known.programs.setdefault(names.key(profile.program.removesuffix(".exe")), profile.title)
        if profile.title not in known.titles:
            known.titles.append(profile.title)
    games = names.games((entry.log.game for entry in entries if entry.log), known)
    for entry in entries:
        entry.game = games[entry.log.game] if entry.log else ""
    return entries


def _values(path: Path, times: list[float]) -> dict[str, str]:
    """The means of the readings beside a game's own log, over the benchmark itself."""
    samples = measures.read(measures.beside(path)) if measures.FRAMETIMES in path.name else []
    return measures.means(measures.during(samples, path.stat().st_mtime, frames.seconds(times))) if samples else {}


def add_history(source: Path, runs: Path) -> int:
    """The series of Bazzite in the histories in *source* and the folders in it; returns how many are new."""
    return sum(history.merge(path, runs, frames.BAZZITE) for path in sorted(source.rglob(history.NAME)))


def add_bazzite(source: Path, bazzite: Path) -> int:
    """Copies the Bazzite runs in *source* and the folders in it, with the readings beside them, and returns how many:
    MangoHud's logs and a game's own logs. One that is there already stays as it is."""
    added = 0
    for path in sorted({*source.rglob("*.csv"), *source.rglob(GAME_LOGS)}):
        target = bazzite / path.name
        if target.exists() or path.name.endswith("_summary.csv"):
            continue
        try:
            if frames.read(path, frames.BAZZITE).system != frames.BAZZITE:
                continue
        except frames.LogError:
            continue
        bazzite.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        added += 1
    for path in source.rglob(f"*{measures.READINGS}*.csv"):
        log = path.stem.replace(measures.READINGS, measures.FRAMETIMES)
        if not (bazzite / path.name).exists() and any((bazzite / f"{log}{end}").is_file() for end in (".csv", ".txt")):
            shutil.copy2(path, bazzite / path.name)
    return added
