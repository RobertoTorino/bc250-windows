# SPDX-License-Identifier: GPL-3.0-or-later
"""The kept series: written while one runs, added from the Bazzite board, put together from files without a history, and
shown on Previous and Runs."""

from __future__ import annotations

import json
import os

import pytest
from fake_game import BOARD, FakeMachine
from PyQt6.QtCore import Qt
from samples import game, mangohud

from game_benchmark import board, frames, history, logs, main_window, measures, runner
from game_benchmark.main_window import MainWindow
from game_benchmark.profiles import SOTTR

BAZZITE = {"Cores": "8 cores, 16 threads", "CUs": "38 (0x1f,0x1f,0x1f,0x1b)", "GPU clock limit": "1800 MHz",
           "CPU clock limit": "3200 MHz", "Kernel": "7.3.9-ogc1.1.fc45.x86_64", "Mesa": "Mesa 26.3.2"}


def state(key: str = "one", **changed) -> dict:
    run = {"state": "Done", "average": "60.0", "note": "", "counts": True, "file": "SOTTR_PC_frametimes_1.txt",
           "gpu": {"GPU clock": "1800 MHz", "1% low": "45.0"}}
    return {"id": key, "game": SOTTR.title, "started": 1000.0, "board": dict(BOARD), "runs": [run], **changed}


def series(machine, tmp_path):
    return runner.Series(SOTTR, machine, tmp_path / "runs")


def recorded(folder, name: str, at: float, ms: float = 12.0):
    path = game(folder / name, [ms] * 1000)
    os.utime(path, (at, at))
    return path


@pytest.fixture
def window(qapp, tmp_path):
    made = []

    def make():
        made.append(MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=tmp_path / "runs",
                               machine=FakeMachine(tmp_path / f"board{len(made)}")))
        return made[-1]
    yield make
    for one in made:
        one.close()


def test_a_series_is_kept_with_its_board_and_every_run(tmp_path, qapp):
    found = series(FakeMachine(tmp_path / "board"), tmp_path)
    found.start(threaded=False)
    kept, = history.load(tmp_path / "runs")
    assert (kept.game, kept.system, kept.outcome) == (SOTTR.title, "Windows", "All runs done") and kept.board == BOARD
    assert [run["counts"] for run in kept.runs] == [False] + [True] * history.COUNTED
    assert [run["file"] for run in kept.runs[1:]] == [path.name for path in found.copied]
    assert kept.runs[0]["average"] == "71.5" and kept.runs[1]["gpu"]["GPU clock"] == "1800 MHz"
    assert (history.kernel(kept.board), history.driver(kept.board)) == ("26H2 build 26300.10253", "40.7.216.117")
    assert runner.load(tmp_path / "runs") is None               # nothing to resume


def test_a_resumed_series_stays_one(tmp_path, qapp):
    machine = FakeMachine(tmp_path / "board")
    machine.frozen_run = 3
    series(machine, tmp_path).start(threaded=False)
    kept, = history.load(tmp_path / "runs")
    assert kept.outcome.startswith("Run 2 hung") and [run["state"] for run in kept.runs] == ["Done", "Done", "Hung"]
    machine.frozen_run = None
    runner.Series(SOTTR, machine, tmp_path / "runs", runner.load(tmp_path / "runs")).start(threaded=False)
    again, = history.load(tmp_path / "runs")
    assert again.id == kept.id and again.outcome == "All runs done" and sum(run["counts"] for run in again.runs) == history.COUNTED


def test_a_history_that_cannot_be_saved_stops_no_series(tmp_path, qapp):
    (tmp_path / "runs" / history.NAME).mkdir(parents=True)
    found, said = series(FakeMachine(tmp_path / "board"), tmp_path), []
    found.done.connect(lambda *args: said.append(args))
    found.start(threaded=False)
    assert said[0][0] is True and said[0][1].startswith("5 runs count.") and "could not be saved" in said[0][1]


def test_only_bazzite_series_are_added_and_only_once(tmp_path):
    source, runs = tmp_path / "usb/deep", tmp_path / "runs"
    history.store(source, state("bazzite", board=BAZZITE), frames.BAZZITE)
    history.store(source, state("windows"))
    history.store(runs, state("own"))
    assert logs.add_history(tmp_path / "usb", runs) == 1 and logs.add_history(tmp_path / "usb", runs) == 0
    assert sorted((found.id, found.system) for found in history.load(runs)) == [("bazzite", "Bazzite"), ("own", "Windows")]
    (source / history.NAME).write_text("not a database", encoding="utf-8")
    assert logs.add_history(tmp_path / "usb", runs) == 0


def test_runs_without_a_history_are_put_together():
    def run(name: str, at: float, system: str = "Bazzite") -> history.Run:
        return history.Run(name, "Game", system, at, "60.0", {})
    found = history.put_together([run("g", 5000), *(run(name, 120.0 * n) for n, name in enumerate("abcdef")),
                                  run("w", 130, "Windows")])
    assert [[one["file"] for one in kept.runs[1:]] for kept in found] == [["a", "b", "c", "d", "e"], ["f"], ["g"], ["w"]]
    assert found[0].runs[0]["note"].startswith("Warm-up") and not found[0].runs[0]["counts"] and not found[0].board


