# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: core's card header (the name, the state, refresh and info at the right end), the counts of the last
results as boxes, Stop and Reports as pills, then the navigation on the left and its page on the right. Overview
runs every test, a category page its own tests. A run is the engine (board-test.ps1, runner.py) as administrator,
with one Windows prompt per run. The boxes count each test's newest result in the stored reports."""

from __future__ import annotations

import sys
import time
from pathlib import Path

from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtGui import QCloseEvent, QHideEvent, QShowEvent
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QListWidget, QMessageBox, QStackedWidget

from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.card import CardWindow
from bc250_core.platform import private
from bc250_core.symbols import StateInfo, board
from bc250_core.theme import BLUE, GREEN, GREY, ORANGE, OUTLINE
from bc250_core.widgets import ActionPill, MetricBox, Pill

from . import APP_NAME, ROOT, __version__, cleanup, notify
from .catalog import CATEGORIES, CATEGORY_OF, TESTS
from .bench import bench_from_report, current_baseline, parse_bench_line, scores_for
from .findings import FindingsDialog, entries
from .history import History, RunInfo, db_path, open_history
from .integrity import IntegrityBanner, blocked_message, check_engine
from .livestatus import LiveStatus
from .logstore import RECENT, last_results, list_logs
from .privacy import Redactor, mask_file
from .graph import show_graph
from .ingame import InGamePage
from .readme import ReadmeView
from .results_dialog import ResultsCardDialog
from .runhistory import HistoryPage
from .scores import CPU_SCORE, GPU_SCORE, SYSTEM_SCORE, Stats, results_card, score_color
from .settings import AppSettings, SettingsOverlay
from .sysscore import SystemScoreDialog, compute as compute_system_score, read_sections
from .pages import (BENCH_TEST_ID, DISK_TEST_ID, OPT_IN, SPEEDTEST_TEST_ID, STRESS_TEST_ID, CategoryPage, Options,
                    OutputPage, OverviewPage)
from .runner import ERROR, IDLE, INFO, RUNNING, SUCCESS, WARNING, RunRequest, TestRunner
from .widgets import LogsDialog

ENGINE = "board-test.ps1"
WIKI_URL = f"{SUITE_MANUAL_URL}apps/check/"
ABOUT = ("Checks the BC-250 board and Windows, and writes a report. Tests 41 to 44 load the board, write a file or "
         f'use the network, and only run when you start them.<br><br><a href="{WIKI_URL}">More in the wiki</a>.'
         "<br><br>License: GPL-3.0-or-later.")
ADMIN = "Windows will ask for an administrator's approval."
_LONG = {STRESS_TEST_ID: "Stress", BENCH_TEST_ID: "Benchmark", DISK_TEST_ID: "Disk", SPEEDTEST_TEST_ID: "Speed"}


def engine_script() -> Path:
    """board-test.ps1: in a release beside the program's files, in a checkout beside the package."""
    for folder in ([Path(sys._MEIPASS)] if hasattr(sys, "_MEIPASS") else []) + [ROOT]:
        if (folder / ENGINE).is_file():
            return folder / ENGINE
    return ROOT / ENGINE


