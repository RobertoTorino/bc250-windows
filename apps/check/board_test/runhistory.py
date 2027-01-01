# SPDX-License-Identifier: GPL-3.0-or-later
"""The History page: past runs by date. A chosen run shows its results and numbers, two are compared."""

from __future__ import annotations

import html
from collections.abc import Callable

from PyQt6.QtCore import QDate, QItemSelectionModel, QUrl, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDateEdit, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QTableWidgetItem, QVBoxLayout, QWidget,
)

from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Table, rows
from bc250_core.theme import ORANGE, muted
from bc250_core.widgets import current_theme

from . import dialogs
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

IN_MENU = 12                    # the runs Compare offers beside the chosen one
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
    """The runs between two dates, newest first: read one, or compare two."""

    open_test = pyqtSignal(str)
    show_files = pyqtSignal(list)          # list[Path]: the chosen run's report
    noted = pyqtSignal()                   # note() says something else

    def __init__(self, history: Callable[[], History | None], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._history = history
        self._runs: list[RunSummary] = []
        self.since: str | None = None      # YYYY-MM-DD, None: every date
        self.until: str | None = None
        self.only_diff = True
        self.dates = ActionButton("Dates", "All dates", "Show the runs between two dates.")
        self.report = ActionButton("Report", "The chosen run", "Read the report of the chosen run.")
        self.compare = ActionButton("Compare", "Two runs", "Put two runs side by side, the older one on the left.")
        self.differences = ActionButton("Differences", "Only what differs", "What a comparison shows.")
        for button, action in ((self.dates, self.choose_dates), (self.report, self._show_report),
                               (self.compare, self.choose_second), (self.differences, self.turn_differences)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        self.table = Table(COLUMNS, wide=1, several=True)
        self.table.itemSelectionChanged.connect(self._chosen)
        self.table.activated.connect(lambda _index: self.read())
        layout = QVBoxLayout(self)
        layout.addWidget(rows([self.dates, self.report, self.compare, self.differences]))
        layout.addWidget(self.table, 1)
        self.reload()

    def note(self) -> str:
        """The page's hint."""
        if self._history() is None:
            return "There is no test history. It is off in Settings, or the app could not open it."
        if not self._runs:
            return "No runs between these dates." if self.since else "No runs yet."
        return "Choose a run to read its results. Compare puts another run beside it."

    # --- The runs ----------------------------------------------------------------------------------------------

    def reload(self) -> None:
        """Reads the runs again and keeps the chosen ones."""
        history = self._history()
        chosen = {run.id for run in self.chosen()}
        self._runs = []
        if history is not None:
            self._runs = history.runs(self.since, self.until) if self.since else history.runs()
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setRowCount(len(self._runs))
        for y, run in enumerate(self._runs):
            cells = [run.started[:16], scope_text(run) + (" (canceled)" if run.cancelled else ""), str(run.tests),
                     str(run.passed + run.info), str(run.warnings), str(run.failures), str(run.hints),
                     "—" if run.cus is None else str(run.cus),
                     "—" if run.cores is None else f"{run.cores}C/{run.threads or '?'}T"]
            for x, text in enumerate(cells):
                self.table.setItem(y, x, QTableWidgetItem(text))
            for x, value in ((4, run.warnings), (5, run.failures)):
                if value:
                    self.table.item(y, x).setForeground(QColor(ORANGE))
        self._choose([y for y, run in enumerate(self._runs) if run.id in chosen] or [0] * bool(self._runs))
        self.table.blockSignals(False)
        count = f"{len(self._runs)} run{'s' if len(self._runs) != 1 else ''}"
        self.dates.caption = f"{self.since} to {self.until}, {count}" if self.since else f"All dates, {count}"
        self.dates.update()
        self._chosen()

    def _choose(self, numbers: list[int]) -> None:
        model, flags = self.table.selectionModel(), QItemSelectionModel.SelectionFlag
        for place, y in enumerate(numbers):
            index = self.table.model().index(y, 0)
            if not place:
                model.setCurrentIndex(index, flags.NoUpdate)
            model.select(index, flags.Select | flags.Rows)

    def chosen(self) -> list[RunSummary]:
        """The chosen runs, newest first."""
        found = sorted({index.row() for index in self.table.selectionModel().selectedRows()})
        return [self._runs[y] for y in found if y < len(self._runs)]

    def _chosen(self) -> None:
        count = len(self.chosen())
        self.dates.setEnabled(self._history() is not None)
        self.report.setEnabled(count == 1)
        self.compare.setEnabled(count == 2 or (count == 1 and len(self._runs) > 1))
        self.noted.emit()

    # --- The dates ---------------------------------------------------------------------------------------------

    def choose_dates(self) -> None:
        menu = popups.Menu(self.window())
        menu.add(glyphs.log, "All dates", lambda: self.set_dates(None, None), on=self.since is None)
        for days in (7, 30, 90):
            menu.add(glyphs.log, f"The last {days} days", lambda days=days: self.last(days))
        menu.add(glyphs.edit, "From and to", self.ask_dates)
        menu.open_under(self.dates)

    def last(self, days: int) -> None:
        today = QDate.currentDate()
        self.set_dates(today.addDays(1 - days), today)

    def set_dates(self, since: QDate | None, until: QDate | None) -> None:
        if since is not None and until is not None and since > until:
            since, until = until, since
        self.since, self.until = (day.toString("yyyy-MM-dd") if day is not None else None for day in (since, until))
        self.reload()

    def ask_dates(self) -> None:
        history = self._history()
        first, last = (history.run_dates() if history else None) or (None, None)
        dialog = QDialog(self.window())
        dialog.setWindowTitle("Runs between two dates")
        layout, line, edits = QVBoxLayout(dialog), QHBoxLayout(), []
        for word, day in (("From", self.since or first), ("to", self.until or last)):
            edit = QDateEdit(QDate.fromString(day, "yyyy-MM-dd") if day else QDate.currentDate())
            edit.setDisplayFormat("yyyy-MM-dd")
            edit.setCalendarPopup(True)
            line.addWidget(QLabel(word))
            line.addWidget(edit, 1)
            edits.append(edit)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.addButton("Show", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addLayout(line)
        layout.addWidget(buttons)
        if popups.ask(dialog) == QDialog.DialogCode.Accepted:
            self.set_dates(*(edit.date() for edit in edits))

    # --- One run, or two ---------------------------------------------------------------------------------------

    def turn_differences(self) -> None:
        self.only_diff = not self.only_diff
        self.differences.caption = "Only what differs" if self.only_diff else "Every test"
        self.differences.update()

    def run_html(self, run: RunSummary) -> str:
        history = self._history()
        return render_run(run, history.run_results(run.id), history.run_metrics(run.id))

    def compare_html(self, one: RunSummary, other: RunSummary) -> str:
        history = self._history()
        older, newer = sorted((one, other), key=lambda run: run.started)
        return render_compare(older, history.run_results(older.id), history.run_metrics(older.id),
                              newer, history.run_results(newer.id), history.run_metrics(newer.id), self.only_diff)

    def read(self) -> None:
        """A run chosen with A, Enter or a double-click. With two chosen, the two compared."""
        found = self.chosen()
        if len(found) == 1:
            self._show(scope_text(found[0]), self.run_html(found[0]))
        elif len(found) == 2:
            self._show("Two runs compared", self.compare_html(*found))

    def choose_second(self) -> None:
        """Compare: at once with two chosen runs, else the menu of the runs to put beside the chosen one."""
        found = self.chosen()
        if len(found) == 2:
            self.read()
            return
        if len(found) != 1:
            return
        menu = popups.Menu(self.window())
        for run in [run for run in self._runs if run.id != found[0].id][:IN_MENU]:
            menu.add(glyphs.log, f"{run.started[:16]}  {scope_text(run)}",
                     lambda run=run: self._show("Two runs compared", self.compare_html(found[0], run)))
        menu.open_under(self.compare)

    def _show(self, title: str, body: str) -> None:
        dialogs.show(dialogs.TextDialog(title, body, self.window(), self._link))

    def _link(self, url: QUrl) -> bool:
        text = url.toString()
        if text.startswith("test:") and text[5:] in CATEGORY_OF:
            self.open_test.emit(text[5:])
            return True
        return False

    def _show_report(self) -> None:
        found = self.chosen()
        if len(found) == 1:
            report = found[0].report
            self.show_files.emit([report] if report is not None and report.is_file() else [])
