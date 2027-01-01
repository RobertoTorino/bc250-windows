# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the runs of both systems side by side, the logs viewed, cut, left out, opened and deleted, the Bazzite
runs added, and a series run."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QFileDialog
from fake_game import FakeMachine
from samples import game, mangohud

from bc250_core.full import before, popups
from bc250_core.keep_dialog import KeepDialog
from bc250_core.picture_dialog import PictureDialog
from game_benchmark import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, main_window, runner
from game_benchmark.charts import verdict
from game_benchmark.log_dialog import LogDialog
from game_benchmark.main_window import MainWindow
from game_benchmark.profiles import SOTTR

TOMB = "Shadow of the Tomb Raider"


def chosen(window) -> str:
    """The title of the box that is lit."""
    return next((box.title for box in window.boxes.values() if box.selected), "")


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
    assert window.windowTitle() == APP_NAME and chosen(window) == TOMB
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [3, 3]
    assert verdict(window.stats, "avg").startswith("Windows -1")
    window.show()
    window.grab()                               # paints both charts


def test_a_window_without_logs(qapp, tmp_path):
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "none", threaded=False, runs=tmp_path / "none-runs")
    window.show()
    window.grab()
    assert window.said == "No runs yet. Choose a game, then press Play." and not window.save_button.isEnabled()
    assert chosen(window) == TOMB and window.play_button.isEnabled()
    assert not any(b.isEnabled() for b in (window.view_button, window.edit_button, window.delete_button, window.log_button))
    window.close()


def test_the_portal_stays_closed_during_a_series(window):
    """The portal is closed before a series, so the way back to it does not start it during one."""
    assert window.portal_stays_closed() == ""
    window.preparing = True
    assert window.portal_stays_closed() == "The portal stays closed during a series."
    window.preparing, window.series = False, object()
    assert window.portal_stays_closed() == "The portal stays closed during a series."
    window.series = None


def test_each_page_has_its_own_symbols(window):
    window.show()
    assert [button.text() for button in window.page_buttons] == ["Benchmark", "Previous", "Runs", "Compare", "Logs", "Driver"]

    def seen():
        return [number for number, buttons in enumerate(window.own_buttons) if any(b.isVisible() for b in buttons)]
    assert window.page == main_window.BENCHMARK and seen() == []
    assert window.print_button.isVisible() and not window.print_button.isEnabled()
    window.page_buttons[3].click()
    assert window.page == main_window.COMPARE and seen() == [3] and window.print_button.isEnabled()
    window.step_page(1)                                 # the controller's RB
    assert window.page == main_window.LOGS and seen() == [4] and window.page_buttons[4].lit
    window.step_page(1)
    assert window.page == main_window.DRIVER and seen() == []      # its Baseline is a button on the page
    window.step_page(1)
    assert window.page == main_window.BENCHMARK


def test_a_key_on_the_chosen_box_starts_on_the_benchmark_page_only(window, monkeypatch):
    started = []
    monkeypatch.setattr(window, "start_series", lambda: started.append(window.game))
    key = "cyberpunk 2077"
    window.show_page(main_window.LOGS)
    QTest.keyClick(window.boxes[key], Qt.Key.Key_Return)
    QTest.keyClick(window.boxes[key], Qt.Key.Key_Return)
    assert window.game == key and not started
    window.show_page(main_window.BENCHMARK)
    QTest.keyClick(window.boxes[key], Qt.Key.Key_Return)
    assert started == [key]


def test_print_shows_the_graphs_without_their_symbols(window, monkeypatch):
    shown = []
    monkeypatch.setattr(PictureDialog, "exec", lambda dialog: shown.append(dialog))
    window.show()
    window.show_page(main_window.COMPARE)
    window.print_button.click()
    assert shown[0].name == f"{TOMB} on Bazzite and Windows" and shown[0].picture.width() > window.charts.width()
    assert window.chart_symbols == (window.runs_info, window.lines_info)        # what a picture leaves out
    assert all(symbol.isVisible() for symbol in window.chart_symbols)


def test_print_of_one_log(window, monkeypatch):
    shown = []
    monkeypatch.setattr(PictureDialog, "exec", lambda dialog: shown.append(dialog))
    dialog = LogDialog(window.entries[0].log, TOMB, 0, 0, window)
    dialog.print_button.click()
    assert shown[0].name in (f"{TOMB} on Windows", f"{TOMB} on Bazzite")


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
    window.view_button.click()
    assert window.part(window.entries[row].path) == (2.0, 8.0)
    assert window.entries[row].path.read_bytes() == before


def test_edit_opens_the_file(window, monkeypatch):
    opened = []
    monkeypatch.setattr(main_window, "open_path", opened.append)
    window.table.selectRow(1)
    window.edit_button.click()
    assert opened == [window.entries[1].path]


