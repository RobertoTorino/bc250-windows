# SPDX-License-Identifier: GPL-3.0-or-later
"""The line under the title, from core's sensors, and the batteries of the connected controllers."""

from __future__ import annotations

import datetime
from collections.abc import Callable
from dataclasses import dataclass

from .. import dualsense, hid
from ..sensors import Reading

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
GB = 1024 ** 3
REPORT_MS = 50                          # a controller in use sends a report every few ms: the window waits no longer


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


@dataclass(frozen=True)
class Battery:
    model: str
    percent: int
    charging: bool


def battery(found: dualsense.Controller, opened: Callable[[hid.Info], hid.Device] = hid.Device) -> Battery | None:
    """A controller's battery from its newest report. Over Bluetooth only the full report has it. A controller sends that
    one once a program such as SDL asked for it, and this never asks."""
    try:
        with opened(found.info) as device:
            data = device.latest(REPORT_MS)
    except (OSError, AttributeError):       # another program has it alone, or it just went
        return None
    if data[:1] != bytes([dualsense.REPORT_USB if found.bus == "usb" else dualsense.REPORT_BT]):
        return None
    reading = dualsense.parse(data)
    level = reading.battery if reading else None
    if level is None or level.capacity is None or level.status == "Not charging":     # an error of the battery, not 0 %
        return None
    return Battery(found.name, level.capacity, level.status == "Charging")


def batteries(find: Callable[[], list[dualsense.Controller]] = dualsense.find,
              opened: Callable[[hid.Info], hid.Device] = hid.Device) -> list[Battery]:
    """The batteries of the connected DualSense controllers. Another controller gives none here."""
    try:
        listed = find()
    except (OSError, AttributeError):       # not on Windows
        return []
    return [one for controller in listed if (one := battery(controller, opened))]
