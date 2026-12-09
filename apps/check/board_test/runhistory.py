# SPDX-License-Identifier: GPL-3.0-or-later
"""The History page: past runs by date. One selected run shows its results and numbers, two selected are compared."""

from __future__ import annotations

import html
from collections.abc import Callable

from PyQt6.QtCore import QDate, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QDateEdit, QHBoxLayout, QHeaderView, QLabel, QSplitter, QTableWidget,
    QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)

from bc250_core.theme import ORANGE, muted
from bc250_core.widgets import ActionPill, current_theme, hint_label, page_header

from .catalog import CATEGORIES, CATEGORY_OF, TESTS
from .history import History, RunSummary
from .runner import ERROR, INFO, SUCCESS, WARNING
from .widgets import LINE_COLORS, STATE_LABEL

BETTER, WORSE = LINE_COLORS[SUCCESS], LINE_COLORS[WARNING]
SEVERITY = {SUCCESS: 0, INFO: 0, WARNING: 1, ERROR: 2}
SAME_WITHIN = 0.02            # differences under 2 % count as unchanged (measurement noise)

# key: (label, unit, decimals, True = higher is better / False = lower / None = neither); history.RunInfo's keys
METRICS: dict[str, tuple[str, str, int, bool | None]] = {
    "bench.cpu_score": ("CPU score (baseline = 100)", "", 0, True),
    "bench.cpu1_score": ("CPU single-thread score", "", 0, True),
    "bench.gpu_score": ("GPU score (baseline = 100)", "", 0, True),
    "bench.cpu_multi": ("CPU multi-thread", "ops/s", 1, True),
    "bench.cpu_single": ("CPU single-thread", "ops/s", 1, True),
    "bench.gpu_fp32": ("GPU FP32 compute", "GFLOPS", 1, True),
    "bench.gpu_copy": ("GPU VRAM copy", "GB/s", 1, True),
    "bench.gpu_mhz": ("GPU clock in benchmark", "MHz", 0, True),
    "stress.gfx_min": ("Stress: GPU clock min", "MHz", 0, True),
    "stress.gfx_avg": ("Stress: GPU clock avg", "MHz", 0, True),
    "stress.gfx_max": ("Stress: GPU clock max", "MHz", 0, True),
    "stress.busy_avg": ("Stress: GPU busy avg", "%", 0, None),
    "stress.busy_max": ("Stress: GPU busy max", "%", 0, None),
    "stress.gpu_temp_max": ("Stress: GPU temperature max", "°C", 1, False),
    "stress.tsi_temp_max": ("Stress: TSI temperature max", "°C", 0, False),
    "stress.cpu_temp_max": ("Stress: CPU temperature max", "°C", 1, False),
    "stress.gpu_power_avg": ("Stress: GPU power avg", "W", 1, None),
    "stress.gpu_power_max": ("Stress: GPU power max", "W", 1, None),
    "stress.gpu_mv_max": ("Stress: GPU voltage max", "mV", 0, None),
    "stress.fan_max": ("Stress: fan max", "RPM", 0, False),
    "stress.cpu_mhz_min": ("Stress: CPU clock min", "MHz", 0, True),
    "stress.cpu_mhz_avg": ("Stress: CPU clock avg", "MHz", 0, True),
    "stress.vram_peak": ("Stress: VRAM peak", "MiB", 0, None),
    "stress.shared_peak": ("Stress: shared memory peak", "MiB", 0, None),
    "disk.read_mbps": ("Disk sequential read", "MB/s", 0, True),
    "disk.write_start_mbps": ("Disk write, start", "MB/s", 0, True),
    "disk.write_end_mbps": ("Disk write, end", "MB/s", 0, True),
    "disk.write_avg_mbps": ("Disk write, average", "MB/s", 0, True),
    "disk.iops_qd1": ("Disk random 4K read QD1", "IOPS", 0, True),
    "disk.iops_qd32": ("Disk random 4K read QD32", "IOPS", 0, True),
    "net.down_mbps": ("Internet download", "Mbps", 1, True),
    "net.up_mbps": ("Internet upload", "Mbps", 1, True),
    "net.ping_ms": ("Internet latency (idle)", "ms", 1, False),
    "cu.sa0": ("CUs in shader array 1", "", 0, None),
    "cu.sa1": ("CUs in shader array 2", "", 0, None),
    "cu.sa2": ("CUs in shader array 3", "", 0, None),
    "cu.sa3": ("CUs in shader array 4", "", 0, None),
    "pkg.total": ("Programs and apps installed", "", 0, None),
    "pkg.sources": ("Sources of programs", "", 0, None),
}
CONFIG_ONLY = {"bench.cores", "bench.threads", "bench.cus"}     # shown with the configuration instead

