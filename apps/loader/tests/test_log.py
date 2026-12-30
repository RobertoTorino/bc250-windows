# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): each game that is played, paused, stopped, added or removed, how
it ended, and why it did not start."""

from __future__ import annotations

import pytest
import samples
from PyQt6.QtWidgets import QDialog

from bc250_core import applog
from bc250_core.full import popups
from bc250_core.pc_games import Game
from game_loader import APP_ID, INFO, games, main_window, run, session
from test_main_window import add, board, window  # noqa: F401 (fixtures)

GAME = "Cyberpunk 2077"
CONFIRM = popups.confirm                # before the window's tests replace it


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "loader.log"
    monkeypatch.setattr(applog, "_app", "")
    monkeypatch.setattr(applog, "_told", set())
    monkeypatch.setattr(applog, "_shown", ("", 0.0))
    monkeypatch.setattr(applog, "_hook", lambda _log: None)
    applog.setup(APP_ID, path, private=True)
    yield lambda: [line.split(" | ", 1)[1] for line in path.read_text(encoding="utf-8").splitlines()]
    logger = applog.logger(APP_ID)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def line(kind: str, text: str, level: str = "INFO") -> str:
    return f"{level} | {INFO.name} | {kind} | {text}"


def test_a_game_that_is_played_paused_and_stopped(log, window, board, monkeypatch):  # noqa: F811
    monkeypatch.setattr(popups, "confirm", CONFIRM)     # core's own question, and its line
    monkeypatch.setattr(popups, "ask", lambda _dialog: QDialog.DialogCode.Accepted)
    for name in ("start", "stop"):
        monkeypatch.setattr(run, name, lambda *_: None)
    monkeypatch.setattr(main_window.pc_games, "pause", lambda *_: None)
    monkeypatch.setattr(main_window.pc_games, "running", lambda _games: {window.games[0].key: list(board)} if board else {})
    window.set_asks(False)
    window.play(window.games[0].key)
    board.append(samples.process(20, "Cyberpunk2077.exe"))
    window.look()
    window.pause_game()
    board[:] = [samples.process(20, "Cyberpunk2077.exe", held=True)]
    window.look()
    window.pause_game()
    window.stop_game()
    assert log() == [line("RESULT", "Games in the list: GOG 1."), line("CHANGE", "Ask before a game starts: off"),
                     line("ACTION", f"Play: {GAME}"), line("RESULT", f"{GAME} is starting. This can take a minute."),
                     line("ACTION", f"Pause: {GAME}"), line("RESULT", f"{GAME} is paused."),
                     line("ACTION", f"Go on: {GAME}"), line("ACTION", f"Stop {GAME}? Stop"),
                     line("RESULT", f"{GAME} was ended.")]


def test_why_a_game_does_not_start(log, window, monkeypatch, tmp_path):  # noqa: F811
    def fails(*_):
        raise OSError(2, "No such file")
    monkeypatch.setattr(run, "start", fails)
    window.launch(window.game())
    game = Game("ps4:x", "A PS4 Game", "PS4", tmp_path / "gone.exe", root=tmp_path, file=tmp_path / "eboot.bin",
                needs="Install Win shadPS4 Manager first")
    monkeypatch.setattr(games, "find", lambda _entries: [game])
    window.refresh()
    window.play("ps4:x")
    assert [one for one in log() if one.startswith("ERROR")] == [
        line("RESULT", f"{GAME} did not start: No such file.", "ERROR"),
        line("RESULT", "A PS4 Game does not start. Install Win shadPS4 Manager first.", "ERROR")]


def test_a_service_that_did_not_stop_is_a_warning(log, window, monkeypatch):  # noqa: F811
    monkeypatch.setattr(run, "start", lambda *_: None)
    monkeypatch.setattr(window.pauses, "stop", lambda *_: ["Still running: Everything", "Windows Update stopped"])
    window.launch(window.game())
    assert line("RESULT", "Still running: Everything", "WARNING") in log()
    assert line("RESULT", "Windows Update stopped") in log()


def test_a_game_that_is_added_and_removed(log, window, tmp_path, monkeypatch):  # noqa: F811
    program = samples.put(tmp_path / "Old/old.exe")
    add(window, monkeypatch, program, "Old Game")
    window.remove_button.click()
    actions = [one for one in log() if "| ACTION |" in one]
    assert len(actions) == 2 and actions[0].startswith(line("ACTION", "Add: Old Game (")) and "old.exe" in actions[0]
    assert actions[1] == line("ACTION", "Remove from the list: Old Game")


@pytest.mark.parametrize("status, level, how", [(0, "INFO", "exit code 0"), (1, "WARNING", "exit code 1"),
                                                (0xC0000005, "ERROR", "exit code 0xC0000005")])
def test_the_session_says_how_a_game_ended(log, monkeypatch, tmp_path, status, level, how):
    quiet_session(monkeypatch, tmp_path)
    monkeypatch.setattr(session, "_start", lambda _game: None)
    monkeypatch.setattr(session, "watch", lambda *_, **_more: status)
    assert session.main(session.pack(Game("gog:1", GAME, "GOG", tmp_path / "game.exe"), False)) == status
    assert log() == [line("RESULT", f"{GAME} started."), line("RESULT", f"{GAME} ended ({how}) after 0 s.", level)]


class Recorder:
    """Nexus Flight Recorder, as the app sees it."""

    def __init__(self, monkeypatch, stops: bool = True) -> None:
        self.running, self.stops, self.started = True, stops, []
        for name in ("runs", "stop", "start"):
            monkeypatch.setattr(session.flight, name, getattr(self, name))

    def runs(self) -> bool:
        return self.running

    def stop(self) -> str:
        self.running = not self.stops
        return "recorder.py --run"

    def start(self, again: str) -> None:
        self.running = True
        self.started.append(again)


def test_the_recorder_stops_for_the_game_and_starts_again(log, monkeypatch, tmp_path):
    quiet_session(monkeypatch, tmp_path)
    recorder, kept = Recorder(monkeypatch), tmp_path / "data" / session.STOPPED
    monkeypatch.setattr(session, "_start", lambda _game: None)
    monkeypatch.setattr(session, "watch", lambda *_, **_more: 0 if kept.read_text(encoding="utf-8") and not recorder.running else 1)
    assert session.main(session.pack(Game("gog:1", GAME, "GOG", tmp_path / "game.exe"), True)) == 0
    assert recorder.started == ["recorder.py --run"] and not kept.exists()
    assert log()[0] == line("RESULT", "Nexus Flight Recorder is stopped until the game ends.")


def test_a_recorder_that_does_not_stop_is_a_warning(log, monkeypatch, tmp_path):
    quiet_session(monkeypatch, tmp_path)
    recorder = Recorder(monkeypatch, stops=False)
    monkeypatch.setattr(session, "_start", lambda _game: None)
    monkeypatch.setattr(session, "watch", lambda *_, **_more: 0)
    assert session.main(session.pack(Game("gog:1", GAME, "GOG", tmp_path / "game.exe"), True)) == 0
    assert log()[0] == line("RESULT", "Nexus Flight Recorder still runs.", "WARNING") and not recorder.started


def test_the_session_says_why_a_game_did_not_start(log, monkeypatch, tmp_path):
    quiet_session(monkeypatch, tmp_path)

    def fails(_game):
        raise OSError(2, "No such file")
    monkeypatch.setattr(session, "_start", fails)
    assert session.main(session.pack(Game("gog:1", GAME, "GOG", tmp_path / "game.exe"), False)) == 1
    assert log() == [line("RESULT", f"{GAME} did not start: No such file.", "ERROR")]


def test_the_two_buttons_are_in_the_log(log, monkeypatch, tmp_path):
    held = samples.process(20, "game.exe", held=True)
    monkeypatch.setattr(session.pc_games, "pause", lambda *_: None)
    monkeypatch.setattr(session.pc_games, "running", lambda _games: {"game": [held]})
    session.toggle(Game("gog:1", GAME, "GOG", tmp_path / "game.exe"))
    assert log() == [line("ACTION", f"Go on: {GAME} (PS + Options)")]


class NoGameLog:
    def __init__(self, *_args, **_kwargs):
        pass

    def begin(self, *_args):
        pass

    note = end = begin


def quiet_session(monkeypatch, tmp_path) -> None:
    """The session without a controller and without the log of the games."""
    monkeypatch.setattr(session, "_pad", lambda: None)
    monkeypatch.setattr(session, "GameLog", NoGameLog)
    monkeypatch.setattr(session, "app_data", lambda _app: tmp_path / "data")
    monkeypatch.setattr(session.run, "log_file", lambda *_: tmp_path / "emulator.log")