class MainWindow(CardWindow):
    def __init__(self, runner: TestRunner | None = None, reports: Path | None = None) -> None:
        super().__init__(APP_NAME, __version__, ABOUT, state=StateInfo("Board test", board, GREEN, ORANGE))
        self.runner = runner or TestRunner(str(engine_script()), parent=self)
        self.reports = reports
        self.options = Options()
        self._status: dict[str, str] = {}           # this session's results, over the stored ones
        self._hints: dict[str, int] = {}
        self._stored: dict[str, tuple[str, int, str, Path]] = {}
        self._origin: OutputPage | None = None
        self._pending: set[str] = set()
        self._total = 0
        self._long: tuple[str, float, int | None] | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._progress)
        self._quitting = False
        self.settings = AppSettings(self)
        self._admin_allowed = self.runner.elevate          # False with --no-admin
        self.runner.set_elevate(self._admin_allowed and self.settings.run_as_admin)
        self._redactor: Redactor | None = None
        self._run_started_at = 0.0
        # The history of every run (history.py); None when its database cannot be opened, and the app goes on
        self.history: History | None = None
        self._open_history()
        self._run_id: int | None = None
        self._run_info = RunInfo()
        self._declined = False

        self.passed_box = MetricBox("Passed", GREEN)
        # A click shows what is behind the count: each test's lines and advice (findings.py)
        self.warn_box = Pill("—", "Warnings", colour=ORANGE)
        self.error_box = Pill("—", "Errors", colour=ORANGE)
        self.hint_box = Pill("—", "Hints", colour=BLUE)
        for box, kind in ((self.warn_box, "warnings"), (self.error_box, "errors"), (self.hint_box, "hints")):
            box.clicked.connect(lambda kind=kind: self.show_findings(kind))
        self.unrun_box = MetricBox("Not run")
        # The scores: the health of the newest results, test 42's benchmark and the system against a stock board
        self.health_box = MetricBox("Health score")
        self.cpu_box = MetricBox("CPU score")
        self.gpu_box = MetricBox("GPU score")
        self.base_pill = Pill("—", "Base System", "Your board against a stock BC-250 on BIOS 5.00, which scores 100.")
        self.ext_pill = Pill("—", "Extended System", "The Base score plus what upgrades add.")
        self.base_pill.clicked.connect(lambda: self._show_system_score(False))
        self.ext_pill.clicked.connect(lambda: self._show_system_score(True))
        self._stats = Stats(len(TESTS))
        self._system = None
        self._bench: tuple[int | None, int | None, int | None] = (None, None, None)
        self.stop_pill = ActionPill("Stop", "The run", "Stop the run before its next test.")
        self.stop_pill.clicked.connect(self.runner.cancel)
        self.reports_pill = ActionPill("Reports", "Earlier runs", "Read the reports of earlier runs.")
        self.reports_pill.clicked.connect(lambda: LogsDialog(None, self).exec())
        self.set_rows([self.passed_box, self.warn_box, self.error_box, self.hint_box, self.unrun_box],
                      [self.health_box, self.cpu_box, self.gpu_box, self.base_pill, self.ext_pill],
                      [self.stop_pill, self.reports_pill])
        # Shown when the engine fails its check, or in a checkout, where no checksum is recorded (integrity.py)
        self.integrity_banner = IntegrityBanner()
        self.page.addWidget(self.integrity_banner)

        main = QHBoxLayout()
        self.nav = QListWidget()
        self.nav.setFixedWidth(200)
        self.nav.setStyleSheet(
            "QListWidget { outline:0; }"
            "QListWidget::item { padding:6px; margin:2px 4px; border:2px solid transparent; border-radius:6px; }"
            f"QListWidget::item:hover {{ border-color:{OUTLINE}; }}"
            "QListWidget::item:selected { background:transparent; color:palette(text);"
            f" border-color:{OUTLINE}; }}")
        self.stack = QStackedWidget()
        main.addWidget(self.nav)
        main.addWidget(self.stack, 1)
        self.page.addLayout(main, 1)

        plain = [t for t in TESTS if t not in OPT_IN]
        self.overview = OverviewPage(self.options, len(plain))
        self.overview.run.clicked.connect(self.run_all)
        self._add_page("Overview", self.overview)
        self.category_pages: dict[str, CategoryPage] = {}
        for category in CATEGORIES:
            page = CategoryPage(category, self.options)
            page.run_tests_requested.connect(self.run_tests)
            self.category_pages[category.key] = page
            self._add_page(category.title, page)
        self.history_page = HistoryPage(lambda: self.history)
        self.history_page.open_test.connect(self.open_test_page)
        self.history_page.show_files.connect(self._show_run_files)
        self.nav.addItem("History")
        self.stack.addWidget(self.history_page)
        self.ingame = InGamePage(lambda path: show_graph(self, path))
        self.nav.addItem("Game details")
        self.stack.addWidget(self.ingame)
        self.nav.addItem("Help")                # the app's chapter of the wiki
        self.stack.addWidget(ReadmeView())
        # Settings is not a page: it opens a panel over the window, and the navigation keeps the page it was on
        self.nav.addItem("Settings")
        self._settings_row = self.nav.count() - 1
        self._nav_row = 0
        self.settings_overlay = SettingsOverlay(self.settings, self.centralWidget(),
                                                admin_locked=not self._admin_allowed,
                                                history_provider=lambda: self.history, reports=self.reports)
        self.settings_overlay.cleanup_requested.connect(self.clean_up_logs)
        self.settings_overlay.print_results_requested.connect(self._print_results)
        self.settings.changed.connect(self._on_setting_changed)
        self.nav.currentRowChanged.connect(self._on_nav)
        self.nav.setCurrentRow(0)

        r = self.runner
        r.run_started.connect(self._on_run_started)
        r.line.connect(self._on_line)
        r.hint.connect(self._on_hint)
        r.test_started.connect(self._on_test_started)
        r.test_finished.connect(self._on_test_finished)
        r.run_finished.connect(self._on_run_finished)
        r.auth_failed.connect(self._on_auth_failed)
        self.live = LiveStatus()
        self.statusBar().addPermanentWidget(self.live)
        self.resize(1180, 800)          # wider than a card: the navigation and the output need it
        self.refresh()
        self.check_engine(report=False)     # the banner only; the message comes with a run

    def _add_page(self, title: str, page: OutputPage) -> None:
        self.nav.addItem(title)
        self.stack.addWidget(page)

    def _on_nav(self, row: int) -> None:
        if row == self._settings_row:
            self.nav.blockSignals(True)
            self.nav.setCurrentRow(self._nav_row)
            self.nav.blockSignals(False)
            self.settings_overlay.open()
            return
        self._nav_row = row
        self.stack.setCurrentIndex(row)

    def _open_history(self) -> None:
        self.history = None
        if not self.settings.keep_history:
            return
        self.history = open_history()
        if self.history is None:
            return
        self.history.keep_system_details = self.settings.store_system_details
        if not self.history.keep_system_details:
            self.history.scrub_system_details()
        self.history.import_reports()
        if self.history.recovered_from is not None:
            QTimer.singleShot(0, self._tell_recovered)

    def _on_setting_changed(self, key: str) -> None:
        if key == "privacy/keep_history":
            if self.runner.busy:
                self._run_id = None             # the running run is not recorded halfway
            self._open_history()
            self.history_page.reload()
        elif key == "privacy/store_system_details" and self.history is not None:
            self.history.keep_system_details = self.settings.store_system_details
            if not self.history.keep_system_details:
                self.history.scrub_system_details()
                self.history_page.reload()
        elif key == "privacy/run_as_admin":
            self.runner.set_elevate(self._admin_allowed and self.settings.run_as_admin)

    def clean_up_logs(self) -> None:
        if self.runner.busy:
            return
        outcome = cleanup.clean_up(self, self.reports)
        if outcome is None:
            return
        if self.history is not None:
            if outcome.remove_all:
                self.history.clear()
            else:
                self.history.mark_logs_removed({str(p) for p in outcome.removed})
        elif outcome.remove_all and db_path().exists():
            history = History()             # the history is off, but an older database may still be there
            history.clear()
            history.close()
        self.refresh()
        self.history_page.reload()
        self.statusBar().showMessage(outcome.message(), 8000)
        if outcome.failed:
            QMessageBox.warning(self, "Clean up logs", "Some files could not be removed:\n\n"
                                + "\n".join(outcome.failed[:10]))

    def _print_results(self) -> None:
        """Settings > Print results: the results card in a preview, with Save, Copy and Show in folder."""
        system = self._system
        cpu, _cpu1, gpu = self._bench
        card = results_card(self._stats, system.base if system else None, system.extended if system else None,
                            cpu, gpu)
        dialog = ResultsCardDialog(card, self._save_results, cleanup.desktop_dir(), parent=self)
        dialog.shared.connect(lambda text: self.statusBar().showMessage(text, 8000))
        self.results_dialog = dialog                # tests reach it; exec() blocks until it is closed
        dialog.exec()
        dialog.deleteLater()

    def _save_results(self, card) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save the results card", str(Path.home() / "results.png"),
                                              "PNG picture (*.png)")
        if path and not card.save(path, "PNG"):
            QMessageBox.warning(self, "Print results", f"The card could not be saved to {private(path)}.")
        elif path:
            self.statusBar().showMessage(f"The results card is saved to {private(path)}.", 8000)

    def _notify_finished(self, cancelled: bool) -> None:
        """Tells that a long run is done when the window is not the active one."""
        if self._quitting or not notify.wanted(time.monotonic() - self._run_started_at, self.isActiveWindow(),
                                               self.settings.notify):
            return
        req = self.runner.request
        ran = [t for t in ((req.test_ids or list(TESTS)) if req else []) if t in TESTS]
        done = {t: self._status[t] for t in ran if t in self._status}
        stats = Stats.from_results(len(ran), done, sum(self._hints.get(t, 0) for t in ran))
        name = "All tests" if req and req.scope == "all" else "Test run"
        summary = f"{name} stopped" if cancelled else f"{name} finished" + (
            f": health {stats.score}%" if stats.score is not None else "")
        body = (f"{stats.ran} of {len(ran)} tests finished: {stats.passed} passed, {stats.warnings} with a warning, "
                f"{stats.failures} with an error.")
        notify.notify(summary, body, self)

    def open_test_page(self, test_id: str) -> None:
        if test_id in CATEGORY_OF:
            self.nav.setCurrentRow(self.stack.indexOf(self.category_pages[CATEGORY_OF[test_id].key]))

    def show_findings(self, kind: str) -> None:
        dialog = FindingsDialog(kind, entries(self._stored), self)
        dialog.open_test.connect(self.open_test_page)
        dialog.open_log.connect(lambda path, test_id: self._show_log_at(dialog, Path(path), test_id))
        dialog.exec()

    def _show_log_at(self, parent, path: Path, test_id: str) -> None:
        logs = LogsDialog(None, parent, [path])
        logs.show_test(test_id)
        logs.exec()

    def _show_run_files(self, files: list[Path]) -> None:
        if files:
            LogsDialog(None, self, files).exec()
        else:
            self.statusBar().showMessage("The report of this run is no longer there.", 8000)

    def _tell_recovered(self) -> None:
        box = QMessageBox(QMessageBox.Icon.Warning, "Test history",
                          "The test history was damaged, so a new one was started.\n\nThe old file was kept as:\n"
                          f"{private(self.history.recovered_from)}", QMessageBox.StandardButton.Ok, self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.exec()

    def _pages(self) -> list[OutputPage]:
        return [self.overview, *self.category_pages.values()]

    def button(self, test_id: str):
        return self.category_pages[CATEGORY_OF[test_id].key].buttons[test_id]

    # --- What the window shows --------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads each test's newest result in the stored reports; the buttons, the boxes and the state follow it.
        The refresh symbol calls it."""
        if self.runner.busy:
            return
        self._stored = last_results(self.reports)
        self._status, self._hints = {}, {}
        for test_id in TESTS:
            if test_id in self._stored:
                status, _hints, when, _path = self._stored[test_id]
                self.button(test_id).set_last_result(status, when)
            else:
                self.button(test_id).set_state(IDLE)
        self._show_counts()
        stored = self._stored.get("42")
        result = bench_from_report(stored[3]) if stored else None
        self._bench = scores_for(result, current_baseline()) if result else (None, None, None)
        self._show_bench()
        # Not on each test: it reads the reports and Windows
        self._system = compute_system_score(read_sections(list_logs(None, self.reports)[:RECENT]), self._stats.score)
        empty = len(self._system.missing) == len(self._system.factors)
        for pill, value in ((self.base_pill, self._system.base), (self.ext_pill, self._system.extended)):
            pill.set_value("—" if empty else str(value), pill.toolTip())
            pill.set_colour(GREY if empty else SYSTEM_SCORE)

    def _show_bench(self) -> None:
        cpu, _cpu1, gpu = self._bench
        for box, value, colour, tip in (
                (self.cpu_box, cpu, CPU_SCORE, "The CPU multi-thread score of test 42. A stock BC-250 scores 100."),
                (self.gpu_box, gpu, GPU_SCORE, "The GPU FP32 score of test 42. A stock BC-250 scores 100.")):
            box.set_value("—" if value is None else str(value), tip)
            box.set_colour(GREY if value is None else colour)

    def _show_system_score(self, extended: bool) -> None:
        if self._system is not None:
            SystemScoreDialog(self._system, extended, self).exec()

    def _results(self) -> dict[str, tuple[str, int]]:
        found = {t: (s, h) for t, (s, h, _w, _p) in self._stored.items() if t in TESTS}
        found.update({t: (s, self._hints.get(t, 0)) for t, s in self._status.items() if s not in (RUNNING, IDLE)})
        return found

    def _show_counts(self) -> None:
        results = self._results()
        count = {level: sum(1 for s, _h in results.values() if s == level) for level in (SUCCESS, WARNING, ERROR,
                                                                                          INFO)}
        hints = sum(h for _s, h in results.values())
        unrun = len(TESTS) - len(results)
        self._stats = Stats(len(TESTS), count[SUCCESS], count[WARNING], count[ERROR], count[INFO], hints)
        score = self._stats.score
        self.health_box.set_value("—" if score is None else f"{score}%",
                                  "Passed and info count fully, warnings half, errors zero.")
        self.health_box.set_colour(score_color(score))
        self.passed_box.set_value(str(count[SUCCESS] + count[INFO]), "Tests whose newest result passed, or only "
                                  "informed.")
        self.warn_box.set_value(str(count[WARNING]), "Tests whose newest result has a warning.")
        self.error_box.set_value(str(count[ERROR]), "Tests whose newest result has an error.")
        self.hint_box.set_value(str(hints), "Advice in the newest results, on each page's right.")
        self.unrun_box.set_value(str(unrun), "Tests without a stored result.")
        for box, n, colour in ((self.warn_box, count[WARNING], ORANGE), (self.error_box, count[ERROR], ORANGE)):
            box.set_colour(colour if n else GREY)
        if self.runner.busy:
            self.state.set_status("Running", "info")
        elif count[ERROR]:
            self.state.set_status(f"{count[ERROR]} with an error", "warn")
        elif count[WARNING]:
            self.state.set_status(f"{count[WARNING]} with a warning", "warn")
        elif results:
            self.state.set_status("All passed", "ok")
        else:
            self.state.set_status("Ready", "ok")
        self.stop_pill.setEnabled(self.runner.busy)
        self.reports_pill.setEnabled(True)

    # --- Runs -------------------------------------------------------------------------------------------------

    def run_all(self) -> None:
        o = self.options
        if o.stress_in_run_all and not self._confirm(STRESS_TEST_ID):
            return
        ids = [t for t in TESTS if t not in OPT_IN or (t == STRESS_TEST_ID and o.stress_in_run_all)]
        self._origin = self.overview
        self._start(RunRequest("all", sorted(ids), stress=o.stress_seconds if o.stress_in_run_all else 0,
                               interval=o.stress_interval, copy_desktop=self.settings.copy_to_desktop))

    def run_tests(self, test_ids: list[str], scope: str) -> None:
        o = self.options
        if len(test_ids) > 1:           # a category: its opt-in tests run on their own, 41 also with Run all
            test_ids = [t for t in test_ids if t not in OPT_IN or (t == STRESS_TEST_ID and o.stress_in_run_all)]
        if not test_ids:
            return
        for test_id in test_ids:
            if test_id in OPT_IN and not self._confirm(test_id):
                return
        has = set(test_ids)
        self._origin = self.category_pages[CATEGORY_OF[test_ids[0]].key]
        self._start(RunRequest(scope, test_ids,
                               stress=o.stress_seconds if STRESS_TEST_ID in has else 0, interval=o.stress_interval,
                               bench=o.bench_seconds if BENCH_TEST_ID in has else 0,
                               save_baseline=BENCH_TEST_ID in has and o.save_baseline,
                               disk=DISK_TEST_ID in has,
                               disk_write=o.disk_write_gib if DISK_TEST_ID in has and o.disk_write else 0,
                               speedtest=SPEEDTEST_TEST_ID in has, copy_desktop=self.settings.copy_to_desktop))

    def question(self, test_id: str) -> tuple[str, str]:
        """The title and the question asked before an opt-in test."""
        o = self.options
        if test_id == STRESS_TEST_ID:
            return "Stress test", (f"Load the CPU and the GPU for {o.stress_seconds} s?\n\n"
                                   "The board responds slowly while the load runs.\n"
                                   "It may freeze, which is what the test looks for.\n"
                                   "Stop ends the load before the next sample.\n" + self._admin())
        if test_id == BENCH_TEST_ID:
            text = (f"Run the benchmark?\n\nThe CPU runs {o.bench_seconds} s on 1 thread and {o.bench_seconds} s on "
                    "every thread.\nThen vkpeak measures the GPU.\nClose games and other heavy programs first.\n")
            if o.save_baseline:
                text += ("This run becomes the baseline, the 100 mark of later scores.\n"
                         "Save a baseline only on a stock board, with 24 CUs, 6 cores and 12 threads.\n")
            return "Benchmark", text + self._admin()
        if test_id == DISK_TEST_ID:
            text = ("Measure the disk speed?\n\nIt reads from the drive that holds the temporary folder.\n"
                    "Reading changes nothing.\nClose games and downloads first.\n")
            if o.disk_write:
                text += (f"It then writes {o.disk_write_gib} GiB to a temporary file and removes it afterward.\n"
                         f"That needs {o.disk_write_gib + 5} GiB free.\n")
            return "Disk speed", text + self._admin()
        return "Internet speed", ("Measure the internet speed?\n\nIt downloads and uploads for about 30 s.\n"
                                  "On a fast connection that is about 1 GB of data.\n"
                                  "Running Ookla's speedtest accepts Ookla's license and privacy terms.\n"
                                  "Pause downloads and streams first.\n" + self._admin())

    def _admin(self) -> str:
        """The question's last line, when the run asks Windows for an administrator's approval."""
        return "\n" + ADMIN if self.runner.elevate else ""

    def _confirm(self, test_id: str) -> bool:
        title, text = self.question(test_id)
        answer = QMessageBox.question(self, title, text, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        return answer == QMessageBox.StandardButton.Yes

    def check_engine(self, report: bool = True) -> bool:
        """The engine's check before every run, before Windows' prompt: False when a release must not run it."""
        verdict = check_engine(self.runner.script)
        self.integrity_banner.show_verdict(verdict)
        if verdict.blocked and report:
            box = QMessageBox(QMessageBox.Icon.Critical, "Tests blocked", blocked_message(verdict),
                              QMessageBox.StandardButton.Ok, self)
            box.setTextFormat(Qt.TextFormat.PlainText)
            box.exec()
        return not verdict.blocked

    def _start(self, req: RunRequest) -> None:
        if not self.runner.busy and self.check_engine():
            self.runner.start(req)

    # --- What a run reports -----------------------------------------------------------------------------------

    def _on_run_started(self, req: RunRequest) -> None:
        ids = req.test_ids or list(TESTS)
        for page in self._pages():
            page.set_running(True)
        for test_id in ids:
            self.button(test_id).set_state(IDLE)
            self.category_pages[CATEGORY_OF[test_id].key].hints.clear_test(test_id)
            self._stored.pop(test_id, None)
            self._status.pop(test_id, None)
            self._hints.pop(test_id, None)
        if self._origin is None:
            self._origin = self.overview
        if req.scope == "all":
            self.overview.hints.clear()
        self._origin.terminal.clear()
        self._pending, self._total, self._long = set(ids), len(ids), None
        self._run_info, self._declined = RunInfo(), False
        self._run_started_at = time.monotonic()
        self.settings_overlay.set_running(True)
        self._run_id = self.history.start_run(req.scope, self.runner.report) if self.history else None
        self._show_counts()
        self._progress()

    def _targets(self, test_id: str | None) -> list[OutputPage]:
        pages = [self._origin] if self._origin else []
        if test_id is not None:
            page = self.category_pages[CATEGORY_OF[test_id].key]
            if page is not self._origin:
                pages.append(page)
        return pages

    def _on_line(self, text: str, level: str, test_id: str | None) -> None:
        self._run_info.scan(text)
        result = parse_bench_line(text) if test_id == BENCH_TEST_ID else None
        if result:
            self._bench = scores_for(result, current_baseline())
            self._show_bench()
        for page in self._targets(test_id):
            page.terminal.append_line(text, level)

    def _on_hint(self, test_id: str, text: str, severity: str) -> None:
        self._hints[test_id] = self._hints.get(test_id, 0) + 1
        for page in self._targets(test_id):
            page.hints.add_hint(test_id, text, severity)

    def _on_test_started(self, test_id: str) -> None:
        if test_id not in TESTS:
            return
        self._status[test_id] = RUNNING
        self.button(test_id).set_state(RUNNING)
        req = self.runner.request
        if req is not None and test_id in _LONG:
            estimate = {STRESS_TEST_ID: req.stress or None, BENCH_TEST_ID: None, DISK_TEST_ID: None,
                        SPEEDTEST_TEST_ID: 40}[test_id]
            self._long = (_LONG[test_id], time.monotonic(), estimate)
            self._timer.start()
        self._progress()

    def _on_test_finished(self, test_id: str, status: str) -> None:
        if test_id not in TESTS:
            return
        if status == IDLE:
            self._status.pop(test_id, None)
        else:
            self._status[test_id] = status
            if self.history and self._run_id is not None:
                self.history.record_result(self._run_id, test_id, status, self._hints.get(test_id, 0))
        self._pending.discard(test_id)
        self.button(test_id).set_state(status)
        if test_id in _LONG:
            self._long = None
            self._timer.stop()
        self._show_counts()
        self._progress()

    def _progress(self) -> None:
        if not self.runner.busy or self._origin is None:
            self._timer.stop()
            return
        text = f"{self._total - len(self._pending)} of {self._total} done"
        if self._long is not None:
            label, started, estimate = self._long
            seconds = round(started + estimate - time.monotonic()) if estimate else round(time.monotonic() - started)
            if estimate:
                text = f"{label} {seconds // 60}:{seconds % 60:02d} left" if seconds > 0 else f"{label} finishing"
            else:
                text = f"{label} {seconds // 60}:{seconds % 60:02d}"
        self._origin.set_progress(text)

    def _on_auth_failed(self, text: str) -> None:
        self._declined = True
        self.state.set_status("Not run", "warn", text)

    def _on_run_finished(self, code: int, cancelled: bool) -> None:
        if self.settings.mask_logs and self.runner.report and not self._declined:
            if self._redactor is None:
                self._redactor = Redactor()
            mask_file(self.runner.report, self._redactor)
        if self.history and self._run_id is not None:
            if self._declined:
                self.history.delete_run(self._run_id)
            else:
                self.history.finish_run(self._run_id, self._run_info, code, cancelled)
        self._run_id = None
        self.history_page.reload()
        self.settings_overlay.set_running(False)
        self._notify_finished(cancelled)
        self._timer.stop()
        self._long = None
        self._pending.clear()
        for page in self._pages():
            page.set_running(False)
        if self.options.save_baseline and self.runner.request and self.runner.request.save_baseline:
            self.options.set(save_baseline=False)
        if self._quitting:
            QTimer.singleShot(0, self.close)
            return
        self.refresh()

    # --- The live status pauses while nobody can see it --------------------------------------------------------

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.WindowStateChange:
            self.live.set_window_visible(not self.isMinimized())
        super().changeEvent(event)

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (Qt override)
        self.live.set_window_visible(not self.isMinimized())
        super().showEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:  # noqa: N802 (Qt override)
        self.live.set_window_visible(False)
        super().hideEvent(event)

    # --- Closing ----------------------------------------------------------------------------------------------

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        if self.runner.busy:
            event.ignore()
            if self._quitting:
                return
            answer = QMessageBox.question(self, "Tests are running", "A test run is still running. Close anyway?",
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                          QMessageBox.StandardButton.No)
            if answer == QMessageBox.StandardButton.Yes and self.runner.busy:
                self._quitting = True
                self.runner.cancel()
                QTimer.singleShot(20000, self.runner.kill)
            elif answer == QMessageBox.StandardButton.Yes:
                QTimer.singleShot(0, self.close)
            return
        self.live.stop()
        super().closeEvent(event)
