# SPDX-License-Identifier: GPL-3.0-or-later
"""The live values from Windows' answers: the counters' values, the CPU's times, the memory, AMD's driver, the
adapters, the NVMe drives and the board's driver, each faked; a value Windows does not give stays None."""

from __future__ import annotations

from bc250_core import kmd, sensors

# Counter values as PDH gives them: {counter: {instance: value}}, recorded on a laptop (07-12-2026) and trimmed
VALUES = {
    "cpu_base": {"_Total": 2400.0},
    "cpu_performance": {"_Total": 151.5},
    "gpu_engine": {"pid_1234_luid_0x00000000_0x0000F2A1_phys_0_eng_0_engtype_3D": 30.0,
                   "pid_5678_luid_0x00000000_0x0000F2A1_phys_0_eng_0_engtype_3D": 15.5,
                   "pid_1234_luid_0x00000000_0x0000F2A1_phys_0_eng_3_engtype_VideoDecode": 20.0},
    "gpu_dedicated": {"luid_0x00000000_0x0000F2A1_phys_0": 5_623_808.0,
                      "luid_0x00000000_0x0000F3B2_phys_0": 1_000_000.0},
    "gpu_shared": {"luid_0x00000000_0x0000F2A1_phys_0": 2_000_000.0},
    "net_down": {"Intel[R] Wi-Fi 6 AX201 160MHz": 1738.0, "Realtek USB GbE Family Controller": 262.0},
    "net_up": {"Intel[R] Wi-Fi 6 AX201 160MHz": 585.0, "Realtek USB GbE Family Controller": 15.0},
    "disk_read": {"_Total": 4594.9},
    "disk_write": {"_Total": 143464.1},
}
# bc250kmd_cli.exe's answers on the board (15-12-2026), trimmed
TELEMETRY = [
    "dpm version=0x000700D8 flags=0x2787 temperature_c=49.6 gfx_mhz=500 busy_pct=0.0 avg_pct=0.6 src=grbm "
    "submit_pct=0.0 power_w=53.3 power_avg_w=37.5",
    "fan fan=2 rpm=1166 turning=1/5 answered=5/5 duty_pct=50 duty_proven=0 mode=0xE0 engine=0x60 tsi_c=48.0 "
    "board_c=44.0 age_ms=610 fresh=1 valid=1 stopped=0 reason=ok samples=68951 errors=0 retries=0 refusals=0",
    "vram segments=4 local_resident_mb=374 local_limit_mb=7904 dedicated_mb=7904 aperture_resident_mb=165",
]
DPM = [
    "driver 0x000700D8, requested dpm, reason none, generation 27912608, ticks 2209309, uptime 141996270 ms",
    "idle: 500 MHz (now) after 3000 ms under 2 permille busy; entries 30 exits 29 refusals 0, 68197850 ms at the point",
    "smu metrics: ok, 68982 tables, 2 failures, last 702 ms ago: gfx 824 mV no clock 45.75 C, soc 1224 mV 45.75 C, "
    "throttler 0x0000",
    "08:07:37.072 dpm  500 MHz  820 mV (SMU  500 MHz VID 116)  49.6 C busy   0.0% avg   0.4% want 1000 cap 2000",
]
BOARD = sensors.DriverValues(gpu_mhz=500, gpu_mv=824, gpu_temp=49.6, chip_watts=53.3, cpu_temp=48.0,
                             fans=(sensors.Fan("Fan 2", 1166),), board_temp=44.0)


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


class FakeDriver:
    def __init__(self, values=sensors.DriverValues()):
        self.answers = values
        self.closed = False

    def read(self):
        return self.answers

    def close(self):
        self.closed = True


class FakeRun:
    """subprocess.run for the driver's tool: its answer to each command."""

    def __init__(self, answers, returncode=0):
        self.answers, self.returncode = answers, returncode
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append(args[1:])
        import subprocess
        return subprocess.CompletedProcess(args, self.returncode, "\n".join(self.answers[args[1]]), "")


def test_a_reading_from_windows_answers():
    reading = sensors.reading_from(VALUES, 4, (14_608_216_064, 68_580_696_064), (None, None, None), 45,
                                   4_260_364_288, [45, 38])
    assert reading == sensors.Reading(
        cpu_load=4, cpu_mhz=3636, cpu_temp=None, gpu_load=45.5, gpu_temp=45, chip_watts=None,
        vram=(6_623_808, 4_260_364_288), ram=(14_608_216_064, 68_580_696_064), nvme_temp=45,
        net=(2000.0, 600.0), disk=(4594.9, 143464.1))


