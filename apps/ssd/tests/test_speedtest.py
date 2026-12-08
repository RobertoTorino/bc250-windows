# SPDX-License-Identifier: GPL-3.0-or-later
"""The speed test: where its file goes, that it measures and deletes the file, and when it cannot run."""

from __future__ import annotations

from collections import namedtuple
import pytest

from ssd_check import speedtest


def test_the_apps_folder_when_it_is_on_the_drive(tmp_path):
    data = tmp_path / "Users" / "user" / "AppData" / "Local" / "bc250-windows-suite" / "win-ssd-check"
    mounts = [str(tmp_path / "Mount"), str(tmp_path)]
    assert speedtest.folder_for(mounts, data) == data


def test_else_a_writable_mount_path_and_none_unmounted(tmp_path):
    second = tmp_path / "D"
    second.mkdir()
    data = tmp_path / "C" / "data"
    assert speedtest.folder_for([str(second)], data) == second
    assert speedtest.folder_for([], data) is None


def test_the_default_folder_is_the_apps_own(tmp_path):
    """LOCALAPPDATA is a temp folder (conftest): the test file goes in the suite's folder for the app."""
    folder = speedtest.folder_for([str(tmp_path)])
    assert folder == tmp_path / "data" / "bc250-windows-suite" / "win-ssd-check"


def test_it_measures_and_leaves_nothing_behind(tmp_path):
    read, write = speedtest.measure(tmp_path / "test", size=4 << 20, block=1 << 20)
    assert read > 0 and write > 0
    assert list((tmp_path / "test").iterdir()) == []


def test_a_slow_drive_stops_at_the_limit(tmp_path):
    ticks = iter(range(1000))
    read, write = speedtest.measure(tmp_path, size=64 << 20, block=1 << 20, limit=2.5,
                                    clock=lambda: next(ticks))
    assert write == pytest.approx(2 * (1 << 20) / 1e6 / 4)      # two blocks before the 2.5 s, flushed at tick 4
    assert not (tmp_path / speedtest.NAME).exists()


def test_not_enough_space_or_no_folder(tmp_path, monkeypatch):
    usage = namedtuple("usage", "total used free")
    with monkeypatch.context() as patch:
        patch.setattr(speedtest.shutil, "disk_usage", lambda path: usage(10, 9, 1 << 20))
        with pytest.raises(speedtest.SpeedError, match="Not enough free space"):
            speedtest.measure(tmp_path, size=1 << 20)
    blocked = tmp_path / "file"
    blocked.write_text("")
    with pytest.raises(speedtest.SpeedError, match="cannot be used"):
        speedtest.measure(blocked / "sub", size=1 << 20)
