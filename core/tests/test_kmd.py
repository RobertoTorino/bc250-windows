# SPDX-License-Identifier: GPL-3.0-or-later
"""kmd: the board's GPU driver asked directly, with a fake gdi32 that answers as the driver does (never the real
driver): the layouts, which adapter is asked, what is read from an answer, and a machine without the driver."""

from __future__ import annotations

import ctypes

from bc250_core import kmd

BOARD, OTHER = (7, *kmd.BOARD_GPU), (3, 0x10DE, 0x1C82)
DPM = {"status": kmd.DONE, "version": 0x000700D8, "flags": kmd.DPM_TEMPERATURE | kmd.DPM_POWER, "current_mhz": 500,
       "temperature_mc": 46750, "busy": 125, "socket_mw": 39337, "gfx_mw": 7182, "soc_mw": 6667, "gfx_mv": 824,
       "soc_mv": 1218, "busy_avg": 2, "max_mhz": 1800, "gfx_temperature_cc": 4450}
HWMON = {"status": kmd.DONE, "flags": kmd.HWMON_VALID | kmd.HWMON_FRESH, "fan_mask": 0x1F, "rpm_valid": 0x1F}


class FakeGdi:
    """gdi32's four calls. *answers*: what the driver puts in the structure of each command."""

    def __init__(self, adapters=(BOARD,), answers=None, status=0):
        self.adapters, self.answers, self.status = list(adapters), answers or {}, status
        self.asked: list[tuple[int, int, int, int, int]] = []
        self.closed: list[int] = []

    def D3DKMTEnumAdapters2(self, ref):  # noqa: N802 (Windows' name)
        found = ref._obj
        if found.adapters:
            for slot, adapter in enumerate(self.adapters):
                found.adapters[slot].handle = adapter[0]
        found.count = len(self.adapters)
        return 0

    def D3DKMTQueryAdapterInfo(self, ref):  # noqa: N802
        query = ref._obj
        ids = ctypes.cast(query.data, ctypes.POINTER(kmd._DeviceIds)).contents
        _handle, ids.vendor, ids.device = next(adapter for adapter in self.adapters if adapter[0] == query.handle)
        return 0

    def D3DKMTEscape(self, ref):  # noqa: N802
        call = ref._obj
        kind = {kmd.RUN_DPM: kmd.Dpm, kmd.RUN_HWMON: kmd.Hwmon}[ctypes.cast(call.data, ctypes.POINTER(ctypes.c_ulong))[1]]
        data = ctypes.cast(call.data, ctypes.POINTER(kind)).contents
        self.asked.append((call.adapter, data.command, data.abi, call.flags, call.size))
        assert data.magic == kmd.MAGIC and data.op == 0 and call.type == 0
        for name, value in self.answers.get(data.command, {}).items():
            if isinstance(value, dict):
                for slot, one in value.items():
                    getattr(data, name)[slot] = one
            else:
                setattr(data, name, value)
        return self.status

    def D3DKMTCloseAdapter(self, ref):  # noqa: N802
        self.closed.append(ref._obj.value)
        return 0


def test_the_layouts_are_the_drivers_to_the_byte():
    """bc250kmd_escape.h: 248 bytes for the governor with the metrics table, 216 for the monitor."""
    assert ctypes.sizeof(kmd.Dpm) == 248 and ctypes.sizeof(kmd.Hwmon) == 216
    assert (kmd.Dpm.current_mhz.offset, kmd.Dpm.temperature_mc.offset, kmd.Dpm.ticks.offset) == (64, 80, 112)
    assert (kmd.Dpm.idle_mhz.offset, kmd.Dpm.metrics_state.offset, kmd.Dpm.socket_mw.offset) == (160, 192, 208)
    assert (kmd.Hwmon.rpm.offset, kmd.Hwmon.temperature_mc.offset, kmd.Hwmon.samples.offset) == (60, 124, 160)
    assert kmd.Hwmon.refusals.offset == 208


def test_only_the_boards_own_gpu_is_asked():
    """Another maker's adapter is closed again and never gets the question. Both reads take one flag alone."""
    gdi = FakeGdi([OTHER, BOARD], {kmd.RUN_DPM: DPM, kmd.RUN_HWMON: HWMON})
    driver = kmd.Driver(gdi)
    assert driver.governor() is not None and driver.monitor() is not None
    assert gdi.closed == [3]
    assert gdi.asked == [(7, kmd.RUN_DPM, 3, kmd.NO_SYNC, 248), (7, kmd.RUN_HWMON, 1, kmd.NO_SYNC, 216)]
    driver.close()
    assert gdi.closed == [3, 7]


