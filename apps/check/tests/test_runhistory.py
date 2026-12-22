# SPDX-License-Identifier: GPL-3.0-or-later
"""The History page: the runs between two dates, one run's results and numbers, two runs compared."""

from __future__ import annotations

from datetime import datetime

import pytest
from PyQt6.QtCore import QDate, QUrl

from bc250_core.full import popups
from board_test import runhistory
from board_test.history import History, RunInfo
from board_test.runhistory import COLUMNS, HistoryPage, render_compare, render_run, scope_text
from board_test.runner import ERROR, INFO, SUCCESS, WARNING


def _info(**metrics: float) -> RunInfo:
    info = RunInfo(meta={"cus": "24", "cores": "6", "threads": "12", "windows_build": "26300",
                         "driver": "40.7.216.112", "bios": "P5.00", "mitigations": "on"})
    info.metrics.update(metrics)
    return info


@pytest.fixture
def history(tmp_path):
    h = History(tmp_path / "history.db")
    older = h.start_run("all", tmp_path / "20261208-100000_all.log", datetime(2026, 12, 8, 10, 0))
    for tid, status, hints in (("00", SUCCESS, 0), ("02", WARNING, 1), ("17", SUCCESS, 0), ("24", ERROR, 1)):
        h.record_result(older, tid, status, hints)
    h.finish_run(older, _info(**{"bench.gpu_fp32": 8000.0, "net.ping_ms": 10.0, "bench.cores": 6.0}), 0, False)
    newer = h.start_run("performance", tmp_path / "20261209-100000_performance.log", datetime(2026, 12, 9, 10, 0))
    for tid, status, hints in (("00", SUCCESS, 0), ("02", SUCCESS, 0), ("17", ERROR, 2), ("42", INFO, 0)):
        h.record_result(newer, tid, status, hints)
    h.finish_run(newer, _info(**{"bench.gpu_fp32": 9000.0, "net.ping_ms": 10.1}), 0, True)
    (tmp_path / "20261209-100000_performance.log").write_text("report\n", encoding="utf-8")
    yield h
    h.close()


@pytest.fixture
def page(qapp, history):
    p = HistoryPage(lambda: history)
    yield p
    p.deleteLater()


def test_what_ran(history):
    newer, older = history.runs()
    assert (scope_text(older), scope_text(newer)) == ("All tests", "Performance")
    older.scope = "test-17"
    assert scope_text(older) == "Test 17 GPU Driver"
    older.scope = "import"
    assert scope_text(older) == "Imported report"


def choose(page, *numbers) -> None:
    page.table.clearSelection()
    page._choose(list(numbers))


@pytest.fixture
def shown(monkeypatch):
    """The text of each dialog the page opens."""
    texts: list[str] = []
    monkeypatch.setattr(runhistory.dialogs, "show", lambda dialog: texts.append(dialog.view.toPlainText()))
    return texts


def test_the_runs_newest_first(page):
    assert page.table.rowCount() == 2
    assert [page.table.horizontalHeaderItem(c).text() for c in range(page.table.columnCount())] == COLUMNS
    row = [page.table.item(0, c).text() for c in range(len(COLUMNS))]
    assert row == ["2026-12-09 10:00", "Performance (canceled)", "4", "3", "0", "1", "2", "24", "6C/12T"]
    assert page.dates.caption == "All dates, 2 runs" and page.note().startswith("Choose a run")
    assert [run.started[:10] for run in page.chosen()] == ["2026-12-09"]       # the newest one, ready to read


def test_the_dates_pick_the_runs(page):
    day = QDate(2026, 12, 8)
    page.set_dates(day, day)
    assert page.table.rowCount() == 1 and page.table.item(0, 1).text() == "All tests"
    assert page.dates.caption == "2026-12-08 to 2026-12-08, 1 run" and not page.compare.isEnabled()
    page.set_dates(QDate(2026, 12, 9), day)                 # the wrong way round
    assert page.table.rowCount() == 2
    page.set_dates(QDate(2020, 1, 1), QDate(2020, 1, 2))
    assert page.table.rowCount() == 0 and page.note() == "No runs between these dates."
    page.set_dates(None, None)
    assert page.table.rowCount() == 2


