# SPDX-License-Identifier: GPL-3.0-or-later
"""The live values from Windows' answers: the counters' values, the CPU's times, the memory, AMD's driver, the
adapters and the NVMe drives, each faked; a value Windows does not give stays None."""

from __future__ import annotations

from bc250_core import sensors

# Counter values as PDH gives them: {counter: {instance: value}}, recorded on a laptop (07-12-2026) and trimmed
VALUES = {
    "cpu_base": {"_Total": 2400.0},
    "cpu_performance": {"_Total": 151.5},
    "gpu_engine": {"pid_1234_luid_0x00000000_0x0000F2A1_phys_0_eng_0_engtype_3D": 30.0,
                   "pid_5678_luid_0x00000000_0x0000F2A1_phys_0_eng_0_engtype_3D": 15.5,
                   "pid_1234_luid_0x00000000_0x0000F2A1_phys_0_eng_3_engtype_VideoDecode": 20.0},
    "gpu_dedicated": {"luid_0x00000000_0x0000F2A1_phys_0": 5_623_808.0,
                      "luid_0x00000000_0x0000F3B2_phys_0": 1_000_000.0},
    "net_down": {"Intel[R] Wi-Fi 6 AX201 160MHz": 1738.0, "Realtek USB GbE Family Controller": 262.0},
    "net_up": {"Intel[R] Wi-Fi 6 AX201 160MHz": 585.0, "Realtek USB GbE Family Controller": 15.0},
    "disk_read": {"_Total": 4594.9},
    "disk_write": {"_Total": 143464.1},
}


class FakeCounters:
    def __init__(self, values=None):
        self.answers = values if values is not None else VALUES
        self.closed = False

    def values(self):
        return self.answers

    def close(self):
        self.closed = True


class FakeAmd:
    def __init__(self, values=(None, None, None)):
        self.answers = values

    def read(self):
        return self.answers

    def close(self):
        pass


def test_a_reading_from_windows_answers():
    reading = sensors.reading_from(VALUES, 4, (14_608_216_064, 68_580_696_064), (None, None, None), 45,
                                   4_260_364_288, [45, 38])
    assert reading == sensors.Reading(
        cpu_load=4, cpu_mhz=3636, cpu_temp=None, gpu_load=46, gpu_temp=45, chip_watts=None,
        vram=(6_623_808, 4_260_364_288), ram=(14_608_216_064, 68_580_696_064), nvme_temp=45,
        net=(2000.0, 600.0), disk=(4594.9, 143464.1))


def test_amds_driver_comes_first():
    reading = sensors.reading_from({}, None, None, (72, 61, 95), 45, None, [])
    assert (reading.cpu_temp, reading.gpu_temp, reading.chip_watts) == (72, 61, 95)


def test_nothing_from_windows_is_all_none():
    assert sensors.reading_from({}, None, None, (None, None, None), None, None, []) == sensors.Reading()


def test_the_gpu_load_is_the_busiest_engine():
    """Task Manager's GPU: an engine's use added up over the programs, the busiest engine wins, at most 100."""
    assert sensors.gpu_load(VALUES["gpu_engine"]) == 46
    assert sensors.gpu_load({"pid_1_luid_0x0_0x1_phys_0_eng_0_engtype_3D": 70.0,
                             "pid_2_luid_0x0_0x1_phys_0_eng_0_engtype_3D": 60.0}) == 100
    assert sensors.gpu_load({}) is None


def test_the_cpu_load_needs_two_readings():
    times = iter([(1000, 1000), (1750, 1250), None])
    load = sensors.CpuLoad(lambda: next(times))
    assert load.read() == 25                                    # 250 busy of 1000
    assert load.read() is None


def test_sensors_reads_each_once_a_second():
    calls = []
    found = sensors.Sensors(FakeCounters(), FakeAmd(), sensors.CpuLoad(lambda: None),
                            ram=lambda: (1, 2), kmt=lambda: calls.append("kmt") or 51,
                            vram=lambda: calls.append("vram") or 4_000_000_000, nvme=lambda: [40])
    first = found.read()
    found.read()
    assert first.gpu_temp == 51 and first.vram == (6_623_808, 4_000_000_000) and first.nvme_temp == 40
    assert calls == ["vram", "kmt", "kmt"]                      # the adapters' memory once, the temperature each read
    found.close()
    assert found.counters.closed


def test_the_network_of_one_interface():
    found = sensors.Sensors(FakeCounters(), FakeAmd(), sensors.CpuLoad(lambda: None),
                            ram=lambda: None, kmt=lambda: None, vram=lambda: None, nvme=lambda: [])
    assert found.interfaces() == ["Intel[R] Wi-Fi 6 AX201 160MHz", "Realtek USB GbE Family Controller"]
    assert found.read().net == (2000.0, 600.0)                  # every adapter
    found.interface = "Realtek USB GbE Family Controller"
    assert found.read().net == (262.0, 15.0)
    found.interface = "Unplugged adapter"
    assert found.read().net is None


def test_no_kmt_call_when_amds_driver_has_the_gpu_temperature():
    found = sensors.Sensors(FakeCounters({}), FakeAmd((None, 60, None)), sensors.CpuLoad(lambda: None),
                            ram=lambda: None, kmt=lambda: 1 / 0, vram=lambda: None, nvme=lambda: [])
    assert found.read().gpu_temp == 60


def test_windows_own_readers_answer_on_windows():
    """On Windows every reader answers without an administrator: values where the machine has them, else None."""
    import sys
    if sys.platform != "win32":
        return
    assert isinstance(sensors.nvme_temperatures(), list)
    assert sensors.memory() is not None and sensors.system_times() is not None
    reader = sensors.Sensors()
    assert isinstance(reader.read(), sensors.Reading)
    reader.close()
