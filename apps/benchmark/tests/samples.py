# SPDX-License-Identifier: GPL-3.0-or-later
"""Logs as MangoHud and PresentMon write them. MangoHud's lines were recorded on a board with vkcube."""

from __future__ import annotations

from pathlib import Path

# bc250kmd_cli.exe dpm and telemetry 1 1 on the Windows board, 20-12-2026
DPM = ["driver 0x000700D8, requested dpm, reason none, generation 35394511, ticks 10719, uptime 330310 ms",
       "smu metrics: ok, 321 tables, 1 failures, last 994 ms ago: gfx 824 mV no clock 43.50 C, soc 862 mV 44.75 C, "
       "throttler 0x0000",
       "00:22:30.420 dpm  500 MHz  820 mV (SMU  500 MHz VID 116)  46.4 C busy   0.0% avg   0.2% want 1000 cap 1800 "
       "max 1800 throttle idle pending  up 0 down 1 thermal 0 err 0  src grbm submit   0.0% sdma   0.0%  power  34.4 W "
       "avg  34.1 W (gfx  7.2 W soc  2.0 W)"]
TELEMETRY = ["dpm version=0x000700D8 flags=0x2787 temperature_c=46.4 gfx_mhz=500 busy_pct=0.0 avg_pct=0.2 power_w=34.4",
             "fan fan=2 rpm=1174 turning=1/5 tsi_c=46.0 board_c=42.0 age_ms=952 fresh=1 valid=1"]

HEAD = ("os,cpu,gpu,ram,kernel,driver,cpuscheduler\n"
        "Bazzite,AMD BC-250,AMD BC-250 (RADV GFX1013),15556896,7.3.6-ogc4.1.fc45.x86_64,,schedutil\n"
        "fps,frametime,cpu_load,cpu_power,gpu_load,cpu_temp,gpu_temp,gpu_core_clock,gpu_mem_clock,gpu_vram_used,"
        "gpu_power,ram_used,swap_used,process_rss,cpu_mhz,elapsed\n")


def mangohud(path: Path, times: list[float], every: int = 1) -> Path:
    """A log of *times*; with *every* over 1 only each so many frames, as a log interval leaves them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines, at = [], 0.0
    for n, ms in enumerate(times):
        at += ms
        if n % every == 0:
            lines.append(f"{1000 / ms:.3f},{ms},2.2,32.9,99,42,60,1500,450,4.1,90,6.5,0.4,0,3400,{int(at * 1e6)}\n")
    path.write_text(HEAD + "".join(lines), encoding="utf-8")
    return path


def game(path: Path, times: list[float]) -> Path:
    """The frame times Shadow of the Tomb Raider's own benchmark writes: the first frame's delta is 0."""
    path.parent.mkdir(parents=True, exist_ok=True)
    at, lines = 0.0, []
    for n, ms in enumerate([0.0, *times], start=1):
        at += ms
        lines.append(f"{n:5d},{at:.3f},{ms:.3f},5248\r\n")
    path.write_text("Frame, Time (ms), Delta (ms) , Memory (mb)\r\n" + "".join(lines), encoding="utf-8")
    return path


def presentmon(path: Path, times: list[float], program: str = "Game.exe") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("Application,ProcessID,MsBetweenPresents\n" + "".join(f"{program},42,{ms}\n" for ms in times),
                    encoding="utf-8")
    return path
