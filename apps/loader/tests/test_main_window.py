# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on GOG's files: the list, the symbols and what a start, a stop and an added game do."""

from __future__ import annotations

import pytest
import samples
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QFileDialog, QInputDialog

from bc250_core import pc_games
from bc250_core.full import before, popups, status
from bc250_core.sensors import Reading
from game_loader import APP_ID, INFO, LOGO_PATH, ROOT, __version__, games, main_window, run
from game_loader.main_window import MainWindow


class NoSensors:
    def read(self):
        return Reading()

    def close(self):
        pass


@pytest.fixture(autouse=True)
def board(tmp_path, monkeypatch):
    """This PC's games and processes, as the test has them."""
    entries, runs = samples.cyberpunk(tmp_path), []
    monkeypatch.setattr(pc_games, "registered", lambda: entries)
    monkeypatch.setattr(games, "ps4", lambda: [])
    monkeypatch.setattr(games, "ps3", lambda: [])
    monkeypatch.setattr(games, "ps2", lambda: [])
    monkeypatch.setattr(games, "psp", lambda: [])
    monkeypatch.setattr(games, "ps5", lambda: [])
    monkeypatch.setattr(games, "vita", lambda: [])
    monkeypatch.setattr(games, "xbox360", lambda: [])
    monkeypatch.setattr(pc_games, "running", lambda games: {games[0].key: list(runs)} if runs and games else {})
    monkeypatch.setattr(main_window.programs, "programs", lambda: [])
    monkeypatch.setattr(before, "open_programs", lambda: [])
    monkeypatch.setattr(before.flight, "runs", lambda: False)
    monkeypatch.setattr(main_window.pauses.Pauses, "rows", lambda *_: [])
    monkeypatch.setattr(main_window, "app_data", lambda _app: tmp_path / "data")
    monkeypatch.setattr(main_window.popups, "confirm", lambda *_: True)
    monkeypatch.setattr(status, "batteries", lambda: [status.Battery("DualSense", 60, False)])
    monkeypatch.setattr(MainWindow, "open_sensors", lambda _window: NoSensors())
    return runs


@pytest.fixture
def window(qapp):
    window = MainWindow()
    window.timer.stop()
    window.resize(1920, 1080)
    window.show()
    yield window
    window.close()


def add(window, monkeypatch, program, title):
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(program), ""))
    monkeypatch.setattr(QInputDialog, "exec", lambda dialog: dialog.setTextValue(title) or 1)
    window.add_button.click()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_first_game_is_chosen_at_once(window):
    box, = window.boxes
    assert (box.title, box.source, box.state) == ("Cyberpunk 2077", "GOG", "")
    assert box.selected and window.play_button.isEnabled()
    assert not window.stop_button.isEnabled() and not window.remove_button.isEnabled()


def many(count):
    return [pc_games.Game(f"added:{n}", f"Game {n:02}", "Added", ROOT / "VERSION") for n in range(count)]


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (3840, 2160), (1024, 768)])
@pytest.mark.parametrize("count", [3, 30])
def test_eight_squares_fill_a_row(window, monkeypatch, size, count):
    monkeypatch.setattr(games, "find", lambda _entries: many(count))
    window.resize(*size)
    window.refresh()
    QTest.qWait(20)
    side, gap = window.boxes[0].width(), window.grid.spacing()
    left = window.scroll.width() - window.columns * side - (window.columns - 1) * gap
    assert window.boxes[0].height() == side and window.columns >= 8 and side <= 260
    assert 0 <= left < window.columns + window.scroll.verticalScrollBar().sizeHint().width()
    assert window.columns == 8 or size[0] > 1920


def test_the_batteries_of_the_controllers_are_in_the_title_row(window):
    window.looks = 0
    window.tick()
    assert [window.battery_row.itemAt(n).widget().battery.percent for n in range(window.battery_row.count())] == [60]


def test_the_recorder_of_a_session_that_was_cut_off_comes_back(qapp, board, monkeypatch, tmp_path):
    kept, started = tmp_path / "data" / main_window.session.STOPPED, []
    monkeypatch.setattr(before.flight, "start", started.append)
    kept.parent.mkdir(parents=True)
    kept.write_text("recorder.py --run", encoding="utf-8")
    board.append(samples.process(20, "Cyberpunk2077.exe"))
    MainWindow().close()                                # the game still runs: not now
    assert kept.is_file() and not started
    board.clear()
    MainWindow().close()
    MainWindow().close()
    assert started == ["recorder.py --run"] and not kept.exists()


def test_the_line_names_the_chosen_game_and_what_it_does(window, board, monkeypatch):
    assert window.message.text() == "Cyberpunk 2077  |  GOG"
    monkeypatch.setattr(main_window.programs, "text", lambda _found: "Uses memory now: Steam 400 MB.")
    window.look()
    assert window.message.text() == "Cyberpunk 2077  |  GOG  |  Uses memory now: Steam 400 MB."
    monkeypatch.setattr(main_window.programs, "text", lambda _found: "")
    board.append(samples.process(20, "Cyberpunk2077.exe"))
    window.look()
    assert window.message.text() == "Cyberpunk 2077  |  GOG  |  Running"


