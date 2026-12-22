# SPDX-License-Identifier: GPL-3.0-or-later
"""processes: finding a program's processes in Windows' list and ending them with everything under them. The list
is given here, so the tests run on any system."""

from __future__ import annotations

import subprocess

from bc250_core import processes


def _list(table: dict[int, tuple[str, int]]):
    """A snapshot of *table*: pid -> (program name, parent pid)."""
    return lambda: [(pid, parent, name) for pid, (name, parent) in table.items()]


def _named(name: str):
    return lambda program, _pid: program.lower() == name


def test_find_gives_only_the_programs_processes():
    take = _list({10: ("xenia_canary.exe", 1), 11: ("Xenia_Canary.exe", 1), 12: ("explorer.exe", 1)})
    assert processes.find(_named("xenia_canary.exe"), take) == [10, 11]
    assert processes.find(_named("rpcs3.exe"), take) == []


def test_find_gives_nothing_when_windows_gives_no_list():
    def no_list():
        raise OSError("no snapshot")
    assert processes.find(_named("xenia_canary.exe"), no_list) == []
    assert processes.tree([10], no_list) == [10]


def test_tree_lists_children_before_their_parents():
    take = _list({10: ("xenia_canary.exe", 1), 20: ("crashpad.exe", 10), 30: ("helper.exe", 20),
                  40: ("explorer.exe", 1)})
    assert processes.tree([10], take) == [30, 20, 10]
    assert processes.tree([10, 20], take) == [30, 20, 10]          # each process once


def test_tree_survives_the_process_that_is_its_own_parent():
    """Windows' idle process (0) names itself as its parent."""
    take = _list({0: ("[System Process]", 0), 4: ("System", 0), 10: ("xenia_canary.exe", 4)})
    assert processes.tree([0], take) == [10, 4, 0]


def test_end_ends_the_program_and_what_it_started():
    take = _list({10: ("xenia_canary.exe", 1), 20: ("crashpad.exe", 10), 40: ("explorer.exe", 1)})
    ended = []
    assert processes.end([10], take, kill=ended.append) == [20, 10]
    assert ended == [20, 10]


def test_end_passes_over_a_process_that_is_gone_or_not_ours():
    take = _list({10: ("xenia_canary.exe", 1), 20: ("gone.exe", 10), 30: ("system.exe", 10)})

    def kill(pid):
        if pid == 20:
            raise ProcessLookupError(pid)
        if pid == 30:
            raise PermissionError(pid)

    assert processes.end([10], take, kill=kill) == [10]


def test_end_of_nothing_sends_nothing():
    take = _list({40: ("explorer.exe", 1)})
    assert processes.end([], take, kill=lambda pid: (_ for _ in ()).throw(AssertionError)) == []


def test_start_starts_the_game_by_itself_without_input_or_console():
    calls = []
    processes.start(["C:/emu/xenia_canary.exe", "--fullscreen=true", "D:/Games/Halo.iso"],
                    popen=lambda command, **options: calls.append((command, options)))
    command, options = calls[0]
    assert command == ["C:/emu/xenia_canary.exe", "--fullscreen=true", "D:/Games/Halo.iso"]
    assert options["stdin"] == options["stdout"] == options["stderr"] == subprocess.DEVNULL
    assert options["creationflags"] == processes.DETACHED | processes.NEW_GROUP
    assert "start_new_session" not in options
    assert "cwd" not in options


def test_start_starts_in_the_folder_given():
    calls = []
    processes.start(["C:/emu/shadPS4.exe", "-b"], popen=lambda command, **options: calls.append(options), cwd="C:/shad")
    assert calls[0]["cwd"] == "C:/shad"


def test_the_list_is_windows_own(monkeypatch):
    """Off Windows there is no snapshot: OSError, which find() turns into no processes."""
    import ctypes
    if not hasattr(ctypes, "WinDLL"):
        try:
            processes.snapshot()
        except OSError:
            pass
        else:
            raise AssertionError("snapshot() answered off Windows")
        assert processes.find(lambda _name, _pid: True) == []
