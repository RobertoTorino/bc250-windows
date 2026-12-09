# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen with the suite's header, counts the newest stored results, and builds each run's
request with the options of tests 41 to 44."""

from __future__ import annotations

from pathlib import Path

import pytest

from board_test import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from board_test.catalog import CATEGORIES, TESTS
from board_test.main_window import ADMIN, MainWindow, engine_script
from board_test.pages import OPT_IN
from board_test.runner import IDLE, INFO as INFO_LEVEL, SUCCESS, WARNING, RunRequest, engine_argv, parse_report

REPORT = """\
2026-12-09 16:18:00 - [TEST 00] Platform Identification Test
2026-12-09 16:18:00 - SUCCESS: The board is a BC-250.
2026-12-09 16:18:01 - [TEST 02] Failed Units Test
2026-12-09 16:18:01 - WARNING: A service failed.
2026-12-09 16:18:01 - HINT: Check the service.
2026-12-09 16:18:02 - [TEST 41] Combined CPU + GPU Stress and Telemetry Test
2026-12-09 16:18:02 - INFO: Skipped. Start test 41 (Stability and thermals page) to load the board.
2026-12-09 16:18:03 - All tests completed.
"""


@pytest.fixture
def window(qapp, tmp_path):
    (tmp_path / "20261209-161800_all.log").write_text(REPORT, encoding="utf-8")
    win = MainWindow(reports=tmp_path)
    win.started = []
    win.runner.start = win.started.append            # no engine: the request is what is checked
    win.show()
    yield win
    win.close()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_engine_is_beside_the_package():
    assert engine_script() == ROOT / "board-test.ps1" and engine_script().is_file()


def test_window_opens_with_the_suites_header(window):
    assert window.windowTitle() == APP_NAME
    # No words beside the name (owner, 08-12-2026): the state is a symbol at the right end, None the stretch.
    row = [window.header.title_row.itemAt(i).widget() for i in range(window.header.title_row.count())]
    assert row == [window.header.title, None, window.state, window.refresh_button, window.info]
    assert [window.nav.item(i).text() for i in range(window.nav.count())] == ["Overview",
                                                                              *(c.title for c in CATEGORIES), "History", "Game details", "Help",
                                                                              "Settings"]


def test_boxes_count_the_newest_stored_results(window):
    assert window.passed_box.value.text() == "1" and window.warn_box.value.text() == "1"
    assert window.error_box.value.text() == "0" and window.hint_box.value.text() == "1"
    assert window.unrun_box.value.text() == str(len(TESTS) - 2)      # a skipped test was not run
    assert window.state.text() == "1 with a warning" and window.state.kind == "warn"
    assert window.button("00").state == SUCCESS and window.button("41").state == IDLE
    assert not window.stop_pill.isEnabled()


def test_a_skipped_test_is_not_run():
    statuses, hints = parse_report(REPORT.splitlines())
    assert statuses == {"00": SUCCESS, "02": WARNING} and hints == {"02": 1}


def test_run_all_leaves_out_the_tests_that_load_the_board(window):
    window.overview.run.click()
    req = window.started[-1]
    assert req.scope == "all" and not set(OPT_IN) & set(req.test_ids) and req.stress == 0
    window.options.set(stress_in_run_all=True, stress_seconds=60, stress_interval=5)
    window._confirm = lambda test_id: True
    window.run_all()
    req = window.started[-1]
    assert "41" in req.test_ids and req.stress == 60
    argv = engine_argv("e.ps1", Path("r.log"), Path("r.stop"), req)
    assert argv[argv.index("-Stress") + 1] == "60" and argv[argv.index("-Interval") + 1] == "5"


def test_a_category_runs_its_plain_tests(window):
    page = window.category_pages["stability"]
    assert page.run.caption.text() == "4 tests"
    page.run.click()
    req = window.started[-1]
    assert req.scope == "stability" and req.test_ids == ["73", "22", "28", "40"]


def test_opt_in_tests_carry_their_options(window, tmp_path):
    window._confirm = lambda test_id: True
    window.options.set(bench_seconds=10, save_baseline=True, disk_write=True, disk_write_gib=4)
    window.category_pages["performance"].buttons["42"].click()
    window.category_pages["storage"].buttons["43"].click()
    window.category_pages["network"].buttons["44"].click()
    bench, disk, speed = window.started[-3:]
    argv = engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", bench)
    assert argv[argv.index("-Only") + 1] == "42" and argv[argv.index("-Bench") + 1] == "10" and "-SaveBaseline" in argv
    argv = engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", disk)
    assert "-DiskBench" in argv and argv[argv.index("-DiskWrite") + 1] == "4"
    assert "-SpeedTest" in engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", speed)


def test_the_engine_words_its_lines_for_the_window(tmp_path):
    # The Desktop copy is off unless Settings > General turns it on.
    argv = engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", RunRequest("all", []))
    assert "-Gui" in argv and "-NoDesktop" in argv


def test_a_declined_question_runs_nothing(window):
    window._confirm = lambda test_id: False
    window.category_pages["stability"].buttons["41"].click()
    assert window.started == []


@pytest.mark.parametrize("test_id", OPT_IN)
def test_each_question_asks_first_and_names_the_prompt_last(window, test_id):
    window.options.set(save_baseline=True, disk_write=True)
    _title, text = window.question(test_id)
    first, *facts = text.split("\n\n")
    assert first.endswith("?") and facts[-1] == ADMIN
    assert all(len(line.split()) <= 25 for line in text.splitlines())


def test_the_options_are_kept_but_the_baseline_is_not(window, qapp):
    window.options.set(stress_seconds=300, save_baseline=True)
    again = MainWindow(reports=window.reports)
    assert again.options.stress_seconds == 300 and again.options.save_baseline is False
    again.close()


def test_a_run_shows_its_lines_and_results(window):
    page = window.category_pages["system"]
    window._origin = page
    window.runner.request = None
    window._on_test_started("00")
    assert window.button("00").state == "running"
    window._on_line("[TEST 00] Platform", "header", "00")
    window._on_hint("00", "Read this.", INFO_LEVEL)
    window._on_test_finished("00", SUCCESS)
    assert "[TEST 00]" in page.terminal.toPlainText() and page.hints.count() == 1
    assert window.button("00").state == SUCCESS
