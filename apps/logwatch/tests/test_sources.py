# SPDX-License-Identifier: GPL-3.0-or-later
"""What each source makes of what it reads. The texts are the ones of Windows on BC-250, 27-12-2026."""

from __future__ import annotations

import os
import struct
import subprocess
import sys
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from bc250_core import kmd
from logwatch_manager import events, findings, sources, startlog
from logwatch_manager.records import CRITICAL, ERROR, INFO, WARNING, Record

NOW = datetime(2026, 12, 27, 14, 46).timestamp()


# --- Our own apps ---------------------------------------------------------------------------------------------------

@pytest.fixture
def apps(tmp_path):
    folder = tmp_path / "bc250-windows-suite" / "win-loader"
    folder.mkdir(parents=True)
    return SimpleNamespace(home=tmp_path, folder=folder, log=folder / "win-loader.log", memory={})


def test_an_apps_lines_get_the_tags_and_its_own_name(apps):
    apps.log.write_text("27-12-2026 14:00:00 INFO Win Game Loader 0.14.0 started. Core 1.16.0.\n"
                        "27-12-2026 14:00:01 ERROR Uncaught error\nTraceback (most recent call last):\n"
                        '  File "x.py", line 3, in go\nAttributeError: no attribute\n'
                        "27-12-2026 14:00:02 ERROR The game was not found.\n27-12-2026 14:00:03 IN", encoding="utf-8")
    reader = sources.AppLogs(apps.home, apps.memory)
    first, error, failed = reader.poll(NOW)
    assert first.text == "Logwatch | INFO | Win Game Loader | Win Game Loader 0.14.0 started. Core 1.16.0."
    assert (error.level, error.finding) == (ERROR, "Error in the code: AttributeError: no attribute")
    assert error.text.endswith("AttributeError: no attribute") and failed.finding == "The game was not found."
    assert reader.poll(NOW) == []
    with apps.log.open("a", encoding="utf-8") as out:                   # the line that was in the making
        out.write("FO Closed.\n")
    again = sources.AppLogs(apps.home, apps.memory).poll(NOW)           # after a restart of the service
    assert [r.text for r in again] == ["Logwatch | INFO | Win Game Loader | Closed."]


def test_the_form_with_the_tags_and_the_older_one_in_one_file(apps):
    apps.log.write_text(
        "27-12-2026 14:00:00 INFO Win Game Loader 0.14.0 started. Core 1.16.0.\n"
        "27-12-2026 14:00:01.250 Logwatch | INFO | Win Game Loader | START | Win Game Loader 0.15.0 started.\n"
        "27-12-2026 14:00:01.345 Logwatch | INFO | Win Game Loader | ACTION | Play: a game | with a line in its name\n"
        "27-12-2026 14:00:01.900 Logwatch | ERROR | Win Game Loader | RESULT | The game was not found.\n"
        "27-12-2026 14:00:02.001 Logwatch | ERROR | Rescue | Uncaught error\nTraceback:\nTypeError: no\n", encoding="utf-8")
    old, start, action, failed, error = sources.AppLogs(apps.home, apps.memory).poll(NOW)
    assert old.text.startswith("Logwatch | INFO | Win Game Loader | Win Game Loader 0.14.0")
    assert start.text == "Logwatch | INFO | Win Game Loader | START | Win Game Loader 0.15.0 started."      # the tags once
    assert action.text.endswith("| ACTION | Play: a game | with a line in its name")
    assert round(action.time - start.time, 3) == 0.095
    assert (failed.level, failed.finding) == (ERROR, "The game was not found.")
    assert (error.name, error.finding) == ("Rescue", "Error in the code: TypeError: no")
    assert apps.memory["names"] == {"win-loader": "Win Game Loader"}


