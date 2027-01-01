# SPDX-License-Identifier: GPL-3.0-or-later
"""The batteries of the devices connected to the board (owner, 22-11-2026): a controller, a mouse, a keyboard, a
headset. The header shows one upright battery for each, left of ☰, with its level under it and a bolt while it
charges; nothing when no device with a battery is connected.

Read from Windows' device properties by core's batteries.py (cfgmgr32: no administrator rights, no process started):
the battery level a device reports, the one Windows' Bluetooth settings show, of every device that is present. Its
name is the device's friendly name. What kind of device it is comes from Windows' category of it, as Input.Mouse; a
category not in KINDS is a "Device". Windows keeps no charging state there, so no bolt shows from it. A device's ID
holds its address, so it is never shown or logged."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from bc250_core.batteries import pnp_query

BATTERY_MS = 5000               # the batteries are read again this often
LOW = 20                        # % and lower: the level shows orange
# Windows' category to the tooltip's first word. Input.Mouse was read from a device; the others are Windows' names
# for the other kinds, not seen on a device yet. A device whose category is not here is a "Device".
KINDS = {"Input.Mouse": "Mouse", "Input.Keyboard": "Keyboard", "Input.Gaming": "Controller",
         "Audio.Headset": "Headset", "Audio.Headphone": "Headphones", "Audio.Speaker": "Speakers"}

Query = Callable[[], list[dict]]        # every present device with a battery: {"name", "percent", "categories"}


@dataclass(frozen=True)
class Device:
    kind: str
    model: str
    percent: int
    charging: bool

    def tooltip(self) -> str:
        """As "Controller: DualSense Wireless Controller, 82 %", with ", charging" while it charges."""
        name = f"{self.kind}: {self.model}" if self.model else self.kind
        return f"{name}, {self.percent} %" + (", charging" if self.charging else "")


def kind_of(categories: list[str]) -> str:
    """The tooltip's first word from Windows' categories of a device; "Device" when none is in KINDS."""
    return next((KINDS[name] for name in categories if name in KINDS), "Device")


def device(properties: dict) -> Device | None:
    """A device with a battery from its properties; None for one without a level."""
    try:
        percent = int(properties["percent"])
    except (KeyError, TypeError, ValueError):
        return None
    return Device(kind_of(list(properties.get("categories") or [])), str(properties.get("name") or "").strip(),
                  max(0, min(100, percent)), bool(properties.get("charging")))


def read(query: Query | None = None) -> list[Device]:
    """The connected devices with a battery, in Windows' order."""
    return [one for properties in (query or pnp_query)() if (one := device(properties)) is not None]
