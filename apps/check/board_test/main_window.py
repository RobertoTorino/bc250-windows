# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py): Overview counts the newest results, Tests has every test by
category, Result shows what a run prints, then the History and Games. Settings, Clean up, Print results, the System
overview and Help are in its menu. A run is the engine (board-test.ps1, runner.py) as administrator, with one Windows
prompt per run. The boxes count each test's newest result in the stored reports."""

from __future__ import annotations

import logging
import sys
import time
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QDialog, QFileDialog, QWidget

from bc250_core import applog, plain_tooltip
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import Page, PagedWindow
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import private
from bc250_core.theme import GREEN, GREY, ORANGE

from . import INFO as APP, ROOT, cleanup, dialogs, notify
from .bench import bench_from_report, current_baseline, parse_bench_line, scores_for
from .catalog import CATEGORY_OF, TESTS
from .findings import FindingsDialog, entries
from .graph import show_graph, show_test_graph
from .history import History, RunInfo, db_path, open_history
from .ingame import InGamePage
from .integrity import blocked_message, check_engine, warning
from .logstore import RECENT, last_results, list_logs
from .pages import (BENCH_TEST_ID, DISK_TEST_ID, OPT_IN, SPEEDTEST_TEST_ID, STRESS_TEST_ID, Options, OverviewPage,
                    ResultPage, TestsPage, option_widgets, plain_tests)
from .privacy import Redactor, mask_file
from .readme import ReadmeView
from .results_dialog import ResultsCardDialog
from .runhistory import HistoryPage
from .runner import ERROR, IDLE, INFO, RUNNING, SUCCESS, WARNING, RunRequest, TestRunner
from .scores import CPU_SCORE, GPU_SCORE, SYSTEM_SCORE, Stats, results_card, score_color
from .settings import ROWS, AppSettings, SettingsDialog
from .sysoverview import SystemOverviewPage
from .sysscore import SystemScoreDialog, compute as compute_system_score, read_sections
from .widgets import LogsDialog

ENGINE = "board-test.ps1"
WIKI_URL = f"{SUITE_MANUAL_URL}apps/check/"
ABOUT = ("Checks the BC-250 board and Windows, and writes a report. Tests 41 to 44 load the board, write a file or "
         f'use the network, and only run when you start them.<br><br><a href="{WIKI_URL}">More in the wiki</a>.'
         "<br><br>License: GPL-3.0-or-later.")
ADMIN = "Windows will ask for an administrator's approval."
OVERVIEW, TESTING, RESULT, HISTORY, GAMES = range(5)
HELP_ZOOM = 1.5
_LONG = {STRESS_TEST_ID: "Stress", BENCH_TEST_ID: "Benchmark", DISK_TEST_ID: "Disk", SPEEDTEST_TEST_ID: "Speed"}


def engine_script() -> Path:
    """board-test.ps1: in a release beside the program's files, in a checkout beside the package."""
    for folder in ([Path(sys._MEIPASS)] if hasattr(sys, "_MEIPASS") else []) + [ROOT]:
        if (folder / ENGINE).is_file():
            return folder / ENGINE
    return ROOT / ENGINE


