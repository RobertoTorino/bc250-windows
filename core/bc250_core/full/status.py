# SPDX-License-Identifier: GPL-3.0-or-later
"""The line under the title, from core's sensors."""

from __future__ import annotations

import datetime

from ..sensors import Reading

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
GB = 1024 ** 3


def clock(now: datetime.datetime | None = None) -> str:
    """As the portal's: "Saturday 12/19/26 | 02:07 PM" and the time zone as the system names it."""
    now = now or datetime.datetime.now().astimezone()
    half = "AM" if now.hour < 12 else "PM"
    return f"{WEEKDAYS[now.weekday()]} {now.month}/{now.day}/{now:%y} | {now:%I:%M} {half} {now.tzname() or ''}".strip()


def _part(name: str, load: float | None, temperature: float | None) -> str:
    values = [f"{load:.0f}%" if load is not None else "", f"{temperature:.0f}°C" if temperature is not None else ""]
    return " ".join([name, *filter(None, values)]) if any(values) else ""


def line(now: Reading) -> str:
    """What the board does now. What it does not report is left out."""
    vram = ""
    if now.vram:
        used, size = now.vram
        vram = f"VRAM {used / GB:.1f} of {size / GB:.1f} GB" if size else f"VRAM {used / GB:.1f} GB"
    parts = (_part("CPU", now.cpu_load, now.cpu_temp), _part("GPU", now.gpu_load, now.gpu_temp), vram,
             f"RAM {(now.ram[1] - now.ram[0]) / GB:.1f} GB free" if now.ram else "", clock())
    return " | ".join(part for part in parts if part)
