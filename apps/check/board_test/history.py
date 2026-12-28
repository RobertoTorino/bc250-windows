# SPDX-License-Identifier: GPL-3.0-or-later
"""Test history in SQLite: every run, the result of every test and the key numbers, for counts that survive a restart
and for browsing and comparing past runs.

The full output stays in the engine's reports; the database only points to them. A run writes a few dozen rows and
the counts are one query, so the cost is small. The database is history.db in the app's data folder,
%LOCALAPPDATA%\\bc250-windows-suite\\win-check. Paths are stored as private() writes them, so it holds no user name."""

from __future__ import annotations

import logging
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from bc250_core import applog
from bc250_core.platform import app_data, expand, private

from . import APP_ID

SCHEMA_VERSION = 1
# The window's reports are <YYYYmmdd-HHMMSS>_<scope>.log, a command-line run's bc250-test-results-<YYYYmmdd-HHMMSS>.log,
# both in reports_dir() (board-test.ps1)
REPORT_GLOBS = ("*_*.log", "bc250-test-results-*.log")
_REPORT_NAME = re.compile(r"^(?:bc250-test-results-(\d{8}-\d{6})|(\d{8}-\d{6})_(.+))\.log$")
_TS_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - ")
_TAG = re.compile(r"^(?:SUCCESS|INFO|WARNING|ERROR|FAILURE|HINT|NOTE):\s*")
_REPORT_PATH = re.compile(r"Review results in (.+\.log)\.$")
SYSTEM_DETAILS = ("windows_build", "driver", "bios", "mitigations")     # kept only while keep_system_details is on


def db_path() -> Path:
    return app_data(APP_ID) / "history.db"


# ------------------------------------------------------------------ line scanning
_NUM = r"(-?\d+(?:\.\d+)?)"
# (regex on the line body without timestamp and tag, [metric names for its groups]): the lines board-test.ps1 prints
_METRICS: list[tuple[re.Pattern, list[str]]] = [
    (re.compile(rf"^gfx clock min {_NUM} / avg {_NUM} / max {_NUM} MHz"),
     ["stress.gfx_min", "stress.gfx_avg", "stress.gfx_max"]),
    (re.compile(rf"^GPU busy\s+avg {_NUM} / max {_NUM}"), ["stress.busy_avg", "stress.busy_max"]),
    (re.compile(rf"^GPU temp\s+max {_NUM}"), ["stress.gpu_temp_max"]),
    (re.compile(rf"^GPU power avg {_NUM} / max {_NUM}"), ["stress.gpu_power_avg", "stress.gpu_power_max"]),
    (re.compile(rf"^TSI temp\s+max {_NUM}"), ["stress.tsi_temp_max"]),
    (re.compile(rf"^Fan\s+max {_NUM}"), ["stress.fan_max"]),
    (re.compile(rf"^GPU voltage max {_NUM} mV"), ["stress.gpu_mv_max"]),
    (re.compile(rf"^CPU temp\s+max {_NUM}"), ["stress.cpu_temp_max"]),
    (re.compile(rf"^CPU clock min {_NUM} / avg {_NUM} MHz"), ["stress.cpu_mhz_min", "stress.cpu_mhz_avg"]),
    (re.compile(rf"^VRAM peak {_NUM} MiB"), ["stress.vram_peak"]),
    (re.compile(rf"^Shared peak {_NUM} MiB"), ["stress.shared_peak"]),
    (re.compile(rf"^Download: {_NUM} Mbps"), ["net.down_mbps"]),
    (re.compile(rf"^Upload: {_NUM} Mbps"), ["net.up_mbps"]),
    (re.compile(rf"^Idle latency: {_NUM} ms"), ["net.ping_ms"]),
    (re.compile(rf"^Sequential read: {_NUM} MB/s"), ["disk.read_mbps"]),
    (re.compile(rf"^Sequential write: {_NUM} MB/s at the start, {_NUM} MB/s at the end, {_NUM} MB/s average"),
     ["disk.write_start_mbps", "disk.write_end_mbps", "disk.write_avg_mbps"]),
    (re.compile(rf"^Random 4K read, queue depth 1: {_NUM} IOPS"), ["disk.iops_qd1"]),
    (re.compile(rf"^Random 4K read, queue depth 32: {_NUM} IOPS"), ["disk.iops_qd32"]),
    (re.compile(rf"^{_NUM} programs and apps installed, from {_NUM} source"), ["pkg.total", "pkg.sources"]),
]
_BENCH = re.compile(r"^BENCH:\s*(.*)$")
# Test 42: "Configuration: <model>, 6C/12T, 24 CUs, DPM max 2000 MHz, mitigations off, Windows build 26300"
_CONFIG = re.compile(r"^Configuration: .*?(\d+)C/(\d+)T, (\d+|unknown) CUs, .*mitigations (\w+), Windows build (\d+)")
_SYSTEM = re.compile(r"^System: .*, build (\d+)$")                             # test 00
_BIOS = re.compile(r"^BIOS: .* version '([^']*)'")                              # test 00
_GPU = re.compile(r"^GPU device: (.*), service '")                              # test 17
_ADAPTER = re.compile(r"^Display adapter: (.*), driver ([^,\s]+), status")     # test 17, one line per adapter
_CUS = re.compile(r"^Active Compute Units: (\d+) of 40")                        # test 21
_CU_ARRAY = re.compile(r"^CUs per shader array \(WGP masks\): ([\d, ]+)$")      # test 21, as administrator
_CORES = re.compile(r": (\d+) cores, (\d+) threads$")                           # test 25