def test_an_emulators_line_with_tags_shows_its_text(apps):
    (apps.folder / "emulator.log").write_text("27-12-2026 14:00:00.500 Logwatch | WARNING | Win Game Loader | RESULT | x\n")
    [line] = sources.AppLogs(apps.home, apps.memory).poll(NOW)
    assert (line.level, line.source, line.text) == (WARNING, "games", "RESULT | x")


def test_a_log_that_turned_over_loses_nothing(apps):
    apps.log.write_text("27-12-2026 14:00:00 INFO one\n")
    reader = sources.AppLogs(apps.home, apps.memory)
    reader.poll(NOW)
    with apps.log.open("a") as out:
        out.write("27-12-2026 14:00:01 INFO two\n")
    os.replace(apps.log, apps.folder / "win-loader.log.1")
    apps.log.write_text("27-12-2026 14:00:02 INFO 3\n")
    assert [r.text[-3:] for r in reader.poll(NOW)] == ["two", "| 3"]


def test_an_emulators_output_is_a_games_and_never_floods(apps):
    (apps.folder / "emulator.log").write_text("27-12-2026 14:00:00 INFO shadPS4 started\n" + "[Render] frame\n" * 900)
    found = sources.AppLogs(apps.home, apps.memory).poll(NOW)
    assert len(found) == sources.PRINTED + 1 and {r.source for r in found} == {"games"}
    assert found[-1].level == WARNING and "401 more lines" in found[-1].text


@pytest.mark.skipif(sys.platform == "win32", reason="a link needs an administrator on Windows")
def test_a_link_out_of_the_folder_is_not_followed(apps):
    secret = apps.home / "secret.log"
    secret.write_text("27-12-2026 14:00:00 INFO a secret\n")
    apps.log.symlink_to(secret)
    assert sources.AppLogs(apps.home, apps.memory).poll(NOW) == []


def test_the_steps_of_a_benchmark_series(apps):
    runs = apps.home / "bc250-windows-suite" / "win-game-benchmark-runs"
    runs.mkdir()
    (runs / "steps.log").write_text("18-12-2026 09:40:03.394  Start: Cyberpunk 2077\nno step\n18-12-2026 09:40:07.432  Starting\n")
    (apps.folder / "steps.log").write_text("18-12-2026 09:40:03.394  of another app\n")
    first, second = sources.AppLogs(apps.home, apps.memory).poll(NOW)
    assert first.text == "Logwatch | INFO | Win Game Benchmark | Start: Cyberpunk 2077" and round(second.time - first.time, 3) == 4.038


# --- The driver -----------------------------------------------------------------------------------------------------

DRAWS = "SysWOW64-tool-2704-20261227T134609Z.log"


def test_the_drivers_log_of_a_program_that_draws(tmp_path):
    file, memory = tmp_path / DRAWS, {}
    file.write_text("d3d12-ddi OpenAdapter12 0\n2910:info:vkd3d_instance_init: build\n2910:err:d3d12_device: it failed\n"
                    "2910:err:vkd3d_pipeline_library_disk_cache_notify_blob_insert: Failed to open\nallocation ha")
    (tmp_path / "notes.log").write_text("no log of the driver\n")
    found = sources.DrawingLogs(tmp_path, memory).poll(NOW)
    assert [r.level for r in found] == [INFO, INFO, ERROR, INFO]
    assert {(r.source, r.name) for r in found} == {("driver", "SysWOW64-tool")}
    assert found[0].time == datetime(2026, 12, 27, 13, 46, 9, tzinfo=UTC).timestamp()       # the program's start
    with file.open("a") as out:
        out.write("ndle=0x1\n")
    [last] = sources.DrawingLogs(tmp_path, memory).poll(NOW)                                # after a restart of the service
    assert last.text == "allocation handle=0x1" and last.time == NOW
    file.unlink()
    sources.DrawingLogs(tmp_path, memory).poll(NOW)
    assert memory["drawing"] == {} and sources.DrawingLogs(tmp_path / "none", memory).poll(NOW) == []


