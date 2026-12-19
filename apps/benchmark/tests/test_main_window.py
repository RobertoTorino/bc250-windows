# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the runs of both systems side by side, the logs viewed, cut, left out, opened and deleted, the Bazzite
runs added, and a series run."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFileDialog
from fake_game import FakeMachine
from samples import game, mangohud

from bc250_core.keep_dialog import KeepDialog
from game_benchmark import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, main_window, runner
from game_benchmark.charts import verdict
from game_benchmark.log_dialog import LogDialog
from game_benchmark.main_window import MainWindow

TOMB = "Shadow of the Tomb Raider"


@pytest.fixture
def window(qapp, tmp_path):
    for n in range(3):
        mangohud(tmp_path / f"bazzite/SOTTR_2026-12-16_16-2{n}-30.csv", [10.0 + n / 10] * 1000)
        game(tmp_path / f"runs/SOTTR_BC-250_frametimes_2026-12-18_09.0{n}.00.txt", [12.0 + n / 10] * 1000)
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=tmp_path / "runs",
                        machine=FakeMachine(tmp_path / "board"))
    yield window
    window.close()


def row_of(window, name: str) -> int:
    return next(n for n, entry in enumerate(window.entries) if entry.path.name == name)


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_both_systems_side_by_side(window):
    assert window.windowTitle() == APP_NAME and window.game_pill.title == TOMB
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [3, 3]
    assert verdict(window.stats, "avg").startswith("Windows -1")
    window.show()
    window.grab()                               # paints both charts


def test_a_window_without_logs(qapp, tmp_path):
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "none", threaded=False, runs=tmp_path / "none-runs")
    window.show()
    window.grab()
    assert window.message_symbol.text_ == "No runs yet. Start a series on the Run tab." and not window.save_pill.isEnabled()
    assert window.game_pill.title == TOMB and window.start_pill.isEnabled()
    assert not any(p.isEnabled() for p in (window.view_pill, window.edit_pill, window.delete_pill))
    window.close()


def test_the_pages_are_tabs_and_their_pills_follow_the_game(window):
    window.show()
    assert [window.tabs.tabText(n) for n in range(window.tabs.count())] == ["Compare", "Logs", "Run"]
    row = [window.centralWidget().layout().itemAt(0).right.itemAt(1).layout().itemAt(n).widget() for n in range(9)]

    def seen():
        return [pill.text() for pill in row if pill.isVisible()]
    assert seen() == [TOMB, "Add", "Save"] and window.add_pill.caption.text() == "Bazzite runs"
    window.tabs.setCurrentIndex(1)
    assert seen() == [TOMB, "View", "Edit", "Delete", "Folder"]
    window.show_page(2)
    assert seen() == [TOMB, "Start", "Stop"] and window.tabs.currentIndex() == 2


def test_an_unchecked_log_does_not_count(window):
    row = row_of(window, "SOTTR_BC-250_frametimes_2026-12-18_09.00.00.txt")
    window.table.item(row, 0).setCheckState(Qt.CheckState.Unchecked)
    assert len(window.stats["Windows"]) == 2 and "at least 3" in window.runs_info.text_
    window.table.item(row, 0).setCheckState(Qt.CheckState.Checked)
    assert len(window.stats["Windows"]) == 3


def test_view_cuts_the_part_that_counts(window, monkeypatch):
    row = row_of(window, "SOTTR_2026-12-16_16-20-30.csv")
    before = window.entries[row].path.read_bytes()

    def choose(dialog):
        dialog.start.setValue(2)
        dialog.end.setValue(8)
        return LogDialog.DialogCode.Accepted
    monkeypatch.setattr(LogDialog, "exec", choose)
    window.table.selectRow(row)
    window.view_pill.click()
    assert window.part(window.entries[row].path) == (2.0, 8.0)
    assert window.entries[row].path.read_bytes() == before


def test_edit_opens_the_file(window, monkeypatch):
    opened = []
    monkeypatch.setattr(main_window, "open_path", opened.append)
    window.table.selectRow(1)
    window.edit_pill.click()
    assert opened == [window.entries[1].path]


def test_delete_asks_what_to_keep(window, monkeypatch):
    window.table.selectAll()
    names = [entry.path for entry in window.entries]
    monkeypatch.setattr(KeepDialog, "exec", lambda _dialog: KeepDialog.DialogCode.Rejected)
    window.delete_pill.click()
    assert all(path.exists() for path in names)


def test_add_bazzite_runs(window, tmp_path, monkeypatch):
    game(tmp_path / "usb/runs/SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt", [10.0] * 1000)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a: str(tmp_path / "usb"))
    window.add_pill.click()
    assert len(window.stats["Bazzite"]) == 4 and window.message_symbol.text_ == "1 Bazzite run added."
    window.add_pill.click()
    assert window.message_symbol.text_ == "No new Bazzite runs in that folder."


def test_save_writes_one_page(window, tmp_path, monkeypatch):
    target = tmp_path / "Game.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(target), ""))
    window.save_pill.click()
    text = target.read_text(encoding="utf-8")
    assert "Windows -1" in text and "data:image/webp;base64,UklGR" in text and "7.3.6-ogc4.1" in text
    assert str(tmp_path) not in text


def test_run_starts_a_series_of_the_chosen_game(qapp, tmp_path):
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    assert window.game_pill.title == TOMB and window.start_pill.isEnabled()
    window.show_page(2)
    window.start_pill.click()
    assert window.message_symbol.text_ == "4 runs count. Compare shows them." and window.series is None
    assert [window.run_page.runs.item(n, 2).text() for n in range(5)] == ["71.5", "72.5", "73.5", "74.5", "75.5"]
    board = {window.run_page.board.item(n, 0).text(): window.run_page.board.item(n, 1).text()
             for n in range(window.run_page.board.rowCount())}
    assert board["Windows"] == "26H2 build 26300.10253" and board["GPU driver"] == "40.7.216.117"
    assert "Flight Recorder" not in board and "Kernel" not in board
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [0, 4]
    assert machine.registry.keys[machine_key()]["VSync"] == (0, 4)
    window.close()


def machine_key() -> str:
    from game_benchmark.profiles import SOTTR
    return SOTTR.registry


def test_a_board_that_restarted_offers_resume_and_discard(qapp, tmp_path):
    machine = FakeMachine(tmp_path / "board")
    runs = tmp_path / "runs"
    runner.save(runs, {"game": TOMB, "board": {}, "boot": "boot-0", "busy": True,
                       "runs": [{"state": "Done", "average": "71.5", "note": "", "counts": False, "file": ""},
                                {"state": "Running", "average": "—", "note": "", "counts": False, "file": ""}]})
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=runs, machine=machine)
    assert window.message_symbol.text_ == "The board restarted during a series. Resume goes on with it."
    assert (window.start_pill.text(), window.start_pill.caption.text()) == ("Resume", "4 runs left")
    assert window.stop_pill.text() == "Discard" and window.stop_pill.isEnabled()
    assert window.run_page.runs.item(1, 1).text() == "Hung" and window.run_page.runs.rowCount() == 2
    window.stop_pill.click()
    assert runner.load(runs) is None and window.start_pill.text() == "Start" and not window.stop_pill.isEnabled()
    window.close()
