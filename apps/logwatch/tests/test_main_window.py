# SPDX-License-Identifier: GPL-3.0-or-later
"""The window with a service, an administrator and lines of the test."""

from __future__ import annotations

import json
import logging
import time

import pytest
from PyQt6.QtCore import QObject, QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtTest import QTest

from bc250_core.full import popups
from logwatch_manager import (
    APP_ID,
    APP_NAME,
    INFO,
    LOGO_PATH,
    ROOT,
    __version__,
    control,
    ignored,
    main_window,
    notify,
    options,
    places,
    store,
)
from logwatch_manager.main_window import IGNORED, RECORDER, SERVICE_PAGE, LogsDialog, MainWindow
from logwatch_manager.records import CRITICAL, ERROR, Record, own
from logwatch_manager.search_page import PeriodDialog


class Runner(QObject):
    ended, declined, failed, busy = pyqtSignal(int), pyqtSignal(), pyqtSignal(str), False

    def __init__(self):
        super().__init__()
        self.started = []

    def start(self, argv):
        self.started.append(argv)


@pytest.fixture
def board(qapp, tmp_path, monkeypatch):
    now = time.time()
    lines = [own("Win Game Loader", 0, f"Restart {n} asked.", now - 7200 + n) for n in range(3)]
    lines += [Record(now - 7100, 0, "driver", "GPU driver", "fan: telemetry, C:\\Users\\Admin at 192.168.178.32"),
              Record(now - 7000, ERROR, "system", "python.exe", "Application Error 1000", "Crashed in Qt6Gui.dll"),
              Record(now - 6900, ERROR, "system", "python.exe", "Application Error 1000", "Crashed in Qt6Gui.dll")]
    store.Store(tmp_path / "days").add(lines)
    monkeypatch.setattr(control, "state", lambda: made.state)
    monkeypatch.setattr(control, "tell", lambda code: made.told.append(code) or True)
    monkeypatch.setattr(control, "installed_version", lambda: made.version)
    monkeypatch.setattr(control, "user_sid", lambda: "S-1-5-21-1-2-3-1001")
    monkeypatch.setattr(popups, "confirm", lambda _w, question, *_a: made.questions.append(question) or made.answer)
    monkeypatch.setattr(main_window.sharing, "names", lambda: {})
    monkeypatch.setattr(places, "skipped", lambda: tmp_path / "skipped.json")
    made = type("Board", (), dict(state=None, told=[], version=__version__, questions=[], answer=True))()
    made.runner, made.days = Runner(), tmp_path / "days"
    made.window = MainWindow(made.runner, lambda: made.days)
    made.window.resize(1280, 720)
    made.window.show()
    yield made
    made.window.close()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_nothing_shows_until_a_search(board, caplog):
    page = board.window.search_page
    assert board.window.windowTitle() == APP_NAME and page.table.rowCount() == 0 and page.field.found == ""
    page.field.setText("restart")
    with caplog.at_level(logging.INFO, logger=APP_ID):
        QTest.keyClick(page.field, Qt.Key.Key_Return)
        page.search()
    assert page.table.rowCount() == 3 and page.field.found == "3 found"
    assert "restart" not in caplog.text.lower() and "3 lines found" in caplog.text      # never what was searched


def test_the_filters_work_on_the_search_that_was_done(board):
    page = board.window.search_page
    page.set_group(False)
    page.search()
    assert page.field.found == "6 found"
    page.choose_source("driver")
    assert page.table.rowCount() == 1 and not page.all.isChecked()
    assert "<ip>" in page.table.item(0, 4).text().lower() or "192.168" not in page.table.item(0, 4).text()
    page.set_masked(False)
    assert "192.168.178.32" in page.table.item(0, 4).text()
    page.choose_source("system")
    assert page.table.rowCount() == 3
    page.choose_source(None)
    page.choose_level(0)
    assert page.table.rowCount() == 2
    page.set_name("Win Game Loader")
    assert page.table.rowCount() == 0
    page.choose_level(0)
    page.field.setText("RESTART")
    page.next_case()
    assert page.table.rowCount() == 0 and page.case_button.text() == "Case: ABC"
    page.set_period(3600)
    assert page.period_button.text() == "Last hour"


def test_a_line_that_came_more_than_once_stands_there_once(board):
    page = board.window.search_page
    page.field.setText("crashed")
    page.search()                                                       # the finding is not in the text of the line
    assert page.table.rowCount() == 0
    page.field.setText("application")
    page.search()
    assert page.field.found == "2 found, 1 different" and not page.table.isColumnHidden(3)
    assert page.table.item(0, 3).text() == "2" and page.table.horizontalHeaderItem(0).text() == "Newest"
    page.table.selectRow(0)
    assert board.window.said.startswith("2 times, the first at ")
    menu = page.open_line(0)
    assert [a.text() for a in menu.actions()] == ["Lines around it", "All 2 times", "Ignore: known issue", "Ignore: false positive"]
    menu.actions()[1].trigger()
    assert page.table.rowCount() == 2 and page.field.found == "2 times" and page.table.isColumnHidden(3)
    page.set_group(False)
    assert page.table.rowCount() == 2 and page.field.found == "2 found"
    assert page.table.horizontalHeaderItem(0).text() == "Date/Time"