class MainWindow(PagedWindow):
    FULL_WIDTH = 1500                       # five pages beside the symbols

    def __init__(self, runner: TestRunner | None = None, reports: Path | None = None) -> None:
        super().__init__(APP, WIKI_URL)
        self.runner = runner or TestRunner(str(engine_script()), parent=self)
        self.reports = reports
        self.options = Options()
        self._status: dict[str, str] = {}           # this session's results, over the stored ones
        self._hints: dict[str, int] = {}
        self._stored: dict[str, tuple[str, int, str, Path]] = {}
        self._pending: set[str] = set()
        self._total = 0
        self._running_test = ""
        self._long: tuple[str, float, int | None] | None = None
        self._again: Callable[[], None] = self.run_all      # what Play on the Result page runs
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick_run)
        self._quitting = False
        self.prefs = AppSettings(self)
        self._admin_allowed = self.runner.elevate          # False with --no-admin
        self.runner.set_elevate(self._admin_allowed and self.prefs.run_as_admin)
        self._redactor: Redactor | None = None
        self._run_started_at = 0.0
        # The history of every run (history.py); None when its database cannot be opened, and the app goes on
        self.history: History | None = None
        self._open_history()
        self._run_id: int | None = None
        self._run_info = RunInfo()
        self._declined = False
        self._stats = Stats(len(TESTS))
        self._system = None
        self._bench: tuple[int | None, int | None, int | None] = (None, None, None)
        self.engine_line = ""
        self.run_line = ""

        self.overview, self.tests, self.result = OverviewPage(), TestsPage(), ResultPage()
        self.history_page = HistoryPage(lambda: self.history)
        self.ingame = InGamePage(lambda path: show_graph(self, path))
        self._connect_pages()
        self.plays: list[SymbolButton] = []
        self.stops: list[SymbolButton] = []
        self.refreshes: list[SymbolButton] = []
        self.set_pages(
            Page("Overview", self._run_symbols("Run every test that only reads", self.run_all), self.overview.contents),
            Page("Tests", self._run_symbols("Run the tests shown here that only read", self.run_shown), self.tests),
            Page("Result", self._run_symbols("Run the same tests again", lambda: self._again()), self.result.contents),
            Page("History", self._read_symbols("Read the history again", self.history_page.reload), self.history_page),
            Page("Games", self._read_symbols("Read the sessions again", self.ingame.reload), self.ingame))
        self.prefs.changed.connect(self._on_setting_changed)
        self._color_starts()

        r = self.runner
        r.run_started.connect(self._on_run_started)
        r.line.connect(self._on_line)
        r.hint.connect(self._on_hint)
        r.test_started.connect(self._on_test_started)
        r.test_finished.connect(self._on_test_finished)
        r.run_finished.connect(self._on_run_finished)
        r.auth_failed.connect(self._on_auth_failed)
        self._set_running(False)
        self.refresh()
        self.check_engine(report=False)     # the line on the Overview only; the message comes with a run

    def _connect_pages(self) -> None:
        o = self.overview
        for button, kind in ((o.warnings, "warnings"), (o.errors, "errors"), (o.hints, "hints")):
            button.clicked.connect(lambda _checked=False, kind=kind: self.show_findings(kind))
        o.base.clicked.connect(lambda _checked=False: self._show_system_score(False))
        o.extended.clicked.connect(lambda _checked=False: self._show_system_score(True))
        for test_id, button in o.starts.items():
            button.clicked.connect(lambda _checked=False, test_id=test_id: self.run_tests([test_id], f"test-{test_id}"))
        o.reports.clicked.connect(lambda _checked=False: self.show_reports())
        self.tests.run_requested.connect(lambda test_id: self.run_tests([test_id], f"test-{test_id}"))
        self.tests.graph_requested.connect(lambda test_id: show_test_graph(self, test_id))
        self.tests.turned.connect(self.show_hint)
        self.history_page.open_test.connect(self.open_test_page)
        self.history_page.show_files.connect(self._show_run_files)
        self.history_page.noted.connect(self.show_hint)
        self.ingame.said.connect(self.say)
        self.ingame.noted.connect(self.show_hint)

    def _color_starts(self) -> None:
        """The accent color on everything that starts a run, while a run asks Windows for an administrator."""
        for play in self.plays:
            play.set_lit(self.runner.elevate)
        for button in [*self.overview.starts.values(), *self.tests.buttons()]:
            button.set_colored(self.runner.elevate)

    def _run_symbols(self, tooltip: str, action: Callable[[], None]) -> list[QWidget]:
        play, stop = SymbolButton(glyphs.play, tooltip), SymbolButton(glyphs.stop, "Stop the run before its next test")
        refresh = SymbolButton(glyphs.refresh, "Read the stored reports again")
        play.clicked.connect(lambda _checked=False: action())
        stop.clicked.connect(lambda _checked=False: self.stop_run())
        refresh.clicked.connect(lambda _checked=False: self.refresh())
        self.plays.append(play)
        self.stops.append(stop)
        self.refreshes.append(refresh)
        return [play, stop, refresh, InfoSymbol(ABOUT)]

    @staticmethod
    def _read_symbols(tooltip: str, action: Callable[[], None]) -> list[QWidget]:
        refresh = SymbolButton(glyphs.refresh, tooltip)
        refresh.clicked.connect(lambda _checked=False: action())
        return [refresh, InfoSymbol(ABOUT)]

    # --- The pages ---------------------------------------------------------------------------------------------

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if number == HISTORY:
            self.history_page.reload()
        elif number == GAMES:
            self.ingame.reload()
        self.show_hint()

    def show_hint(self) -> None:
        """The open page's line at the bottom."""
        self.hint = self._hint()
        self.show_message()

    def _hint(self) -> str:
        if self.page == OVERVIEW:
            return self.engine_line or (f"Play runs the {len(plain_tests())} tests that only read. "
                                        "Choose Warnings, Errors or Hints to read them.")
        if self.page == TESTING:
            if self.tests.opened is None:
                return "Choose a category to see its tests. Play runs every test that only reads."
            return f"{self.tests.categories[self.tests.opened].category.title}. Choose a test to run it."
        if self.page == RESULT:
            return self.run_line or "Nothing has run yet. Play runs every test that only reads."
        return self.history_page.note() if self.page == HISTORY else self.ingame.note()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Escape and B go from a category's tests back to the categories first."""
        if event.key() == Qt.Key.Key_Escape and self.page == TESTING and self.tests.opened is not None:
            self.tests.close_category()
            event.accept()
        else:
            super().keyPressEvent(event)

    def open_test_page(self, test_id: str) -> None:
        if test_id in CATEGORY_OF:
            self.open_page(TESTING)
            self.tests.open(CATEGORY_OF[test_id].key, test_id)

    # --- The menu ----------------------------------------------------------------------------------------------

    def fill_menu(self, menu: popups.Menu) -> None:
        menu.add(glyphs.edit, "Settings", self.open_settings)
        menu.add(glyphs.view, "System overview", self.open_system)
        menu.add(glyphs.camera, "Print results", self.print_results)
        menu.add(glyphs.delete, "Clean up logs", self.clean_up_logs).setEnabled(not self.runner.busy)
        menu.add(glyphs.ask, "Help", self.open_help)

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.prefs, self, admin_locked=not self._admin_allowed)
        dialog.resize(round(self.width() * 0.8), 0)
        popups.ask(dialog)

    def open_system(self) -> None:
        page = SystemOverviewPage(lambda: self.history, self.reports)
        page.refresh()
        dialogs.show(dialogs.holding("System overview", page, self), large=False)

    def open_help(self) -> None:
        dialogs.show(dialogs.holding("Help", ReadmeView(zoom=HELP_ZOOM * popups.px(1000) / 1000), self))

    def _open_history(self) -> None:
        self.history = None
        if not self.prefs.keep_history:
            return
        self.history = open_history()
        if self.history is None:
            return
        self.history.keep_system_details = self.prefs.store_system_details
        if not self.history.keep_system_details:
            self.history.scrub_system_details()
        self.history.import_reports()
        if self.history.recovered_from is not None:
            QTimer.singleShot(0, self._tell_recovered)

    def _on_setting_changed(self, key: str) -> None:
        for setting, text, _facts in ROWS:
            if setting == key:
                applog.change(f"{text}: {'on' if self.prefs.get(key) else 'off'}")
        if key == "privacy/keep_history":
            if self.runner.busy:
                self._run_id = None             # the running run is not recorded halfway
            self._open_history()
            self.history_page.reload()
        elif key == "privacy/store_system_details" and self.history is not None:
            self.history.keep_system_details = self.prefs.store_system_details
            if not self.history.keep_system_details:
                self.history.scrub_system_details()
                self.history_page.reload()
        elif key == "privacy/run_as_admin":
            self.runner.set_elevate(self._admin_allowed and self.prefs.run_as_admin)
            self._color_starts()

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
        self.say(outcome.message(), logging.WARNING if outcome.failed else logging.INFO)
        if outcome.failed:
            dialogs.tell(self, "Clean up logs", "Some files could not be removed:\n\n" + "\n".join(outcome.failed[:10]))

    def print_results(self) -> None:
        """The results card in a preview, with Save, Copy and Show in folder."""
        system = self._system
        cpu, _cpu1, gpu = self._bench
        card = results_card(self._stats, system.base if system else None, system.extended if system else None,
                            cpu, gpu)
        dialog = ResultsCardDialog(card, self._save_results, cleanup.desktop_dir(), parent=self)
        dialog.shared.connect(self.say)
        self.results_dialog = dialog                # tests reach it; ask() blocks until it is closed
        dialogs.show(dialog, large=False)
        dialog.deleteLater()

    def _save_results(self, card) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save the results card", str(Path.home() / "results.png"),
                                              "PNG picture (*.png)")
        if path and not card.save(path, "PNG"):
            dialogs.tell(self, "Print results", f"The card could not be saved to {private(path)}.")
        elif path:
            self.say(f"The results card is saved to {private(path)}.")

    # --- The reports --------------------------------------------------------------------------------------------

    def show_reports(self) -> None:
        dialogs.show(LogsDialog(None, self))

    def show_findings(self, kind: str) -> None:
        dialog = FindingsDialog(kind, entries(self._stored), self)
        dialog.open_test.connect(self.open_test_page)
        dialog.open_log.connect(lambda path, test_id: self._show_log_at(Path(path), test_id))
        dialogs.show(dialog)

    def _show_log_at(self, path: Path, test_id: str) -> None:
        logs = LogsDialog(None, self, [path])
        QTimer.singleShot(0, lambda: logs.show_test(test_id))       # once it has its size
        dialogs.show(logs)

    def _show_run_files(self, files: list[Path]) -> None:
        if files:
            dialogs.show(LogsDialog(None, self, files))
        else:
            self.say("The report of this run is no longer there.", logging.WARNING)

    def _tell_recovered(self) -> None:
        dialogs.tell(self, "Test history", "The test history was damaged, so a new one was started.\n\n"
                     f"The old file was kept as:\n{private(self.history.recovered_from)}")

    def _notify_finished(self, cancelled: bool) -> None:
        """Tells that a long run is done when the window is not the active one."""
        if self._quitting or not notify.wanted(time.monotonic() - self._run_started_at, self.isActiveWindow(),
                                               self.prefs.notify):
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

    # --- What the window counts --------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads each test's newest result in the stored reports; the tests and the boxes follow it. The refresh symbol
        calls it."""
        if self.runner.busy:
            return
        self._stored = last_results(self.reports)
        self._status, self._hints = {}, {}
        for test_id in TESTS:
            if test_id in self._stored:
                status, _hints, when, _path = self._stored[test_id]
                self.tests.button(test_id).set_last_result(status, when)
            else:
                self.tests.button(test_id).set_state(IDLE)
        self._show_counts()
        stored = self._stored.get(BENCH_TEST_ID)
        result = bench_from_report(stored[3]) if stored else None
        self._bench = scores_for(result, current_baseline()) if result else (None, None, None)
        self._show_bench()
        # Not on each test: it reads the reports and Windows
        self._system = compute_system_score(read_sections(list_logs(None, self.reports)[:RECENT]), self._stats.score)
        empty = len(self._system.missing) == len(self._system.factors)
        for button, value, tip in (
                (self.overview.base, self._system.base,
                 "Your board against a stock BC-250 on BIOS 5.00, which scores 100."),
                (self.overview.extended, self._system.extended, "The Base score plus what upgrades add.")):
            button.set_value("—" if empty else str(value), tip, None if empty else SYSTEM_SCORE)

    def _show_bench(self) -> None:
        cpu, _cpu1, gpu = self._bench
        for box, value, color, tip in (
                (self.overview.cpu, cpu, CPU_SCORE, "The CPU multi-thread score of test 42. A stock BC-250 scores 100."),
                (self.overview.gpu, gpu, GPU_SCORE, "The GPU FP32 score of test 42. A stock BC-250 scores 100.")):
            box.set_value("—" if value is None else str(value), tip, None if value is None else color)

    def _show_system_score(self, extended: bool) -> None:
        if self._system is not None:
            dialogs.show(SystemScoreDialog(self._system, extended, self))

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
        o, color = self.overview, score_color(score)
        o.health.set_value("—" if score is None else f"{score}%", "Passed and info count fully, warnings half, errors "
                           "zero.", None if color == GREY else color)
        good = count[SUCCESS] + count[INFO]
        o.passed.set_value(str(good), "Tests whose newest result passed, or only informed.", GREEN if good else None)
        o.warnings.set_value(str(count[WARNING]), "Tests whose newest result has a warning. Press to read them.",
                             ORANGE if count[WARNING] else None)
        o.errors.set_value(str(count[ERROR]), "Tests whose newest result has an error. Press to read them.",
                           ORANGE if count[ERROR] else None)
        o.hints.set_value(str(hints), "Advice in the newest results. Press to read it.")
        o.unrun.set_value(str(unrun), "Tests without a stored result.")
        self.tests.follow()

    # --- Runs -------------------------------------------------------------------------------------------------

    def _set_running(self, running: bool) -> None:
        held = self.focusWidget()
        for symbol in (*self.plays, *self.refreshes):
            symbol.setEnabled(not running)
        for symbol in self.stops:
            symbol.setEnabled(running)
        self.overview.set_running(running)
        self.tests.set_running(running)
        if held is not None and not held.isEnabled():
            self.first().setFocus()

    def stop_run(self) -> None:
        self.runner.cancel()
        if self.runner.busy:
            self.say("The run stops before its next test.")
            applog.action("Stop the run")

    def run_all(self) -> None:
        o = self.options
        if o.stress_in_run_all and not self._confirm(STRESS_TEST_ID):
            return
        self._again = self.run_all
        ids = plain_tests() + [STRESS_TEST_ID] * o.stress_in_run_all       # read again: the question can change it
        self._start(RunRequest("all", sorted(ids), stress=o.stress_seconds if o.stress_in_run_all else 0,
                               interval=o.stress_interval, copy_desktop=self.prefs.copy_to_desktop))

    def run_shown(self) -> None:
        """Play on the Tests page: the open category, else every test."""
        if self.tests.opened is None:
            self.run_all()
        else:
            category = self.tests.categories[self.tests.opened].category
            self.run_tests(category.test_ids, category.key)

    def run_tests(self, test_ids: list[str], scope: str) -> None:
        o = self.options
        asked = list(test_ids)
        if len(test_ids) > 1:           # a category: its opt-in tests run on their own, 41 also with Run all
            test_ids = [t for t in test_ids if t not in OPT_IN or (t == STRESS_TEST_ID and o.stress_in_run_all)]
        if not test_ids:
            return
        for test_id in test_ids:
            if test_id in OPT_IN and not self._confirm(test_id):
                return
        self._again = lambda: self.run_tests(asked, scope)
        has = set(test_ids)
        self._start(RunRequest(scope, test_ids,
                               stress=o.stress_seconds if STRESS_TEST_ID in has else 0, interval=o.stress_interval,
                               bench=o.bench_seconds if BENCH_TEST_ID in has else 0,
                               save_baseline=BENCH_TEST_ID in has and o.save_baseline,
                               disk=DISK_TEST_ID in has,
                               disk_write=o.disk_write_gib if DISK_TEST_ID in has and o.disk_write else 0,
                               speedtest=SPEEDTEST_TEST_ID in has, copy_desktop=self.prefs.copy_to_desktop))

    def question(self, test_id: str) -> tuple[str, str]:
        """The question before an opt-in test, and the facts under it."""
        o = self.options
        if test_id == STRESS_TEST_ID:
            return "Load the CPU and the GPU?", (
            f"The load runs for {o.stress_seconds} s.\n"
            "The board responds slowly while the load runs.\n"
            "It may freeze, which is what the test looks for.\n"
            "Stop ends the load before the next sample.\n" + self._admin())
        if test_id == BENCH_TEST_ID:
            text = (f"The CPU runs {o.bench_seconds} s on 1 thread and {o.bench_seconds} s on "
                    "every thread.\nThen vkpeak measures the GPU.\nClose games and other heavy programs first.\n")
            if o.save_baseline:
                text += ("This run becomes the baseline, the 100 mark of later scores.\n"
                         "Save a baseline only on a stock board, with 24 CUs, 6 cores and 12 threads.\n")
            return "Run the benchmark?", text + self._admin()
        if test_id == DISK_TEST_ID:
            text = ("It reads from the drive that holds the temporary folder.\n"
                    "Reading changes nothing.\nClose games and downloads first.\n")
            if o.disk_write:
                text += (f"It then writes {o.disk_write_gib} GiB to a temporary file and removes it afterward.\n"
                         f"That needs {o.disk_write_gib + 5} GiB free.\n")
            return "Measure the disk speed?", text + self._admin()
        return "Measure the internet speed?", (
            "It downloads and uploads for about 30 s.\n"
            "On a fast connection that is about 1 GB of data.\n"
            "Running Ookla's speedtest accepts Ookla's license and privacy terms.\n"
            "Pause downloads and streams first.\n" + self._admin())

    def _admin(self) -> str:
        """The question's last line, when the run asks Windows for an administrator's approval."""
        return "\n" + ADMIN if self.runner.elevate else ""

    def _confirm(self, test_id: str) -> bool:
        """The question before an opt-in test, with its options."""
        dialog = dialogs.StartDialog(lambda: self.question(test_id), *option_widgets(self.options, test_id),
                                     self.options.changed, self)
        started = dialogs.show(dialog, large=False) == QDialog.DialogCode.Accepted
        applog.answered(self.question(test_id)[0], "Start" if started else "Cancel")
        if started:
            return True
        if self.options.save_baseline:              # a baseline is saved on purpose, never by a later run
            self.options.set(save_baseline=False)
        return False

    def check_engine(self, report: bool = True) -> bool:
        """The engine's check before every run, before Windows' prompt: False when a release must not run it."""
        verdict = check_engine(self.runner.script)
        self.engine_line = warning(verdict)
        self.message.setToolTip(plain_tooltip("\n".join(f"• {p}" for p in verdict.problems)) if self.engine_line else "")
        self.show_hint()
        if verdict.blocked and report:
            dialogs.tell(self, "Tests blocked", blocked_message(verdict))
        return not verdict.blocked

    def _start(self, req: RunRequest) -> None:
        if not self.runner.busy and self.check_engine():
            self.runner.start(req)

    # --- What a run reports -----------------------------------------------------------------------------------

    def _on_run_started(self, req: RunRequest) -> None:
        ids = req.test_ids or list(TESTS)
        applog.action(f"Run test {ids[0]}, {TESTS[ids[0]].name}" if len(ids) == 1 and ids[0] in TESTS else
                      f"Run {len(ids)} tests: {req.scope}")
        for test_id in ids:
            self.tests.button(test_id).set_state(IDLE)
            self._stored.pop(test_id, None)
            self._status.pop(test_id, None)
            self._hints.pop(test_id, None)
        self.result.clear()
        self._pending, self._total, self._long, self._running_test = set(ids), len(ids), None, ""
        self._run_info, self._declined = RunInfo(), False
        self._run_started_at = time.monotonic()
        self._run_id = self.history.start_run(req.scope, self.runner.report) if self.history else None
        self._set_running(True)
        self._show_counts()
        self.run_line = "The run starts."
        self._timer.start()
        self.open_page(RESULT)
        self._progress()

    def _on_line(self, text: str, level: str, test_id: str | None) -> None:
        self._run_info.scan(text)
        if level == ERROR and test_id is None:      # the engine did not start, or stopped outside a test
            applog.result(text, logging.ERROR)
        result = parse_bench_line(text) if test_id == BENCH_TEST_ID else None
        if result:
            self._bench = scores_for(result, current_baseline())
            self._show_bench()
        self.result.output.append_line(text, level)

    def _on_hint(self, test_id: str, text: str, severity: str) -> None:
        self._hints[test_id] = self._hints.get(test_id, 0) + 1
        self.result.hints.add_hint(test_id, text, severity)

    def _on_test_started(self, test_id: str) -> None:
        if test_id not in TESTS:
            return
        self._status[test_id] = RUNNING
        self._running_test = test_id
        self.tests.button(test_id).set_state(RUNNING)
        self.tests.follow()
        req = self.runner.request
        if req is not None and test_id in _LONG:
            estimate = {STRESS_TEST_ID: req.stress or None, BENCH_TEST_ID: None, DISK_TEST_ID: None,
                        SPEEDTEST_TEST_ID: 40}[test_id]
            self._long = (_LONG[test_id], time.monotonic(), estimate)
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
        if status in (WARNING, ERROR):              # a test that passes is counted in the run's last line
            applog.result(f"Test {test_id}, {TESTS[test_id].name}: {'an error' if status == ERROR else 'a warning'}",
                          logging.ERROR if status == ERROR else logging.WARNING)
        self._pending.discard(test_id)
        self._running_test = ""
        self.tests.button(test_id).set_state(status)
        if test_id in _LONG:
            self._long = None
        self._show_counts()
        self._progress()

    def _tick_run(self) -> None:
        """Every second of a run. Nothing is drawn while nobody looks at the page."""
        if not self.runner.busy:
            self._timer.stop()
        elif self.page == RESULT and self.active:
            self._progress()

    def _run_counts(self) -> tuple[int, int, int]:
        """(passed, with a warning, with an error) in the run of now."""
        req = self.runner.request
        states = [self._status.get(t) for t in ((req.test_ids or list(TESTS)) if req else [])]
        return tuple(sum(s in kinds for s in states) for kinds in ((SUCCESS, INFO), (WARNING,), (ERROR,)))

    def _progress(self) -> None:
        done = self._total - len(self._pending)
        _passed, warned, failed = self._run_counts()
        self.result.show_run(min(self._total, done + bool(self._running_test)), self._total,
                             time.monotonic() - self._run_started_at, warned, failed)
        if self._running_test:
            self.run_line = f"Running: {TESTS[self._running_test].name}."
        if self._long is not None:
            label, started, estimate = self._long
            spent = round(time.monotonic() - started)
            left = (estimate or 0) - spent
            if not estimate:
                self.run_line = f"{label}: {spent // 60}:{spent % 60:02d}."
            else:
                self.run_line = f"{label}: {left // 60}:{left % 60:02d} left." if left > 0 else f"{label} is finishing."
        if self.page == RESULT:
            self.show_hint()

    def _on_auth_failed(self, text: str) -> None:
        self._declined = True
        self._why_not = text

    def _on_run_finished(self, code: int, cancelled: bool) -> None:
        if self.prefs.mask_logs and self.runner.report and not self._declined:
            if self._redactor is None:
                self._redactor = Redactor()
            mask_file(self.runner.report, self._redactor)
        if self.history and self._run_id is not None:
            if self._declined:
                self.history.delete_run(self._run_id)
            else:
                self.history.finish_run(self._run_id, self._run_info, code, cancelled)
        self._run_id = None
        self._timer.stop()
        self._running_test, self._long = "", None
        self._progress()
        passed, warned, failed = self._run_counts()
        if self._declined:
            self.run_line = self._why_not
        else:
            self.run_line = (f"{'Stopped' if cancelled else 'Finished'}: {passed} passed, {warned} with a warning, "
                             f"{failed} with an error.")
        report = f" Report: {self.runner.report.name}" if self.runner.report and not self._declined else ""
        applog.result(self.run_line + report, logging.WARNING if self._declined else logging.INFO)
        self._notify_finished(cancelled)
        self._pending.clear()
        self._set_running(False)
        if self.options.save_baseline and self.runner.request and self.runner.request.save_baseline:
            self.options.set(save_baseline=False)
        if self._quitting:
            QTimer.singleShot(0, self.close)
            return
        self.refresh()
        self.history_page.reload()
        if self.page == RESULT:
            self.say("")
        self.show_hint()

    # --- Closing ----------------------------------------------------------------------------------------------

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        if self.runner.busy:
            event.ignore()
            if self._quitting:
                return
            if popups.confirm(self, "Close while tests are running?", "The run is stopped first, and then the window "
                              "closes. The results so far are kept.", "Close"):
                if self.runner.busy:
                    self._quitting = True
                    self.runner.cancel()
                    QTimer.singleShot(20000, self.runner.kill)
                else:
                    QTimer.singleShot(0, self.close)
            return
        super().closeEvent(event)
