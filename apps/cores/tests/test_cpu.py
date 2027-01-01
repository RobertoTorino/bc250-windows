# SPDX-License-Identifier: GPL-3.0-or-later
"""What the test reads of the processor and Windows: the core of each thread, the temperature from the GPU driver,
the hardware error events, the restart, and a load pinned to chosen threads. The tools' output is faked here. The
pinned load runs a real Python child on thread 0, which every machine has."""

from __future__ import annotations

import sys

import pytest

from bc250_core import kmd
from core_unlock import cpu

# The real functions, taken before the conftest swaps them for fakes in every test.
CPU_TEMP, WHEA_EVENTS, RESTART = cpu.cpu_temp, cpu.whea_events, cpu.restart

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class Done:
    def __init__(self, stdout="", returncode=0):
        self.stdout, self.returncode = stdout, returncode


def test_the_cores_of_the_threads():
    """The owner's board unlocked: 16 threads, 2 per core. Threads 6 and 7 are core 3, 14 and 15 core 7."""
    cores = cpu.thread_cores(lambda: [c for c in range(8) for _ in range(2)])
    assert cpu.core_threads(cores, 3) == [6, 7] and cpu.core_threads(cores, 7) == [14, 15]
    assert cpu.online_core_ids(cores) == list(range(8))
    assert cpu.mask([14, 15]) == 0xC000 and cpu.thread_list([6, 7]) == "6,7"


def test_no_core_ids_count_as_not_read():
    def broken():
        raise OSError("no CPUID")
    assert cpu.thread_cores(lambda: [0] * 12) == []
    assert cpu.thread_cores(broken) == []


def test_the_temperature_comes_from_the_driver_itself():
    """Issue 313: the driver's hardware monitor is asked directly, without the driver's tool."""
    class Asked:
        answer = kmd.Monitor(47.25, 43.0)

        def monitor(self):
            return self.answer
    asked = Asked()
    assert CPU_TEMP(asked) == 47
    asked.answer = kmd.Monitor(None, None)          # no reading
    assert CPU_TEMP(asked) == 0
    asked.answer = None                             # no driver
    assert CPU_TEMP(asked) == 0


def test_whea_events_are_one_line_each():
    out = ("Event[0]:\n  Log Name: System\n  Source: Microsoft-Windows-WHEA-Logger\n  Date: 2026-12-10T10:00:01.000\n"
           "  Event ID: 19\n  Level: Warning\nEvent[1]:\n  Date: 2026-12-10T10:00:05.000\n  Event ID: 18\n"
           "  Level: Error\n")
    seen = []
    lines = WHEA_EVENTS(0, lambda argv, **k: (seen.append(argv), Done(out))[1])
    assert lines == ["2026-12-10T10:00:01.000 WHEA event 19 (Warning)",
                     "2026-12-10T10:00:05.000 WHEA event 18 (Error)"]
    assert seen[0][:3] == ["wevtutil", "qe", "System"] and cpu.WHEA in seen[0][3]
    assert "1970-01-01T00:00:00.000Z" in seen[0][3]
    assert WHEA_EVENTS(0, lambda argv, **k: Done("")) == []


def test_restart_says_when_windows_refused():
    calls = []
    assert RESTART(lambda argv, **k: (calls.append(argv), Done(returncode=0))[1]) is True
    assert calls == [["shutdown", "/r", "/t", "0"]]
    assert RESTART(lambda argv, **k: Done(returncode=1190)) is False


AFFINITY = ("import ctypes; k = ctypes.windll.kernel32; a = ctypes.c_size_t(); s = ctypes.c_size_t(); "
            "k.GetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.byref(a), ctypes.byref(s)); print(a.value)")


def test_a_pinned_load_runs_on_its_threads_only(tmp_path):
    log = tmp_path / "load.log"
    load = cpu.PinnedLoad([sys.executable, "-c", AFFINITY], [0], tmp_path, log)
    assert load.close() == 0
    assert log.read_text().strip() == "1"


def test_stop_ends_the_load(tmp_path):
    load = cpu.PinnedLoad([sys.executable, "-c", "import time; time.sleep(60)"], [0], tmp_path, tmp_path / "l.log")
    assert load.poll() is None
    load.stop()
    assert load.close() == 1


def test_a_missing_program_raises(tmp_path):
    with pytest.raises(OSError):
        cpu.PinnedLoad([str(tmp_path / "missing.exe")], [0], tmp_path, tmp_path / "l.log")
