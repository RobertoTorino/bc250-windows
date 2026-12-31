# SPDX-License-Identifier: GPL-3.0-or-later
"""The header's status line (owner, 05-11-2026): the CPU's load, the GPU's load and temperature, the date and time."""

from __future__ import annotations

import datetime
import subprocess
import threading
import zoneinfo

from bc250_core.sensors import DriverTool
from bc250_portal import status

AMSTERDAM = zoneinfo.ZoneInfo("Europe/Amsterdam")


ENGINE_3D = "pid_{}_luid_0x00000000_0x0000E90A_phys_0_eng_0_engtype_3D"
ENGINE_COPY = "pid_{}_luid_0x00000000_0x0000E90A_phys_0_eng_2_engtype_Copy"


def board(engines: dict | None = None, temperature: float | None = 61.0, cpu: float | None = 54.875):
    """A reader of made-up Windows readings: the CPU's (busy, total) times, the GPU's engine counters, the GPU's and
    the CPU's temperature."""
    times = [(200, 1000)]
    reader = status.Status(lambda: times[0], lambda: dict(engines or {}), lambda: temperature, lambda: cpu)
    return reader, times


THURSDAY = datetime.datetime(2026, 11, 5, 19, 44, tzinfo=AMSTERDAM)


def test_the_clock_reads_as_the_owner_wrote_it():
    assert status.clock_text(THURSDAY) == "Thursday 11/5/26 | 07:44 PM CET"
    assert status.clock_text(datetime.datetime(2026, 7, 2, 9, 5, tzinfo=AMSTERDAM)) == "Thursday 7/2/26 | 09:05 AM CEST"


def test_the_line_has_the_load_from_the_second_sample():
    reader, times = board({ENGINE_3D.format(4242): 37.0})
    assert reader.line(THURSDAY) == "CPU 55°C | GPU 37% 61°C | Thursday 11/5/26 | 07:44 PM CET"   # no load yet
    times[0] = (260, 1100)                                          # 60 busy of 100
    assert reader.line(THURSDAY) == "CPU 60% 55°C | GPU 37% 61°C | Thursday 11/5/26 | 07:44 PM CET"


def test_the_gpu_load_is_the_busiest_engine_with_its_processes_summed():
    """As Task Manager's: two processes on the 3D engine add up, the copy engine is another engine."""
    reader, _ = board({ENGINE_3D.format(1): 20.0, ENGINE_3D.format(2): 15.5, ENGINE_COPY.format(1): 30.0,
                       "an instance of another kind": 99.0})
    assert reader.gpu_load() == 35.5
    assert status.busiest_engine({ENGINE_3D.format(1): 80.0, ENGINE_3D.format(2): 70.0}) == 100.0
    assert status.busiest_engine({}) is None


def test_what_the_system_does_not_report_is_left_out():
    reader = status.Status(lambda: None, dict, lambda: None, lambda: None)
    assert reader.line(THURSDAY) == "Thursday 11/5/26 | 07:44 PM CET"
    assert reader.line(THURSDAY) == "Thursday 11/5/26 | 07:44 PM CET"
    reader, times = board({}, temperature=None, cpu=None)           # no GPU engines and no sensors: the loads only
    assert reader.loads() == ""
    times[0] = (300, 1100)
    assert reader.loads() == "CPU 100%"


def test_the_engine_counters_have_no_rate_at_the_first_read():
    counters = status.EngineCounters()
    assert counters.read() == {}


def test_the_readers_of_windows_answer_in_their_form():
    """GetSystemTimes and the temperatures, read from this machine: a value in its form, or None."""
    busy, total = status.system_times()
    assert 0 <= busy <= total
    temperature = status.gpu_temperature()
    assert temperature is None or 0 < temperature < 150


def test_the_cpus_temperature_comes_from_the_driver_now_and_then(tmp_path):
    """Issue 152: read on a thread, at most every CPU_EVERY seconds, and an old value is not shown."""
    cli, asked, now, said = tmp_path / "bc250kmd_cli.exe", [], [100.0], ["fan fan=2 rpm=1156 tsi_c=45.0 valid=1"]

    answers = threading.Event()

    def run(command, **_):
        answers.wait(5)
        asked.append(command[1:])
        return subprocess.CompletedProcess(command, 0, said[0], "")

    def after(seconds: float) -> float | None:
        now[0] += seconds
        read()
        if read.thread:
            read.thread.join(5)
        return read()

    read = status.CpuTemperature(DriverTool(cli, run), lambda: now[0])
    assert after(0) is None and not asked                   # no driver: its tool is not there
    cli.touch()
    assert read() is None                                   # the window does not wait for the first answer
    answers.set()
    assert after(0) == 45.0
    said[0] = "fan fan=2 tsi_c=51.5 valid=1"
    assert after(2) == 45.0 and asked == [["telemetry", "1", "1"]]
    assert after(4) == 51.5 and len(asked) == 2
    now[0] += 60                                            # it was minimized
    answers.clear()
    assert read() is None
    answers.set()
    read.thread.join(5)
    said[0] = "fan fan=2 tsi_c=51.5 valid=0"                # the driver says its reading is not right
    assert after(6) is None


def test_the_clock_as_the_settings_set_it():
    """The Settings page's clock (owner, 05-11-2026): 12 or 24 hours, the seconds, the board's zone, CET or UTC. The
    default reads as the clock always did."""
    at = datetime.datetime(2026, 11, 5, 19, 44, 7, tzinfo=AMSTERDAM)
    assert status.clock_text(at, status.ClockStyle()) == "Thursday 11/5/26 | 07:44 PM CET"
    assert status.clock_text(at, status.ClockStyle(hours=24)) == "Thursday 11/5/26 | 19:44 CET"
    assert status.clock_text(at, status.ClockStyle(seconds=True)) == "Thursday 11/5/26 | 07:44:07 PM CET"
    assert status.clock_text(at, status.ClockStyle(24, True, "utc")) == "Thursday 11/5/26 | 18:44:07 UTC"
    late = datetime.datetime(2026, 11, 5, 23, 30, tzinfo=datetime.timezone.utc)      # the date follows the zone
    assert status.clock_text(late, status.ClockStyle(24, False, "cet")) == "Friday 11/6/26 | 00:30 CET"
    summer = datetime.datetime(2026, 7, 2, 7, 5, tzinfo=datetime.timezone.utc)
    assert status.clock_text(summer, status.ClockStyle(24, False, "cet")) == "Thursday 7/2/26 | 09:05 CEST"
    assert set(status.ZONES) == {"local", "cet", "utc"}


def test_the_loads_without_the_clock():
    """The window samples the loads every 2 s and draws the clock every second: loads() is the line's first part."""
    reader, _ = board({ENGINE_3D.format(7): 3.0})
    assert reader.loads() == "CPU 55°C | GPU 3% 61°C"
    assert reader.line(THURSDAY, status.ClockStyle(hours=24)).endswith(" | Thursday 11/5/26 | 19:44 CET")
