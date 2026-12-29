# SPDX-License-Identifier: GPL-3.0-or-later
"""The log check: every log a board has needs a decision. The names are the ones of Windows on BC-250, 29-12-2026."""

from __future__ import annotations

import os
import sys
import threading

import pytest

from logwatch_manager import coverage, known_logs
from logwatch_manager.known_logs import DRIVER, FILES, KNOWN, WINDOWS
from logwatch_manager.records import INFO, WARNING

NOW = 1_800_000_000.0
SUITE = r"\Users\*\AppData\Local\bc250-windows-suite"


def decision(kind, name):
    [found] = coverage.decide(kind, [name])
    return found.known


@pytest.mark.parametrize(("kind", "name"), [
    (DRIVER, "GameLogUntil"), (DRIVER, r"amdgpu-wddm\logs\games"),
    (FILES, r"\ProgramData\amdgpu-wddm\logs\games\*.log"), (FILES, SUITE + r"\win-loader\win-loader.log"),
    (FILES, SUITE + r"\win-shadps4\emulator.log"), (FILES, SUITE + r"\win-logwatch\windows.log"),
    (FILES, r"\Users\*\Documents\3DMark\*.log"), (FILES, r"\Windows\INF\*.log"), (FILES, r"\Users\*\AppData\Local\Temp\*.log"),
    (FILES, r"\Program Files (x86)\Steam\logs\*.txt"), (FILES, SUITE + r"\win-game-benchmark-runs\steps.log")])
def test_what_the_service_reads(kind, name):
    assert decision(kind, name).read


@pytest.mark.parametrize(("kind", "name"), [
    (DRIVER, "BC250_NEW_LOG"), (DRIVER, "AMDGPU_WDDM_SHADER_LOG"), (DRIVER, "PresentLogUntil"), (DRIVER, r"amdgpu-wddm\logs\display"),
    (FILES, r"\ProgramData\amdgpu-wddm\logs\display\*.log"), (FILES, r"\Windows\System32\newdriver\*.log"),
    (FILES, SUITE + r"\win-loader\second.log"), (FILES, r"\Program Files\A new program\*.log"), (WINDOWS, "on A new log"),
    (FILES, r"\Users\*\Documents\A new game\*.log"), (FILES, r"\Program Files (x86)\Epic Games\logs\*.txt")])
def test_a_new_log_has_no_decision(kind, name):
    """The rules are narrow enough for that: a log of the driver, of Windows or of an app of ours shows when it is new."""
    assert decision(kind, name) is None


def test_every_decision_says_why():
    for known in KNOWN:
        assert known.kind in coverage.KINDS and len(known.why) > 15 and not known.why.endswith("."), known


def test_the_reader_and_the_decision_name_the_same_files():
    """A file the decisions call read is one the service has a reader for."""
    from logwatch_manager import sources
    assert decision(FILES, SUITE + "\\" + sources.STEPS.replace("/", "\\")).read
    assert decision(FILES, SUITE + "\\win-pcsx2\\" + sources.EMULATOR).read


def test_the_settings_in_a_file():
    data = (b"\0AMDGPU_WDDM_GAMELOG\0D3D12_PRIMITIVE_TOPOLOGY\0MESA_LOG_LEVEL\0GL_LOGIC_OP\0amdgpu-wddm\\logs\\games\0\0\0"
            + "GameLogUntil".encode("utf-16-le") + b"\0\0x" + "BC250_NEW_LOG".encode("utf-16-le") + b"\0\0")
    assert coverage.settings_in(data) == {"AMDGPU_WDDM_GAMELOG", "MESA_LOG_LEVEL", r"amdgpu-wddm\logs\games", "GameLogUntil",
                                          "BC250_NEW_LOG"}


@pytest.mark.parametrize(("folder", "name", "place"), [
    (r"C:\Users\Someone\AppData\Local\bc250-windows-suite\win-loader", "win-loader.log.1", SUITE + r"\win-loader\win-loader.log"),
    ("C:\\", "DumpStack.log", r"\*.log"),
    (r"C:\ProgramData\bc250-windows-driver-library\logs\2026-12-24_18-45-06_39v10", "install.log",
     r"\ProgramData\bc250-windows-driver-library\logs\#_39v10\*.log"),
    (r"C:\ProgramData\Microsoft\Windows\WER\ReportQueue\Kernel_1b8_fcbc734aaba24a44eea4a6c4896de8a20f2ca7_00000000_0f571cba-2b7e-420b-"
     "8cb0-1bcc0a631b8a", "Report.wer", None)])