def test_amds_driver_comes_first():
    reading = sensors.reading_from({}, None, None, (72, 61, 95), 45, None, [])
    assert (reading.cpu_temp, reading.gpu_temp, reading.chip_watts) == (72, 61, 95)


def test_the_boards_driver_fills_what_amds_driver_does_not():
    reading = sensors.reading_from({}, None, None, (None, None, None), 45, None, [], driver=BOARD)
    assert (reading.cpu_temp, reading.gpu_temp, reading.chip_watts) == (48.0, 49.6, 53.3)
    assert (reading.gpu_mhz, reading.gpu_mv, reading.fans) == (500, 824, (sensors.Fan("Fan 2", 1166),))
    assert reading.fan == sensors.Fan("Fan 2", 1166) and reading.board_temp == 44.0
    reading = sensors.reading_from({}, None, None, (72, 61, 95), 45, None, [], driver=BOARD)
    assert (reading.cpu_temp, reading.gpu_temp, reading.chip_watts) == (72, 61, 95)


def test_the_drivers_answers():
    assert sensors.driver_values(TELEMETRY, DPM) == BOARD


def test_an_smu_voltage_with_a_clock():
    assert sensors.driver_values([], ["smu metrics: ok, last 9 ms ago: gfx 1010 mV 1500 MHz 61.00 C"]).gpu_mv == 1010


def test_a_fan_line_the_driver_marks_not_valid_is_no_fan():
    lines = [ln.replace("valid=1", "valid=0") if ln.startswith("fan ") else ln for ln in TELEMETRY]
    found = sensors.driver_values(lines, [])
    assert found.fans == () and found.cpu_temp is None and found.board_temp is None and found.gpu_mhz == 500


def test_the_gpus_own_watts():
    """The dpm line's gfx part, in the form Win Game Benchmark's recorded answer has it."""
    line = "08:07:37.072 dpm 1500 MHz  900 mV (SMU 1500 MHz VID 100)  60.0 C power  36.0 W avg  34.1 W (gfx  7.2 W soc  2.0 W)"
    assert sensors.gpu_watts([*DPM, line]) == 7.2 and sensors.gpu_watts(DPM) is None
    assert sensors.driver_values(TELEMETRY, [*DPM, line]).gpu_watts == 7.2


def test_the_gpus_memory_is_its_own_and_what_it_takes_of_the_ram():
    found = sensors.Sensors(FakeCounters(), FakeAmd(), sensors.CpuLoad(lambda: None), ram=lambda: None,
                            kmt=lambda: None, vram=lambda: None, nvme=lambda: [],
                            driver=FakeDriver(sensors.DriverValues(gpu_watts=7.2)))
    assert found.gpu_memory() == 8_623_808 and found.gpu_watts() == 7.2
    assert sensors.gpu_memory({"gpu_dedicated": {"a": 5.0}}) == 5 and sensors.gpu_memory({}) is None


def test_the_fields_stand_in_bc250_bazzites_order_with_the_boards_own_last():
    import dataclasses
    assert [field.name for field in dataclasses.fields(sensors.Reading)] == [
        "cpu_load", "cpu_mhz", "cpu_temp", "gpu_load", "gpu_mhz", "chip_watts", "gpu_mv", "gpu_temp", "vram", "ram",
        "nvme_temp", "net", "disk", "fans", "board_temp"]


def test_no_answer_from_the_driver_is_all_none():
    assert sensors.driver_values([], []) == sensors.DriverValues()


def test_the_driver_is_asked_directly_without_its_tool():
    """The values of core's kmd as the rows show them (owner, 01-01-2027). Without the board's driver all are None."""
    class Asked:
        closed = False

        def governor(self):
            return kmd.Governor(0x000700D8, 500, 46.75, 0.0, 824, 1218, 39.337, 7.182, 6.667)

        def monitor(self):
            return kmd.Monitor(46.0, 43.5, ((2, 1170),))

        def close(self):
            self.closed = True
    asked = Asked()
    reader = sensors.DriverReader(asked)
    assert reader.read() == sensors.DriverValues(gpu_mhz=500, gpu_mv=824, gpu_temp=46.75, chip_watts=39.337, cpu_temp=46.0,
                                                 fans=(sensors.Fan("Fan 2", 1170),), gpu_watts=7.182, board_temp=43.5)
    reader.close()
    assert asked.closed
    Asked.governor = Asked.monitor = lambda self: None
    assert sensors.DriverReader(Asked()).read() == sensors.DriverValues()