def test_a_program_that_draws_never_floods(tmp_path):
    (tmp_path / DRAWS).write_text("allocation handle=0x1\n" * (sources.DRAWN + 7))
    found = sources.DrawingLogs(tmp_path, {}).poll(NOW)
    assert len(found) == sources.DRAWN + 1 and found[-1].level == WARNING and "7 more lines" in found[-1].text


class FakeKmd:
    """Core's kmd.Driver: the driver's log from a line on. *lines* None is a machine without the driver."""

    def __init__(self, lines):
        self.lines, self.asked = lines, []

    def log(self, first=0):
        self.asked.append(first)
        if self.lines is None:
            return None
        total = self.lines[-1][0] + 1 if self.lines else 0
        return kmd.DriverLog(total, 0, tuple(kmd.LogLine(*row) for row in self.lines if row[0] >= first))


def driver(memory, lines, booted=NOW - 1000):
    return sources.DriverLog(memory, lambda: booted, FakeKmd(lines))


def test_the_drivers_lines_come_once_and_with_their_time():
    memory = {}
    one = [(0, 0.004, "interop: registration 0x00000000"), (1, 990.5, "fan: telemetry board")]
    found = driver(memory, one).poll(NOW)
    assert [r.text for r in found] == ["interop: registration 0x00000000", "fan: telemetry board"]
    assert abs(found[1].time - (NOW - 5)) < 6 and found[0].level == INFO
    again = driver(memory, one)
    assert again.poll(NOW + 10) == [] and again.driver.asked == [2]         # only what is new is asked for
    lost, new = driver(memory, [*one, (5, 1008.0, "dpm: idle")]).poll(NOW + 10)
    assert lost.level == WARNING and "3 lines of the driver were lost" in lost.text and new.text == "dpm: idle"
    again = driver(memory, one, booted=NOW + 100).poll(NOW + 1200)          # Windows started again
    assert len(again) == 2


def test_a_driver_loaded_again_is_read_from_its_first_line():
    """Issue 313: the driver counts from 0 again, for example after its install, while Windows stays up."""
    memory = {}
    assert len(driver(memory, [(number, float(number), f"line {number}") for number in range(40)]).poll(NOW)) == 40
    fresh = driver(memory, [(0, 0.1, "interop: registration 0x00000000"), (1, 0.2, "cursor: setting")])
    found = fresh.poll(NOW + 20)
    assert [r.text for r in found] == ["interop: registration 0x00000000", "cursor: setting"] and fresh.driver.asked == [40, 0]
    assert all(r.level == INFO for r in found) and memory["last"] == 1


def test_a_machine_without_the_driver_gives_nothing():
    assert driver({}, None).poll(NOW) == [] and driver({}, []).poll(NOW) == []


@pytest.mark.parametrize("line", [
    "dpaudio: ep0 cfg 0x0 hpc 0x0 unsol 0x0 sense 0x0; first fail 0x0",
    "gpumem: GFXHUB after-invalidate-ack sample 0x1 fault 0x0",
    "wddm: preemption queued fence 8121 node 0: 1 in 3 ms (0 of 1 silent)",
    "wddm: AdapterRecoveryMode 1: ResetFromTimeout kills hung waves, then succeeds only on idle engines",
    "wddm: HangRecoveryMode 1: a node-0 ResetEngine tries stage-1 soft recovery, verdicts in Parameters",
    "display modes: AUX 4 transactions 4 attempts, 0 defers 0 timeouts 0 invalid 0 nacks 0 busy",
    "hwmon: telemetry 148656 samples 0 errors 0 retries 0 refusals", "fan: telemetry 0 failures 0 emergencies 0 doubts",
    "wddm summary: no TDR (ResetEngine, ResetFromTimeout and RestartFromTimeout were never called)"])
def test_a_line_of_a_healthy_board_is_no_fault(line):
    assert findings.of_driver(line) == (INFO, "")


