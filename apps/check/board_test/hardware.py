# SPDX-License-Identifier: GPL-3.0-or-later
"""What Windows tells any user about the board, without an administrator's rights and without the registry: the
firmware's SMBIOS tables (GetSystemFirmwareTable "RSMB"), the drives' model, serial, bus and size (DeviceIoControl
on \\\\.\\PhysicalDriveN opened for no access), the volumes' serial numbers (GetVolumeInformationW), the network
adapters' MAC addresses (GetAdaptersAddresses) and the CPU's cores and threads (GetLogicalProcessorInformationEx).
Checked on the BC-250 under a user's rights, 09-12-2026. Each reader answers empty off Windows or when Windows has
no answer; the parsers are separate, so the tests give them recorded bytes."""

from __future__ import annotations

import ctypes
import struct
import uuid
from dataclasses import dataclass, field
from pathlib import Path

RSMB = int.from_bytes(b"RSMB", "big")       # the raw SMBIOS table's provider
STORAGE_QUERY_PROPERTY = 0x2D1400           # IOCTL_STORAGE_QUERY_PROPERTY: the drive's descriptor
DRIVE_GEOMETRY_EX = 0x700A0                 # IOCTL_DISK_GET_DRIVE_GEOMETRY_EX: its size, with no access
VOLUME_DISK_EXTENTS = 0x560000              # IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS: the drives a volume lies on
BUS_NVME = 17                               # STORAGE_BUS_TYPE's BusTypeNvme
MAX_DRIVES = 16                             # PhysicalDrive0 to 15 are read; numbers may have gaps
FIXED, REMOVABLE = 3, 2                     # GetDriveTypeW's answers
INVALID_HANDLE = ctypes.c_void_p(-1).value
PLACEHOLDERS = {"", "none", "default string", "to be filled by o.e.m.", "system serial number", "0"}


@dataclass
class Smbios:
    """The firmware's own strings: the BIOS (type 0), the system's serial and UUID (type 1), the board's (type 2)
    and the case's (type 3) serials."""
    bios_vendor: str = ""
    bios_version: str = ""
    bios_date: str = ""
    serials: list[str] = field(default_factory=list)
    uuid: str = ""                          # as Windows writes it: 03000200-0400-...


@dataclass
class Drive:
    number: int                             # N of \\.\PhysicalDriveN
    model: str
    serial: str
    bus: int
    size: int                               # bytes, 0 unknown

    @property
    def nvme(self) -> bool:
        return self.bus == BUS_NVME


def _placeholder(text: str) -> bool:
    return text.strip().lower() in PLACEHOLDERS


def parse_smbios(raw: bytes) -> Smbios:
    """GetSystemFirmwareTable's RSMB answer: an 8-byte header with the table's length, then the structures, each a
    formatted part and its strings."""
    found = Smbios()
    if len(raw) < 8:
        return found
    length = struct.unpack_from("<I", raw, 4)[0]
    data = raw[8:8 + length]
    i = 0
    while i + 4 <= len(data):
        kind, size = data[i], data[i + 1]
        end = data.find(b"\0\0", i + size)
        if size < 4 or end < 0:
            break
        strings = data[i + size:end].split(b"\0")

        def text(offset: int) -> str:
            index = data[i + offset] if offset < size else 0
            return strings[index - 1].decode("ascii", "replace").strip() if 0 < index <= len(strings) else ""
        if kind == 0:
            found.bios_vendor, found.bios_version, found.bios_date = text(4), text(5), text(8)
        elif kind in (1, 2, 3):
            serial = text(7)
            if not _placeholder(serial) and serial not in found.serials:
                found.serials.append(serial)
            if kind == 1 and size >= 24:
                raw_id = data[i + 8:i + 24]
                if raw_id not in (b"\0" * 16, b"\xff" * 16):
                    found.uuid = str(uuid.UUID(bytes_le=raw_id)).upper()
        elif kind == 127:
            break
        i = end + 2
    return found


