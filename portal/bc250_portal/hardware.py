# SPDX-License-Identifier: GPL-3.0-or-later
"""What Sys info (sysinfo.py) reads through Windows' own functions, because no CIM class has it: each graphics
adapter's memory and VBIOS (D3DKMT), the speed each USB device runs at (its hub is asked), the resolution each screen
runs at in real pixels, the fastest core's clock (performance counters) and core's sensors. Nothing needs an
administrator, nothing is written, and what Windows does not say is left out."""

from __future__ import annotations

import ctypes
import struct
import time
import uuid
from collections.abc import Callable

from bc250_core import applog, sensors
from bc250_core.platform import WINDOWS

from .status import ADAPTER_TYPE, SOFTWARE, _Enum2, _KmtAdapter, _Query

# D3DKMT: KMTQAITYPE_GETSEGMENTSIZE, _ADAPTERREGISTRYINFO and _PHYSICALADAPTERDEVICEIDS
SEGMENT_SIZE, REGISTRY_INFO, DEVICE_IDS = 3, 8, 31
# The USB hubs: their interface, and the two questions usbview asks them too (usbioctl.h)
HUB_INTERFACE = uuid.UUID("f18a0e88-c30c-11d0-8815-00a0c906bed8")      # GUID_DEVINTERFACE_USB_HUB
IOCTL_NODE_INFORMATION, IOCTL_NODE_CONNECTION = 0x220408, 0x220448
CONNECTED = 1                           # USB_CONNECTION_STATUS: DeviceConnected
GENERIC_WRITE, SHARE_READ_WRITE, OPEN_EXISTING = 0x40000000, 3, 3
CURRENT_SETTINGS = -1                   # EnumDisplaySettings' ENUM_CURRENT_SETTINGS
ATTACHED = 0x1                          # a display device that is part of the desktop
CLOCKS = {"base": r"\Processor Information(*)\Processor Frequency",
          "performance": r"\Processor Information(*)\% Processor Performance"}
CLOCK_SAMPLE_S = 0.1                    # a rate needs two samples


class _SegmentSize(ctypes.Structure):           # D3DKMT_SEGMENTSIZEINFO
    _fields_ = [("dedicated_video", ctypes.c_uint64), ("dedicated_system", ctypes.c_uint64),
                ("shared_system", ctypes.c_uint64)]


class _RegistryInfo(ctypes.Structure):          # D3DKMT_ADAPTERREGISTRYINFO
    _fields_ = [("name", ctypes.c_wchar * 260), ("bios", ctypes.c_wchar * 260), ("dac", ctypes.c_wchar * 260),
                ("chip", ctypes.c_wchar * 260)]


class _DeviceIds(ctypes.Structure):             # D3DKMT_QUERY_DEVICE_IDS
    _fields_ = [("index", ctypes.c_uint32), ("vendor", ctypes.c_uint32), ("device", ctypes.c_uint32),
                ("subvendor", ctypes.c_uint32), ("subsystem", ctypes.c_uint32), ("revision", ctypes.c_uint32),
                ("bus", ctypes.c_uint32)]


class _DisplayDevice(ctypes.Structure):         # DISPLAY_DEVICEW
    _fields_ = [("size", ctypes.c_uint32), ("name", ctypes.c_wchar * 32), ("text", ctypes.c_wchar * 128),
                ("flags", ctypes.c_uint32), ("id", ctypes.c_wchar * 128), ("key", ctypes.c_wchar * 128)]


def adapters() -> list[dict]:
    """Each hardware graphics adapter: its PCI vendor and device number (Ids), its own memory and the memory it
    shares in bytes, and its VBIOS."""
    gdi = ctypes.WinDLL("gdi32")
    found = _Enum2()
    if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)) or not found.count:
        return []
    handles = (_KmtAdapter * found.count)()
    found.adapters = handles
    if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)):
        return []

    def ask(handle: int, kind: int, data) -> bool:
        return not gdi.D3DKMTQueryAdapterInfo(ctypes.byref(_Query(handle, kind, ctypes.cast(
            ctypes.byref(data), ctypes.c_void_p), ctypes.sizeof(data))))
    rows = []
    for adapter in handles[:found.count]:
        kind, size, info, ids = ctypes.c_uint32(), _SegmentSize(), _RegistryInfo(), _DeviceIds()
        if ask(adapter.handle, ADAPTER_TYPE, kind) and not kind.value & SOFTWARE and \
                ask(adapter.handle, DEVICE_IDS, ids):
            sized, named = ask(adapter.handle, SEGMENT_SIZE, size), ask(adapter.handle, REGISTRY_INFO, info)
            rows.append({"Ids": f"{ids.vendor:04X}:{ids.device:04X}",
                         "Memory": size.dedicated_video if sized else 0, "Shared": size.shared_system if sized else 0,
                         "VBIOS": info.bios if named else ""})
        gdi.D3DKMTCloseAdapter(ctypes.byref(ctypes.c_uint32(adapter.handle)))
    return rows


