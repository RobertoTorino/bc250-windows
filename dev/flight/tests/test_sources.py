# SPDX-License-Identifier: GPL-3.0-or-later
"""What Windows reports becomes one Reading, whatever the machine has: the counters of a laptop with two GPUs
(recorded on one, 07-12-2026), of a machine without GPU counters or thermal zones, and AMD's driver where it is."""

from __future__ import annotations

import sys

import pytest

from nexus_flight_recorder import sources

ENGINE = "pid_{pid}_luid_0x00000000_0x{luid}_phys_0_eng_{eng}_engtype_{kind}"
# Recorded on a laptop with an Intel and an NVIDIA GPU (two adapters, one shared-memory only) and one ACPI zone
TWO_GPUS = {
    "cpu_base": {"_Total": 2400.0}, "cpu_performance": {"_Total": 162.7}, "queue": {"": 1.0},
    "gpu_engine": {ENGINE.format(pid=10808, luid="0000E90A", eng=0, kind="3D"): 3.0,
                   ENGINE.format(pid=4120, luid="0000E90A", eng=0, kind="3D"): 4.5,
                   ENGINE.format(pid=4120, luid="0000E90A", eng=10, kind="GDI Render"): 0.0,
                   ENGINE.format(pid=6000, luid="0000ED40", eng=2, kind="VideoDecode"): 12.0},
    "gpu_dedicated": {"luid_0x00000000_0x0000E90A_phys_0": 0.0, "luid_0x00000000_0x0000ED40_phys_0": 131190784.0},
    "gpu_shared": {"luid_0x00000000_0x0000E90A_phys_0": 304615424.0, "luid_0x00000000_0x0000ED0D_phys_0": 8192.0,
                   "luid_0x00000000_0x0000ED40_phys_0": 38674432.0},
    "pagefile": {"_Total": 0.0}, "pages_in": {"": 1.0}, "disk_idle": {"_Total": 99.2},
    "zone_temp": {"\\_TZ.TZ00": 3010.0}, "zone_limit": {"\\_TZ.TZ00": 100.0},
    "process": {"_Total": 1600.0, "Idle": 1400.0, "esrv_svc": 81.9, "chrome#3": 120.5, "System": 20.1},
}


def test_a_machine_with_two_gpus():
    reading = sources.reading_from(TWO_GPUS, 17, (16340, 24, 17062), (None, None, None), 49)
    assert reading.cpu_mhz == 3905 and reading.cpu_load == 17 and reading.queue == 1
    assert reading.gpu_load == 12               # the busiest engine of either adapter: the NVIDIA's video decoder
    assert reading.gpu_temp == 49 and reading.cpu_temp is None and reading.chip_watts is None
    assert reading.vram_used == 125 and reading.shared_used == 327      # every adapter's together, in MiB
    assert reading.zone_temp == 27.9 and reading.zone_limit == 100
    assert (reading.ram_used, reading.ram_load, reading.commit_used) == (16340, 24, 17062)
    assert reading.pagefile == 0 and reading.pages_in == 1 and reading.disk_busy == 1
    assert reading.busiest == "chrome"          # Windows' "#3" left out


def test_a_machine_without_gpu_counters_or_thermal_zones():
    plain = {key: value for key, value in TWO_GPUS.items() if not key.startswith(("gpu", "zone"))}
    reading = sources.reading_from(plain, None, None, (None, None, None), None)
    assert reading.gpu_load is reading.vram_used is reading.shared_used is reading.gpu_temp is None
    assert reading.zone_temp is reading.zone_limit is reading.ram_used is reading.cpu_load is None
    assert reading.cpu_mhz == 3905


def test_nothing_read_is_an_empty_reading():
    assert sources.reading_from({}, None, None, (None, None, None), None) == sources.Reading()


def test_amd_s_driver_gives_the_temperatures_and_the_power_first():
    reading = sources.reading_from(TWO_GPUS, 30, None, (71, 63, 95), 49)
    assert (reading.cpu_temp, reading.gpu_temp, reading.chip_watts) == (71, 63, 95)


def test_the_gpu_load_adds_up_each_engine_over_the_programs():
    engines = {ENGINE.format(pid=pid, luid="00000001", eng=0, kind="3D"): 40.0 for pid in (1, 2, 3)}
    engines[ENGINE.format(pid=1, luid="00000002", eng=0, kind="3D")] = 90.0
    assert sources.gpu_load(engines) == 100     # 120 % of one engine is its whole
    engines = {ENGINE.format(pid=1, luid="00000001", eng=0, kind="3D"): 20.0,
               ENGINE.format(pid=1, luid="00000002", eng=0, kind="3D"): 45.0}
    assert sources.gpu_load(engines) == 45
    assert sources.gpu_load({}) is None and sources.gpu_load({"something else": 5.0}) is None


def test_the_busiest_program():
    assert sources.busiest({"_Total": 100.0, "Idle": 99.0}) == ""
    assert sources.busiest({"a,b": 3.0, "c": 2.0}) == "a b"
    assert sources.busiest({"steam#2": 0.0}) == ""


def test_the_cpu_load_is_the_busy_part_since_the_last_read():
    times = iter([(100, 100), (150, 250), None])
    load = sources.CpuLoad(lambda: next(times))
    assert load.read() == 75 and load.read() is None


def test_the_sources_read_once_a_second():
    class Fake:
        def __init__(self, value):
            self.value, self.closed = value, False

        def values(self):
            return self.value

        def read(self):
            return self.value

        def close(self):
            self.closed = True
    counters, amd = Fake(TWO_GPUS), Fake((None, None, None))
    asked = []
    found = sources.Sources(counters, amd, Fake(5), lambda: (1, 2, 3), lambda: asked.append(1) or 44)
    assert found.read().gpu_temp == 44 and asked == [1]
    amd.value = (60, 55, 80)
    assert found.read().gpu_temp == 55 and asked == [1]     # D3DKMT only without AMD's GPU temperature
    found.close()
    assert counters.closed and amd.closed


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' own APIs")
def test_windows_answers_without_an_administrator():
    """What any Windows has: the CPU's times, the memory, the uptime and the CPU counters. The rest depends on the
    machine, so only its shape is checked."""
    assert sources.system_times() is not None
    used, load, commit = sources.memory()
    assert used > 0 and 0 <= load <= 100 and commit > 0
    assert sources.uptime_s() > 0
    counters = sources.Counters()
    import time
    time.sleep(0.5)
    values = counters.values()
    counters.close()
    assert values.get("cpu_base") and values.get("process")
    reading = sources.reading_from(values, None, None, (None, None, None), sources.kmt_temperature())
    assert reading.cpu_mhz and reading.cpu_mhz > 0
    assert reading.gpu_temp is None or 0 < reading.gpu_temp < 130