def test_delete_asks_what_to_keep(window, monkeypatch):
    window.table.selectAll()
    names = [entry.path for entry in window.entries]
    monkeypatch.setattr(KeepDialog, "exec", lambda _dialog: KeepDialog.DialogCode.Rejected)
    window.delete_button.click()
    assert all(path.exists() for path in names)


def test_add_bazzite_runs(window, tmp_path, monkeypatch):
    game(tmp_path / "usb/runs/SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt", [10.0] * 1000)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a: str(tmp_path / "usb"))
    window.add_button.click()
    assert len(window.stats["Bazzite"]) == 4 and window.said == "1 Bazzite run added."
    window.add_button.click()
    assert window.said == "No new Bazzite runs in that folder."


def test_save_writes_one_page(window, tmp_path, monkeypatch):
    target = tmp_path / "Game.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(target), ""))
    window.save_button.click()
    text = target.read_text(encoding="utf-8")
    assert "Windows -1" in text and "data:image/webp;base64,UklGR" in text and "7.3.6-ogc4.1" in text
    assert str(tmp_path) not in text


def test_run_starts_a_series_of_the_chosen_game(qapp, tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    assert chosen(window) == TOMB and window.play_button.isEnabled()
    seen = []
    monkeypatch.setattr(window, "showMinimized", lambda: seen.append((window.series is not None, window.exit_keys)))
    window.play_button.click()
    assert seen == [(True, False)] and not window.aside and window.exit_keys
    assert window.said == "5 runs count. Compare shows them." and window.series is None
    assert window.boxes[window.game].state == "5 runs count" and window.log_button.isEnabled()
    page = window.run_page
    # the warm-up, 71.5, does not count and has no row (owner, 29-12-2026)
    assert [page.text(n, "Average") for n in range(len(page.rows))] == ["72.5", "73.5", "74.5", "75.5", "76.5"]
    assert [(page.text(n, "Run"), page.text(n, "State")) for n in range(5)] == [(str(n), "Done") for n in range(1, 6)]
    assert (page.text(1, "GPU load"), page.text(1, "Chip power"), page.text(1, "Swap")) == ("97 %", "95 W", "—")
    assert page.text(1, "1% low") != "—"
    assert (page.board["Windows"].text(), page.board["Windows"].toolTip()) == ("26H2", "26H2 build 26300.10253")
    assert page.board["CPU clock limit"].text() == "3200 MHz" and page.board["GPU clock limit"].text() == "1800 MHz"
    assert [len(window.stats[system]) for system in ("Bazzite", "Windows")] == [0, 5]
    assert machine.registry.keys[SOTTR.registry]["VSync"] == (0, 4)
    window.close()


def test_exit_ends_the_game_of_a_series_and_closes(qapp, tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path / "board")
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    window.show()
    monkeypatch.setattr(window, "showMinimized", window.exit)           # Exit while the game starts
    window.play_button.click()
    assert machine.killed and window.closed and window.series is None


def test_a_board_that_restarted_offers_resume_and_discard(qapp, tmp_path):
    machine = FakeMachine(tmp_path / "board")
    runs = tmp_path / "runs"
    runner.save(runs, {"game": TOMB, "board": {}, "boot": "boot-0", "busy": True,
                       "runs": [{"state": "Done", "average": "71.5", "note": "", "counts": False, "file": ""},
                                {"state": "Running", "average": "—", "note": "", "counts": False, "file": ""}]})
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=runs, machine=machine)
    assert window.said.startswith("The board restarted during a series. What Windows logged about it is in ")
    assert "restart-" in window.said and window.said.endswith(".txt. Play goes on with the series.")
    assert window.play_button.toolTip() == "Resume: 5 runs left" and window.boxes[window.game].state == "Stopped: 5 runs left"
    assert window.stop_button.toolTip().startswith("Discard") and window.stop_button.isEnabled()
    assert [window.run_page.text(n, "State") for n in range(5)] == ["Hung"] + ["Waiting"] * 4
    window.pad_button("y")                              # the controller's Y never discards
    assert runner.load(runs) is not None
    window.stop_button.click()
    assert runner.load(runs) is None and window.play_button.toolTip().startswith("Start") and not window.stop_button.isEnabled()
    window.close()


def test_a_changed_board_is_orange_and_says_what_it_was(window):
    window.run_page.show_board({"GPU clock limit": "1800 MHz"}, {"GPU clock limit": "1500 MHz"})
    label = window.run_page.board["GPU clock limit"]
    assert (label.text(), label.property("part")) == ("1500 MHz", "changed")
    assert label.toolTip() == "1500 MHz. At the start of the series: 1800 MHz"