def connection(answer: bytes) -> tuple[str, int] | None:
    """(vendor and product number, speed) of the device on a hub's port, from USB_NODE_CONNECTION_INFORMATION_EX:
    speed 0 low, 1 full, 2 high, 3 super or faster. None for an empty port."""
    if len(answer) < 35 or struct.unpack_from("<I", answer, 31)[0] != CONNECTED:
        return None
    vendor, product = struct.unpack_from("<HH", answer, 4 + 8)      # after the port's number: the device descriptor
    return f"{vendor:04x}:{product:04x}", answer[23]


def usb_speeds() -> dict[str, int]:
    """{vendor and product number: speed} of every USB device; the fastest of two of the same kind."""
    from ctypes import wintypes
    k, cm = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("cfgmgr32")
    k.CreateFileW.restype = wintypes.HANDLE
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                              wintypes.DWORD, wintypes.HANDLE]
    k.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                  wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    guid = (ctypes.c_byte * 16).from_buffer_copy(HUB_INTERFACE.bytes_le)
    size = wintypes.ULONG()
    if cm.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), guid, None, 0) or not size.value:
        return {}
    names = ctypes.create_unicode_buffer(size.value)
    if cm.CM_Get_Device_Interface_ListW(guid, None, names, size, 0):
        return {}

    def ask(handle, code: int, question: bytes, room: int) -> bytes:
        buffer, got = ctypes.create_string_buffer(question, room), wintypes.DWORD()
        done = k.DeviceIoControl(handle, code, buffer, room, buffer, room, ctypes.byref(got), None)
        return buffer.raw[:got.value] if done else b""
    found: dict[str, int] = {}
    for name in (n for n in names[:size.value].split("\0") if n):
        handle = k.CreateFileW(name, GENERIC_WRITE, SHARE_READ_WRITE, None, OPEN_EXISTING, 0, None)
        if handle in (None, wintypes.HANDLE(-1).value):
            continue
        try:
            hub = ask(handle, IOCTL_NODE_INFORMATION, bytes(4), 76)
            for port in range(1, (hub[6] if len(hub) > 6 else 0) + 1):      # the hub descriptor's number of ports
                device = connection(ask(handle, IOCTL_NODE_CONNECTION, struct.pack("<I", port), 35 + 30 * 11))
                if device:
                    found[device[0]] = max(device[1], found.get(device[0], 0))
        finally:
            k.CloseHandle(handle)
    return found


def screen_modes() -> list[str]:
    """The resolution each screen of the desktop runs at, in real pixels: 3840x2160."""
    user = ctypes.WinDLL("user32")
    found = []
    device, n = _DisplayDevice(size=ctypes.sizeof(_DisplayDevice)), 0
    while user.EnumDisplayDevicesW(None, n, ctypes.byref(device), 0):
        n += 1
        mode = ctypes.create_string_buffer(220)                 # DEVMODEW: its size at 68, the pixels at 172 and 176
        struct.pack_into("<H", mode, 68, len(mode))
        if device.flags & ATTACHED and user.EnumDisplaySettingsW(device.name, CURRENT_SETTINGS, mode):
            found.append("{}x{}".format(*struct.unpack_from("<II", mode, 172)))
    return found


def fastest(values: dict[str, dict[str, float]]) -> int:
    """The fastest core's clock in MHz from the counters' values, its base clock times its performance; 0 without
    them. The totals are left out."""
    base = values.get("base", {})
    return round(max((base.get(core, 0.0) * part / 100 for core, part in values.get("performance", {}).items()
                      if "_Total" not in core), default=0.0))


def clock_now() -> int:
    counters = sensors.Counters(CLOCKS)
    try:
        time.sleep(CLOCK_SAMPLE_S)
        return fastest(counters.values())
    finally:
        counters.close()


def reading() -> sensors.Reading:
    """Core's sensors, read once."""
    reader = sensors.Sensors()
    try:
        return reader.read()
    finally:
        reader.close()


READERS: dict[str, Callable[[], object]] = {"adapters": adapters, "usb_speeds": usb_speeds, "modes": screen_modes,
                                            "clock": clock_now, "sensors": reading}


def read(readers: dict[str, Callable[[], object]] | None = None) -> dict:
    """Each reader's answer by its name; one that fails is left out. {} off Windows."""
    if not WINDOWS and readers is None:
        return {}
    found = {}
    for name, reader in (readers or READERS).items():
        try:
            found[name] = reader()
        except (OSError, AttributeError, ValueError, struct.error) as exc:
            applog.once(f"Sys info could not read the {name.replace('_', ' ')} ({type(exc).__name__}).")
    return found
