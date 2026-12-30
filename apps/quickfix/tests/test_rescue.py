# SPDX-License-Identifier: GPL-3.0-or-later
"""Rescue's controller service: how long both buttons are held, which programs it ends, and the order of a restart.
No test ends a program, restarts the board or reads a controller."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from quickfix import rescue


class Pad:
    def __init__(self, found, acts):
        self.found, self.acts, self.down, self.left = found, acts, False, False

    def held(self):
        if self.left:
            raise OSError(1167, "The device is not connected")
        return self.down

    def rumble(self, times):
        self.acts.append(f"rumble {times}")

    def close(self):
        self.acts.append("closed")


class Board:
    """A service with a clock of its own and one controller."""

    def __init__(self, tmp_path, works=True):
        self.now, self.acts, self.said, self.finds = 0.0, [], [], 0
        self.listed = ["one"]
        self.found = [SimpleNamespace(node="edge", name="DualSense Edge", connection="USB cable", bus="usb")]
        self.service = rescue.Service(
            tmp_path, self.said.append, paths=lambda: list(self.listed), find=self.find,
            open_pad=lambda found: Pad(found, self.acts), clock=lambda: self.now,
            end=lambda log: self.acts.append("end") or 1,
            keep=lambda where: self.acts.append("keep") or where / "rescue-1.txt",
            again=lambda: self.acts.append("restart") or works)

    def find(self):
        self.finds += 1
        return self.found

    @property
    def pad(self):
        return self.service.pads["edge"]

    def run(self, seconds):
        for _ in range(round(seconds / rescue.LOOK)):
            self.service.step()
            self.now += rescue.LOOK


def test_five_seconds_end_the_game_and_fifteen_restart_the_board(tmp_path):
    board = Board(tmp_path)
    board.run(1)
    board.pad.down = True
    board.run(4.75)
    assert board.acts == []
    board.run(1)
    assert board.acts == ["rumble 1", "end"]
    board.run(8.5)
    assert board.acts == ["rumble 1", "end"]                    # once, however long it is held
    board.run(2)
    assert board.acts == ["rumble 1", "end", "rumble 2", "keep", "restart"]
    assert [line for line in board.said if "rumble" in line] == ["Held for 5.0 s: one rumble.",
                                                                 "Held for 15.0 s: two rumbles."]
    board.run(20)
    assert board.acts.count("restart") == 1


def test_a_slipping_thumb_does_not_start_the_count_over_and_letting_go_does(tmp_path):
    board = Board(tmp_path)
    board.run(1)
    board.pad.down = True
    board.run(3)
    board.pad.down = False
    board.run(0.5)
    board.pad.down = True
    board.run(2)
    assert board.acts == ["rumble 1", "end"]
    board.pad.down = False
    board.run(2)
    board.pad.down = True
    board.run(4.5)
    assert board.acts == ["rumble 1", "end"]
    board.run(1)
    assert board.acts == ["rumble 1", "end"] * 2


def test_windows_is_asked_for_the_devices_only_when_its_list_changed(tmp_path):
    board = Board(tmp_path)
    board.run(30)
    assert board.finds == 1
    board.listed, board.found = ["one", "two"], []
    board.run(4)
    assert board.finds == 2 and board.acts == ["closed"] and not board.service.pads


def test_a_controller_that_leaves_while_held_counts_as_let_go(tmp_path):
    board = Board(tmp_path)
    board.run(1)
    board.pad.down = True
    board.run(3)
    board.pad.left = True
    board.found = []
    board.run(20)
    assert board.acts == ["closed"] and not board.service.watch.since


def test_a_controller_that_cannot_be_read_is_tried_again(tmp_path):
    board = Board(tmp_path)

    def refuse(found):
        raise OSError(5, "Access is denied")
    board.service.open_pad = refuse
    board.run(7)
    assert board.finds == 3 and not board.service.pads and "could not be read" in board.said[0]


def test_the_pad_reads_the_newest_report_and_stops_its_motors():
    class Device:
        def __init__(self):
            self.report, self.written, self.closed = b"", [], False

        def get_feature(self, report_id):
            raise OSError("no answer")

        def latest(self, _timeout):
            return self.report

        def write(self, data):
            self.written.append(data)

        def close(self):
            self.closed = True
    device = Device()
    pad = rescue.Pad(SimpleNamespace(info="info", bus="usb", edge=True), open_device=lambda info: device)
    assert pad.held() is False                                  # no report: as good as let go
    device.report = bytes([0x01, 128, 128, 128, 128, 0, 0, 0, 0x08, 0x10, 0x01]).ljust(64, b"\0")
    assert pad.held() is True
    device.report = bytes([0x01, 128, 128, 128, 128, 0, 0, 0, 0x08, 0x10, 0x00]).ljust(64, b"\0")
    assert pad.held() is False                                  # Create alone
    pad.rumble(2, sleep=lambda seconds: None)
    assert [report[4] for report in device.written] == [rescue.RUMBLE, 0, rescue.RUMBLE, 0]


def _path(*parts):
    return str(Path(*parts))


def test_every_program_in_a_games_folder_is_the_game(tmp_path):
    programs = {10: _path(tmp_path, "Games", "One", "bin", "one.exe"), 11: _path(tmp_path, "Games", "One", "crash.exe"),
                12: _path(tmp_path, "Games", "One and Two", "two.exe"), 13: ""}
    found = rescue.game_processes([tmp_path / "Games" / "One"], lambda: [(pid, 1, "") for pid in programs],
                                  lambda pid: programs.get(pid, ""), fills=lambda: 12)
    assert found == [10, 11]


def test_without_one_the_program_that_fills_the_screen(tmp_path, monkeypatch):
    monkeypatch.setenv("SystemRoot", str(tmp_path / "Windows"))
    monkeypatch.setattr(rescue.platform, "app_data", lambda app_id: tmp_path / "suite" / app_id)
    path = ""

    def ask():
        return rescue.game_processes([], lambda: [(20, 1, "")], lambda pid: path, fills=lambda: 20)
    for path in (_path(tmp_path, "Emulators", "xenia.exe"), _path(tmp_path, "suite", "win-xenia", "builds", "xenia.exe")):
        assert ask() == [20]
    for path in ("", _path(tmp_path, "Windows", "explorer.exe"), _path(tmp_path, "Brave", "brave.exe"),
                 _path(tmp_path, "Python", "python.exe"), _path(tmp_path, "Steam", "steam.exe"), _path(tmp_path, "suite", "win-check", "app", "Win-Board-Test.exe")):
        assert ask() == []
    assert rescue.game_processes([], lambda: [], lambda pid: "x", fills=lambda: 0) == []


def test_the_folders_of_epic_and_steam(tmp_path, monkeypatch):
    monkeypatch.setattr(rescue.pc_games, "gog", lambda: [SimpleNamespace(root=tmp_path / "GOG"), SimpleNamespace(root=None)])
    epic, steam = tmp_path / "epic", tmp_path / "steam"
    epic.mkdir()
    (epic / "a.item").write_text(json.dumps({"InstallLocation": str(tmp_path / "Epic Game")}), encoding="utf-8")
    (epic / "b.item").write_text("not json", encoding="utf-8")
    (steam / "steamapps").mkdir(parents=True)
    (steam / "steamapps" / "libraryfolders.vdf").write_text('"0" { "path"  "D:\\\\SteamLibrary" }', encoding="utf-8")
    found = rescue.game_folders(epic, steam)
    assert found[:2] == [tmp_path / "GOG", tmp_path / "Epic Game"]
    assert set(found[2:]) == {steam / "steamapps" / "common", Path("D:\\SteamLibrary") / "steamapps" / "common"}


def test_ending_says_what_it_ended():
    said = []
    assert rescue.end_game(said.append, lambda: [1, 2], lambda pids: pids, lambda pid: _path("C:", "Game", "game.exe")) == 2
    assert rescue.end_game(said.append, lambda: [], lambda pids: pytest.fail("nothing to end")) == 0
    assert said == ["Ended 2 of the game's processes: game.exe.", "No game that could be ended was running."]


def test_the_events_are_kept_without_names(tmp_path, monkeypatch):
    monkeypatch.setenv("COMPUTERNAME", "MYBOARD")
    asked = []

    def run(command, **_options):
        asked.append(command)
        return SimpleNamespace(stdout="Event[0]\n  Computer: MYBOARD\n")
    text = rescue.keep_events(tmp_path / "new", run).read_text(encoding="utf-8")
    assert "Event[0]" in text and "MYBOARD" not in text and asked[0][:3] == ["wevtutil", "qe", "System"]

    def late(command, **_options):
        raise subprocess.TimeoutExpired(command, 10)
    assert "no events" in rescue.keep_events(tmp_path / "late", late).read_text(encoding="utf-8")


def test_the_restart_closes_what_is_frozen():
    asked = []
    assert rescue.restart(lambda command, **_options: asked.append(command) or SimpleNamespace(returncode=0))
    assert asked == [["shutdown", "/r", "/f", "/t", "0"]]


def test_the_shortcut_starts_the_service(tmp_path):
    assert rescue.target(True)[1] == rescue.FLAG
    program, arguments = rescue.target(False)
    assert program.name == "pythonw.exe" and arguments.endswith(f" {rescue.FLAG}")      # no console, so no terminal
    assert rescue.link(tmp_path) == tmp_path / "Win Quickfix Rescue.lnk"
    script = (rescue.ROOT / "install.ps1").read_text(encoding="utf-8")
    assert '"$AppName Rescue.lnk"' in script and f"-ArgumentList '{rescue.FLAG}'" in script


@pytest.mark.skipif(os.name != "nt", reason="Windows' events")
def test_running_is_the_services_event(monkeypatch):
    monkeypatch.setattr(rescue, "STOP", f"Local\\win-quickfix-test-{os.getpid()}")
    assert not rescue.running()
    event = rescue._kernel().CreateEventW(None, True, False, rescue.STOP)
    assert rescue.running()
    rescue._kernel().CloseHandle(event)
    assert not rescue.running()


def test_the_service_loads_no_qt():
    code = "import sys; import quickfix.rescue; print([name for name in sys.modules if 'PyQt' in name])"
    paths = os.pathsep.join([str(rescue.ROOT), str(rescue.ROOT.parents[1] / "core")])
    import sys
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env={**os.environ, "PYTHONPATH": paths})
    assert out.stdout.strip() == "[]", out.stderr


@pytest.mark.skipif(os.name != "nt", reason="Windows' shortcuts")
def test_a_shortcut_that_does_not_start_this_app_is_reported(tmp_path):
    installed, other = tmp_path / "app" / "Win-Quickfix.exe", tmp_path / "venv" / "Scripts" / "pythonw.exe"
    for program in (installed, other):
        program.parent.mkdir(parents=True)
        program.write_bytes(b"MZ")
    shortcut = rescue.link(tmp_path)
    assert rescue.shortcut_program(shortcut) is None and rescue.problem(shortcut, installed) == ""      # turned off
    rescue.platform.make_shortcut(shortcut, installed, rescue.FLAG)
    assert rescue.shortcut_program(shortcut) == installed and rescue.problem(shortcut, installed) == ""
    rescue.platform.make_shortcut(shortcut, other, rescue.FLAG)
    assert "another copy" in rescue.problem(shortcut, installed)
    config = tmp_path / "venv" / "pyvenv.cfg"
    config.write_text(f"home = {tmp_path}\nversion = 3.15\n", encoding="utf-8")
    assert "another copy" in rescue.problem(shortcut, installed)
    config.write_text(f"home = {tmp_path / 'gone'}\nversion = 3.15\n", encoding="utf-8")
    assert "its Python is gone" in rescue.problem(shortcut, installed)
    other.unlink()
    assert "its program is gone" in rescue.problem(shortcut, installed)


def test_a_file_that_is_no_shortcut_is_no_problem(tmp_path):
    shortcut = rescue.link(tmp_path)
    shortcut.write_bytes(b"not a shortcut")
    assert rescue.shortcut_program(shortcut) is None and rescue.problem(shortcut, tmp_path / "x.exe") == ""
