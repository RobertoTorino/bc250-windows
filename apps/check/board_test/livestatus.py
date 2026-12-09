# SPDX-License-Identifier: GPL-3.0-or-later
"""Status-bar widget with the live CPU and GPU load, the network speed and the display's refresh rate.

The values are what core's sensors.py reads for Win System Overlay, without administrator rights: the CPU's load from
Windows' own times, the GPU's load and the network from Windows' performance counters. One sample costs a few
milliseconds, every two seconds, and none while the window is minimized. Windows gives no running game's name to read
here, so the line names none."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QWidget

from bc250_core import plain_tooltip
from bc250_core.sensors import COUNTERS, WINDOWS, Counters, CpuLoad, gpu_load
from bc250_core.theme import ORANGE

BASE_INTERVAL_MS = 2000
MAX_INTERVAL_MS = 8000
SLOW_SAMPLE_MS = 30.0
BUSY = 90                                   # % from which a load shows in orange
LIVE_COUNTERS = ("gpu_engine", "net_down", "net_up")


@dataclass(frozen=True)
class LiveSample:
    cpu: float | None = None                # percent
    gpu: float | None = None                # percent, the busiest engine, as Task Manager's GPU
    net_down: float | None = None           # bits per second, every network adapter
    net_up: float | None = None
    net_ifaces: list[str] = field(default_factory=list)
    cost_ms: float = 0.0                    # what the sample took


class Sampler:
    """The readers, opened once. Tests pass their own."""

    def __init__(self, counters: Counters | None = None, cpu: CpuLoad | None = None, available: bool = WINDOWS):
        self.available = available
        self.counters = counters or Counters({key: COUNTERS[key] for key in LIVE_COUNTERS})
        self.cpu = cpu or CpuLoad()

    def sample(self) -> LiveSample:
        started = time.perf_counter()
        values = self.counters.values()
        cpu = self.cpu.read()
        down, up = values.get("net_down", {}), values.get("net_up", {})
        return LiveSample(cpu=cpu, gpu=gpu_load(values.get("gpu_engine", {})),
                          net_down=sum(down.values()) * 8 if down else None,
                          net_up=sum(up.values()) * 8 if up else None, net_ifaces=sorted(down),
                          cost_ms=(time.perf_counter() - started) * 1000)

    def close(self) -> None:
        self.counters.close()


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v:.0f}%"


def _rate(bits: float | None) -> str:
    if bits is None:
        return "—"
    if bits >= 1e9:
        return f"{bits / 1e9:.2f} Gbit/s"
    if bits >= 1e6:
        return f"{bits / 1e6:.1f} Mbit/s"
    return f"{bits / 1e3:.0f} kbit/s"


def _value(v: float | None) -> str:
    """A load in bold, in orange from BUSY."""
    style = f" style='color:{ORANGE}'" if v is not None and v >= BUSY else ""
    return f"<b{style}>{_pct(v)}</b>"


class LiveStatus(QWidget):
    def __init__(self, sampler: Sampler | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.sampler = sampler or Sampler()
        self._visible = True
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 4, 0)
        row.setSpacing(12)
        self.cpu = QLabel()
        self.gpu = QLabel()
        self.hz = QLabel()
        self.net = QLabel()
        self.enabled = QCheckBox("Live")
        self.enabled.setChecked(self.sampler.available)
        self.enabled.setEnabled(self.sampler.available)
        self.enabled.setToolTip("Live CPU and GPU load, network speed and refresh rate. "
                                "Paused while the window is minimized.")
        self.enabled.toggled.connect(self._apply_state)
        for w in (self.cpu, self.gpu, self.net, self.hz, self.enabled):
            row.addWidget(w)

        self.timer = QTimer(self)
        self.timer.setInterval(BASE_INTERVAL_MS)
        self.timer.timeout.connect(self.tick)
        self._show(LiveSample())
        self._apply_state()

    def set_window_visible(self, visible: bool) -> None:
        self._visible = visible
        self._apply_state()

    def stop(self) -> None:
        """No more samples: the timer stops and Windows' counters close. For the window's end."""
        self.timer.stop()
        self.sampler.available = False
        self.sampler.close()

    def _apply_state(self) -> None:
        run = self._visible and self.enabled.isChecked() and self.sampler.available
        for w in (self.cpu, self.gpu, self.net, self.hz):
            w.setVisible(self.enabled.isChecked())
        if run and not self.timer.isActive():
            self.tick()
            self.timer.start()
        elif not run:
            self.timer.stop()

    def tick(self) -> None:
        s = self.sampler.sample()
        # Back off if sampling ever gets expensive, recover when it is cheap.
        interval = self.timer.interval()
        if s.cost_ms > SLOW_SAMPLE_MS:
            self.timer.setInterval(min(MAX_INTERVAL_MS, interval * 2))
        elif s.cost_ms < SLOW_SAMPLE_MS / 3 and interval > BASE_INTERVAL_MS:
            self.timer.setInterval(BASE_INTERVAL_MS)
        self._show(s)

    def _show(self, s: LiveSample) -> None:
        self.cpu.setText(f"CPU {_value(s.cpu)}")
        self.gpu.setText(f"GPU {_value(s.gpu)}")
        cost = f"\nSampling every {self.timer.interval() / 1000:.0f} s took {s.cost_ms:.1f} ms."
        self.cpu.setToolTip(plain_tooltip("The whole CPU's load, as Task Manager shows it." + cost))
        self.gpu.setToolTip(plain_tooltip("The GPU's load: its busiest engine, as Task Manager shows it." + cost))

        if s.net_ifaces:
            self.net.setText(f"↓ {_rate(s.net_down)}  ↑ {_rate(s.net_up)}")
            self.net.setToolTip(plain_tooltip(
                f"Network traffic right now over {', '.join(s.net_ifaces)}. Download is ↓, upload is ↑."))
        else:
            self.net.setText("")
            self.net.setToolTip("")

        screen = self.window().screen() if self.window() else None
        hz = screen.refreshRate() if screen else 0
        self.hz.setText(f"{hz:.0f} Hz" if hz else "")
        self.hz.setToolTip(f"Refresh rate of the display this window is on ({screen.name() if screen else '?'})")