def test_play_asks_first_and_makes_the_board_ready(window, monkeypatch):
    galaxy = before.Program("galaxyclient.exe", "GOG Galaxy", True, 260, [6])
    steam = before.Program("steam.exe", "Steam", True, 300, [7])
    order, answers = [], [before.CANCEL, before.CLOSE]
    monkeypatch.setattr(before, "found", lambda: [steam, galaxy])
    window.machine.open_steps = [before.Program("power-plan", "High performance", True, note="Back after the series"),
                                 before.Program("Spooler", "Stop the print spooler", False, note="Administrator")]

    def answer(dialog):
        order.append([program.name for program in dialog.chosen()])
        return answers.pop(0)
    monkeypatch.setattr(main_window.popups, "ask", answer)
    monkeypatch.setattr(before.programs, "close", lambda chosen: order.append([program.key for program in chosen]))
    monkeypatch.setattr(before.programs, "still_open", lambda _chosen: [])
    monkeypatch.setattr(runner.Series, "start", lambda series, _threaded: order.append(series.keys))
    window.play_button.click()
    asked = ["GOG Galaxy", "High performance"]      # not Steam: it starts this game
    assert order == [asked] and window.series is None
    window.play_button.click()
    assert order == [asked, asked, ["galaxyclient.exe"], {"power-plan"}] and not window.preparing
    window.series = None


def test_a_step_that_was_left_out_is_no_reason_to_ask(window, monkeypatch):
    asked = []
    monkeypatch.setattr(main_window.popups, "ask", lambda dialog: asked.append(dialog) or before.CANCEL)
    window.machine.open_steps = [before.Program("Spooler", "Stop the print spooler", False)]
    window.play_button.click()
    assert not asked and window.said == "5 runs count. Compare shows them."
    window.settings.setValue(before.KEY + "Spooler", "1")       # checked the last time
    window.play_button.click()
    assert len(asked) == 1


def test_the_menu_turns_the_question_off(window, monkeypatch):
    monkeypatch.setattr(before, "found", lambda: [before.Program("galaxyclient.exe", "GOG Galaxy", True, 260, [6])])
    monkeypatch.setattr(main_window.popups, "ask", lambda _dialog: pytest.fail("asked"))
    menu = popups.Menu(window)
    window.fill_menu(menu)
    menu.actions()[0].trigger()
    window.play_button.click()
    assert not window.asks() and window.said == "5 runs count. Compare shows them."


def test_a_wrong_setting_stops_play_until_the_user_wants_it(window, tmp_path, monkeypatch):
    asked, answers = [], [False, True]
    window.machine.not_right = ["Hibernation is on.", "Windows Search is on."]
    monkeypatch.setattr(main_window.popups, "confirm", lambda _window, *words: asked.append(words) or answers.pop(0))
    window.play_button.click()
    assert asked == [("Not ready for a benchmark", "Hibernation is on.\nWindows Search is on.", "Start anyway")]
    assert window.said == "Not started. Hibernation is on. And 1 more." and window.play_button.isEnabled()
    window.play_button.click()
    assert window.said == "5 runs count. Compare shows them."
    steps = (tmp_path / "runs" / runner.STEPS).read_text(encoding="utf-8")
    assert "Started anyway: Hibernation is on." in steps and "At the end: Windows Search is on." in steps


def test_a_row_left_out_once_is_checked_again_the_next_time(window, monkeypatch):
    """After one test without them, the updaters stayed on for the next series, and nothing said so (20-12-2026)."""
    chosen_keys = []
    monkeypatch.setattr(main_window.popups, "ask", lambda dialog: chosen_keys.append([p.key for p in dialog.chosen()]) or before.CANCEL)
    window.machine.open_steps = [before.Program("updaters", "Pause the updaters", True)]
    window.settings.setValue(before.KEY + "updaters", "0")
    window.play_button.click()
    assert chosen_keys == [["updaters"]]


def test_a_step_that_windows_refused_stops_the_series(window, monkeypatch):
    window.set_asks(False)                              # no question, and the steps are done all the same
    window.machine.open_steps = [before.Program("Spooler", "Stop the print spooler", True)]
    window.machine.left_undone = ["Stop the print spooler"]
    window.play_button.click()
    assert window.said.startswith("Stopped: Not done: Stop the print spooler.") and not window.machine.pressed
    window.machine.left_undone = []
    window.play_button.click()
    assert window.said == "5 runs count. Compare shows them." and window.machine.ready[-2:] == [["Spooler"], "restored"]


def test_a_change_of_defender_stops_the_series_before_the_game(window):
    window.set_asks(False)
    window.machine.open_steps = [before.Program("Spooler", "Stop the print spooler", True)]
    window.machine.defender_problem = "Windows Defender checks its files."
    window.play_button.click()
    assert window.said == "Stopped: Windows Defender checks its files." and not window.machine.pressed


def test_play_is_colored_when_windows_asks_right_away(window):
    window.show_page(main_window.BENCHMARK)
    assert not window.play_button.lit                   # the question before the benchmark comes first
    window.set_asks(False)
    assert window.play_button.lit
    window.set_asks(True)
    window.show_page(main_window.DRIVER)
    assert window.play_button.lit