def smbios() -> Smbios:
    """The firmware's SMBIOS strings, as any user may read them."""
    try:
        kernel = ctypes.WinDLL("kernel32")  # type: ignore[attr-defined]  # Windows only
    except (AttributeError, OSError):
        return Smbios()
    kernel.GetSystemFirmwareTable.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
    size = kernel.GetSystemFirmwareTable(RSMB, 0, None, 0)
    if not size:
        return Smbios()
    buffer = ctypes.create_string_buffer(size)
    if kernel.GetSystemFirmwareTable(RSMB, 0, buffer, size) != size:
        return Smbios()
    return parse_smbios(buffer.raw)


def parse_descriptor(raw: bytes) -> tuple[str, str, int]:
    """STORAGE_DEVICE_DESCRIPTOR: the model, the serial and the bus type."""
    def text(offset: int) -> str:
        at = struct.unpack_from("<I", raw, offset)[0] if len(raw) >= offset + 4 else 0
        if not at or at >= len(raw):
            return ""
        return raw[at:raw.find(b"\0", at)].decode("ascii", "replace").strip()
    bus = struct.unpack_from("<I", raw, 28)[0] if len(raw) >= 32 else 0
    return text(16), text(24), bus


def _kernel():
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only
    kernel.CreateFileW.restype = w.HANDLE
    kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    kernel.DeviceIoControl.argtypes = [w.HANDLE, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, w.DWORD,
                                       ctypes.POINTER(w.DWORD), ctypes.c_void_p]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    return kernel


def _control(kernel, device: str, code: int, query: bytes = b"", size: int = 1024) -> bytes | None:
    """One DeviceIoControl on *device*, opened for no access (what a user may do); None when Windows refuses."""
    from ctypes import wintypes as w
    handle = kernel.CreateFileW(device, 0, 3, None, 3, 0, None)     # share read and write, open existing
    if not handle or handle == INVALID_HANDLE:
        return None
    try:
        out = ctypes.create_string_buffer(size)
        got = w.DWORD()
        if not kernel.DeviceIoControl(handle, code, query or None, len(query), out, size, ctypes.byref(got), None):
            return None
        return out.raw[:got.value]
    finally:
        kernel.CloseHandle(handle)


def drives() -> list[Drive]:
    """The physical drives Windows has now."""
    try:
        kernel = _kernel()
    except (AttributeError, OSError):
        return []
    found = []
    for number in range(MAX_DRIVES):
        device = f"\\\\.\\PhysicalDrive{number}"
        descriptor = _control(kernel, device, STORAGE_QUERY_PROPERTY, struct.pack("<II4s", 0, 0, b""))
        if descriptor is None:
            continue
        model, serial, bus = parse_descriptor(descriptor)
        geometry = _control(kernel, device, DRIVE_GEOMETRY_EX, size=256)
        size = struct.unpack_from("<q", geometry, 24)[0] if geometry and len(geometry) >= 32 else 0
        found.append(Drive(number, model, serial, bus, size))
    return found


def system_drive_number(root: str) -> int | None:
    """The drive the volume *root* (C:\\) lies on: its first extent's disk."""
    try:
        kernel = _kernel()
    except (AttributeError, OSError):
        return None
    extents = _control(kernel, f"\\\\.\\{root[:2]}", VOLUME_DISK_EXTENTS, size=256)
    if not extents or len(extents) < 12 or struct.unpack_from("<I", extents, 0)[0] < 1:
        return None
    return struct.unpack_from("<I", extents, 8)[0]