def test_the_readings_come_with_a_bazzite_run(tmp_path):
    source, bazzite = tmp_path / "usb", tmp_path / "bazzite"
    path = recorded(source, "SOTTR_bc250-1_frametimes_2026-12-20_18.00.00.txt", 10_000)
    row = (1.0,) * (len(measures.COLUMNS) - 1)
    measures.write(measures.beside(path), [(9_000.0, 100.0, *row), (9_995.0, 50.0, *row), (9_996.0, 52.0, *row)])
    assert logs.add_bazzite(source, bazzite) == 1 and logs.add_bazzite(source, bazzite) == 0
    entry, = logs.read(logs.files(bazzite), None, bazzite)                  # the readings are no log of their own
    assert entry.values["GPU load"] == "51 %"                               # without the loading before the run


def test_previous_shows_the_chosen_series(window, tmp_path):
    runs = tmp_path / "runs"
    first = recorded(runs, "SOTTR_PC_frametimes_1.txt", 100_000)
    recorded(runs, "SOTTR_PC_frametimes_2.txt", 900_000)
    bazzite = recorded(tmp_path / "bazzite", "SOTTR_PC_frametimes_3.txt", 500_000)
    history.store(runs, state(started=100_000.0))
    other = state("two", board=BAZZITE, started=500_000.0)
    other["runs"][0]["file"] = bazzite.name
    history.store(runs, other, frames.BAZZITE)
    page = window().previous_page
    assert page.table.texts("System") == ["Windows", "Bazzite", "Windows"]              # the newest first
    assert page.table.texts("Kernel or build") == ["—", "7.3.9-ogc1.1", "26300.10253"]
    assert page.table.texts("Driver") == ["—", "Mesa 26.3.2", "40.7.216.117"]
    assert page.table.texts("Average") == ["83.3"] * 3                                  # of the logs, as Compare
    assert page.table.texts("Runs that count") == ["1 of 5"] * 3 and page.cards.text(0, "Average") == "83.3"
    page.table.selectRow(1)
    assert page.cards.board["Windows"].text() == "7.3.9-ogc1.1" and page.cards.board_names["GPU driver"].text() == "Mesa"
    page.table.selectRow(2)
    assert page.cards.text(0, "GPU clock") == "1800 MHz" and page.cards.board_names["GPU driver"].text() == "GPU driver"
    assert page.cards.board["Windows"].text() == "26H2"
    first.unlink()
    again = window().previous_page                              # a deleted log counts no more, its series stays
    assert again.table.texts("Runs that count") == ["1 of 5", "1 of 5", "0 of 5"]


def test_a_click_on_a_column_sorts_the_runs(window, tmp_path):
    runs = tmp_path / "runs"
    for number, ms in enumerate((12.0, 9.0, 14.0), 1):
        recorded(runs, f"SOTTR_PC_frametimes_{number}.txt", 100_000.0 * number, ms)
    history.store(runs, state())
    shown = window()
    table = shown.runs_page.table
    assert table.texts("Average") == ["71.4", "111.1", "83.3"] and table.texts("Run") == ["1", "1", "1"]
    table.sortItems(table.columns.index("Average"), Qt.SortOrder.AscendingOrder)
    assert table.texts("Average") == ["71.4", "83.3", "111.1"]                      # numbers, not texts
    for way in (Qt.SortOrder.AscendingOrder, Qt.SortOrder.DescendingOrder):
        table.sortItems(table.columns.index("Driver"), way)
        assert table.texts("Driver") == ["40.7.216.117", "—", "—"]                   # a dash is always last
    shown.show_page(main_window.LOGS)
    shown.table.item(0, 0).setCheckState(Qt.CheckState.Unchecked)
    assert table.rowCount() == 2 and shown.previous_page.table.texts("Runs that count").count("0 of 5") == 1


def test_a_mangohud_log_brings_its_own_kernel(window, tmp_path):
    mangohud(tmp_path / "bazzite/Game_2026-12-16_16-21-30.csv", [10.0] * 1000)
    shown = window()
    shown.choose_game("game")
    assert shown.runs_page.table.texts("Kernel or build") == ["7.3.6-ogc4.1"]
    assert shown.runs_page.table.texts("Run") == [board.NONE] and shown.previous_page.table.rowCount() == 0


def test_a_run_of_the_warm_up_count_is_the_same_everywhere():
    assert runner.COUNTED == history.COUNTED == 5


def test_a_warm_up_has_no_place_and_a_failed_run_gives_its_own_away():
    def one(state: str, note: str = "", counts: bool = False) -> dict:
        return {"state": state, "note": note, "counts": counts}
    warm, done = one("Done", "Warm-up, does not count"), one("Done", counts=True)
    assert history.places([warm, done, one("Hung", "Stood still"), warm, done, done]) == [None, 0, 1, None, 1, 2]
    assert history.places([warm, done, warm, done]) == [None, 0, None, 1]          # stopped after a run, and resumed
    assert history.places([one("Hung", "Stood still"), one("Running")]) == [None, None]
    assert history.places([done]) == [0] and history.places([]) == []


def test_an_older_series_with_four_runs_is_whole():
    """Four runs counted before 29-12-2026."""
    runs = [{"counts": False}] + [{"counts": True}] * 4
    assert history.Series("a", "Game", "Windows", 1.0, history.ALL_DONE, runs=runs).whole() == 4
    assert history.Series("files:a", "Game", "Bazzite", 1.0, runs=runs).whole() == 4
    assert history.Series("a", "Game", "Windows", 1.0, "Stopped after a run", runs=runs).whole() == 5


def test_a_board_that_is_no_table_is_no_error(tmp_path):
    history.store(tmp_path, state(board=["x"]))
    assert history.load(tmp_path)[0].board == {} and json.dumps(history.load(tmp_path)[0].runs)