COLUMNS = ["Date", "What ran", "Tests", "Passed", "Warnings", "Errors", "Hints", "CUs", "Cores"]


def scope_text(run: RunSummary) -> str:
    if run.scope == "import":
        return "Imported report"
    if run.scope == "all":
        return "All tests"
    if run.scope.startswith("test-") and (t := TESTS.get(run.scope[5:])):
        return f"Test {t.id} {t.name}"
    for cat in CATEGORIES:
        if cat.key == run.scope:
            return cat.title
    return run.scope


def _gray() -> str:
    return muted(current_theme())


def _e(value: object) -> str:
    return html.escape("—" if value is None or value == "" else str(value))


def _count(n: int, word: str) -> str:
    return f"<b>{n}</b> {word}{'' if n == 1 else 's'}"


def _mix(base: str, color: str, share: float) -> str:
    """*color* laid over *base* at *share*, as one solid color."""
    a, b = QColor(base), QColor(color)
    return QColor(*(round(x + (y - x) * share) for x, y in ((a.red(), b.red()), (a.green(), b.green()),
                                                           (a.blue(), b.blue())))).name()


def _fmt(key: str, value: float | None) -> str:
    if value is None:
        return "—"
    _label, unit, decimals, _better = METRICS.get(key, (key, "", 2, None))
    return f"{value:,.{decimals}f}" + (f" {unit}" if unit else "")


def _metric_keys(*metric_sets: dict[str, float]) -> list[str]:
    keys = {k for m in metric_sets for k in m} - CONFIG_ONLY
    order = list(METRICS)
    return sorted(keys, key=lambda k: (order.index(k) if k in order else len(order), k))


def _status_cell(status: str | None, hints: int = 0) -> str:
    gray = _gray()
    if status is None:
        return f"<td style='color:{gray};'>not run</td>"
    extra = f" <span style='color:{gray};'>· {hints} hint{'s' if hints != 1 else ''}</span>" if hints else ""
    return (f"<td><span style='color:{LINE_COLORS.get(status, gray)}; font-weight:600;'>"
            f"{_e(STATE_LABEL.get(status) or status)}</span>{extra}</td>")


def _test_link(tid: str) -> str:
    t = TESTS.get(tid)
    return (f"<a href='test:{tid}' style='color:{current_theme().text}; text-decoration:none;'>"
            f"[{_e(tid)}] {_e(t.name if t else '?')}</a>")


def _config_rows(run: RunSummary) -> list[tuple[str, str]]:
    return [("CUs", _e(run.cus)), ("Cores / threads", f"{_e(run.cores)} / {_e(run.threads)}"),
            ("Windows build", _e(run.windows_build)), ("GPU driver", _e(run.driver)), ("BIOS", _e(run.bios)),
            ("Mitigations", _e(run.mitigations))]


TABLE = "<table cellspacing='0' cellpadding='4' style='margin-bottom:10px;'>"


def _th() -> str:
    return f"<th align='left' style='color:{_gray()}; font-weight:600; padding-right:18px;'>"


def render_run(run: RunSummary, results: dict[str, tuple[str, int]], metrics: dict[str, float]) -> str:
    gray, th = _gray(), _th()
    state = "canceled" if run.cancelled else (
        "imported from its report" if run.source == "script" else
        f"finished {run.finished[11:16] if run.finished[:10] == run.started[:10] else run.finished[:16]}"
        if run.finished else "did not finish")
    parts = [f"<h2 style='margin-bottom:0;'>{_e(run.started[:16])} — {_e(scope_text(run))}</h2>",
             f"<p style='color:{gray}; margin-top:2px;'>{_e(state)}</p>"]
    parts.append(TABLE + "<tr>" + "".join(f"<td style='padding-right:22px;'>{x}</td>" for x in (
        _count(run.tests, "test"),
        f"<span style='color:{BETTER};'><b>{run.passed + run.info}</b> passed</span>",
        f"<span style='color:{LINE_COLORS[WARNING]};'>{_count(run.warnings, 'warning')}</span>",
        f"<span style='color:{LINE_COLORS[ERROR]};'>{_count(run.failures, 'error')}</span>",
        f"<span style='color:{LINE_COLORS['hint']};'>{_count(run.hints, 'hint')}</span>")) + "</tr></table>")
    parts.append("<h3>Configuration</h3>" + TABLE + "".join(
        f"<tr>{th}{label}</th><td>{value}</td></tr>" for label, value in _config_rows(run)) + "</table>")
    parts.append("<h3>Results</h3>" + TABLE)
    for cat in CATEGORIES:
        ids = [t for t in cat.test_ids if t in results]
        if not ids:
            continue
        parts.append(f"<tr><td colspan='2' style='color:{gray}; padding-top:8px;'><i>{_e(cat.title)}</i></td></tr>")
        parts += [f"<tr><td style='padding-right:24px;'>{_test_link(t)}</td>{_status_cell(*results[t])}</tr>"
                  for t in ids]
    parts.append("</table>")
    keys = _metric_keys(metrics)
    if keys:
        parts.append("<h3>Measurements</h3>" + TABLE + "".join(
            f"<tr>{th}{_e(METRICS.get(k, (k,))[0])}</th><td align='right'>{_e(_fmt(k, metrics[k]))}</td></tr>"
            for k in keys) + "</table>")
    if run.report_path:
        note = " (removed)" if run.logs_removed else ""
        parts.append(f"<p style='color:{gray}; font-size:small;'>Report{note}: {_e(run.report_path)}</p>")
    return "".join(parts)


