# SPDX-License-Identifier: GPL-3.0-or-later
"""The battery level of every device connected to the board, as Windows has it: a mouse, a keyboard, a headset, a
controller. The portal's header and the full-screen window's title row show them.

Read from Windows' device properties without administrator rights (cfgmgr32: no process started): the battery level
a device reports, the one Windows' Bluetooth settings show, of every device that is present. Its name is the
device's friendly name, and Windows' category of it says what kind of device it is, as Input.Mouse. Windows keeps no
charging state there. A device's ID holds its address, so it is never given, shown or logged.

Windows gives no charging state with it. The yes/no value beside the level (the same key, number 3) stayed No for a
Bluetooth mouse on its charging cable, while its level rose from 86 to 92 % (Windows on BC-250, 01-01-2027). No
battery-class device stands for such a device either, so the charging bolt never shows."""

from __future__ import annotations

import ctypes
import sys
import uuid

# Device properties, as Windows lists them for a Bluetooth mouse (07-12-2026): the battery level in % (a byte), the
# friendly name, and DEVPKEY_DeviceContainer_Category (a string list, as Input.Mouse)
BATTERY_KEY = ("{104EA319-6EE2-4701-BD47-8DDBF425BBE5}", 2)
NAME_KEY = ("{A45C254E-DF1C-4EFD-8020-67D146A850E0}", 14)
CATEGORY_KEY = ("{78C34FC8-104A-4ACA-9EA4-524D52996E57}", 90)
FILTER_PRESENT = 0x100          # CM_GETIDLIST_FILTER_PRESENT
CR_BUFFER_SMALL = 0x1A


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
