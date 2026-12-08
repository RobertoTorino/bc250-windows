# SPDX-License-Identifier: GPL-3.0-or-later
"""The recordings read back: the days, the minutes around a time, the last minutes, and the line before a fault."""

from __future__ import annotations

import datetime

from nexus_flight_recorder import reader


def stat(window, name):
    return next(s for s in window.stats if s.name == name)


def test_days_newest_first(recordings):
    (recordings / "recorder.log.csv").write_text("", encoding="utf-8")
    assert reader.days(recordings) == ["2026-11-27", "2026-11-26"]


def test_the_minutes_around_a_time(recordings):
    window = reader.around("2026-11-27", (0, 46), recordings)
    assert (window.start, window.end, window.lines) == ("00:41:00", "00:51:00", 601)
    clock = stat(window, "CPU clock")
    assert (clock.last, clock.low, clock.high) == (4100, 2400, 4100) and clock.text(clock.last) == "4100 MHz"
    assert window.busiest[0] == ("game", 301) and window.boots == 2
    assert stat(window, "CPU temperature").last is None         # not on this machine


def test_the_last_minutes_read_only_the_end_of_the_file(recordings, monkeypatch):
    window = reader.around("2026-11-27", None, recordings)
    assert (window.start, window.end, window.lines) == ("00:43:00", "00:52:59", 600)
    monkeypatch.setattr(reader, "TAIL_BYTES", 2000)
    window = reader.around("2026-11-27", None, recordings)
    assert 0 < window.lines < 60 and window.end == "00:52:59"
    assert reader.around("", None, recordings).lines == 0
    assert reader.around("2026-11-26", None, recordings).lines == 0


def test_the_line_before_a_fault(recordings):
    assert reader.last_before(datetime.datetime(2026, 11, 27, 0, 46, 30), recordings) == ("2026-11-27", "00:46:30")
    assert reader.last_before(datetime.datetime(2026, 11, 27, 9, 0), recordings) == ("2026-11-27", "00:52:59")
    assert reader.last_before(datetime.datetime(2026, 11, 28, 0, 1), recordings) == ("2026-11-27", "00:52:59")
    assert reader.last_before(datetime.datetime(2026, 11, 27, 0, 10), recordings) is None


def test_typed_times():
    assert reader.parse_time("00:46") == (0, 46) and reader.parse_time("9.05") == (9, 5)
    assert reader.parse_time("24:00") is None and reader.parse_time("soon") is None
    assert reader.size_text(3 << 20) == "3.0 MB" and reader.size_text(5000) == "4 KB"
