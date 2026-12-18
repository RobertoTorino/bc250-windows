# SPDX-License-Identifier: GPL-3.0-or-later
"""PresentMon beside the game: where it is, its command, its log's frames, and its start and end."""

from __future__ import annotations

import subprocess

from game_benchmark import presentmon


def test_presentmon_is_found_anywhere_under_the_tools_folder(tmp_path):
    assert presentmon.find(tmp_path / "tools") is None
    exe = tmp_path / "tools" / "presentmon" / "PresentMon.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ")
    assert presentmon.find(tmp_path / "tools") == exe


def test_its_command_names_the_game_the_log_and_its_own_session(tmp_path):
    log = tmp_path / "SOTTR_2026-12-18_04-00-00.csv"
    command = presentmon.command(tmp_path / "PresentMon.exe", "SOTTR.exe", log)
    assert command[1:] == ["--process_name", "SOTTR.exe", "--output_file", str(log), "--no_console_stats",
                           "--session_name", presentmon.SESSION, "--stop_existing_session"]
    timed = presentmon.command(tmp_path / "PresentMon.exe", "SOTTR.exe", log, 3)
    assert timed[-3:] == ["--timed", "3", "--terminate_after_timed"]


def test_a_log_is_named_as_mangohud_names_its_logs():
    import time
    at = time.mktime((2026, 12, 18, 4, 5, 6, 0, 0, -1))
    assert presentmon.log_name("Cyberpunk2077.exe", at) == "Cyberpunk2077_2026-12-18_04-05-06.csv"


def test_the_frames_of_a_log_are_its_lines_after_the_header(tmp_path):
    log = tmp_path / "a.csv"
    assert presentmon.rows(log) == 0
    log.write_text("Application,ProcessID,MsBetweenPresents\n" + "SOTTR.exe,1,16.6\n" * 5, encoding="utf-8")
    assert presentmon.rows(log) == 5


def test_what_presentmon_said_is_read_in_utf_16(tmp_path):
    recorder = presentmon.Recorder(tmp_path / "PresentMon.exe", tmp_path)
    recorder.output.write_bytes('Started recording.\n"Performance Log Users"'.encode("utf-16-le"))
    assert presentmon.NO_RIGHTS in recorder.said()
    recorder.output.write_text("Started recording.", encoding="utf-8")
    assert recorder.said() == "Started recording."


def test_two_starts_in_one_second_get_two_logs(tmp_path):
    recorder = presentmon.Recorder(tmp_path / "PresentMon.exe", tmp_path / "logs", lambda *_a, **_k: FakeProcess(),
                                   lambda *_a, **_k: None)
    first = recorder.start("SOTTR.exe", 0)
    first.write_text("x", encoding="utf-8")
    recorder.process = None
    assert recorder.start("SOTTR.exe", 0) != first


class FakeProcess:
    def __init__(self) -> None:
        self.ended, self.killed = False, False

    def poll(self):
        return 0 if self.ended else None

    def wait(self, timeout=None):
        if not self.ended:
            raise subprocess.TimeoutExpired("PresentMon", timeout)
        return 0

    def kill(self) -> None:
        self.killed = True


def test_its_session_is_ended_by_name_so_it_writes_its_log(tmp_path):
    started, ended = [], []
    process = FakeProcess()

    def popen(command, **_options):
        started.append(command)
        return process

    def run(command, **_options):
        ended.append(command)
        process.ended = True

    recorder = presentmon.Recorder(tmp_path / "PresentMon.exe", tmp_path / "logs", popen, run)
    log = recorder.start("SOTTR.exe", 0)
    assert log.parent == tmp_path / "logs" and started[0][2] == "SOTTR.exe"
    recorder.stop()
    assert ended == [[str(tmp_path / "PresentMon.exe"), "--terminate_existing_session", "--session_name",
                      presentmon.SESSION]]
    assert not process.killed and recorder.process is None


def test_a_presentmon_that_does_not_end_is_ended_by_force(tmp_path, monkeypatch):
    monkeypatch.setattr(presentmon, "STOP_WAIT", 0)
    process = FakeProcess()
    recorder = presentmon.Recorder(tmp_path / "PresentMon.exe", tmp_path / "logs", lambda *_a, **_k: process,
                                   lambda *_a, **_k: None)
    recorder.start("SOTTR.exe", 0)
    recorder.stop()
    assert process.killed
