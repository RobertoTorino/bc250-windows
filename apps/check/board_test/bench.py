# SPDX-License-Identifier: GPL-3.0-or-later
"""Performance benchmark (test 42): the baseline, the scores and the run history.

The engine measures the CPU on 1 thread and on every thread (its own matrix product) and the GPU's FP32 compute
(vkpeak), and prints one machine-readable line, "BENCH: key=value ...". Scores are 100 x result / baseline, where the
baseline is a run on a stock BC-250 (6C/12T, 24 CUs), saved as bench-baseline.json in the default report folder."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from bc250_core.platform import app_data, private
from bc250_core.text import window_title

from . import APP_ID, APP_NAME

BASELINE_NAME = "bench-baseline.json"
HISTORY_NAME = "bc250-bench-history.csv"
_TS_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - ")


def baseline_path() -> Path:
    """The engine keeps one baseline whatever folder its report goes to:
    %LOCALAPPDATA%\\bc250-windows-suite\\win-check\\reports\\bench-baseline.json."""
    return app_data(APP_ID) / "reports" / BASELINE_NAME


def parse_bench_line(line: str) -> dict[str, str] | None:
    """The key=value pairs of a "BENCH: ..." line, with or without the report's time in front (empty values
    dropped), or None."""
    body = _TS_PREFIX.sub("", line)
    if not body.startswith("BENCH: "):
        return None
    pairs = (kv.split("=", 1) for kv in body[7:].split() if "=" in kv)
    return {k: v for k, v in pairs if v}


def bench_from_report(path: Path) -> dict[str, str] | None:
    """The last BENCH line of a report, or None when the report has none."""
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        if (found := parse_bench_line(line)) is not None:
            return found
    return None


def _num(value: object) -> float | None:
    try:
        v = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None


def score(value: object, base: object) -> int | None:
    v, b = _num(value), _num(base)
    return round(100 * v / b) if v and b else None


def load_baseline(path: Path) -> dict | None:
    try:
        # utf-8-sig: a baseline saved by hand in Notepad may start with a byte order mark
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def current_baseline() -> dict | None:
    return load_baseline(baseline_path())


def describe_baseline(base: dict | None) -> str:
    if not base:
        return ("No baseline yet. Run the benchmark once on a stock board with \"Save as baseline\" checked. "
                "A stock board has 24 CUs, 6 cores and 12 threads.")
    return (f"Baseline (= 100): {base.get('cores', '?')}C/{base.get('threads', '?')}T, {base.get('cus', '?')} CUs, "
            f"~{base.get('gpu_mhz', '?')} MHz, measured {base.get('date', '?')}. "
            f"CPU {base.get('cpu_multi', '?')} ops/s, GPU {base.get('gpu_fp32', '?')} GFLOPS.")


def load_history() -> list[dict[str, str]]:
    """Every benchmark run in bc250-bench-history.csv, the oldest first. Its columns are date, cores, threads, cus,
    gpu_max_mhz, gpu_mhz, mitigations, cpu_single, cpu_multi, gpu_fp32, gpu_copy_gbps, cpu_score, gpu_score and
    windows_build."""
    from .graph import history_csv
    path = history_csv()
    if path is None:
        return []
    try:
        with path.open(newline="", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def last_result() -> dict[str, str] | None:
    """The newest run in the history."""
    rows = load_history()
    return rows[-1] if rows else None


def scores_for(result: dict, base: dict | None) -> tuple[int | None, int | None, int | None]:
    """(CPU multi-thread, CPU single-thread, GPU) scores against base; falls back to the scores the engine stored
    when there is no baseline. The history stores no single-thread score, a BENCH line does."""
    if base:
        return (score(result.get("cpu_multi"), base.get("cpu_multi")),
                score(result.get("cpu_single"), base.get("cpu_single")),
                score(result.get("gpu_fp32"), base.get("gpu_fp32")))
    as_int = lambda k: round(_num(result.get(k))) if _num(result.get(k)) else None  # noqa: E731
    return as_int("cpu_score"), as_int("cpu1_score"), as_int("gpu_score")


class BenchHistoryDialog(QDialog):
    COLUMNS = [
        ("Date", "date"), ("Cores/threads", None), ("CUs", "cus"), ("GPU MHz", "gpu_mhz"),
        ("DPM max MHz", "gpu_max_mhz"), ("CPU 1T ops/s", "cpu_single"), ("CPU MT ops/s", "cpu_multi"),
        ("GPU GFLOPS", "gpu_fp32"), ("VRAM GB/s", "gpu_copy_gbps"), ("CPU score", None), ("CPU 1T score", None),
        ("GPU score", None), ("Mitigations", "mitigations"), ("Windows build", "windows_build"),
    ]

    def __init__(self, base: dict | None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title("benchmark history", APP_NAME))
        self.resize(1150, 480)
        layout = QVBoxLayout(self)
        info = QLabel(describe_baseline(base) + "<br>Scores are recalculated against the current baseline.")
        info.setWordWrap(True)
        layout.addWidget(info)

        rows = list(reversed(load_history()))
        self.table = table = QTableWidget(len(rows), len(self.COLUMNS))
        table.setHorizontalHeaderLabels([c[0] for c in self.COLUMNS])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        for r, row in enumerate(rows):
            cpu, cpu1, gpu = scores_for(row, base)
            computed = {"Cores/threads": f"{row.get('cores') or '?'}C/{row.get('threads') or '?'}T",
                        "CPU score": cpu, "CPU 1T score": cpu1, "GPU score": gpu}
            for c, (title, key) in enumerate(self.COLUMNS):
                value = row.get(key, "") if key else computed[title]
                table.setItem(r, c, QTableWidgetItem("" if value is None else str(value)))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(table, 1)
        if not rows:
            from .graph import folders
            layout.addWidget(QLabel("No benchmark runs found in " + " or ".join(private(f) for f in folders()) + "."))

        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(close)
        layout.addLayout(row)