def test_a_place_has_no_user_and_no_number_of_one_run(folder, name, place):
    found = coverage.place_of(folder, name)
    assert found == place if place else "0f571cba" not in found and "Kernel_1b8_" in found
    assert "Someone" not in found


def test_the_files_that_changed_and_no_others(tmp_path):
    for name in ("a/new.log", "a/b/trace.etl", "a/old.log", "a/topology.txt", "a/readme.txt", "a/log-1.txt"):
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("x")
        os.utime(file, (NOW, NOW))
    os.utime(tmp_path / "a/old.log", (NOW - 99, NOW - 99))
    found = [place.rpartition("\\")[2] for place in coverage.log_files(str(tmp_path), NOW - 9)]
    assert sorted(found) == ["*.etl", "*.log", "*.txt"]
    assert list(coverage.log_files(str(tmp_path), NOW - 9, lambda: True)) == []


# --- What the service says about it -----------------------------------------------------------------------------------

FOUND = [coverage.Found(DRIVER, "GameLogUntil", next(k for k in KNOWN if k.kind == DRIVER and k.read)), coverage.Found(DRIVER, "BC250_NEW_LOG", None),
         coverage.Found(FILES, r"\Program Files\New\*.log", None)]


def test_a_new_log_is_told_once():
    driver, file, total = coverage.lines(FOUND, set(), NOW)
    assert (driver.level, driver.finding) == (WARNING, "A new log is not read") and "BC250_NEW_LOG" in driver.text
    assert (file.level, file.finding) == (INFO, "")                     # another program's file is no fault of the board
    assert "2 without a decision" in total.text and "1 read" in total.text
    assert len(coverage.lines(FOUND, {"BC250_NEW_LOG", r"\Program Files\New\*.log"}, NOW)) == 1


def test_a_flood_of_new_logs_is_counted():
    many = [coverage.Found(FILES, f"log {n}", None) for n in range(coverage.MOST + 5)]
    found = coverage.lines(many, set(), NOW)
    assert len(found) == coverage.MOST + 2 and "5 more logs" in found[-2].text


def finish(check):
    check.thread.join(5)
    assert not check.thread.is_alive()


def test_it_runs_after_an_install_and_once_a_week():
    runs, installed = [], ["one"]
    memory = {"versions": {"Windows": "1"}}

    def make():
        return coverage.LogCheck(memory, lambda stop: runs.append(1) or FOUND, lambda: installed[0])
    check = make()
    assert check.poll(NOW) == [] and check.thread is None                # not while Windows still starts
    later = NOW + coverage.SETTLED
    assert check.poll(later) == [] and check.thread is not None
    finish(check)
    assert len(check.poll(later + 60)) == 3 and runs == [1]
    assert check.poll(later + 120) == [] and check.thread is None        # nothing new
    installed[0] = "two"
    check.poll(later + 180)
    finish(check)
    assert len(check.poll(later + 240)) == 1 and runs == [1, 1]          # told before, so only the totals
    check.poll(later + 240 + coverage.AGAIN)
    finish(check)
    check.poll(later + 300 + coverage.AGAIN)
    assert len(runs) == 3
    memory["versions"] = {"Windows": "2"}                               # an update of Windows, and a new start
    again = make()
    again.poll(later + coverage.AGAIN + 400)
    again.poll(later + coverage.AGAIN + 400 + coverage.SETTLED)
    finish(again)
    assert len(runs) == 4


def test_a_check_that_fails_says_so_and_is_not_tried_each_minute():
    def fail(_stop):
        raise OSError("no drive")
    check = coverage.LogCheck({}, fail, lambda: "one")
    check.poll(NOW)
    check.poll(NOW + coverage.SETTLED)
    finish(check)
    with pytest.raises(OSError, match="no drive"):
        check.poll(NOW + coverage.SETTLED + 60)
    check.poll(NOW + coverage.SETTLED + 120)
    assert check.thread is None


def test_a_series_ends_a_check_that_runs():
    seen = threading.Event()

    def wait(stop):
        while not stop():
            seen.wait(0.01)
        return []
    check = coverage.LogCheck({}, wait, lambda: "one")
    check.poll(NOW)
    check.poll(NOW + coverage.SETTLED)
    check.close()
    finish(check)
    assert "time" not in check.memory                                   # so it begins again after the series


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' own list of logs")
def test_every_event_log_of_this_windows_has_a_decision():
    assert [found.name for found in coverage.event_logs() if found.known is None] == []


def test_the_first_decision_that_fits_counts():
    assert known_logs.Known(FILES, r"\\a\\.*", True, "").fits(r"\A\b.log") and not known_logs.Known(FILES, "a", True, "").fits("ab")