@pytest.mark.parametrize(("line", "level", "finding"), [
    ("wddm: timeout seq 812 fence 9001 node 0 vmid 3 ctx 0x0 pid 812 ctxflags 0x0", ERROR, "GPU timeout in the driver"),
    ("wddm: *** ResetEngine node 0: SOFT RECOVERED, aborted fence 12, node reopened ***", ERROR, ""),
    ("wddm: ResetFromTimeout failed: GPU memory access not proven stopped", ERROR, ""),
    ("wddm: phoenix umd submit fence 3 node 0 failed 0xC0000001", WARNING, "")])
def test_a_line_about_a_timeout_is_one(line, level, finding):
    assert findings.of_driver(line) == (level, finding)


# --- Windows --------------------------------------------------------------------------------------------------------

def event(provider, number, level, data, channel="System", row=7):
    values = "".join(f"<Data Name='{k}'>{v}</Data>" if not k.isdigit() else f"<Data>{v}</Data>" for k, v in data)
    return (f"<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><Provider Name='{provider}' "
            f"Guid='{{a0}}'/><EventID>{number}</EventID><Version>0</Version><Level>{level}</Level>"
            f"<TimeCreated SystemTime='2026-12-26T19:06:48.8919515Z'/><EventRecordID>{row}</EventRecordID>"
            f"<Channel>{channel}</Channel><Computer>BC-250</Computer></System><EventData>{values}</EventData></Event>")


def test_a_crash_of_a_program_names_the_file(tmp_path):
    record, place = events.parse(event("Application Error", 1000, 2, [("AppName", "python.exe"), ("AppVersion", "3.15"),
                                 ("AppTimeStamp", "6b"), ("ModuleName", "QtCore.pyd")], "Application", 2270), "Faulting\r\n name")
    assert (record.name, record.finding, record.level) == ("python.exe", "Crashed in QtCore.pyd", ERROR)
    assert record.text == "Application Error 1000: Faulting name" and place == ("Application", 2270)
    assert datetime.fromtimestamp(record.time).minute == 6 and record.source == "system"


@pytest.mark.parametrize(("provider", "number", "data", "name", "finding", "level"), [
    ("Microsoft-Windows-Kernel-Power", 41, [("BugcheckCode", "0")], "Windows", "The board stopped without a normal shutdown",
     CRITICAL),
    ("Application Hang", 1002, [("0", "SOTTR.exe"), ("1", "1.0")], "SOTTR.exe", "Stopped responding and was closed", ERROR),
    ("Display", 4101, [("0", "bc250kmd")], "GPU driver", "GPU timeout, the driver recovered", ERROR),
    ("Application Popup", 26, [("Caption", "game.exe - System Error"), ("Message", "because D3DCOMPILER_43.dll was not found")],
     "game.exe", "Missing DLL: D3DCOMPILER_43.dll", ERROR),
    ("Application Popup", 26, [("Caption", "Windows - Virtual Memory Minimum Too Low"), ("Message", "Your system is low")],
     "Windows", "The memory is almost full", WARNING),
    ("User32", 1074, [("param1", "shutdown.exe")], "User32", "", INFO)])
def test_the_events_with_a_finding(provider, number, data, name, finding, level):
    record, _place = events.parse(event(provider, number, 4, data))
    assert (record.name, record.finding, record.level) == (name, finding, level)


def test_what_is_no_event_is_left_out():
    assert events.parse("") is None and events.parse("<Event/>") is None


def test_the_question_for_windows_is_whole():
    import xml.etree.ElementTree as ElementTree
    asked = events.query(["System", 'A "log" & more'], NOW, full=False)
    selects = ElementTree.fromstring(asked).findall(".//Select")
    assert [s.get("Path") for s in selects] == ["System", 'A "log" & more'] and "Level=3" in selects[0].text
    assert "Level" not in events.query(["System"], NOW, full=True) and events.LEFT_OUT.search("Windows PowerShell")


