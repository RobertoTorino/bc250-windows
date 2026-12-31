# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen with its five pages, counts the newest stored results, and builds each run's
request with the options of tests 41 to 44."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QCheckBox, QDialog

from bc250_core.full import popups
from bc250_core.full.pages import ActionButton
from bc250_core.theme import GREEN, ORANGE, YELLOW
from board_test import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, main_window
from board_test.catalog import CATEGORIES, TESTS
from board_test.dialogs import Choice
from board_test.integrity import BLOCKED, DEVELOPMENT, Verdict
from board_test.main_window import ADMIN, OVERVIEW, RESULT, TESTING, MainWindow, engine_script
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


def titles(menu_class, monkeypatch) -> list[str]:
    """What the window's menu holds, without opening it."""
    found: list[str] = []
    monkeypatch.setattr(menu_class, "popup", lambda self, _place: found.extend(a.text() for a in self.actions()))
    return found


def test_the_window_has_five_pages(window):
    assert window.windowTitle() == APP_NAME and window.title.text() == APP_NAME
    assert [page.name for page in window.pages] == ["Overview", "Tests", "Result", "History", "Games"]
    assert list(window.tests.tiles) == [c.key for c in CATEGORIES]


def test_the_menu_holds_the_rest(window, monkeypatch):
    found = titles(popups.Menu, monkeypatch)
    window.open_menu()
    assert found == ["Full screen", "Settings", "System overview", "Print results", "Clean up logs", "Help", "The wiki"]


def test_boxes_count_the_newest_stored_results(window):
    o = window.overview
    assert (o.passed.value, o.warnings.value, o.errors.value, o.hints.value) == ("1", "1", "0", "1")
    assert o.unrun.value == str(len(TESTS) - 2)      # a skipped test was not run
    assert o.passed.color == GREEN and o.warnings.color == ORANGE and o.errors.color is None
    assert window.tests.button("00").state == SUCCESS and window.tests.button("41").state == IDLE
    assert not any(stop.isEnabled() for stop in window.stops) and all(play.isEnabled() for play in window.plays)


def test_a_category_shows_what_its_tests_found(window):
    tile = window.tests.tiles["system"]
    assert tile.caption == "1 of 9 passed, 1 warning" and tile.color == ORANGE
    other = window.tests.tiles["network"]
    assert other.caption == "7 tests" and other.color is None


def test_a_category_opens_and_escape_goes_back(window, qapp):
    window.open_page(TESTING)
    window.tests.tiles["cpu"].click()
    assert window.tests.opened == "cpu" and "CPU and firmware" in window.hint
    assert window.tests.categories["cpu"].buttons["24"].isVisible()
    QTest.keyClick(window, Qt.Key.Key_Escape)
    assert window.tests.opened is None and window.isVisible()
    window.open_test_page("24")
    assert window.page == TESTING and window.tests.opened == "cpu"
    window.tests.categories["cpu"].back.click()
    assert window.tests.opened is None


def test_every_test_has_a_button(window):
    assert all(window.tests.button(test_id).test.id == test_id for test_id in TESTS)


def test_a_skipped_test_is_not_run():
    statuses, hints = parse_report(REPORT.splitlines())
    assert statuses == {"00": SUCCESS, "02": WARNING} and hints == {"02": 1}


def test_play_leaves_out_the_tests_that_load_the_board(window):
    window.plays[OVERVIEW].click()
    req = window.started[-1]
    assert req.scope == "all" and not set(OPT_IN) & set(req.test_ids) and req.stress == 0
    window.options.set(stress_in_run_all=True, stress_seconds=60, stress_interval=5)
    window._confirm = lambda test_id: True
    window.run_all()
    req = window.started[-1]
    assert "41" in req.test_ids and req.stress == 60
    argv = engine_argv("e.ps1", Path("r.log"), Path("r.stop"), req)
    assert argv[argv.index("-Stress") + 1] == "60" and argv[argv.index("-Interval") + 1] == "5"