def volume_serials() -> list[str]:
    """The serial numbers of the fixed and removable volumes, as Windows writes them: 72A5-4075."""
    from bc250_core.drives import drive_types
    try:
        kernel = ctypes.WinDLL("kernel32")  # type: ignore[attr-defined]  # Windows only
    except (AttributeError, OSError):
        return []
    found = []
    for letter, kind in drive_types():
        if kind not in (FIXED, REMOVABLE):
            continue
        serial = ctypes.c_uint32()
        if kernel.GetVolumeInformationW(f"{letter}:\\", None, 0, ctypes.byref(serial), None, None, None, 0):
            if serial.value:
                found.append(f"{serial.value >> 16:04X}-{serial.value & 0xFFFF:04X}")
    return found


def mac_addresses() -> list[str]:
    """The network adapters' MAC addresses, as Windows writes them: A8-A1-59-B2-84-3D."""
    from ctypes import wintypes as w

    class Adapter(ctypes.Structure):        # IP_ADAPTER_ADDRESSES, up to the physical address
        pass
    Adapter._fields_ = [("length", w.ULONG), ("index", w.DWORD), ("next", ctypes.POINTER(Adapter)),
                        ("name", ctypes.c_char_p), ("unicast", ctypes.c_void_p), ("anycast", ctypes.c_void_p),
                        ("multicast", ctypes.c_void_p), ("dns", ctypes.c_void_p), ("suffix", ctypes.c_wchar_p),
                        ("description", ctypes.c_wchar_p), ("friendly", ctypes.c_wchar_p),
                        ("address", ctypes.c_ubyte * 8), ("address_length", w.DWORD)]
    try:
        api = ctypes.WinDLL("iphlpapi")  # type: ignore[attr-defined]  # Windows only
    except (AttributeError, OSError):
        return []
    size = w.ULONG(32768)
    for _attempt in range(3):
        buffer = ctypes.create_string_buffer(size.value)
        result = api.GetAdaptersAddresses(0, 0x0F, None, buffer, ctypes.byref(size))   # no addresses, no DNS
        if result != 111:                   # ERROR_BUFFER_OVERFLOW: *size* is the size it needs
            break
    if result != 0:
        return []
    found = []
    adapter = ctypes.cast(buffer, ctypes.POINTER(Adapter))
    while adapter:
        item = adapter.contents
        address = bytes(item.address[:min(item.address_length, 8)])
        if len(address) == 6 and address.strip(b"\0"):
            mac = "-".join(f"{b:02X}" for b in address)
            if mac not in found:
                found.append(mac)
        adapter = item.next
    return found


def parse_processors(raw: bytes) -> tuple[int, int]:
    """GetLogicalProcessorInformationEx's RelationProcessorCore records: (cores, threads)."""
    cores = threads = offset = 0
    while offset + 8 <= len(raw):
        _relation, size = struct.unpack_from("<II", raw, offset)
        if size < 32:
            break
        groups = struct.unpack_from("<H", raw, offset + 30)[0]
        for group in range(groups):
            threads += bin(struct.unpack_from("<Q", raw, offset + 32 + group * 16)[0]).count("1")
        cores += 1
        offset += size
    return cores, threads


def cpu_topology() -> tuple[int, int] | None:
    """(cores, threads) Windows runs on now; None off Windows."""
    from ctypes import wintypes as w
    try:
        kernel = ctypes.WinDLL("kernel32")  # type: ignore[attr-defined]  # Windows only
    except (AttributeError, OSError):
        return None
    kernel.GetLogicalProcessorInformationEx.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(w.DWORD)]
    size = w.DWORD(0)
    kernel.GetLogicalProcessorInformationEx(0, None, ctypes.byref(size))     # RelationProcessorCore
    if not size.value:
        return None
    buffer = ctypes.create_string_buffer(size.value)
    if not kernel.GetLogicalProcessorInformationEx(0, buffer, ctypes.byref(size)):
        return None
    cores, threads = parse_processors(buffer.raw[:size.value])
    return (cores, threads) if cores else None


def windows_root() -> str:
    """The volume Windows runs from: C:\\ on most machines."""
    import os
    return str(Path(os.environ.get("SystemRoot", r"C:\Windows")).anchor or "C:\\")