def test_the_same_event_does_not_come_twice_after_a_restart():
    memory = {}
    first = events.Events(memory, True, 4)
    first.since = first.newest = 100.0
    one = events.parse(event("User32", 1074, 4, []))
    assert first._new(*one)
    second = events.Events(memory, True, 400)                   # stopped in the middle: "events" does not know it yet
    assert memory["events"] == 0 and not second._new(*one) and second._new(one[0], ("System", 8))
    cleared = events.parse(event("User32", 1074, 4, [], row=1).replace("2026-12-26", "2026-12-27"))
    assert events.Events(memory, True, 400)._new(*cleared)      # a cleared log counts from 1 again


def report(folder, name, kind, code, time):
    place = folder / "ReportQueue" / name
    place.mkdir(parents=True)
    text = f"Version=1\r\nEventType={kind}\r\nEventTime={round((time + 11644473600) * 1e7)}\r\nSig[0].Name=Code\r\n" \
           f"Sig[0].Value={code}\r\nSig[1].Value=ffffcf8f\r\n"
    (place / "Report.wer").write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))


def test_an_old_crash_report_counts_once_and_has_its_own_time(tmp_path):
    memory, time = {}, datetime(2026, 12, 21, 16, 42, 10).timestamp()
    report(tmp_path, "Kernel_116_65_0", "BlueScreen", "116", time)
    report(tmp_path, "Kernel_1a8_e6_0", "LiveKernelEvent", "1a8", time + 60)
    (tmp_path / "ReportQueue" / "Kernel_141_in_the_making").mkdir()
    found = {r.finding: r for r in sources.CrashReports(tmp_path, memory).poll(NOW)}
    assert set(found) == {"Blue screen 0x116: the GPU did not recover from a timeout", "Black screen, Windows report 0x1A8"}
    blue = found["Blue screen 0x116: the GPU did not recover from a timeout"]
    assert blue.level == CRITICAL and abs(blue.time - time) < 0.01 and blue.name == "GPU driver"
    assert sources.CrashReports(tmp_path, memory).poll(NOW) == []
    report(tmp_path / "x", "y", "BlueScreen", "116", time)
    assert findings.of_code(0x9F, False).text == "Windows report 0x9F"


# --- The sbl --------------------------------------------------------------------------------------------------------

def variable(*starts):
    rows = bytearray(16 * 24)
    for place, (number, time, step) in enumerate(starts):
        struct.pack_into("<IBB", rows, place * 24, number, step, 1)
        struct.pack_into("<HBBBBB", rows, place * 24 + 14, time.year, time.month, time.day, time.hour, time.minute, time.second)
    return b"B25L" + bytes([1, len(starts), len(starts) % 16, 0]) + bytes(rows)


def test_the_start_log_and_a_start_that_stopped(tmp_path):
    good, bad = datetime(2026, 12, 25, 21, 6, 20), datetime(2026, 12, 25, 14, 0)
    starts = startlog.parse(variable((40, bad, 1), (41, good, 4)))
    assert [s.number for s in starts] == [40, 41] and starts[1].cores == "switched on"
    stopped, fine = startlog.lines(starts, good.timestamp() + 10 - 3600, 0, 0)      # the BIOS clock is an hour ahead
    assert stopped.level == ERROR and stopped.finding == "The start began and went no further"
    assert fine.level == INFO and abs(fine.time - (good.timestamp() - 3600)) < 1 and "started Windows" in fine.text
    assert startlog.lines(starts, good.timestamp(), 0, 41) == []
    assert startlog.parse(b"") == [] and startlog.parse(b"x" * 392) == []


def test_a_restart_that_hung_is_found_once():
    back = datetime(2026, 12, 25, 21, 6, 20)
    memory, closed = {}, back.timestamp() - 600
    source = startlog.StartLog(memory, back.timestamp, lambda: variable((41, back, 4)), lambda: closed)
    assert [r.finding for r in source.poll(NOW)] == ["", "The restart hung before the sbl, or waited in the BIOS"]
    assert source.poll(NOW) == []