def test_the_question_can_take_stress_out_of_run_all(window):
    window.options.set(stress_in_run_all=True)

    def without(_test_id):
        window.options.set(stress_in_run_all=False)
        return True
    window._confirm = without
    window.run_all()
    assert "41" not in window.started[-1].test_ids and window.started[-1].stress == 0


def test_play_runs_the_open_category(window):
    window.open_page(TESTING)
    window.tests.open("stability")
    window.plays[TESTING].click()
    req = window.started[-1]
    assert req.scope == "stability" and req.test_ids == ["73", "22", "28", "40"]
    window.tests.close_category()
    window.plays[TESTING].click()
    assert window.started[-1].scope == "all"
    window.run_tests(["00"], "test-00")
    window.plays[RESULT].click()                    # the same again
    assert [req.scope for req in window.started[-2:]] == ["test-00", "test-00"]


def test_opt_in_tests_carry_their_options(window, tmp_path):
    window._confirm = lambda test_id: True
    window.options.set(bench_seconds=10, save_baseline=True, disk_write=True, disk_write_gib=4)
    window.overview.starts["42"].click()
    window.tests.button("43").click()
    window.overview.starts["44"].click()
    bench, disk, speed = window.started[-3:]
    argv = engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", bench)
    assert argv[argv.index("-Only") + 1] == "42" and argv[argv.index("-Bench") + 1] == "10" and "-SaveBaseline" in argv
    argv = engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", disk)
    assert "-DiskBench" in argv and argv[argv.index("-DiskWrite") + 1] == "4"
    assert "-SpeedTest" in engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", speed)


def test_the_engine_words_its_lines_for_the_window(tmp_path):
    # The Desktop copy is off unless Settings turns it on.
    argv = engine_argv("e.ps1", tmp_path / "r.log", tmp_path / "r.stop", RunRequest("all", []))
    assert "-Gui" in argv and "-NoDesktop" in argv


def test_a_declined_question_runs_nothing(window, monkeypatch):
    monkeypatch.setattr(popups, "ask", lambda dialog: QDialog.DialogCode.Rejected)
    window.options.set(save_baseline=True)
    window.tests.button("42").click()
    assert window.started == [] and not window.options.save_baseline


@pytest.mark.parametrize("test_id", OPT_IN)
def test_each_question_asks_first_and_names_the_prompt_last(window, test_id):
    window.options.set(save_baseline=True, disk_write=True)
    title, text = window.question(test_id)
    assert title.endswith("?") and text.split("\n\n")[-1] == ADMIN
    assert all(len(line.split()) <= 25 for line in text.splitlines())


def test_the_question_holds_the_options(window, monkeypatch):
    asked = []

    def ask(dialog):
        choices = {choice.caption: choice for choice in dialog.findChildren(Choice)}
        boxes = {box.text(): box for box in dialog.findChildren(QCheckBox)}
        asked.append((dialog.windowTitle(), sorted(choices), sorted(boxes)))
        if "Load time" in choices:
            choices["Load time"].choose(300)
            assert "300 s" in dialog.facts.text()           # the facts follow the choice
        if "Also test writes" in boxes:
            boxes["Also test writes"].setChecked(True)
            assert "writes 8 GiB" in dialog.facts.text()
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(popups, "ask", ask)
    for test_id in OPT_IN:
        window.run_tests([test_id], f"test-{test_id}")
    assert asked == [
        ("Load the CPU and the GPU?", ["Between two samples", "Load time"], ["Also when Play runs all tests"]),
        ("Run the benchmark?", ["CPU time per phase"], ["Save as baseline (stock board only)"]),
        ("Measure the disk speed?", ["Write size"], ["Also test writes"]),
        ("Measure the internet speed?", [], [])]
    assert window.started[0].stress == 300 and window.started[2].disk_write == 8


def test_the_options_are_kept_but_the_baseline_is_not(window, qapp):
    window.options.set(stress_seconds=300, save_baseline=True)
    again = MainWindow(reports=window.reports)
    assert again.options.stress_seconds == 300 and again.options.save_baseline is False
    again.close()