def test_the_governors_answer():
    driver = kmd.Driver(FakeGdi(answers={kmd.RUN_DPM: DPM}))
    assert driver.governor() == kmd.Governor(0x000700D8, 500, 46.75, 12.5, 824, 1218, 39.337, 7.182, 6.667, 0.2, 1800,
                                             44.5)
    stale = {**DPM, "flags": 0}                     # no fresh metrics table, no temperature of this tick
    assert kmd.Driver(FakeGdi(answers={kmd.RUN_DPM: stale})).governor() == kmd.Governor(
        0x000700D8, 500, None, 12.5, busy_avg=0.2, max_mhz=1800)


def test_the_monitors_answer():
    """The CPU's own sensor, the warmer of the board's two thermistors, and each fan that turns."""
    answer = {**HWMON, "rpm": {0: 0, 1: 1170}, "temperature_mc": {0: 46000, 1: 43000, 2: 43500},
              "source": {0: kmd.SOURCE_CPU, 1: 0x08, 2: 0x09}}
    assert kmd.Driver(FakeGdi(answers={kmd.RUN_HWMON: answer})).monitor() == kmd.Monitor(46.0, 43.5, ((2, 1170),))
    refused = {**answer, "rpm_valid": 0, "source": {0: kmd.SOURCE_CPU, 1: 0, 2: 0}}      # no board reading, no fan
    assert kmd.Driver(FakeGdi(answers={kmd.RUN_HWMON: refused})).monitor() == kmd.Monitor(46.0, None)
    for flags in (0, kmd.HWMON_VALID, kmd.HWMON_FRESH):      # not valid, or the driver's sampler stopped
        stale = {**answer, "flags": flags}
        assert kmd.Driver(FakeGdi(answers={kmd.RUN_HWMON: stale})).monitor() == kmd.Monitor(None, None)


def test_a_machine_without_the_board_is_looked_at_again_later():
    now = [100.0]
    gdi = FakeGdi([OTHER])
    driver = kmd.Driver(gdi, lambda: now[0])
    assert driver.governor() is None and driver.monitor() is None and gdi.asked == [] and gdi.closed == [3]
    now[0] += kmd.RETRY
    gdi.adapters = [BOARD]
    gdi.answers = {kmd.RUN_DPM: DPM}
    assert driver.governor().mhz == 500


def test_a_driver_that_refuses_gives_no_values():
    """Windows' own refusal (another layout, a driver installed again) closes the adapter. The driver's own refusal
    does not."""
    gdi = FakeGdi(answers={kmd.RUN_DPM: DPM}, status=0xC000000D - (1 << 32))
    driver = kmd.Driver(gdi)
    assert driver.governor() is None and gdi.closed == [7]
    refusing = FakeGdi(answers={kmd.RUN_DPM: {**DPM, "status": 2}})
    assert kmd.Driver(refusing).governor() is None and refusing.closed == []


def test_the_drivers_log_is_read_a_page_at_a_time():
    """From the line asked for, 64 lines at a time, until the driver gives none. The numbers show what its ring lost."""
    class Logging(FakeGdi):
        kept = [(number, number * 500, f"line {number}".encode()) for number in (*range(3), *range(10, 150))]

        def D3DKMTEscape(self, ref):  # noqa: N802
            data = ctypes.cast(ref._obj.data, ctypes.POINTER(kmd.Log)).contents
            assert (data.magic, data.command, ref._obj.size, ref._obj.flags) == (kmd.MAGIC, kmd.GET_LOG, 10812, kmd.NO_SYNC)
            self.asked.append(data.first)
            page = [row for row in self.kept if row[0] >= data.first][:kmd.LOG_LINES]
            for slot, (number, ms, text) in enumerate(page):
                data.lines[slot].sequence, data.lines[slot].milliseconds, data.lines[slot].text = number, ms, text
            data.total, data.lost, data.returned = 150, 7, len(page)
            data.next = page[-1][0] + 1 if page else data.first
            return 0
    gdi = Logging()
    log = kmd.Driver(gdi).log()
    assert (log.total, log.lost, len(log.lines)) == (150, 7, 143) and gdi.asked == [0, 71, 135, 150]
    assert log.lines[3] == kmd.LogLine(10, 5.0, "line 10") and log.lines[-1].number == 149
    assert [line.number for line in kmd.Driver(Logging()).log(147).lines] == [147, 148, 149]
    assert kmd.Driver(FakeGdi([OTHER])).log() is None               # a machine without the board's driver


def test_the_logs_layout_is_the_drivers_to_the_byte():
    assert ctypes.sizeof(kmd.Log) == 10812 and ctypes.sizeof(kmd._LogLine) == 168
    assert (kmd.Log.first.offset, kmd.Log.returned.offset, kmd.Log.next.offset, kmd.Log.lines.offset) == (24, 40, 44, 60)