def test_windows_ending_for_a_restart():
    def run(kind):
        xml = event("Microsoft-Windows-Kernel-Power", 109, 4, [("ShutdownActionType", kind)])
        return lambda *a, **k: subprocess.CompletedProcess(a, 0, xml, "")
    assert startlog.closed_for_restart(run("5")) > 0 and startlog.closed_for_restart(run("6")) == 0


# --- The rest -------------------------------------------------------------------------------------------------------

def test_a_connection_is_a_line_when_it_opens_and_when_it_is_gone():
    now = {(7, "1.2.3.4", 443)}
    source = sources.Network(lambda: set(now), lambda: {7: "chrome.exe"})
    assert [r.text for r in source.poll(NOW)] == ["chrome.exe connected to 1.2.3.4 port 443"]
    assert source.poll(NOW) == []
    now.clear()
    assert [r.text for r in source.poll(NOW)] == ["chrome.exe closed the connection to 1.2.3.4 port 443"]


def test_a_line_of_the_counters_has_every_column():
    from bc250_core.sensors import Reading
    read = SimpleNamespace(read=lambda: Reading(cpu_load=12, gpu_temp=43, vram=(1 << 30, None), disk=(5.4, 0)), close=lambda: None)
    source = sources.Counters(lambda: read)
    line = source.line(NOW)
    assert line.startswith("2026-12-27 14:46:00,12,") and len(line.split(",")) == len(source.HEADER.split(","))
    assert ",1024," in line


def test_what_the_recorder_page_needs_more_is_at_the_end_of_the_line():
    from bc250_core.sensors import Reading
    read = SimpleNamespace(read=lambda: Reading(), close=lambda: None)
    values = {"queue": {"": 3.0}, "commit": {"": 5 * 2 ** 20}, "pagefile": {"": 12.4}, "pages_in": {"": 0.4},
              "gpu_shared": {"a": 2 ** 20, "b": 2 ** 20}, "disk_idle": {"": 101.0},
              "process": {"_Total": 1200.0, "Idle": 900.0, "game#2": 250.0, "chrome": 9.0}}
    closed = []
    source = sources.Counters(lambda: read, lambda: SimpleNamespace(values=lambda: values, close=lambda: closed.append(1)))
    assert source.line(NOW).split(",")[-7:] == ["3", "5", "12", "0", "2", "0", "game"]
    values.clear()                                      # the first look has none: two make a rate
    assert source.line(NOW).split(",")[-7:] == [""] * 7
    source.close()
    assert closed == [1]


@pytest.mark.parametrize(("provider", "number", "data", "level", "finding"), [
    ("Microsoft-Windows-StorPort", 549, {"SenseKey": "5"}, INFO, ""),
    ("Microsoft-Windows-StorPort", 549, {"SenseKey": "0x3"}, ERROR, "The drive reported an error"),
    ("Service Control Manager", 7034, {"param1": "Windows-Audio", "param2": "1", "2": "audiosrv".encode("utf-16-le").hex()}, ERROR,
     "The service stopped by itself"),
    ("Application Popup", 26, {"Caption": f"Windows - {findings.memory_titles()[0]}", "Message": "x"}, WARNING,
     "The memory is almost full"),
    ("HidBth", 2, {"0": "x"}, WARNING, "A Bluetooth device dropped out")])
def test_what_went_wrong_is_a_finding(provider, number, data, level, finding):
    """Whatever the language of Windows: only its numbers and names are read."""
    found = findings.of_event(provider, number, data)
    assert (found.level, found.text) == (level, finding)


def test_of_powershell_only_the_errors_are_asked_for():
    asked = events.query([events.SHELL, "System"], 0, True)
    assert asked.count(f"EventID={events.SHELL_ERROR}") == 1