def test_a_ps4_game_that_cannot_start_says_what_to_install(window, monkeypatch, tmp_path):
    game = pc_games.Game("ps4:x", "A PS4 Game", "PS4", tmp_path / "gone.exe", root=tmp_path / "win-shadps4",
                         file=tmp_path / "eboot.bin", needs="Install Win shadPS4 Manager first")
    monkeypatch.setattr(games, "find", lambda _entries: [game])
    monkeypatch.setattr(run, "start", lambda *_: pytest.fail("started"))
    window.refresh()
    assert not window.play_button.isEnabled() and not window.remove_button.isEnabled()
    window.play("ps4:x")
    assert window.message.text() == "A PS4 Game does not start. Install Win shadPS4 Manager first."
    assert not window.log_button.isEnabled()
    opened = []
    samples.put(tmp_path / "win-shadps4/emulator.log")
    monkeypatch.setattr(main_window, "open_path", lambda path: opened.append(path) or True)
    window.look()
    window.log_button.click()
    assert opened == [tmp_path / "win-shadps4/emulator.log"]


@pytest.mark.parametrize("press", [lambda box: QTest.keyClick(box, Qt.Key.Key_Return),
                                   lambda box: QTest.mouseClick(box, Qt.MouseButton.LeftButton),
                                   lambda box: QTest.mouseDClick(box, Qt.MouseButton.LeftButton) or box.click()])
def test_one_click_or_key_starts_a_game_once(window, monkeypatch, press):
    started = []
    monkeypatch.setattr(run, "start", lambda game, *_: started.append(game))
    press(window.boxes[0])
    assert len(started) == 1


def test_a_click_holds_a_running_game_and_a_right_click_asks_to_stop_it(window, board, monkeypatch):
    sent, ended, asked = [], [], []
    monkeypatch.setattr(pc_games, "pause", lambda found, on: sent.append(([one.pid for one in found], on)))
    monkeypatch.setattr(run, "stop", lambda found: ended.extend(one.pid for one in found))
    QTest.mouseClick(window.boxes[0], Qt.MouseButton.RightButton)               # nothing runs: it only chooses
    board.append(samples.process(20, "Cyberpunk2077.exe"))
    window.look()
    QTest.mouseClick(window.boxes[0], Qt.MouseButton.LeftButton)
    assert sent == [([20], True)] and ended == []
    monkeypatch.setattr(main_window.popups, "confirm", lambda _window, question, *_: asked.append(question))
    QTest.mouseClick(window.boxes[0], Qt.MouseButton.RightButton)
    window.exit_button.click()
    assert asked == ["Stop Cyberpunk 2077?", "Stop Cyberpunk 2077 and close?"] and ended == [] and window.isVisible()


def test_a_start_minimizes_the_window_and_the_games_end_brings_it_back(window, monkeypatch):
    monkeypatch.setattr(run, "start", lambda *_: None)
    window.play(window.games[0].key)
    assert window.isMinimized()
    window.started = (window.started[0], window.started[1] - 100)
    window.look()
    QTest.qWait(50)
    assert window.isVisible() and not window.isMinimized() and window.said == ""


def test_pause_holds_the_game_and_play_lets_it_go_on(window, board, monkeypatch):
    sent = []
    monkeypatch.setattr(pc_games, "pause", lambda found, on: sent.append(([one.pid for one in found], on)))
    assert not window.pause_button.isEnabled()
    board.append(samples.process(20, "Cyberpunk2077.exe"))
    window.look()
    window.pause_button.click()
    assert sent == [([20], True)] and not window.isMinimized()
    board[:] = [samples.process(20, "Cyberpunk2077.exe", held=True)]
    window.look()
    assert window.boxes[0].state == "Paused" and window.pause_button.lit and window.play_button.isEnabled()
    window.play_button.click()
    assert sent[-1] == ([20], False) and window.isMinimized()


def test_exit_ends_the_game_and_close_does_not(window, board, monkeypatch):
    ended = []
    monkeypatch.setattr(run, "stop", lambda found: ended.extend(one.pid for one in found))
    board.append(samples.process(20, "Cyberpunk2077.exe"))
    window.close_button.click()
    assert ended == [] and not window.isVisible()
    window.show()
    window.exit_button.click()
    assert ended == [20] and not window.isVisible()


def test_nothing_is_read_behind_another_window(window, monkeypatch):
    window.timer.start()
    window.set_active(False)
    monkeypatch.setattr(status, "line", lambda _sensors: pytest.fail("read"))
    monkeypatch.setattr(pc_games, "running", lambda *_: pytest.fail("read"))
    window.tick()
    assert not window.timer.isActive()