def _delta(key: str, a: float | None, b: float | None) -> str:
    gray = _gray()
    if a is None or b is None:
        return f"<td style='color:{gray};'>—</td>"
    diff = b - a
    rel = diff / abs(a) if a else (0.0 if diff == 0 else 1.0)
    better = METRICS.get(key, ("", "", 2, None))[3]
    if abs(rel) < SAME_WITHIN:
        return f"<td style='color:{gray};'>same</td>"
    color = gray if better is None else BETTER if (diff > 0) == better else WORSE
    sign = "+" if diff > 0 else "−"
    pct = f" ({sign}{abs(rel):.0%})" if a else ""
    return f"<td style='color:{color};'>{sign}{_e(_fmt(key, abs(diff)))}{pct}</td>"


def render_compare(a: RunSummary, ra: dict[str, tuple[str, int]], ma: dict[str, float],
                   b: RunSummary, rb: dict[str, tuple[str, int]], mb: dict[str, float],
                   only_differences: bool) -> str:
    """a is the older run, b the newer one; differences read from a to b."""
    gray, th = _gray(), _th()
    head = (f"<tr>{th}</th>{th}{_e(a.started[:16])}<br><span style='font-weight:normal;'>{_e(scope_text(a))}</span></th>"
            f"{th}{_e(b.started[:16])}<br><span style='font-weight:normal;'>{_e(scope_text(b))}</span></th>"
            f"{th}Change</th></tr>")
    parts = ["<h2 style='margin-bottom:0;'>Comparison</h2>",
             f"<p style='color:{gray}; margin-top:2px;'>The older run is on the left. Green is better, orange is worse. "
             f"Differences under {SAME_WITHIN:.0%} count as the same.</p>", "<h3>Summary</h3>", TABLE, head]
    rows = [("Passed", a.passed + a.info, b.passed + b.info, True), ("Warnings", a.warnings, b.warnings, False),
            ("Errors", a.failures, b.failures, False), ("Hints", a.hints, b.hints, False)]
    for label, va, vb, higher in rows:
        if va == vb:
            change = f"<td style='color:{gray};'>same</td>"
        else:
            change = f"<td style='color:{BETTER if (vb > va) == higher else WORSE};'>{vb - va:+d}</td>"
        parts.append(f"<tr>{th}{label}</th><td>{_e(va)}</td><td>{_e(vb)}</td>{change}</tr>")
    for (label, va), (_l, vb) in zip(_config_rows(a), _config_rows(b)):
        known = "—" not in f"{va}{vb}"         # a run without the value is no change
        changed = f"<td style='color:{LINE_COLORS[WARNING]};'>changed</td>" if known and va != vb else "<td></td>"
        parts.append(f"<tr>{th}{label}</th><td>{va}</td><td>{vb}</td>{changed}</tr>")
    parts.append("</table>")

    ids = [t for c in CATEGORIES for t in c.test_ids if t in ra or t in rb]
    test_rows = []
    for tid in ids:
        st_a, h_a = ra.get(tid, (None, 0))
        st_b, h_b = rb.get(tid, (None, 0))
        if st_a is None or st_b is None:
            change = f"<td style='color:{gray};'>only in one run</td>"
            differs = True
        elif SEVERITY.get(st_a, 0) != SEVERITY.get(st_b, 0):
            worse = SEVERITY.get(st_b, 0) > SEVERITY.get(st_a, 0)
            change = f"<td style='color:{WORSE if worse else BETTER};'>{'worse' if worse else 'better'}</td>"
            differs = True
        else:
            differs = st_a != st_b          # OK <-> info; a different number of hints alone is no difference
            change = f"<td style='color:{gray};'>{'changed' if differs else 'same'}</td>"
        if only_differences and not differs:
            continue
        test_rows.append(f"<tr><td style='padding-right:24px;'>{_test_link(tid)}</td>"
                         f"{_status_cell(st_a, h_a)}{_status_cell(st_b, h_b)}{change}</tr>")
    title = "Tests with a different result" if only_differences else "Results"
    parts.append(f"<h3>{title}</h3>")
    if test_rows:
        parts.append(TABLE + head.replace(f"{th}</th>", f"{th}Test</th>", 1) + "".join(test_rows) + "</table>")
    else:
        parts.append(f"<p style='color:{gray};'>Every test that ran in both has the same result.</p>")

    keys = _metric_keys(ma, mb)
    if only_differences:
        keys = [k for k in keys if k in ma and k in mb]
    if keys:
        parts.append("<h3>Measurements</h3>" + TABLE + head.replace(f"{th}</th>", f"{th}Measurement</th>", 1))
        for k in keys:
            va, vb = ma.get(k), mb.get(k)
            parts.append(f"<tr>{th}{_e(METRICS.get(k, (k,))[0])}</th><td align='right'>{_e(_fmt(k, va))}</td>"
                         f"<td align='right'>{_e(_fmt(k, vb))}</td>{_delta(k, va, vb)}</tr>")
        parts.append("</table>")
    return "".join(parts)