def test_the_menu_of_the_dates(page, monkeypatch):
    offered = []
    monkeypatch.setattr(popups.Menu, "popup", lambda self, _place: offered.extend(self.actions()))
    page.dates.click()
    assert [a.text() for a in offered] == ["All dates", "The last 7 days", "The last 30 days", "The last 90 days",
                                           "From and to"]
    offered[1].trigger()
    today = QDate.currentDate()
    assert (page.since, page.until) == (today.addDays(-6).toString("yyyy-MM-dd"), today.toString("yyyy-MM-dd"))


def test_one_run_with_its_results_and_numbers(page, shown):
    choose(page, 1)
    page.read()
    text = shown[0]
    assert "2026-12-08 10:00 — All tests" in text
    assert "Windows build" in text and "26300" in text and "40.7.216.112" in text and "P5.00" in text
    assert "[24] CPU Mitigations" in text and "error" in text
    assert "GPU FP32 compute" in text and "8,000.0 GFLOPS" in text
    assert "bench.cores" not in text                    # shown with the configuration
    assert page.report.isEnabled()


def test_two_runs_compared(page, shown):
    choose(page, 0, 1)
    assert not page.report.isEnabled() and page.compare.isEnabled()
    page.compare.click()
    text = shown[0]
    assert "Comparison" in text and "Tests with a different result" in text
    assert "[02] Failed Units" in text and "better" in text
    assert "[17] GPU Driver" in text and "worse" in text
    assert "[00]" not in text                           # the same in both
    assert "+1,000.0 GFLOPS (+12%)" in text and "same" in text      # 10.0 to 10.1 ms is within 2 %
    page.differences.click()
    assert page.differences.caption == "Every test"
    page.read()
    assert "[00] Platform Identification" in shown[1]


def test_compare_offers_the_other_runs(page, shown, monkeypatch):
    """With a controller one run is chosen at a time: Compare asks for the second."""
    offered = []
    monkeypatch.setattr(popups.Menu, "popup", lambda self, _place: offered.extend(self.actions()))
    choose(page, 1)
    page.compare.click()
    assert [a.text() for a in offered] == ["2026-12-09 10:00  Performance"]
    offered[0].trigger()
    assert "Comparison" in shown[0] and "[17] GPU Driver" in shown[0]


def test_render_compare_reads_from_older_to_newer(history):
    newer, older = history.runs()
    html = render_compare(older, history.run_results(older.id), history.run_metrics(older.id),
                          newer, history.run_results(newer.id), history.run_metrics(newer.id), True)
    assert "only in one run" in html                    # 24 and 42 ran in one of the two
    assert "The older run is on the left." in html


def test_render_run_shows_the_report_without_the_user_name(history):
    newer, _older = history.runs()
    html = render_run(newer, history.run_results(newer.id), history.run_metrics(newer.id))
    assert f"Report: {newer.report_path}" in html and "canceled" in html


def test_the_report_of_the_selected_run(page, tmp_path):
    shown = []
    page.show_files.connect(shown.append)
    page.table.selectRow(0)
    page.report.click()
    page.table.selectRow(1)
    page.report.click()             # its report is no longer there
    assert shown == [[tmp_path / "20261209-100000_performance.log"], []]


def test_a_test_link_opens_its_page(page):
    opened = []
    page.open_test.connect(opened.append)
    assert page._link(QUrl("test:17")) and not page._link(QUrl("test:99"))
    assert opened == ["17"]


def test_a_new_run_shows_after_reload(page, history):
    run = history.start_run("all", None)
    history.record_result(run, "00", SUCCESS, 0)
    page.reload()
    assert page.table.rowCount() == 3


def test_without_a_history(qapp):
    p = HistoryPage(lambda: None)
    assert p.table.rowCount() == 0
    assert not any(button.isEnabled() for button in (p.dates, p.report, p.compare))
    assert "no test history" in p.note()
    p.deleteLater()


def test_an_empty_history(qapp, tmp_path):
    h = History(tmp_path / "empty.db")
    p = HistoryPage(lambda: h)
    assert p.table.rowCount() == 0 and p.note() == "No runs yet."
    p.deleteLater()
    h.close()