def test_a_run_shows_its_lines_and_results(window):
    req = RunRequest("system", ["00", "02"])
    window.runner.request = req
    window._on_run_started(req)
    assert window.page == RESULT and window.result.test.value == "0 of 2"
    assert window.stops[RESULT].isEnabled() and not window.plays[RESULT].isEnabled()
    assert not window.tests.button("00").isEnabled() and not window.overview.starts["41"].isEnabled()
    window._on_test_started("00")
    assert window.tests.button("00").state == "running" and window.tests.tiles["system"].color == YELLOW
    assert window.result.test.value == "1 of 2" and "Platform Identification" in window.hint
    window._on_line("[TEST 00] Platform", "header", "00")
    window._on_hint("00", "Read this.", INFO_LEVEL)
    window._on_test_finished("00", SUCCESS)
    window._on_test_started("02")
    window._on_test_finished("02", WARNING)
    assert "[TEST 00]" in window.result.output.toPlainText() and "Read this." in window.result.hints.toPlainText()
    assert window.result.test.value == "2 of 2" and window.result.warnings.value == "1"
    window._on_run_finished(0, False)
    assert window.hint == "Finished: 1 passed, 1 with a warning, 0 with an error."
    assert not window.stops[RESULT].isEnabled() and window.plays[RESULT].isEnabled() and not window._timer.isActive()


def test_a_declined_prompt_says_so(window):
    req = RunRequest("system", ["00"])
    window.runner.request = req
    window._on_run_started(req)
    window._on_auth_failed("Windows' prompt was declined. No test ran.")
    window._on_run_finished(1, False)
    assert window.hint == "Windows' prompt was declined. No test ran."


def test_the_line_of_a_checkout(window):
    assert window.page == OVERVIEW and window.hint == DEVELOPMENT and "checksum" in window.message.toolTip()


def test_a_blocked_engine_runs_nothing(window, monkeypatch, tmp_path):
    told = []
    monkeypatch.setattr(main_window.dialogs, "tell", lambda _window, title, _text: told.append(title))
    monkeypatch.setattr(main_window, "check_engine", lambda _script: Verdict(tmp_path / "e.ps1", True, ["Changed."]))
    window.run_all()
    assert window.started == [] and told == ["Tests blocked"] and window.hint == BLOCKED


def test_closing_during_a_run_asks(window, monkeypatch):
    answers, cancelled = [False, True], []
    monkeypatch.setattr(popups, "confirm", lambda *_args: answers.pop(0))
    monkeypatch.setattr(type(window.runner), "busy", property(lambda _self: True))
    window.runner.cancel = lambda: cancelled.append(True)
    window.close()
    assert window.isVisible() and cancelled == []
    window.close()
    assert window.isVisible() and cancelled == [True] and not window.closed
    monkeypatch.undo()


@pytest.mark.parametrize("size", [(1920, 1080), (1920, 1000), (1280, 720)])
def test_every_page_fits(window, qapp, size):
    """No row of a page goes under the line at the bottom."""
    window.resize(*size)
    for number in range(len(window.pages)):
        window.open_page(number)
        for key in (window.tests.categories if number == TESTING else [None]):
            if key:
                window.tests.open(key)
            qapp.processEvents()
            for widget in window.pages[number].contents.findChildren(ActionButton):
                if widget.isVisible():
                    bottom = widget.mapTo(window, widget.rect().bottomLeft()).y()
                    assert bottom < window.message.geometry().top(), (window.pages[number].name, key, widget.text())


def test_what_starts_a_run_is_colored_while_windows_asks_for_an_administrator(window):
    starts = [*window.overview.starts.values(), *window.tests.buttons()]
    assert len(starts) == 4 + len(TESTS) and len(window.plays) == 3
    window._admin_allowed = True
    for on in (False, True):
        window.prefs.set("privacy/run_as_admin", on)
        window._on_setting_changed("privacy/run_as_admin")
        assert {button.colored for button in starts} == {play.lit for play in window.plays} == {on}
