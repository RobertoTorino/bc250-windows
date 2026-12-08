# SPDX-License-Identifier: GPL-3.0-or-later
"""The System log's faults: the query's JSON as one recorded on a laptop (07-12-2026), each fault once, at 6008's
time of the shutdown when it has one."""

from __future__ import annotations

import base64
import datetime
import json
import struct
import subprocess

from nexus_flight_recorder import faults


def systemtime(*when: int) -> bytes:
    year, month, day, hour, minute, second = when
    return struct.pack("<8H", year, month, 2, day, hour, minute, second, 89)


# 6008's data: the local time, then the same in UTC, as Windows wrote it for a shutdown at 02:40:49
DATA = base64.b64encode(systemtime(2026, 12, 1, 2, 40, 49) + systemtime(2026, 12, 1, 1, 40, 49) + bytes(32)).decode()
RECORDED = json.dumps([
    {"logged": "2026-12-01T11:06:25", "id": 41, "data": ""},
    {"logged": "2026-12-01T11:06:39", "id": 6008, "data": DATA},
    {"logged": "2026-11-30T10:20:40", "id": 41, "data": ""},
    {"logged": "2026-11-30T10:20:41", "id": 1001, "data": ""},
])


def test_one_fault_per_start_at_the_shutdown_s_own_time():
    found = faults.parse(RECORDED)
    assert found == [faults.Fault(datetime.datetime(2026, 12, 1, 2, 40, 49), "Unexpected shutdown", True),
                     faults.Fault(datetime.datetime(2026, 11, 30, 10, 20, 40), "Stop error", False)]


def test_one_event_alone_and_nothing():
    alone = json.dumps({"logged": "2026-12-01T11:06:25", "id": 41, "data": ""})     # PowerShell's single object
    assert faults.parse(alone) == [faults.Fault(datetime.datetime(2026, 12, 1, 11, 6, 25), "Unexpected shutdown",
                                                False)]
    assert faults.parse("") == faults.parse("[]") == faults.parse("not json") == []
    assert faults.parse(json.dumps([{"id": 41}, {"logged": "soon", "id": 41}])) == []


def test_a_6008_without_its_time_counts_from_when_it_was_logged():
    events = json.dumps([{"logged": "2026-12-01T11:06:39", "id": 6008, "data": "AAAA"}])
    assert faults.parse(events)[0].when == datetime.datetime(2026, 12, 1, 11, 6, 39)


def test_read_runs_one_powershell_query(monkeypatch):
    monkeypatch.setattr(faults.platform, "WINDOWS", True)
    asked = []

    def run(argv, **options):
        asked.append(argv)
        return subprocess.CompletedProcess(argv, 0, RECORDED + "\n", "")
    assert len(faults.read(run)) == 2 and asked[0][0] == "powershell.exe" and "-EncodedCommand" in asked[0]
    assert faults.read(lambda argv, **o: subprocess.CompletedProcess(argv, 1, "", "denied")) == []

    def fails(argv, **options):
        raise OSError("no powershell")
    assert faults.read(fails) == []
