# SPDX-License-Identifier: GPL-3.0-or-later
"""The recorder writes a line per second into a file per day, keeps the newest 7 days and stops when asked. On
Windows the real one runs once, as the window starts it, under its own names: the test stops it and leaves nothing
running."""

from __future__ import annotations

import csv
import datetime
import subprocess
import sys
import time
import uuid

import pytest

from nexus_flight_recorder import control, recorder, sources


def test_a_line_has_every_column():
    reading = sources.Reading(cpu_load=12, zone_temp=27.9, busiest="game")
    line = recorder.row(reading, datetime.datetime(2026, 12, 7, 0, 46, 5), "2026-12-07 00:01")
    assert len(line) == len(recorder.COLUMNS) and recorder.COLUMNS[:3] == ("time", "boot", "cpu_load")
    found = dict(zip(recorder.COLUMNS, line))
    assert found["time"] == "00:46:05" and found["cpu_load"] == "12" and found["zone_temp"] == "27.9"
    assert found["busiest"] == "game" and found["cpu_temp"] == ""


def test_the_boot_is_when_windows_started():
    now = datetime.datetime(2026, 12, 7, 12, 13, 50)
    assert recorder.boot_text(now, 38404) == "2026-12-07 01:33"
    assert recorder.boot_text(now, None) == ""


def test_a_file_per_day_and_the_newest_seven_kept(tmp_path):
    for day in range(1, 9):
        (tmp_path / f"2026-11-{day:02d}.csv").write_text("time\n", encoding="utf-8")
    (tmp_path / "notes.csv").write_text("mine\n", encoding="utf-8")
    moments = iter([datetime.datetime(2026, 11, 9, 23, 59, 59, 900000), datetime.datetime(2026, 11, 9, 23, 59, 59, 950000),
                    datetime.datetime(2026, 11, 10, 0, 0, 0, 10000), datetime.datetime(2026, 11, 10, 0, 0, 0, 20000)])
    waits = []

    def stop(seconds):
        waits.append(seconds)
        return len(waits) == 2
    lines = recorder.record(tmp_path, lambda: sources.Reading(cpu_load=5), stop, "boot", now=lambda: next(moments),
                            monotonic=lambda: 0.0)
    assert lines == 2 and 0.05 <= waits[0] <= 0.06
    assert sorted(p.name for p in tmp_path.glob("2026-*.csv"))[0] == "2026-11-04.csv"
    assert len(list(tmp_path.glob("2026-*.csv"))) == 7 and (tmp_path / "notes.csv").is_file()
    for day, time_text in (("2026-11-09", "23:59:59"), ("2026-11-10", "00:00:00")):
        rows = list(csv.DictReader((tmp_path / f"{day}.csv").open(encoding="utf-8")))
        assert [(r["time"], r["boot"], r["cpu_load"]) for r in rows] == [(time_text, "boot", "5")]


@pytest.mark.skipif(sys.platform != "win32", reason="the recorder is a Windows process")
def test_the_real_recorder_starts_once_and_stops_when_asked():
    names = f"-test-{uuid.uuid4().hex[:8]}"
    command = control.argv(names)
    command[0] = sys.executable                 # the test's python, so a failure shows its output
    process = subprocess.Popen(command, cwd=recorder.SCRIPT.parent, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 30
        while not control.running(names) and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.1)
        assert control.running(names), process.stdout.read().decode(errors="replace") if process.poll() else ""
        assert subprocess.run(command, timeout=30).returncode == 0      # a second one leaves at once
        deadline = time.monotonic() + 30
        while not list(recorder.out_folder().glob("*.csv")) and time.monotonic() < deadline:
            time.sleep(0.2)
        time.sleep(2.5)
        assert control.since(recorder.out_folder())
        assert '"code"' in (recorder.out_folder() / recorder.STATE).read_text(encoding="utf-8")
        assert control.current(recorder.out_folder())
        assert control.stop(names)
        assert process.wait(timeout=15) == 0 and not control.running(names)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    rows = list(csv.DictReader(next(recorder.out_folder().glob("*.csv")).open(encoding="utf-8")))
    assert len(rows) >= 2 and len({r["time"] for r in rows}) == len(rows)
    assert rows[-1]["boot"] and rows[-1]["ram_used"] and rows[-1]["cpu_mhz"]
    assert not (recorder.out_folder() / recorder.STATE).exists()
    log = (recorder.out_folder() / recorder.LOG).read_text(encoding="utf-8")
    assert "Recording started" in log and "Recording stopped" in log
