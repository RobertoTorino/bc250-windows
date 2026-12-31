# SPDX-License-Identifier: GPL-3.0-or-later
"""What the helper tells about the windows and the devices, and what the service takes from its file."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from logwatch_manager import ROOT, sources, windows
from logwatch_manager.records import ERROR, GAVE, INFO, SAYS, TITLE, WARNING, without_free_text
from logwatch_manager.windows import Story, Window

NOW = 1_800_000_000.0
GAME, FOLDER = Window(1, 10, "3DMark.exe", "3DMark Steel Nomad"), Window(2, 20, "explorer.exe", "Private folder")


@pytest.fixture
def told():
    made = SimpleNamespace(lines=[], now=0.0)
    made.story = Story(lambda *line: made.lines.append(line), lambda: made.now)
    made.texts = lambda: [line[2] for line in made.lines]
    return made


def test_who_takes_the_front(told):
    for window in (GAME, GAME, FOLDER):
        told.story.front(window)
    told.story.minimized(GAME, False)
    assert told.texts() == ["3DMark.exe came to the front | Title: 3DMark Steel Nomad",
                            "explorer.exe came to the front | Title: Private folder",
                            "3DMark.exe was minimized | Title: 3DMark Steel Nomad"]


def test_a_message_and_its_words(told):
    told.story.front(Window(3, 30, "game.exe", "Error", True, "It cannot start."))
    assert told.texts() == ["game.exe opened a message" + TITLE + "Error" + SAYS + "It cannot start."]
    assert without_free_text(told.texts()[0]) == "game.exe opened a message | <left out>"
    assert without_free_text("game.exe ended with code 0.") == "game.exe ended with code 0."


def test_a_program_that_does_not_answer_is_told_once_with_how_long(told):
    told.story.front(GAME)
    for hangs in (True, False, True, True, True):
        told.now += windows.LOOK
        told.story.look(hangs)
    told.now += windows.LOOK
    told.story.look(False)
    assert [line[3] for line in told.lines].count("Stopped responding") == 1
    assert "did not answer for about 20 seconds" in told.texts()[-1]


@pytest.mark.parametrize(("code", "level", "finding"), [
    (0, INFO, ""), (1, INFO, ""), (0xC0000005, ERROR, "Ended with error 0xC0000005"), (0xC000013A, INFO, ""),
    (0xFFFFFFFF, INFO, ""), (0xE0434352, ERROR, "Ended with error 0xE0434352")])
def test_the_end_of_a_program(told, code, level, finding):
    told.story.ended("game.exe", code)
    assert (told.lines[0][0], told.lines[0][3]) == (level, finding)


def test_a_device_tells_itself_once(told):
    pad = "HID#VID_054C&PID_0CE6#7&1&0&0000#{class}"
    for _ in range(3):
        told.story.device(pad, False, lambda _path: "Controller")
    told.story.device("STORAGE#x", False, lambda _path: "A drive")
    told.now = 10
    told.story.device(pad, True, lambda _path: "Controller")
    assert [(line[0], line[3]) for line in told.lines] == [(WARNING, "Controller is gone"), (INFO, "")]


def test_the_screen_and_the_sound(told):
    for found in (["3840x2160 at 60 Hz"], ["3840x2160 at 60 Hz"], ["1920x1080 at 60 Hz"], []):
        told.story.show_screens(found)
    for state in (1, 1, 8):
        told.story.show_sound({"a": ("TV", state)})
    assert told.texts() == ["The screen is 3840x2160 at 60 Hz.", "The screen changed from 3840x2160 at 60 Hz to 1920x1080 at 60 Hz.",
                            "The screen changed from 1920x1080 at 60 Hz to none.",
                            "The sound output TV was on and is now unplugged.", "There is no sound output left."]


def edid(blocks: int = 1, clock: int = 14850, wide: int = 1920, high: int = 1080, blank: tuple[int, int] = (280, 45)) -> bytes:
    data = bytearray(128 * blocks)
    data[54:62] = [*clock.to_bytes(2, "little"), wide & 255, blank[0] & 255, wide >> 8 << 4 | blank[0] >> 8,
                   high & 255, blank[1] & 255, high >> 8 << 4 | blank[1] >> 8]
    data[127] = -sum(data[:127]) % 256
    return bytes(data)


def test_what_a_description_says():
    assert windows.edid_text(edid()) == "128 bytes, prefers 1920x1080 at 60 Hz"
    assert windows.edid_text(edid(2, 29700, 3840, 2160, (560, 90))) == "256 bytes, prefers 3840x2160 at 30 Hz"
    assert windows.edid_text(edid()[:-1] + b"\1").endswith(", damaged") and windows.edid_text(b"\0" * 5) == "5 bytes, damaged"


def test_another_description_of_the_same_screen(told):
    first, other = edid(), edid(2)
    told.story.show_descriptions({})
    assert told.story.unread                                    # no screen yet: it is asked again
    for found in (first, first):                                # the start, and a new resolution
        told.story.show_descriptions({"TV": found})
    for found in (first, other):
        told.now += 10
        told.story.device("DISPLAY#TV#1#{class}", True, lambda _path: "TV")
        assert told.story.unread
        told.story.show_descriptions({"TV": found})
        assert not told.story.unread
    told_screen = [line for line in told.lines if line[1] == "Screen"]
    assert [(line[0], line[3]) for line in told_screen] == [(INFO, ""), (INFO, ""), (WARNING, "The screen has another description")]
    assert "the same description as before" in told_screen[1][2]
    assert told_screen[2][2].endswith("It was: 128 bytes, prefers 1920x1080 at 60 Hz" + GAVE + other.hex().upper())
    assert "In full" not in without_free_text(told_screen[2][2])


def test_the_description_is_remembered(tmp_path, told):
    path = tmp_path / windows.SCREENS
    assert windows.remembered(path) == {}
    windows.remember(path, {"TV": edid()})
    assert windows.remembered(path) == {"TV": edid()} and os.listdir(tmp_path) == [windows.SCREENS]
    story = Story(lambda *line: told.lines.append(line), described=windows.remembered(path))
    story.show_descriptions({"TV": edid(2)})                    # after a restart
    assert told.lines[0][3] == "The screen has another description"
    path.write_text("[1]", encoding="utf-8")
    assert windows.remembered(path) == {}


def test_two_windows_that_fight_for_the_front(told):
    for turn in range(200):
        told.story.front((GAME, FOLDER)[turn % 2])
    assert len(told.lines) == windows.MOST
    told.now = 60
    told.story.front(Window(9, 9, "other.exe"))
    assert told.texts()[-2:] == ["140 changes of windows came too fast and are not here.", "other.exe came to the front"]


class Helper:
    def __init__(self):
        self.kept, self.stopped = 0, 0

    def keep(self, _now):
        self.kept += 1

    def stop(self):
        self.stopped += 1


def test_the_service_reads_the_file(tmp_path):
    helper, path = Helper(), windows.file(tmp_path)
    source = sources.WindowLines(tmp_path, {}, helper)
    assert source.poll(NOW) == [] and helper.kept == 1
    path.parent.mkdir(parents=True)
    log = windows.Log(path)
    log.write(WARNING, "game.exe", "game.exe does not answer.", "Stopped responding")
    with path.open("a", encoding="utf-8") as out:
        out.write('no json\n{"time": 1}\n' + json.dumps({"time": NOW, "level": 99, "name": "", "text": "", "finding": ""}) + "\n")
    [record] = source.poll(time.time())
    assert (record.level, record.source, record.name, record.finding) == (WARNING, "system", "game.exe", "Stopped responding")
    assert source.poll(time.time()) == []
    source.close()
    assert helper.stopped == 1


def test_the_file_turns_over(tmp_path, monkeypatch):
    monkeypatch.setattr(windows, "LARGEST", 100)
    log = windows.Log(tmp_path / "windows.log")
    for _ in range(4):
        log.write(INFO, "a.exe", "x" * 60, "")
    assert sorted(os.listdir(tmp_path)) == ["windows.log", "windows.log.1"]


def test_the_helper_starts_without_qt():
    code = "import sys, logwatch_manager.windows; sys.exit(any(name.startswith('PyQt6') for name in sys.modules))"
    assert subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)}).returncode == 0


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' own calls")
def test_the_board_answers():
    found = []
    board = windows.Board(Story(lambda *line: found.append(line)), lambda: False)       # the service is gone: it ends after a look
    board.run()
    assert isinstance(board.screens(), list) and isinstance(windows.sound_outputs(), dict)
    assert all(isinstance(data, bytes) for data in board.descriptions().values())
