# SPDX-License-Identifier: GPL-3.0-or-later
"""What runs beside a game: the two buttons that hold it, and the wait for its end."""

from __future__ import annotations

from pathlib import Path

from bc250_core.pc_games import Game
from game_loader import run, session

GAME = Game("gog:1", "A Game", "GOG", Path("C:/Games/A Game/game.exe"), ["-a", "b c"], Path("C:/Games/A Game"),
            Path("C:/Games/A Game"), "12")


class Clock:
    now = 100.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Pad:
    """The events of each look, then none."""

    def __init__(self, *looks):
        self.looks = list(looks)

    def events(self):
        return self.looks.pop(0) if self.looks else []


class Process:
    returncode = 3

    def __init__(self, looks):
        self.looks = looks

    def poll(self):
        self.looks -= 1
        return None if self.looks > 0 else self.returncode


def down(name):
    return ("button", name, True)


def test_the_game_reaches_the_session_whole():
    started = []
    run.start(GAME, True, started.append)
    command, = started
    assert command[-2] == session.FLAG
    game, paused = session.unpack(command[-1])
    assert paused and (game.title, game.program, game.arguments, game.starts_in, game.root, game.build) == (
        GAME.title, GAME.program, GAME.arguments, GAME.folder, GAME.root, GAME.build)


def test_a_game_of_an_emulator_keeps_its_file():
    game = Game("ps4:1", "A PS4 Game", "PS4", Path("C:/m/app/m.exe"), ["--play"], root=Path("C:/m"), file=Path("C:/g/eboot.bin"))
    assert session.unpack(session.pack(game))[0].file == game.file
    assert session.unpack(session.pack(GAME))[0].file is None
    assert run.log_file(game) == Path("C:/m/emulator.log") != run.log_file(GAME) == run.log_file()


def test_both_buttons_for_a_second_count_once():
    clock = Clock()
    chord = session.Chord(clock)
    chord.feed([down("guide"), down("start")])
    assert not chord.held()
    clock.now += 1
    assert chord.held() and not chord.held()
    chord.feed([("button", "start", False), down("start")])
    clock.now += 0.5
    assert not chord.held()
    chord.feed([("removed", "", False)])
    chord.feed([down("start")])
    clock.now += 2
    assert not chord.held()


def test_holding_them_holds_the_game():
    clock, changed = Clock(), []
    pad = Pad([down("guide")], [down("start"), down("a")])
    assert session.watch(GAME, Process(20), pad, clock.sleep, clock, lambda _games: {}, changed.append) == 3
    assert changed == [GAME]


def test_the_notice_about_the_controller_runs_beside_the_game():
    """The session gives the notice its time at every look, with and without a controller reader."""
    clock, told = Clock(), []
    warning = type("Warning", (), {"tick": lambda _self, now: told.append(now)})()
    session.watch(GAME, Process(3), None, clock.sleep, clock, lambda _games: {}, None, warning)
    assert told == [100.0, 100.0 + session.POLL]


def test_the_recording_keys_are_looked_at_beside_the_game():
    """With the process whose window is the game's: the program that was started, then what a launcher left."""
    clock, seen = Clock(), []
    record = type("Record", (), {"tick": lambda _self, pid, now: seen.append(pid)})()
    process = Process(3)
    process.pid = 41
    left = type("Detail", (), {"pid": 77})()
    looks = [{"game": [left]}, {}]
    session.watch(GAME, process, None, clock.sleep, clock, lambda _games: looks.pop(0), None, None, record)
    assert seen[:2] == [41, 41] and seen[-1] == 77 and not looks


def test_a_launcher_that_left_is_not_the_games_end():
    clock, looks = Clock(), [{"game": [1]}, {"game": [1]}, {}]
    began = clock.now
    assert session.watch(GAME, Process(1), None, clock.sleep, clock, lambda _games: looks.pop(0), None) == 3
    assert not looks and clock.now - began >= 2 * session.AGAIN