def test_the_driver_tool_asks_at_the_first_read_and_then_on_its_thread(tmp_path):
    cli = tmp_path / "bc250kmd_cli.exe"
    cli.write_bytes(b"")
    run = FakeRun({"telemetry": TELEMETRY, "dpm": DPM})
    tool = sensors.DriverTool(cli, run, interval=60)
    assert tool.read() == BOARD
    assert run.calls == [["telemetry", "1", "1"], ["dpm"]]
    assert tool.read() == BOARD and len(run.calls) == 2         # the thread waits a minute here
    tool.close()


def test_the_driver_tool_without_the_tool_or_with_a_failure(tmp_path):
    run = FakeRun({"telemetry": TELEMETRY, "dpm": DPM})
    assert sensors.DriverTool(tmp_path / "missing.exe", run).read() == sensors.DriverValues()
    assert run.calls == []
    cli = tmp_path / "bc250kmd_cli.exe"
    cli.write_bytes(b"")
    failing = sensors.DriverTool(cli, FakeRun({"telemetry": TELEMETRY, "dpm": DPM}, returncode=1), interval=60)
    assert failing.read() == sensors.DriverValues()
    failing.close()


def test_nothing_from_windows_is_all_none():
    reading = sensors.reading_from({}, None, None, (None, None, None), None, None, [])
    assert reading == sensors.Reading()
    assert reading.fans == () and reading.fan is None


def test_the_gpu_load_is_the_busiest_engine():
    """Task Manager's GPU: an engine's use added up over the programs, the busiest engine wins, at most 100."""
    assert sensors.gpu_load(VALUES["gpu_engine"]) == 45.5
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
                            vram=lambda: calls.append("vram") or 4_000_000_000, nvme=lambda: [40],
                            driver=FakeDriver())
    first = found.read()
    found.read()
    assert first.gpu_temp == 51 and first.vram == (6_623_808, 4_000_000_000) and first.nvme_temp == 40
    assert calls == ["vram", "kmt", "kmt"]                      # the adapters' memory once, the temperature each read
    found.close()
    assert found.counters.closed and found.driver.closed


def test_the_network_of_one_interface():
    found = sensors.Sensors(FakeCounters(), FakeAmd(), sensors.CpuLoad(lambda: None),
                            ram=lambda: None, kmt=lambda: None, vram=lambda: None, nvme=lambda: [],
                            driver=FakeDriver())
    assert found.interfaces() == ["Intel[R] Wi-Fi 6 AX201 160MHz", "Realtek USB GbE Family Controller"]
    assert found.read().net == (2000.0, 600.0)                  # every adapter
    found.interface = "Realtek USB GbE Family Controller"
    assert found.read().net == (262.0, 15.0)
    found.interface = "Unplugged adapter"
    assert found.read().net is None


def test_no_kmt_call_when_amds_driver_has_the_gpu_temperature():
    found = sensors.Sensors(FakeCounters({}), FakeAmd((None, 60, None)), sensors.CpuLoad(lambda: None),
                            ram=lambda: None, kmt=lambda: 1 / 0, vram=lambda: None, nvme=lambda: [],
                            driver=FakeDriver())
    assert found.read().gpu_temp == 60


def test_no_kmt_call_when_the_boards_driver_has_the_gpu_temperature():
    found = sensors.Sensors(FakeCounters({}), FakeAmd(), sensors.CpuLoad(lambda: None),
                            ram=lambda: None, kmt=lambda: 1 / 0, vram=lambda: None, nvme=lambda: [],
                            driver=FakeDriver(BOARD))
    assert found.read().gpu_temp == 49.6


def test_windows_own_readers_answer_on_windows():
    """On Windows every reader answers without an administrator: values where the machine has them, else None."""
    import sys
    if sys.platform != "win32":
        return
    assert isinstance(sensors.nvme_temperatures(), list)
    assert sensors.memory() is not None and sensors.system_times() is not None
    pages = sensors.swap()                                      # None on a machine without a page file
    assert pages is None or 0 <= pages[0] <= pages[1]
    reader = sensors.Sensors()
    assert isinstance(reader.read(), sensors.Reading)
    reader.close()