def test_a_line_is_ignored_and_recorded_again(board):
    window, page = board.window, board.window.search_page
    board.state = control.RUNNING
    page.field.setText("application")
    page.search()
    page.open_line(0).actions()[-1].trigger()
    entry, = ignored.read(window.ignored_file)
    assert (entry.why, entry.level, entry.name, entry.text) == (ignored.FALSE, ERROR, "python.exe", "Application Error 1000")
    assert board.told == [control.CHANGED] and window.said == "False positive: the line is skipped from now on."
    places.skipped().write_text(json.dumps({entry.key: 12}))
    window.open_page(IGNORED)
    row = [window.ignored_table.item(0, x).text() for x in range(1, 6)]
    assert row == ["ERROR", "python.exe", "False positive", "12", "Application Error 1000"]
    window.ignored_table.selectRow(0)
    places.skipped().write_text(json.dumps({entry.key: 13}))
    window.refresh()
    assert window.ignored_table.item(0, 4).text() == "13" and window.ignored_table.currentRow() == 0
    assert [a.text() for a in page.open_line(0).actions()][-1] == "Record it again"
    window.ignored_table.chosen.emit(0)
    assert ignored.read(window.ignored_file) == [] and window.ignored_table.rowCount() == 0
    assert window.said == "The line is recorded again from now on."
    board.state = None
    page.open_line(0).actions()[-1].trigger()
    assert window.said.endswith("once Logwatch Service runs.")


def test_a_full_list_says_so(board, monkeypatch):
    monkeypatch.setattr(ignored, "MOST", 1)
    for n in range(2):
        board.window.set_ignored(own("Win Game Loader", 0, f"Restart {n}", 1.0), ignored.KNOWN)
    assert "full" in board.window.said and len(ignored.read(board.window.ignored_file)) == 1


def test_a_period_of_the_users_own(board):
    dialog = PeriodDialog(board.window, 2000000000, 1000000000)
    first, last = dialog.period()
    assert first < last and last % 60 == 59


def test_a_controllers_a_opens_the_keyboard_and_enter_searches(board, monkeypatch):
    field = board.window.search_page.field
    seen = []
    monkeypatch.setattr(field, "keyboard", lambda: seen.append("keyboard"))
    field.asked.connect(lambda: seen.append("search"))
    field.keyPressEvent(QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))
    assert seen == ["keyboard"]


def test_a_finding_opens_the_lines_around_it(board):
    window = board.window
    window.open_page(1)
    assert window.findings_table.rowCount() == 1 and window.findings_table.item(0, 3).text() == "Crashed in Qt6Gui.dll, 2 times"
    window.open_finding(0)
    assert window.page == 0 and window.search_page.table.rowCount() == 1        # one minute before and after
    window.search_page.search()
    assert window.search_page.table.rowCount() == 5                             # the crash that came twice stands there once


def test_the_service_page_and_turning_it_on_and_off(board):
    window = board.window
    window.open_page(SERVICE_PAGE)
    assert window.on_box.value == "Off" and window.on_button.isEnabled() and not window.off_button.isEnabled()
    assert (window.lines_box.value, window.level_boxes[ERROR].value, window.weeks_box.value) == ("6", "2", "4 weeks")
    window.on_button.click()
    assert board.questions == ["Turn on Logwatch Service?"]
    assert board.runner.started[0][-8:-5] == ["--set", "on", "--home"] and board.runner.started[0][-1].startswith("S-1-5-21")
    board.state = control.RUNNING
    board.runner.ended.emit(control.DONE)
    assert window.on_box.value == "On" and window.off_button.isEnabled() and window.said.endswith("The app closes in 3 seconds.")
    board.version = "0.0.1"
    window.refresh()
    assert window.on_box.value == "Old version" and window.on_button.isEnabled()
    board.runner.ended.emit(control.NOT_BUILT)
    assert "installed app" in window.said
    board.answer = False
    window.off_button.click()
    assert len(board.runner.started) == 1


def test_the_window_closes_once_the_service_is_on(board, monkeypatch):
    monkeypatch.setattr(main_window, "SECOND", 1)
    window = board.window
    window.turn_on()
    board.runner.ended.emit(control.FAILED)
    QTest.qWait(60)
    assert window.isVisible()                                           # it did not work: the reason stays
    window.toggle_dashboard()
    window.turn_on()
    board.runner.ended.emit(control.DONE)
    QTest.qWait(60)
    assert window.isVisible()                                           # the dashboard is the window's
    window.toggle_dashboard()
    window.turn_on()
    board.runner.ended.emit(control.DONE)
    QTest.qWait(60)
    assert not window.isVisible()