@dataclass
class RunInfo:
    """What a run's report says about the board, and the numbers worth comparing between runs."""
    meta: dict[str, str] = field(default_factory=dict)  # windows_build, driver, bios, cus, cores, threads, mitigations
    metrics: dict[str, float] = field(default_factory=dict)
    report_path: str | None = None
    gpu_name: str | None = field(default=None, repr=False)     # test 17's GPU: its adapter's driver is the one kept
    _driver_of_gpu: bool = field(default=False, repr=False)

    def scan(self, raw: str) -> None:
        body = _TS_PREFIX.sub("", raw.rstrip("\r"))
        if m := _REPORT_PATH.search(body):
            self.report_path = str(expand(m.group(1)))
        if m := _BENCH.match(body):
            for kv in m.group(1).split():
                key, _, value = kv.partition("=")
                try:
                    self.metrics[f"bench.{key}"] = float(value)
                except ValueError:          # a value the run did not get is empty
                    pass
            return
        body = _TAG.sub("", body)
        if m := _CONFIG.match(body):
            cores, threads, cus, mit, build = m.groups()
            self.meta.update(cores=cores, threads=threads, mitigations=mit, windows_build=build)
            if cus != "unknown":
                self.meta["cus"] = cus
            return
        if m := _CU_ARRAY.match(body):
            for i, n in enumerate(v for v in m.group(1).replace(" ", "").split(",") if v):
                self.metrics[f"cu.sa{i}"] = float(n)
            return
        if m := _SYSTEM.match(body):
            self.meta.setdefault("windows_build", m.group(1))
        elif m := _BIOS.match(body):
            if m.group(1):
                self.meta.setdefault("bios", m.group(1))
        elif m := _GPU.match(body):
            self.gpu_name = m.group(1)
        elif m := _ADAPTER.match(body):
            if m.group(1) == self.gpu_name:
                self.meta["driver"], self._driver_of_gpu = m.group(2), True
            elif not self._driver_of_gpu:
                self.meta.setdefault("driver", m.group(2))
        elif m := _CUS.match(body):
            self.meta.setdefault("cus", m.group(1))
        elif m := _CORES.search(body):
            self.meta.setdefault("cores", m.group(1))
            self.meta.setdefault("threads", m.group(2))
        # Test 24: the registry values first, then the state Windows runs with, which wins
        elif body.startswith("The registry values that turn off the CPU mitigations are set."):
            self.meta["mitigations"] = "off"
        elif body.startswith("The CPU mitigations are on:") or body.startswith("Active mitigations remain for:"):
            self.meta["mitigations"] = "on"
        elif body.startswith("Windows reports no active CPU mitigations."):
            self.meta["mitigations"] = "off"
        for rx, names in _METRICS:
            if m := rx.match(body):
                for name, value in zip(names, m.groups()):
                    self.metrics[name] = float(value)
                break


