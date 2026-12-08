# SPDX-License-Identifier: GPL-3.0-or-later
"""The batteries of the devices connected to the board (owner, 22-11-2026): a controller, a mouse, a keyboard, a
headset. The header shows one upright battery for each, left of ☰, with its level under it and a bolt while it
charges; nothing when no device with a battery is connected.

Read from Windows' device properties without administrator rights (cfgmgr32: no process started): the battery level
a device reports, the one Windows' Bluetooth settings show, of every device that is present. Its name is the
device's friendly name. What kind of device it is comes from Windows' category of it, as Input.Mouse; a category
not in KINDS is a "Device". Windows keeps no charging state there, so no bolt shows from it. A device's ID holds its
address, so it is never shown or logged."""

from __future__ import annotations

import ctypes
import sys
import uuid
from collections.abc import Callable
from dataclasses import dataclass

BATTERY_MS = 5000               # the batteries are read again this often
LOW = 20                        # % and lower: the level shows orange
# Device properties, as Windows lists them for a Bluetooth mouse (07-12-2026): the battery level in % (a byte), the
# friendly name, and DEVPKEY_DeviceContainer_Category (a string list, as Input.Mouse)
BATTERY_KEY = ("{104EA319-6EE2-4701-BD47-8DDBF425BBE5}", 2)
NAME_KEY = ("{A45C254E-DF1C-4EFD-8020-67D146A850E0}", 14)
CATEGORY_KEY = ("{78C34FC8-104A-4ACA-9EA4-524D52996E57}", 90)
FILTER_PRESENT = 0x100          # CM_GETIDLIST_FILTER_PRESENT
CR_BUFFER_SMALL = 0x1A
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


class _Guid(ctypes.Structure):
    _fields_ = [("data1", ctypes.c_uint32), ("data2", ctypes.c_uint16), ("data3", ctypes.c_uint16),
                ("data4", ctypes.c_ubyte * 8)]


class _PropKey(ctypes.Structure):              # DEVPROPKEY
    _fields_ = [("fmtid", _Guid), ("pid", ctypes.c_ulong)]


def _key(key: tuple[str, int]) -> _PropKey:
    fields = uuid.UUID(key[0]).fields
    node = fields[3:5] + tuple(fields[5].to_bytes(6, "big"))
    return _PropKey(_Guid(fields[0], fields[1], fields[2], (ctypes.c_ubyte * 8)(*node)), key[1])


def _property(cfg, node: int, key: _PropKey) -> bytes | None:
    kind, size = ctypes.c_ulong(), ctypes.c_ulong(0)
    if cfg.CM_Get_DevNode_PropertyW(node, ctypes.byref(key), ctypes.byref(kind), None, ctypes.byref(size), 0) \
            != CR_BUFFER_SMALL or not size.value:
        return None
    buffer = ctypes.create_string_buffer(size.value)
    if cfg.CM_Get_DevNode_PropertyW(node, ctypes.byref(key), ctypes.byref(kind), buffer, ctypes.byref(size), 0):
        return None
    return buffer.raw[:size.value]


def _text(raw: bytes | None) -> list[str]:
    """A property's UTF-16 string, or a string list's strings, which NULs separate."""
    return [part for part in (raw or b"").decode("utf-16-le", "replace").split("\0") if part]


def pnp_query() -> list[dict]:
    """Every present device that reports a battery level, in Windows' order; [] off Windows."""
    if sys.platform != "win32":
        return []
    cfg = ctypes.WinDLL("cfgmgr32")
    size = ctypes.c_ulong(0)
    if cfg.CM_Get_Device_ID_List_SizeW(ctypes.byref(size), None, FILTER_PRESENT) or not size.value:
        return []
    ids = ctypes.create_unicode_buffer(size.value)
    if cfg.CM_Get_Device_ID_ListW(None, ids, size.value, FILTER_PRESENT):
        return []
    battery, name, category = _key(BATTERY_KEY), _key(NAME_KEY), _key(CATEGORY_KEY)
    found = []
    for instance in ids[:size.value].split("\0"):
        node = ctypes.c_uint32()
        if not instance or cfg.CM_Locate_DevNodeW(ctypes.byref(node), instance, 0):
            continue
        level = _property(cfg, node.value, battery)
        if not level:
            continue
        found.append({"name": " ".join(_text(_property(cfg, node.value, name))), "percent": level[0],
                      "categories": _text(_property(cfg, node.value, category))})
    return found


def read(query: Query | None = None) -> list[Device]:
    """The connected devices with a battery, in Windows' order."""
    return [one for properties in (query or pnp_query)() if (one := device(properties)) is not None]