def test_a_service_that_says_nothing_has_no_finding():
    maps = {"param1": "Windows Audio", "1": "MapsBroker".encode("utf-16-le").hex()}
    assert findings.of_event("Service Control Manager", 7023, maps) is None
    assert findings.of_event("Service Control Manager", 7023, {"param1": "Windows Audio"}) is None


SHELL_CONTEXT = "        Host Application = C:\\Windows\\powershell.exe -Token geheim -File C:\\{0}.ps1\r\n        Scriptnaam = {1}\r\n"


def test_an_error_of_powershell_without_its_command():
    """The labels are in the language of Windows, and the program's own line has the whole command, with a key in it."""
    data = [("ContextInfo", SHELL_CONTEXT.format("a", "C:\\Tools\\b.ps1")),
            ("Payload", "Foutmelding = Cannot find path = x\r\nVolledige fout-id = PathNotFound,Get\r\n")]
    record, _place = events.parse(event("Microsoft-Windows-PowerShell", 4100, 3, data, events.SHELL), "Context: geheim")
    assert record.text == "PowerShell 4100: Cannot find path = x PathNotFound,Get In C:\\Tools\\b.ps1" and record.level == WARNING
    data = [("ContextInfo", SHELL_CONTEXT.format("a", "")), ("Payload", "Foutmelding = Systeemfout.\r\n")]
    record, _place = events.parse(event("Microsoft-Windows-PowerShell", 4100, 3, data, events.SHELL), "Context: geheim")
    assert record.text == "PowerShell 4100: Systeemfout." and record.level == INFO


HOME, LOOKING = "{a9b4}", "{4f8a}"


def network(number, at, which=HOME):
    return Record(at, INFO, "system", "Network", f"NetworkProfile {number}: x"), which


def paused(at, text="Kernel-Power 109: x"):
    return Record(at, INFO, "system", "Kernel-Power", text), ""


def told(source, now, *found):
    source._pauses(list(found))
    return [(r.time, r.text, r.finding) for r in source._networks(now)]


def test_a_network_that_was_gone_is_told_when_it_is_back():
    source = events.Events({}, True, 4)
    assert told(source, 1010, network(10001, 1000), network(10000, 1003, LOOKING), network(10000, 1005), network(10000, 1006)) == [
        (1005, "The network is back after 5 seconds.", "The network was gone")]
    assert told(source, 5000) == []


def test_a_network_that_stays_away_is_told_once():
    source = events.Events({}, True, 4)
    assert told(source, 1030, network(10001, 1000)) == []
    assert told(source, 1061) == [(1000, "The network was gone for more than 60 seconds.", "The network was gone")]
    assert told(source, 1100) == []
    assert told(source, 1310, network(10000, 1300)) == [(1300, "The network is back after 300 seconds.", "")]


@pytest.mark.parametrize("pause", [980, 1030])
def test_the_network_goes_at_every_shutdown_and_start(pause):
    source = events.Events({}, True, 4)
    assert told(source, 2000, network(10001, 1000), paused(pause)) == []
    assert told(source, 2010, network(10000, 2000)) == []


def test_a_shutdown_that_is_read_first_hides_no_earlier_loss():
    """The service reads each log by itself, so after a time without it the shutdown of the evening can come first."""
    source = events.Events({}, True, 4)
    source._pauses([paused(9000)])
    assert told(source, 9500, network(10001, 1000), network(10000, 1007)) == [
        (1007, "The network is back after 7 seconds.", "The network was gone")]


def test_a_bluetooth_device_that_goes_with_a_shutdown_is_no_fault():
    lost = Record(1010, WARNING, "system", "Devices", "HidBth 2: x", "A Bluetooth device dropped out")
    source = events.Events({}, True, 4)
    assert source._pauses([(lost, "")])[0].finding == lost.finding
    assert source._pauses([paused(1000), (lost, "")])[1].finding == ""
