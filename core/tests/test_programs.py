# SPDX-License-Identifier: GPL-3.0-or-later
"""What is open before a game: whole programs with their memory, and which of them can close."""

from __future__ import annotations

import sys

import pytest

from bc250_core import programs
from bc250_core.full import before
from bc250_core.processes import Detail


def process(pid: int, name: str, parent: int = 1, megabytes: int = 0, created: int = 0) -> Detail:
    return Detail(pid, parent, name, created or pid, megabytes << 20, False)


OPEN = [process(1, "explorer.exe", 0, 300),
        process(10, "msedge.exe", 1, 100), process(11, "msedge.exe", 10, 250),
        process(20, "steam.exe", 1, 60), process(21, "steamwebhelper.exe", 20, 90),
        process(30, "editor.exe", 1, 900), process(31, "small.exe", 1, 20), process(32, "nowindow.exe", 1, 500),
        process(40, "terminal.exe", 1, 400), process(41, "python.exe", 40, 80)]
SEEN = {1, 10, 30, 31, 40}


def found():
    return programs.programs(OPEN, SEEN, lambda _pid: "", own=41)


def test_a_program_is_all_its_processes_and_the_largest_comes_first():
    assert [(one.name, one.megabytes, one.closes) for one in found()] == [
        ("Editor", 900, False), ("Microsoft Edge", 350, True), ("Steam", 150, True)]


def test_the_desktop_and_what_this_app_was_started_from_are_never_listed():
    assert not {"explorer.exe", "terminal.exe", "python.exe", "nowindow.exe"} & {one.key for one in found()}


def test_an_old_number_is_no_parent():
    """Windows gives a number again: a program that came later did not start this one."""
    listed = [process(10, "msedge.exe", 1, 100, created=50), process(60, "other.exe", 10, 700, created=5)]
    one, = programs.programs(listed, set(), lambda _pid: "", own=0)
    assert one.megabytes == 100


def test_only_a_browser_or_a_launcher_is_a_reason_to_ask():
    assert before.worth_asking(found()) and not before.worth_asking(found()[:1])


def test_the_line_names_the_large_ones():
    assert programs.text(found()) == "Uses memory now: Editor 0.9 GB, Microsoft Edge 0.3 GB."
    assert programs.text([]) == ""


def test_a_program_is_open_while_one_of_its_processes_is():
    edge = found()[1]
    assert programs.still_open([edge], [process(11, "msedge.exe")]) == [edge]
    assert programs.still_open([edge], [process(11, "another.exe")]) == []


def test_only_a_launcher_other_than_steam_is_ended():
    ended = []
    galaxy = programs.Program("galaxyclient.exe", "GOG Galaxy", True, 100, [70, 71])
    programs.end_launchers([*found(), galaxy], ended.append)
    assert ended == [[70, 71]]


def test_the_log_has_every_program_once_with_all_its_memory():
    assert programs.sizes(OPEN, least=80) == [("editor.exe", 900), ("nowindow.exe", 500), ("terminal.exe", 400),
                                              ("msedge.exe", 350), ("explorer.exe", 300), ("steamwebhelper.exe", 90),
                                              ("python.exe", 80)]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' own services")
def test_windows_gives_the_services_that_run():
    assert "RpcSs" in programs.services()
