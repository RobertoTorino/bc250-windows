# SPDX-License-Identifier: GPL-3.0-or-later
"""The live status line: CPU and GPU load, the network and the refresh rate, read from stand-ins for Windows'
counters. It samples only while the window can be seen."""

from __future__ import annotations

from board_test import livestatus
from board_test.livestatus import BASE_INTERVAL_MS, MAX_INTERVAL_MS, LiveSample, LiveStatus, Sampler

ENGINE = "pid_1504_luid_0x00000000_0x00008428_phys_0_eng_0_engtype_3D"
COPY = "pid_4_luid_0x00000000_0x00008428_phys_0_eng_1_engtype_Copy"
NIC = "Realtek PCIe GbE Family Controller"


class FakeCounters:
    def __init__(self, values=None):
        self.values_ = values if values is not None else {
            "gpu_engine": {ENGINE: 93.0, COPY: 2.0}, "net_down": {NIC: 1_250_000.0}, "net_up": {NIC: 12_500.0}}
        self.reads = 0
        self.closed = False

    def values(self):
        self.reads += 1
        return self.values_

    def close(self):
        self.closed = True


class FakeCpu:
    def read(self):
        return 41


def _sampler(values=None, available=True) -> Sampler:
    return Sampler(FakeCounters(values), FakeCpu(), available=available)


def test_a_sample_reads_task_managers_values():
    s = _sampler().sample()
    assert (s.cpu, s.gpu) == (41, 93)                    # the busiest engine
    assert (s.net_down, s.net_up) == (10_000_000.0, 100_000.0) and s.net_ifaces == [NIC]       # bits per second


def test_no_counters_give_dashes():
    s = _sampler({}).sample()
    assert s.gpu is None and s.net_down is None and s.net_ifaces == []
    assert livestatus._pct(None) == "—" and livestatus._rate(None) == "—"


def test_the_line_shows_the_values(qapp):
    live = LiveStatus(_sampler())
    assert "41%" in live.cpu.text() and "93%" in live.gpu.text()
    assert livestatus.ORANGE in live.gpu.text() and livestatus.ORANGE not in live.cpu.text()      # busy from 90 %
    assert live.net.text() == "↓ 10.0 Mbit/s  ↑ 100 kbit/s" and NIC in live.net.toolTip()
    live.stop()


def test_the_refresh_rate_is_the_windows_screens(qapp):
    live = LiveStatus(_sampler())
    screen = live.window().screen()
    assert live.hz.text() == (f"{screen.refreshRate():.0f} Hz" if screen.refreshRate() else "")
    live.stop()


def test_it_pauses_while_the_window_is_minimized(qapp):
    sampler = _sampler()
    live = LiveStatus(sampler)
    assert live.timer.isActive()
    live.set_window_visible(False)
    assert not live.timer.isActive()
    reads = sampler.counters.reads
    live.set_window_visible(True)
    assert live.timer.isActive() and sampler.counters.reads == reads + 1     # a sample at once
    live.enabled.setChecked(False)
    assert not live.timer.isActive() and live.cpu.isHidden()
    live.stop()
    assert sampler.counters.closed and not live.timer.isActive()


def test_off_windows_it_stays_off(qapp):
    live = LiveStatus(_sampler(available=False))
    assert not live.enabled.isEnabled() and not live.enabled.isChecked() and not live.timer.isActive()


def test_a_slow_sample_slows_the_timer(qapp):
    live = LiveStatus(_sampler())
    live.sampler.sample = lambda: LiveSample(cost_ms=100.0)
    for _ in range(5):
        live.tick()
    assert live.timer.interval() == MAX_INTERVAL_MS
    live.sampler.sample = lambda: LiveSample(cost_ms=1.0)
    live.tick()
    assert live.timer.interval() == BASE_INTERVAL_MS
    live.stop()


def test_the_real_counters_need_no_administrator(qapp):
    """On Windows the sampler reads Windows' own counters, without administrator rights."""
    sampler = Sampler()
    if sampler.available:
        s = sampler.sample()
        assert s.cpu is None or 0 <= s.cpu <= 100
        assert s.gpu is None or 0 <= s.gpu <= 100
    sampler.close()
