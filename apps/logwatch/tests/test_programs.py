# SPDX-License-Identifier: GPL-3.0-or-later
"""The logs of programs that are not ours. The lines are the ones of Windows on BC-250, 29-12-2026."""

from __future__ import annotations

import os
from datetime import datetime

import pytest

from logwatch_manager import programs, sources
from logwatch_manager.records import ERROR, INFO, WARNING, Record

NOW = datetime(2026, 12, 29, 16, 5).timestamp()
FULL_SCREEN = "Exclusive full screen mode is not available. Possible reason is that the focus was switched"


def put(path, text, time=NOW):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, (time, time))
    return path


def test_3dmark_says_why_a_test_failed(tmp_path):
    put(tmp_path / "Documents/3DMark/3DMark.log", "23:59:00.000 INFO  started\r\n16:04:31.100 ERROR workload: it stopped\r\n"
        f"Message: {FULL_SCREEN}\r\n16:04:32.000 ERROR BenchmarkRunError\r\n16:04:40.000 ERROR no website\r\n16:04:41.000 INFO cut")
    source = programs.ThreeDMark(tmp_path, {})
    first, reason, failed, website = source.poll(NOW)
    assert datetime.fromtimestamp(first.time).day == 28 and datetime.fromtimestamp(failed.time).day == 29
    assert failed.level == ERROR and failed.finding.startswith("A test failed: Exclusive full screen mode")
    assert FULL_SCREEN in reason.text and (website.level, website.finding) == (WARNING, "")
    assert source.poll(NOW) == []


def test_a_game_that_fails_shows_its_last_lines_once(tmp_path):
    put(tmp_path / "Documents/Shadow of the Tomb Raider/game.log", "\n".join(f"line {n}" for n in range(90)))
    put(tmp_path / "Documents/Shadow of the Tomb Raider/old.log", "old", NOW - 9999)
    source = programs.LastLines(tmp_path, tmp_path / "store")
    crash = Record(NOW, ERROR, "apps", "SOTTR.exe", "it crashed", "Crashed: SOTTR.exe")
    [found] = source.told([crash, crash], NOW)
    assert "line 89" in found.text and "line 49" not in found.text and "line 50" in found.text
    assert source.told([crash], NOW + 5) == []
    assert source.told([Record(NOW, INFO, "apps", "SOTTR.exe", "fine")], NOW + 99) == []


@pytest.mark.parametrize(("code", "count"), [("1603", 2), ("0", 0), ("3010", 0), ("1602", 0)])
def test_an_installer_that_fails(tmp_path, code, count):
    put(tmp_path / "AppData/Local/Temp/setup.log", "it went wrong")
    source = programs.LastLines(tmp_path, tmp_path / "store")
    found = source.told([Record(NOW, INFO, "system", "GameSetup.exe", f"GameSetup.exe ended with code {code}.")], NOW)
    assert len(found) == count
    if count:
        assert found[0].finding == "An installer failed with code 1603" and "it went wrong" in found[1].text


PART = """>>>  [{name}]\r
>>>  Section start 2026/12/24 18:45:0{n}.000\r
     dvi: {step}\r
<<<  Section end 2026/12/24 18:45:09.000\r
<<<  [Exit status: {end}]\r
"""


def test_the_drivers_windows_installs(tmp_path):
    file = put(tmp_path / "INF/setupapi.dev.log", "[Device Install Log]\r\n" + PART.format(name="ours", n=1, step="bc250kmd.sys", end="SUCCESS")
               + PART.format(name="a mouse", n=2, step="x", end="SUCCESS") + PART.format(name="a printer", n=3, step="x", end="FAILURE(0x5)")
               + ">>>  [half]\r\n>>>  Section start 2026/12/24 18:46:00.000\r\n")
    source = programs.DriverInstalls(tmp_path, tmp_path, {})
    good, bad = source.poll(NOW)
    assert (good.level, bad.level) == (INFO, ERROR) and "a printer" in bad.finding and "bc250kmd.sys" in good.text
    assert source.poll(NOW) == []
    with file.open("ab") as out:
        out.write(b"     dvi: bc250kmd\r\n<<<  [Exit status: SUCCESS]\r\n")
    [half] = source.poll(NOW)
    assert half.text.startswith("half: SUCCESS")                        # written in two goes, read as one


def test_the_gpu_drivers_installer(tmp_path):
    put(tmp_path / "bc250-windows-driver/install.log", "2026-12-24T18:45:06   screen: Mi TV\n2026-12-24T18:45:06 \n"
        "2026-12-24T18:45:07 Failed: no signature\n")
    good, bad = programs.DriverInstalls(tmp_path, tmp_path, {}).poll(NOW)
    assert (good.finding, bad.level, bad.finding) == ("", ERROR, "Failed: no signature")


def reading(**values):
    return type("R", (), {"cpu_temp": 60, "gpu_temp": 60, "gpu_load": 99, "gpu_mhz": 1800, "ram": (1, 16), **values})()


@pytest.mark.parametrize(("values", "finding"), [
    ({"gpu_temp": 95}, "The chip is too hot"), ({"gpu_mhz": 400}, "The GPU clock stays low under load"),
    ({"ram": (15.9, 16)}, "The memory is almost full"), ({"cpu_temp": None, "gpu_mhz": None, "ram": None}, "")])
def test_what_stays_wrong_is_told_once(values, finding):
    limits = sources.Limits()
    for second in range(60):
        limits.look(reading(**values), NOW + second)
    assert [record.finding for record in limits.news] == [finding] * bool(finding)
    limits.look(reading(), NOW + 60)
    limits.look(reading(**values), NOW + 61)
    assert len(limits.news) == bool(finding)                            # a moment is no news
