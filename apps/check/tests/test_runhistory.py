# SPDX-License-Identifier: GPL-3.0-or-later
"""The History page: the runs between two dates, one run's results and numbers, two runs compared."""

from __future__ import annotations

from datetime import datetime

import pytest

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


def test_the_runs_newest_first(page):
    assert page.table.rowCount() == 2
    assert [page.table.horizontalHeaderItem(c).text() for c in range(page.table.columnCount())] == COLUMNS
    row = [page.table.item(0, c).text() for c in range(len(COLUMNS))]
    assert row == ["2026-12-09 10:00", "Performance (canceled)", "4", "3", "0", "1", "2", "24", "6C/12T"]
    assert page.count.text() == "2 runs"
    assert not page.report.isEnabled() and "Select a run" in page.view.toPlainText()


def test_the_dates_pick_the_runs(page):
    from PyQt6.QtCore import QDate
    page.until.setDate(QDate(2026, 12, 8))
    assert page.table.rowCount() == 1 and page.table.item(0, 1).text() == "All tests"
    page.all_dates.click()
    assert page.table.rowCount() == 2


def test_one_run_with_its_results_and_numbers(page, history):
    page.table.selectRow(1)
    text = page.view.toPlainText()
    assert "2026-12-08 10:00 — All tests" in text
    assert "Windows build" in text and "26300" in text and "40.7.216.112" in text and "P5.00" in text
    assert "[24] CPU Mitigations" in text and "error" in text
    assert "GPU FP32 compute" in text and "8,000.0 GFLOPS" in text
    assert "bench.cores" not in text                    # shown with the configuration
    assert page.report.isEnabled() and not page.only_diff.isVisibleTo(page)


def test_two_runs_compared(page):
    page.table.selectRow(0)
    page.table.selectionModel().select(page.table.model().index(1, 0),
                                       page.table.selectionModel().SelectionFlag.Select
                                       | page.table.selectionModel().SelectionFlag.Rows)
    text = page.view.toPlainText()
    assert "Comparison" in text and "Tests with a different result" in text
    assert "[02] Failed Units" in text and "better" in text
    assert "[17] GPU Driver" in text and "worse" in text
    assert "[00]" not in text                           # the same in both
    assert "+1,000.0 GFLOPS (+12%)" in text and "same" in text      # 10.0 to 10.1 ms is within 2 %
    assert not page.report.isEnabled() and page.only_diff.isVisibleTo(page)
    page.only_diff.setChecked(False)
    assert "[00] Platform Identification" in page.view.toPlainText()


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
    from PyQt6.QtCore import QUrl
    opened = []
    page.open_test.connect(opened.append)
    page._link(QUrl("test:17"))
    page._link(QUrl("test:99"))
    assert opened == ["17"]


def test_a_new_run_shows_after_reload(page, history):
    run = history.start_run("all", None)
    history.record_result(run, "00", SUCCESS, 0)
    page.reload()
    assert page.table.rowCount() == 3


def test_without_a_history(qapp):
    p = HistoryPage(lambda: None)
    assert p.table.rowCount() == 0 and not p.table.isEnabled() and not p.report.isEnabled()
    assert "could not be opened" in p.view.toPlainText()
    p.deleteLater()


def test_an_empty_history(qapp, tmp_path):
    h = History(tmp_path / "empty.db")
    p = HistoryPage(lambda: h)
    assert p.table.rowCount() == 0 and p.count.text() == "No runs yet"
    p.deleteLater()
    h.close()
