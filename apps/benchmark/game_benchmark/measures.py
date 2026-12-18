# SPDX-License-Identifier: GPL-3.0-or-later
"""The GPU's columns of a run: its power, clock and temperature. BC-250 Game Benchmark reads them from MangoHud's log on
Bazzite, this app from the board's GPU driver tool (gpu.py)."""

from __future__ import annotations

COLUMNS = {"GPU power": ("gpu_power", "W"), "GPU clock": ("gpu_core_clock", "MHz"), "GPU temp": ("gpu_temp", "°C")}