def test_the_settings_reach_the_service(board):
    window = board.window
    menu = popups.Menu(window)
    window.fill_menu(menu)
    words = " ".join(action.text() for action in menu.actions())
    for word in ("Logging: Full", "Logs: 7 of 7", "Retention: 4 weeks", "Notifications: CRITICAL", "Purge all logs"):
        assert word in words
    window.set_option(options.FULL, False)
    window.set_weeks(2)
    read = window.chosen()
    assert not read.full and read.weeks == 2 and board.told == [control.CHANGED] * 2 and len(board.questions) == 1
    assert options.read(type(board.days)(window.settings.fileName())) == read            # as the service reads the file
    window.set_weeks(4)
    assert len(board.questions) == 1                                                    # keeping longer deletes nothing


def test_the_seven_switches(board):
    dialog = LogsDialog(board.window, frozenset({"driver", "sbl"}))
    dialog.boxes["games"].setChecked(True)
    assert dialog.chosen() == {"driver", "sbl", "games"} and len(dialog.boxes) == 7


def test_purge_goes_through_the_service_when_it_runs(board):
    board.window.purge()
    assert "purge" in board.runner.started[0]
    board.state = control.RUNNING
    board.window.purge()
    assert board.told == [control.PURGE] and len(board.runner.started) == 1


def test_the_dashboard(board):
    board.window.toggle_dashboard()
    dashboard = board.window.dashboard
    assert dashboard.isVisible() and len(dashboard.lines) == 6 and dashboard.levels == [4, 0, 2, 0]
    assert dashboard.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating) and not dashboard.grab().isNull()
    board.window.toggle_dashboard()
    assert board.window.dashboard is None and not dashboard.timer.isActive()


def test_the_dashboard_fills_the_screen_or_is_a_bar(board):
    board.window.toggle_dashboard()
    dashboard = board.window.dashboard
    small, whole = dashboard.geometry(), board.window.screen().geometry()

    def click(number):
        place = dashboard.buttons()[number][0].center()
        QTest.mouseClick(dashboard, Qt.MouseButton.LeftButton, pos=(QPointF(place) * dashboard.scale).toPoint())
        image = dashboard.grab().toImage()                      # each shape draws, and what is behind it stays in sight
        assert 0 < image.pixelColor(image.width() // 2, image.height() - 6).alpha() < 255
    click(1)
    assert dashboard.shape == "full" and dashboard.geometry() == whole
    click(2)
    assert dashboard.shape == "bar" and dashboard.height() < small.height() // 5 and dashboard.geometry().right() == small.right()
    click(1)
    assert dashboard.shape == "full"                            # as it was before the bar
    click(1)
    assert dashboard.shape == "small" and dashboard.geometry() == small
    click(2)
    QTest.mouseClick(dashboard, Qt.MouseButton.LeftButton, pos=(QPointF(dashboard.buttons()[0][0].center()) * dashboard.scale).toPoint())
    assert board.window.dashboard is None


def test_a_message_comes_once(board):
    settings = board.window.settings
    found = [Record(200.0, CRITICAL, "system", "Windows", "x", "The board stopped"), Record(100.0, ERROR, "system", "a", "x", "y")]
    assert notify.news(settings, lambda: found) == found[:1]
    settings.setValue(notify.TOLD, 200.0)
    assert notify.news(settings, lambda: found) == []


def test_only_a_known_action_and_a_real_user_reach_windows(monkeypatch, tmp_path):
    done = []
    monkeypatch.setattr(control, "perform", lambda *given: done.append(given) or control.DONE)
    monkeypatch.setattr(control.applog, "setup", lambda *a, **k: None)
    good = ["on", "--home", str(tmp_path), "--config", str(tmp_path), "--user", "S-1-5-21-1-2-3-1001"]
    assert control.elevated_main(good) == control.DONE and done == [("on", str(tmp_path), str(tmp_path), good[-1])]
    for bad in (["format", *good[1:]], [*good[:-1], "S-1-5-21-1 & calc"], ["on"], [], [*good[:2], "relative", *good[3:]]):
        assert control.elevated_main(bad) == control.BAD
    assert len(done) == 1


def test_a_checkout_never_becomes_a_service(tmp_path):
    assert control.perform("on", str(tmp_path), str(tmp_path), "S-1-5-21-1-2-3-1001") == control.NOT_BUILT


def test_the_recorder_page_has_its_clock(board, monkeypatch):
    window, asked = board.window, []
    window.open_page(RECORDER)
    assert window.time_button.isVisible() and window.recorder_page.until_box.value == "—"
    monkeypatch.setattr(window.recorder_page, "choose", asked.append)
    window.time_button.click()
    assert asked == [window.time_button]