def scan_report(lines: list[str]) -> RunInfo:
    info = RunInfo()
    for raw in lines:
        info.scan(raw)
    return info


@dataclass
class LatestResult:
    status: str
    hints: int
    started: str
    report_path: str | None = None    # the run's report, as private() writes it

    @property
    def report(self) -> Path | None:
        return expand(self.report_path) if self.report_path else None


@dataclass
class RunSummary:
    """One row of the History page: a run with its result counts."""
    id: int
    started: str
    finished: str | None
    scope: str
    source: str
    cancelled: bool
    exit_code: int | None
    windows_build: str | None
    driver: str | None
    bios: str | None
    cus: int | None
    cores: int | None
    threads: int | None
    mitigations: str | None
    report_path: str | None
    logs_removed: bool
    passed: int = 0
    warnings: int = 0
    failures: int = 0
    info: int = 0
    hints: int = 0

    @property
    def tests(self) -> int:
        return self.passed + self.warnings + self.failures + self.info

    @property
    def report(self) -> Path | None:
        return expand(self.report_path) if self.report_path else None


class History:
    def __init__(self, path: Path | None = None):
        self.path = path or db_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.recovered_from: Path | None = None     # set when a damaged database was moved aside
        try:
            self.db = self._open()
        except sqlite3.DatabaseError:
            self.recovered_from = self._move_aside()
            self.db = self._open()
        self.keep_system_details = True     # Windows build, driver, BIOS and mitigation state
        self._migrate()

    def _open(self) -> sqlite3.Connection:
        """Open the database; raise DatabaseError when it is damaged or holds objects this app never creates."""
        if self.path.is_symlink():
            raise sqlite3.DatabaseError("the history file is a symbolic link")
        db = sqlite3.connect(self.path)
        try:
            # A changed file must not be able to run code: no functions with side effects from triggers or views,
            # and no triggers or views at all (this app creates neither).
            db.execute("PRAGMA trusted_schema = OFF")
            db.execute("PRAGMA foreign_keys = ON")
            check = db.execute("PRAGMA quick_check").fetchone()[0]
            if check != "ok":
                raise sqlite3.DatabaseError(f"integrity check failed: {check}")
            foreign = db.execute("SELECT type, name FROM sqlite_master WHERE type IN ('trigger', 'view')").fetchall()
            if foreign:
                raise sqlite3.DatabaseError("unexpected objects in the database: "
                                            + ", ".join(f"{t} {n}" for t, n in foreign))
        except (sqlite3.DatabaseError, OSError):
            db.close()
            raise
        return db

    def _move_aside(self) -> Path:
        stamp = f"{self.path.name}.damaged-{datetime.now():%Y%m%d-%H%M%S}"
        target, n = self.path.with_name(stamp), 1
        while target.exists() or target.is_symlink():
            n += 1
            target = self.path.with_name(f"{stamp}-{n}")
        for suffix in ("", "-wal", "-shm", "-journal"):
            src = Path(str(self.path) + suffix)
            if src.exists() or src.is_symlink():
                src.rename(Path(str(target) + suffix))
        return target

    def close(self) -> None:
        self.db.close()

    def _migrate(self) -> None:
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version >= SCHEMA_VERSION:
            return
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS runs (
                id            INTEGER PRIMARY KEY,
                started       TEXT NOT NULL,            -- 'YYYY-MM-DD HH:MM:SS', local time
                finished      TEXT,
                scope         TEXT NOT NULL,            -- 'all', a category key, 'test-NN', 'import'
                source        TEXT NOT NULL,            -- 'gui' or 'script' (an imported report)
                report_path   TEXT UNIQUE,              -- the engine's report, as private() writes it
                exit_code     INTEGER,
                cancelled     INTEGER NOT NULL DEFAULT 0,
                windows_build TEXT, driver TEXT, bios TEXT,
                cus INTEGER, cores INTEGER, threads INTEGER, mitigations TEXT,
                logs_removed  INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS results (
                run_id  INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                test_id TEXT NOT NULL,
                status  TEXT NOT NULL,
                hints   INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (run_id, test_id)
            );
            CREATE TABLE IF NOT EXISTS metrics (
                run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                key    TEXT NOT NULL,
                value  REAL NOT NULL,
                PRIMARY KEY (run_id, key)
            );
            CREATE INDEX IF NOT EXISTS results_test ON results(test_id);
            CREATE INDEX IF NOT EXISTS runs_started ON runs(started);
        """)
        self.db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        self.db.commit()

    # -------------------------------------------------------------- writing
    def start_run(self, scope: str, report: Path | None, started: datetime | None = None) -> int:
        """A run the window starts; *report* is the file the engine writes (TestRunner.report)."""
        stored = _stored(report)
        if stored and self.db.execute("SELECT 1 FROM runs WHERE report_path = ?", (stored,)).fetchone():
            stored = None
        cur = self.db.execute(
            "INSERT INTO runs (started, scope, source, report_path) VALUES (?, ?, 'gui', ?)",
            ((started or datetime.now()).strftime("%Y-%m-%d %H:%M:%S"), scope, stored))
        self.db.commit()
        return int(cur.lastrowid)

    def record_result(self, run_id: int, test_id: str, status: str, hints: int) -> None:
        self.db.execute("INSERT OR REPLACE INTO results (run_id, test_id, status, hints) VALUES (?, ?, ?, ?)",
                        (run_id, test_id, status, hints))
        self.db.commit()

    def finish_run(self, run_id: int, info: RunInfo, exit_code: int | None, cancelled: bool) -> None:
        m = info.meta if self.keep_system_details else {k: v for k, v in info.meta.items()
                                                         if k not in SYSTEM_DETAILS}
        report = _stored(info.report_path)
        if report and self.db.execute("SELECT 1 FROM runs WHERE report_path = ? AND id != ?",
                                      (report, run_id)).fetchone():
            report = None
        self.db.execute(
            "UPDATE runs SET finished = ?, exit_code = ?, cancelled = ?, report_path = COALESCE(report_path, ?),"
            " windows_build = ?, driver = ?, bios = ?, cus = ?, cores = ?, threads = ?, mitigations = ? WHERE id = ?",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), exit_code, int(cancelled), report,
             m.get("windows_build"), m.get("driver"), m.get("bios"), _int(m.get("cus")), _int(m.get("cores")),
             _int(m.get("threads")), m.get("mitigations"), run_id))
        self.db.executemany("INSERT OR REPLACE INTO metrics (run_id, key, value) VALUES (?, ?, ?)",
                            [(run_id, k, v) for k, v in info.metrics.items()])
        self.db.commit()

    def delete_run(self, run_id: int) -> None:
        self.db.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        self.db.commit()

    # -------------------------------------------------------------- reading
    def latest_results(self) -> dict[str, LatestResult]:
        """The most recent result of every test, over all runs."""
        rows = self.db.execute("""
            SELECT test_id, status, hints, started, report_path FROM (
                SELECT r.test_id, r.status, r.hints, runs.started, runs.report_path,
                       ROW_NUMBER() OVER (PARTITION BY r.test_id ORDER BY runs.started DESC, runs.id DESC) AS n
                FROM results r JOIN runs ON runs.id = r.run_id)
            WHERE n = 1""").fetchall()
        return {row[0]: LatestResult(*row[1:]) for row in rows}

    def latest_config(self, column: str) -> tuple[int, str] | None:
        """Latest known (value, run date) of cus, cores or threads."""
        if column not in ("cus", "cores", "threads"):
            raise ValueError(column)
        row = self.db.execute(f"SELECT {column}, started FROM runs WHERE {column} IS NOT NULL "
                              "ORDER BY started DESC, id DESC LIMIT 1").fetchone()
        return (int(row[0]), row[1]) if row else None

    def latest_metric(self, key: str) -> tuple[float, str] | None:
        """Latest (value, run date) of a metric such as net.down_mbps."""
        row = self.db.execute("SELECT m.value, runs.started FROM metrics m JOIN runs ON runs.id = m.run_id "
                              "WHERE m.key = ? ORDER BY runs.started DESC, runs.id DESC LIMIT 1", (key,)).fetchone()
        return (float(row[0]), row[1]) if row else None

    def runs(self, since: str | None = None, until: str | None = None) -> list[RunSummary]:
        """Runs with at least one result, newest first; since and until are 'YYYY-MM-DD', both inclusive."""
        rows = self.db.execute("""
            SELECT runs.id, started, finished, scope, source, cancelled, exit_code, windows_build, driver, bios,
                   cus, cores, threads, mitigations, report_path, logs_removed,
                   SUM(r.status = 'success'), SUM(r.status = 'warning'), SUM(r.status = 'error'),
                   SUM(r.status = 'info'), SUM(r.hints)
            FROM runs JOIN results r ON r.run_id = runs.id
            WHERE (? IS NULL OR substr(started, 1, 10) >= ?) AND (? IS NULL OR substr(started, 1, 10) <= ?)
            GROUP BY runs.id ORDER BY started DESC, runs.id DESC""", (since, since, until, until)).fetchall()
        return [RunSummary(*row[:5], bool(row[5]), *row[6:15], bool(row[15]), *(int(v or 0) for v in row[16:]))
                for row in rows]

    def run_dates(self) -> tuple[str, str] | None:
        """('YYYY-MM-DD' of the first run, of the last run) of the runs with results, or None."""
        row = self.db.execute("SELECT MIN(substr(started, 1, 10)), MAX(substr(started, 1, 10)) FROM runs "
                              "WHERE id IN (SELECT run_id FROM results)").fetchone()
        return (row[0], row[1]) if row and row[0] else None

    def run_results(self, run_id: int) -> dict[str, tuple[str, int]]:
        """test id -> (status, hints) of one run."""
        return {t: (st, h) for t, st, h in self.db.execute(
            "SELECT test_id, status, hints FROM results WHERE run_id = ?", (run_id,))}

    def latest_run_metrics(self, key: str) -> dict[str, float]:
        """All metrics of the newest run that recorded *key* (empty when none did)."""
        row = self.db.execute("SELECT m.run_id FROM metrics m JOIN runs ON runs.id = m.run_id WHERE m.key = ? "
                              "ORDER BY runs.started DESC, runs.id DESC LIMIT 1", (key,)).fetchone()
        return self.run_metrics(row[0]) if row else {}

    def run_metrics(self, run_id: int) -> dict[str, float]:
        return {k: float(v) for k, v in self.db.execute("SELECT key, value FROM metrics WHERE run_id = ?", (run_id,))}

    def run_count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM runs").fetchone()[0]

    # -------------------------------------------------------------- import
    def import_reports(self, dirs: tuple[Path, ...] | None = None) -> int:
        """Add the reports no run in the database points to: runs from before the database existed and command-line
        runs. A report is known by its file name; one from within 15 s of a window's run without a report is that
        run's. Call it while no run is going: the report of a running test is not complete yet."""
        from .runner import parse_report, reports_dir      # runner imports nothing from here; avoids a cycle at load

        known = {Path(p).name for (p,) in self.db.execute(
            "SELECT report_path FROM runs WHERE report_path IS NOT NULL")}
        seen: dict[str, Path] = {}
        for d in dirs or (reports_dir(),):
            for pattern in REPORT_GLOBS:
                try:
                    for p in d.glob(pattern):
                        seen.setdefault(p.name, p)
                except OSError:
                    continue
        added = 0
        for name, path in sorted(seen.items()):
            if name in known or not (m := _REPORT_NAME.match(name)):
                continue
            try:
                started = datetime.strptime(m.group(1) or m.group(2), "%Y%m%d-%H%M%S")
            except ValueError:
                continue
            near = self.db.execute(
                "SELECT 1 FROM runs WHERE source = 'gui' AND report_path IS NULL"
                " AND abs(strftime('%s', started) - strftime('%s', ?)) <= 15",
                (started.strftime("%Y-%m-%d %H:%M:%S"),)).fetchone()
            if near:
                continue
            try:
                lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
            except OSError:
                continue
            statuses, hints = parse_report(lines)
            if not statuses:
                continue
            info = scan_report(lines)
            info.report_path = str(path)
            cur = self.db.execute(
                "INSERT INTO runs (started, finished, scope, source, report_path) VALUES (?, ?, ?, 'script', ?)",
                (started.strftime("%Y-%m-%d %H:%M:%S"), None, m.group(3) or "import", _stored(path)))
            run_id = int(cur.lastrowid)
            self.db.executemany("INSERT INTO results (run_id, test_id, status, hints) VALUES (?, ?, ?, ?)",
                                [(run_id, t, s, hints.get(t, 0)) for t, s in statuses.items()])
            self.finish_run(run_id, info, None, False)
            self.db.execute("UPDATE runs SET finished = NULL WHERE id = ?", (run_id,))
            added += 1
        self.db.commit()
        return added

    # -------------------------------------------------------------- cleanup
    def mark_logs_removed(self, removed: set[str] | set[Path]) -> None:
        """The runs whose report was removed keep their results, marked as without a report."""
        removed_names = {_stored(p) for p in removed}
        for run_id, report_path in self.db.execute(
                "SELECT id, report_path FROM runs WHERE logs_removed = 0 AND report_path IS NOT NULL").fetchall():
            if report_path in removed_names:
                self.db.execute("UPDATE runs SET logs_removed = 1 WHERE id = ?", (run_id,))
        self.db.commit()

    def scrub_system_details(self) -> None:
        """Forget the Windows builds, driver and BIOS versions and mitigation states of earlier runs."""
        if self.db.execute("SELECT 1 FROM runs WHERE windows_build IS NOT NULL OR driver IS NOT NULL"
                           " OR bios IS NOT NULL OR mitigations IS NOT NULL").fetchone():
            self.db.execute("UPDATE runs SET windows_build = NULL, driver = NULL, bios = NULL, mitigations = NULL")
            self.db.commit()

    def clear(self) -> None:
        self.db.executescript("DELETE FROM metrics; DELETE FROM results; DELETE FROM runs;")
        self.db.commit()
        self.db.execute("VACUUM")


def open_history(path: Path | None = None) -> History | None:
    """The history, or None when it cannot be opened at all: a broken database never stops the app. A damaged one is
    moved aside and a new one starts (History.recovered_from)."""
    try:
        return History(path)
    except (sqlite3.Error, OSError) as error:
        applog.result(f"The test history cannot be opened: {error}", logging.ERROR)
        return None


def _stored(path: Path | str | None) -> str | None:
    """A path as the database keeps it: private() writes the user's folders as %LOCALAPPDATA%, %APPDATA% and
    %USERPROFILE%, so it holds no user name. expand() gives the path back."""
    return private(str(path)) if path else None


def _int(value: str | None) -> int | None:
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None