def test_start_and_stop(window, board, monkeypatch):
    started, ended = [], []
    monkeypatch.setattr(run, "start", lambda game, *_: started.append(game))
    monkeypatch.setattr(run, "stop", lambda found: ended.extend(one.pid for one in found))
    window.play(window.games[0].key)
    assert [game.title for game in started] == ["Cyberpunk 2077"] and not window.play_button.isEnabled()
    board.append(samples.process(20, "Cyberpunk2077.exe"))
    window.look()
    assert window.boxes[0].state == "Running"
    assert window.stop_button.isEnabled() and not window.play_button.isEnabled()
    window.stop_button.click()
    assert ended == [20]


def test_a_game_that_ends_soon_points_to_the_log(window, monkeypatch):
    monkeypatch.setattr(run, "start", lambda *_: None)
    window.play(window.games[0].key)
    window.started = (window.started[0], window.started[1] - 10)
    window.look()
    assert window.message.text() == "Cyberpunk 2077 ended after 10 seconds. Choose Log to see why."
    assert window.play_button.isEnabled()


def test_an_added_game_is_kept_and_can_be_removed(window, tmp_path, monkeypatch):
    program = samples.put(tmp_path / "Old/old.exe")
    add(window, monkeypatch, program, "Old Game")
    assert window.game().title == "Old Game" and window.remove_button.isEnabled()
    other = MainWindow()
    assert [game.title for game in other.games] == ["Cyberpunk 2077", "Old Game"]
    other.close()
    add(window, monkeypatch, program, "Again")
    assert window.message.text() == "This game is in the list already."
    window.remove_button.click()
    assert [game.title for game in window.games] == ["Cyberpunk 2077"] and program.is_file()


def test_without_games_the_window_says_how_to_get_one(qapp, monkeypatch):
    monkeypatch.setattr(pc_games, "registered", lambda: [])
    window = MainWindow()
    assert window.message.text() == main_window.NO_GAMES
    assert not window.play_button.isEnabled()
    window.close()


def test_it_asks_only_while_the_menu_says_so(window, monkeypatch):
    edge = before.Program("msedge.exe", "Microsoft Edge", True, 400, [5])
    asked, started = [], []
    monkeypatch.setattr(before, "found", lambda: [edge])
    monkeypatch.setattr(main_window.popups, "ask", lambda dialog: asked.append(dialog.windowTitle()) or before.CANCEL)
    monkeypatch.setattr(run, "start", lambda game, *_: started.append(game))
    window.start_game()
    assert asked == ["Close these before Cyberpunk 2077?"] and not started
    menu = popups.Menu(window)
    window.fill_menu(menu)
    action, = menu.actions()
    assert action.text() == "Ask before a game starts" and action.isChecked()
    action.trigger()
    window.start_game()
    assert len(asked) == 1 and len(started) == 1 and not window.asks()


def test_what_is_checked_closes_first_and_the_recorder_stops_for_the_game(window, monkeypatch):
    galaxy = before.Program("galaxyclient.exe", "GOG Galaxy", True, 300, [6])
    recorder = before.Program(before.RECORDER, before.flight.NAME, True)
    closed, ended, started, still = [], [], [], [galaxy]
    monkeypatch.setattr(before.programs, "close", closed.extend)
    monkeypatch.setattr(main_window.programs, "still_open", lambda _chosen: list(still))
    monkeypatch.setattr(main_window.programs, "end_launchers", lambda left: ended.extend(left) or still.clear())
    monkeypatch.setattr(before, "LAUNCHER", 0.0)
    monkeypatch.setattr(before, "STEP", 10)
    monkeypatch.setattr(run, "start", lambda _game, *rest: started.append(rest))
    window.prepare(window.game(), [galaxy, recorder])
    assert closed == [galaxy] and not started
    QTest.qWait(100)
    assert ended == [galaxy] and started == [(True, False)]


def test_a_pause_lasts_until_the_session_ends_it(window, monkeypatch):
    """Everything and the updaters stop before the game; a game that did not start puts them back at once."""
    steps = [before.Program("Everything", "Stop Everything (file search)", False, note="Back")]
    stopped, back, started = [], [], []
    monkeypatch.setattr(window.pauses, "rows", lambda *_: steps)
    monkeypatch.setattr(window.pauses, "stop", lambda keys, _wait: stopped.append(keys) or ["Stopped"] * bool(keys))
    monkeypatch.setattr(window.pauses, "back", lambda: back.append(1))
    monkeypatch.setattr(main_window.popups, "ask", lambda dialog: dialog.boxes[0].setChecked(True) or dialog.close_and_play()
                        or before.CLOSE)
    monkeypatch.setattr(run, "start", lambda _game, *rest: started.append(rest))
    window.start_game()                                 # a pause alone is worth the question
    assert stopped == [{"Everything"}] and started == [(False, True)] and not back

    def fails(*_):
        raise OSError(2, "No such file")
    monkeypatch.setattr(run, "start", fails)
    window.prepare(window.game(), steps)
    assert back == [1]