class HistoryPage(QWidget):
    """Runs between two dates; select one to see it, two to compare them."""

    open_test = pyqtSignal(str)
    show_files = pyqtSignal(list)          # list[Path]: the selected run's report

    def __init__(self, history: Callable[[], History | None], parent: QWidget | None = None):
        super().__init__(parent)
        self._history = history
        self._runs: list[RunSummary] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        head, _title = page_header("History")
        self.all_dates = ActionPill("All dates", "Every run", "Show every run in the history.")
        self.all_dates.clicked.connect(self._reset_dates)
        self.report = ActionPill("Report", "Selected run", "Read the report of the selected run.")
        self.report.clicked.connect(self._show_report)
        head.addWidget(self.all_dates)
        head.addWidget(self.report)
        layout.addLayout(head)
        layout.addWidget(hint_label("Select a run to see its results, or two runs to compare them."))

        row = QHBoxLayout()
        row.addWidget(QLabel("From"))
        self.since = self._date_edit()
        row.addWidget(self.since)
        row.addWidget(QLabel("to"))
        self.until = self._date_edit()
        row.addWidget(self.until)
        self.count = QLabel()
        self.count.setStyleSheet(f"color:{_gray()};")
        row.addSpacing(10)
        row.addWidget(self.count)
        row.addStretch(1)
        self.only_diff = QCheckBox("Only differences")
        self.only_diff.setToolTip("Show only the tests whose result changed, and the measurements both runs have.")
        self.only_diff.setChecked(True)
        self.only_diff.toggled.connect(self._show_selection)
        row.addWidget(self.only_diff)
        layout.addLayout(row)

        self.split = QSplitter(Qt.Orientation.Vertical)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        # A dim amber selection, the accent a third over the table, with the theme's text: the full accent with its
        # dark text is hard to read over a whole row.
        theme = current_theme()
        dim = _mix(theme.base, theme.accent, 0.35)
        self.table.setStyleSheet("QTableWidget { outline:0; }"
                                 f"QTableWidget::item:selected {{ background:{dim}; color:{theme.text}; }}")
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._show_selection)
        self.view = QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.anchorClicked.connect(self._link)
        self.split.addWidget(self.table)
        self.split.addWidget(self.view)
        self.split.setSizes([260, 420])
        layout.addWidget(self.split, 1)

        self.since.dateChanged.connect(self._filter_changed)
        self.until.dateChanged.connect(self._filter_changed)
        self._range: tuple[str, str] | None = None
        self.reload()

    @staticmethod
    def _date_edit() -> QDateEdit:
        edit = QDateEdit()
        edit.setCalendarPopup(True)
        edit.setDisplayFormat("yyyy-MM-dd")
        return edit

    # ------------------------------------------------------------------ data
    def reload(self) -> None:
        """Read the history again, after a run; the chosen dates stay."""
        history = self._history()
        enabled = history is not None
        for w in (self.since, self.until, self.all_dates, self.table, self.only_diff):
            w.setEnabled(enabled)
        if history is None:
            self._runs = []
            self.table.setRowCount(0)
            self.count.clear()
            self.report.setEnabled(False)
            self.view.setHtml(f"<p style='color:{_gray()};'>The test history could not be opened.</p>")
            return
        dates = history.run_dates()
        old_range, self._range = self._range, dates
        if dates:
            first, last = (QDate.fromString(d, "yyyy-MM-dd") for d in dates)
            today = QDate.currentDate()
            for edit in (self.since, self.until):
                edit.blockSignals(True)
                edit.setDateRange(first, max(last, today))
            # Follow new runs while the end date was at the newest run; otherwise keep the user's choice.
            if old_range is None or self.until.date().toString("yyyy-MM-dd") >= old_range[1]:
                self.until.setDate(max(last, today))
            if old_range is None or self.since.date() < first:
                self.since.setDate(first)
            for edit in (self.since, self.until):
                edit.blockSignals(False)
        self._fill()

    def _reset_dates(self) -> None:
        if self._range:
            for edit, date in ((self.since, QDate.fromString(self._range[0], "yyyy-MM-dd")),
                               (self.until, self.until.maximumDate())):
                edit.blockSignals(True)
                edit.setDate(date)
                edit.blockSignals(False)
            self._fill()

    def _filter_changed(self) -> None:
        if self.since.date() > self.until.date():
            sender = self.sender()
            other = self.until if sender is self.since else self.since
            other.blockSignals(True)
            other.setDate(sender.date())
            other.blockSignals(False)
        self._fill()

    def _fill(self) -> None:
        history = self._history()
        selected = {self._runs[i].id for i in self._selected_rows()} if self._runs else set()
        self._runs = history.runs(self.since.date().toString("yyyy-MM-dd"),
                                  self.until.date().toString("yyyy-MM-dd")) if history and self._range else []
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setRowCount(len(self._runs))
        for i, run in enumerate(self._runs):
            cells = [run.started[:16], scope_text(run) + (" (canceled)" if run.cancelled else ""), str(run.tests),
                     str(run.passed + run.info), str(run.warnings), str(run.failures), str(run.hints),
                     "—" if run.cus is None else str(run.cus),
                     "—" if run.cores is None else f"{run.cores}C/{run.threads or '?'}T"]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col >= 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(i, col, item)
            for col, value in ((4, run.warnings), (5, run.failures)):
                if value:
                    self.table.item(i, col).setForeground(QColor(ORANGE))
            if run.id in selected:
                self.table.selectRow(i)
        self.table.blockSignals(False)
        total = len(self._runs)
        self.count.setText(f"{total} run{'s' if total != 1 else ''}" if self._range else "No runs yet")
        self._show_selection()

    # ------------------------------------------------------------------ view
    def _selected_rows(self) -> list[int]:
        return sorted({i.row() for i in self.table.selectionModel().selectedRows()})

    def _show_selection(self) -> None:
        history = self._history()
        rows = self._selected_rows()
        self.report.setEnabled(len(rows) == 1)
        self.only_diff.setVisible(len(rows) == 2)
        if history is None:
            return
        gray = _gray()
        if not rows:
            self.view.setHtml(f"<p style='color:{gray};'>Select a run to see its results. "
                              "Ctrl-click a second run to compare the two.</p>" if self._runs else
                              f"<p style='color:{gray};'>No runs between these dates.</p>")
        elif len(rows) == 1:
            run = self._runs[rows[0]]
            self.view.setHtml(render_run(run, history.run_results(run.id), history.run_metrics(run.id)))
        elif len(rows) == 2:
            newer, older = (self._runs[r] for r in rows)        # the table is newest first
            self.view.setHtml(render_compare(older, history.run_results(older.id), history.run_metrics(older.id),
                                             newer, history.run_results(newer.id), history.run_metrics(newer.id),
                                             self.only_diff.isChecked()))
        else:
            self.view.setHtml(f"<p style='color:{gray};'>{len(rows)} runs are selected. "
                              "Select one run to see it, or two to compare them.</p>")

    def _link(self, url: QUrl) -> None:
        text = url.toString()
        if text.startswith("test:") and text[5:] in CATEGORY_OF:
            self.open_test.emit(text[5:])

    def _show_report(self) -> None:
        rows = self._selected_rows()
        if len(rows) != 1:
            return
        report = self._runs[rows[0]].report
        self.show_files.emit([report] if report is not None and report.is_file() else [])
