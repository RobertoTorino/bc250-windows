# SPDX-License-Identifier: GPL-3.0-or-later
"""The minutes around a moment, from day files of the test, and the page that shows them."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from PyQt6.QtWidgets import QDialog, QWidget

from bc250_core.full import popups
from logwatch_manager import minutes, recorder_page, sources, store
from logwatch_manager.records import CRITICAL, CUT_OFF, ERROR, SERVICE, WARNING, Record

NIGHT = datetime(2026, 12, 30, 0, 0, 0)


def line(at: datetime, **values) -> str:
    row = {name: "" for name in minutes.COLUMNS} | {"time": f"{at:%Y-%m-%d %H:%M:%S}"} | values
    return ",".join(str(value) for value in row.values())


def write(folder, day: str, lines) -> None:
    (folder / f"{day}{store.COUNTERS}").write_text("\n".join([sources.Counters.HEADER, *lines]) + "\n", encoding="utf-8")
    (folder / f"{day}.jsonl").touch()                    # the service always writes lines beside them


@pytest.fixture
def days(tmp_path):
    """From 23:50 to 00:20 around midnight, a line a second. The load counts the seconds."""
    for day, start, count in (("2026-12-29", NIGHT - timedelta(minutes=10), 600), ("2026-12-30", NIGHT, 1200)):
        write(tmp_path, day, [line(start + timedelta(seconds=n), cpu_load=n, read_bytes=n * 1e6,
                                   busiest="game" if n % 4 else "") for n in range(count)])
    return tmp_path


@pytest.mark.parametrize("second", [0, 1, 299, 1000, 1199])
def test_a_moment_is_found_in_the_file(days, second):
    at = NIGHT + timedelta(seconds=second)
    assert [row[0] for row in minutes.between(days, at, at)] == [f"{at:%Y-%m-%d %H:%M:%S}"]


def test_minutes_go_over_midnight_and_a_day_without_a_file_is_no_fault(days):
    found = minutes.around(days, NIGHT)
    assert (found.since, found.until) == ("2026-12-29 23:55:00", "2026-12-30 00:05:00")
    assert minutes.around(days, NIGHT + timedelta(days=5)) == minutes.Window()
    assert minutes.latest(days / "gone", NIGHT) == minutes.Window()


def test_the_last_the_lowest_and_the_highest(days):
    found = minutes.latest(days, NIGHT + timedelta(seconds=1199))
    assert found.stats["cpu_load"] == minutes.Stat("1 199", "599", "1 199")
    assert found.stats["read_bytes"].last == "1 199" and found.stats["gpu_mv"] == minutes.Stat()
    assert found.busiest == [("game", 75)]


def test_lines_from_before_the_new_columns_are_read(tmp_path):
    old = [",".join(line(NIGHT + timedelta(seconds=n), cpu_load=5).split(",")[:17]) for n in range(3)]
    write(tmp_path, "2026-12-30", old + [line(NIGHT + timedelta(seconds=3), cpu_load=7, queue=2, busiest="new")])
    found = minutes.around(tmp_path, NIGHT)
    assert found.stats["cpu_load"] == minutes.Stat("7", "5", "7") and found.stats["queue"] == minutes.Stat("2", "2", "2")
    assert found.busiest == [("new", 25)]


def test_a_line_that_was_cut_off_by_the_stop_is_no_fault(tmp_path):
    write(tmp_path, "2026-12-30", [line(NIGHT, cpu_load=5), "2026-12-30 00:00:01,1"])
    assert minutes.around(tmp_path, NIGHT).stats["cpu_load"].last == "1"


def test_before_a_fault_what_came_after_the_new_start_is_left_out(tmp_path):
    lines = [line(NIGHT + timedelta(seconds=n), cpu_load=1) for n in range(1000)]
    lines += [line(NIGHT + timedelta(seconds=n), cpu_load=99) for n in range(1040, 1060)]
    write(tmp_path, "2026-12-30", lines)
    found = minutes.before(tmp_path, NIGHT + timedelta(seconds=1050))
    assert found.until == "2026-12-30 00:16:39" and found.stats["cpu_load"].highest == "1"
    assert found.since == "2026-12-30 00:06:40"


def test_one_stop_is_one_fault():
    at = (NIGHT + timedelta(minutes=46)).timestamp()
    records = [Record(at + 9, CRITICAL, "system", "Windows", "x", "The board stopped"),
               Record(at, WARNING, "system", SERVICE, "x", CUT_OFF), Record(at - 50, ERROR, "system", "a.exe", "x", "Crashed"),
               Record(at - 9000, WARNING, "system", SERVICE, "x", CUT_OFF),
               Record(at - 9 * 86400, CRITICAL, "system", "Windows", "x", "Too old")]
    assert [fault.text for fault in minutes.faults(records, "2026-12-29")] == ["The board stopped", CUT_OFF]


def test_every_value_of_the_page_is_a_column_of_the_file():
    assert {column for _name, values in minutes.GROUPS for column, _what, _unit in values} <= set(minutes.COLUMNS)


# --- The page -------------------------------------------------------------------------------------------------------

@pytest.fixture
def page(qapp, days):
    made = recorder_page.RecorderPage(lambda: days, lambda text: text.replace("game", "<masked>"),
                                      lambda: NIGHT + timedelta(seconds=1199))
    made.refresh()
    yield made
    made.close()


def test_the_page_shows_the_last_minutes_masked(page):
    assert (page.since_box.value, page.until_box.value) == ("30-12 00:09:59", "30-12 00:19:59")
    assert page.busiest_box.value == "<masked> 75%"
    assert [page.tables[0].item(0, x).text() for x in range(4)] == ["Load, %", "1 199", "599", "1 199"]
    assert page.tables[1].item(2, 1).text() == recorder_page.NONE


def test_a_time_is_chosen_from_lists(page, monkeypatch):
    def answer(dialog):
        assert [dialog.day.itemText(n) for n in range(dialog.day.count())] == ["30-12-2026", "29-12-2026"]
        dialog.day.setCurrentIndex(1)
        dialog.hour.setCurrentIndex(23)
        dialog.minute.setCurrentIndex(55)
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(popups, "ask", answer)
    page.ask_time(minutes.counted(page.folder()))
    assert page.kind == recorder_page.AROUND and page.since_box.value == "29-12 23:50:00"
    monkeypatch.setattr(popups, "ask", lambda _dialog: QDialog.DialogCode.Rejected)
    page.ask_time(minutes.counted(page.folder()))
    assert page.when == datetime(2026, 12, 29, 23, 55)


def test_the_menu_has_the_faults(page, monkeypatch):
    at = NIGHT + timedelta(minutes=10)
    monkeypatch.setattr(store, "findings", lambda _folder: [Record(at.timestamp(), CRITICAL, "system", "Windows", "x", "It stopped")])
    monkeypatch.setattr(popups.Menu, "open_under", lambda *_: None)
    menu = page.choose(QWidget())
    assert [action.text() for action in menu.actions()] == ["The last minutes", "Around a time", "30-12 00:10  It stopped"]
    menu.actions()[2].trigger()
    assert page.kind == recorder_page.BEFORE and page.until_box.value == "30-12 00:10:00"


def test_nothing_recorded_yet(qapp, tmp_path, monkeypatch):
    page = recorder_page.RecorderPage(lambda: tmp_path, str)
    page.refresh()
    monkeypatch.setattr(popups.Menu, "open_under", lambda *_: None)
    assert page.until_box.value == page.busiest_box.value == recorder_page.NONE
    assert [action.text() for action in page.choose(QWidget()).actions()] == ["The last minutes"]
