# SPDX-License-Identifier: GPL-3.0-or-later
"""What is behind the Warnings, Errors and Hints boxes: each counted test's lines and hints, read from its report."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import QUrl

from board_test.findings import Entry, FindingsDialog, entries, parse_findings, render
from board_test.runner import ERROR, INFO, SUCCESS, WARNING

# In the engine's line format, with a hint wrapped over two lines as the engine may write it
REPORT = """﻿Starting Win Board Test - 2026-12-09 16:18:00
2026-12-09 16:18:00 - [TEST 00] Platform Identification Test
2026-12-09 16:18:00 - Verify this is a BC-250 board running Windows
2026-12-09 16:18:00 - INFO: Board: ASRock AMD BC-250
2026-12-09 16:18:00 - SUCCESS: BC-250 board detected.
2026-12-09 16:18:00 - NOTE: Menu-unlock mods keep the stock version string.
2026-12-09 16:18:01 - [TEST 02] Failed Units Test
2026-12-09 16:18:01 - WARNING: The service <Spooler> stopped with an error.
2026-12-09 16:18:01 - HINT: Check the service in Services
2026-12-09 16:18:01 - HINT: and start it again.
2026-12-09 16:18:02 - [TEST 17] GPU Driver Test
2026-12-09 16:18:02 - INFO: GPU device: BC-250 GPU (amdgpu-wddm), service 'bc250kmd', problem code 0
2026-12-09 16:18:02 - ERROR: The GPU driver reports problem code 43.
2026-12-09 16:18:02 - WARNING: 2 error or warning event(s) of the graphics driver in the System log.
2026-12-09 16:18:03 - All tests completed.
2026-12-09 16:18:03 - [SUMMARY] Test Results
2026-12-09 16:18:03 - FAILURE: Errors were found. Please review the report for more details.
"""


@pytest.fixture
def stored(tmp_path) -> Path:
    path = tmp_path / "20261209-161800_all.log"
    path.write_text(REPORT, encoding="utf-8")
    return path


def test_each_tests_lines_and_hints(qapp):
    found = parse_findings(REPORT.splitlines())
    assert found["00"].lines == [(INFO, "Board: ASRock AMD BC-250")]
    assert found["00"].hints == [("note", "Menu-unlock mods keep the stock version string.")]
    assert found["02"].lines == [(WARNING, "The service <Spooler> stopped with an error.")]
    assert found["02"].hints == [(WARNING, "Check the service in Services and start it again.")]
    assert found["17"].lines == [(INFO, "GPU device: BC-250 GPU (amdgpu-wddm), service 'bc250kmd', problem code 0"),
                                 (ERROR, "The GPU driver reports problem code 43."),
                                 (WARNING, "2 error or warning event(s) of the graphics driver in the System log.")]


def test_entries_from_the_newest_results(stored):
    results = {"02": (WARNING, 1, "2026-12-09 16:18", stored), "99": (SUCCESS, 0, "2026-12-09 16:18", stored)}
    assert entries(results) == [Entry("02", WARNING, 1, "2026-12-09 16:18", [stored])]


def test_warnings_lists_the_tests_with_a_warning(qapp, stored):
    items = [Entry("00", SUCCESS, 1, "2026-12-09 16:18", [stored]), Entry("02", WARNING, 1, "2026-12-09 16:18", [stored]),
             Entry("17", ERROR, 0, "2026-12-09 16:18", [stored])]
    body, count = render("warnings", items)
    assert count == 1
    assert "[02] Failed Units" in body and "[17]" not in body and "[00]" not in body
    assert "&lt;Spooler&gt;" in body and "<Spooler>" not in body           # report text is escaped
    assert "Check the service in Services and start it again." in body


def test_errors_shows_only_the_error_lines(qapp, stored):
    body, count = render("errors", [Entry("17", ERROR, 0, None, [stored])])
    assert count == 1
    assert "problem code 43" in body and "System log" not in body and "GPU device" not in body


def test_hints_lists_every_test_with_a_hint(qapp, stored):
    items = [Entry("00", SUCCESS, 1, None, [stored]), Entry("02", WARNING, 1, None, [stored]),
             Entry("17", ERROR, 0, None, [stored])]
    body, count = render("hints", items)
    assert count == 2
    assert "NOTE</span> Menu-unlock mods" in body and "HINT</span> Check the service" in body
    assert "[17]" not in body and "Spooler" not in body


def test_a_report_that_is_gone(qapp, tmp_path):
    body, count = render("warnings", [Entry("02", WARNING, 1, None, [tmp_path / "gone.log"])])
    assert count == 1 and "The report of this result is gone." in body


def test_nothing_to_show(qapp):
    body, count = render("errors", [Entry("00", SUCCESS, 0, None, [])])
    assert count == 0 and "No errors in the newest results." in body


def test_the_report_is_shown_without_the_user_name(qapp, monkeypatch, tmp_path):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    path = tmp_path / "20261209-161800_all.log"
    path.write_text(REPORT, encoding="utf-8")
    body, _count = render("warnings", [Entry("02", WARNING, 1, None, [path])])
    assert "From %USERPROFILE%\\20261209-161800_all.log" in body


def test_the_dialog_opens_a_test_and_its_report(qapp, stored):
    dialog = FindingsDialog("warnings", [Entry("02", WARNING, 1, None, [stored])])
    assert dialog.head.text() == "<b>Warnings</b> in 1 test"
    opened, logs = [], []
    dialog.open_test.connect(opened.append)
    dialog.open_log.connect(lambda path, tid: logs.append((Path(path), tid)))
    dialog._link(QUrl(f"log:02:{stored}"))
    assert logs == [(stored, "02")]
    dialog._link(QUrl("test:99"))           # not a test of this app
    dialog._link(QUrl("test:02"))
    assert opened == ["02"]
    dialog.deleteLater()


def test_the_dialogs_link_to_the_report_round_trips(qapp, stored):
    """The link in the HTML, as QTextBrowser gives it back, names the same file."""
    body, _count = render("warnings", [Entry("02", WARNING, 1, None, [stored])])
    href = body.split("href='log:", 1)[1].split("'", 1)[0]
    dialog = FindingsDialog("warnings", [])
    logs = []
    dialog.open_log.connect(lambda path, tid: logs.append((Path(path), tid)))
    dialog._link(QUrl("log:" + href))
    assert logs == [(stored, "02")]
    dialog.deleteLater()
