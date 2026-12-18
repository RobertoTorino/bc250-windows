# SPDX-License-Identifier: GPL-3.0-or-later
"""The GPU's power, clock and temperature from the GPU driver's tool, as MangoHud gives them on Bazzite."""

from __future__ import annotations

import subprocess

from game_benchmark import gpu

# bc250kmd_cli.exe dpm on the Windows board, 18-12-2026
ANSWER = ["smu metrics: ok, 24290 tables, 2 failures, last 211 ms ago: gfx 824 mV no clock 44.00 C, soc 993 mV 44.75 C",
          "04:30:22.847 dpm  500 MHz  820 mV (SMU  500 MHz VID 116)  45.4 C busy   0.0% avg   0.2% want 1000 cap 2000 "
          "max 2000 throttle idle pending  up 269 down 584 thermal 0 err 0  src grbm submit   0.0% sdma   0.0%  power  "
          "34.1 W avg  34.2 W (gfx  7.8 W soc  1.1 W)"]


def test_the_power_is_the_graphics_part_not_the_whole_chip_and_the_temperature_the_smu_s():
    assert gpu.reading(ANSWER) == (7.8, 500.0, 44.0)         # the SMU's graphics temperature, not the dpm line's
    assert gpu.reading(["no dpm here"]) is None and gpu.reading(ANSWER[1:]) is None


def test_the_means_of_a_run_are_those_inside_it():
    samples = [(1.0, 10.0, 1000.0, 50.0), (2.0, 14.0, 1500.0, 56.0), (3.0, 16.0, 1700.0, 58.0), (9.0, 40.0, 500, 40)]
    assert gpu.means(samples, 2.0, 3.0) == {"GPU power": "15 W", "GPU clock": "1600 MHz", "GPU temp": "57 °C"}
    assert gpu.means(samples, 4.0, 5.0) == {"GPU power": "—", "GPU clock": "—", "GPU temp": "—"}


def test_readings_go_to_a_log_beside_presentmon_s(tmp_path):
    cli = tmp_path / "bc250kmd_cli.exe"
    cli.write_bytes(b"MZ")
    answer = subprocess.CompletedProcess([], 0, "\n".join(ANSWER), "")
    sampler = gpu.Sampler(cli, lambda *_a, **_k: answer, clock=lambda: 5.0, interval=0.01)
    log = tmp_path / "SOTTR_2026-12-18_04-00-00_gpu.csv"
    sampler.start(log)
    while not sampler.samples:
        pass
    sampler.stop()
    lines = log.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "time,gpu_power_w,gpu_clock_mhz,gpu_temp_c" and lines[1] == "5.0,7.8,500.0,44.0"


def test_without_the_tool_there_are_no_readings(tmp_path):
    sampler = gpu.Sampler(tmp_path / "missing.exe")
    sampler.start()
    sampler.stop()
    assert sampler.samples == []
