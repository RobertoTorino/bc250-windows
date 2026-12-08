# SPDX-License-Identifier: GPL-3.0-or-later
"""What Windows tells a user without administrator rights about the disks, through kernel32 and cfgmgr32. smart.py
turns the answers into drives; tests give it a source of recorded answers instead (Windows, below, is the real one).

- The disks are the interfaces of the disk class (GUID_DEVINTERFACE_DISK), each opened with no access rights:
  IOCTL_STORAGE_QUERY_PROPERTY then still answers.
- StorageDeviceProperty: the vendor, the model, the firmware, the serial and the bus.
- IOCTL_DISK_GET_DRIVE_GEOMETRY_EX: the size. IOCTL_STORAGE_GET_DEVICE_NUMBER: the disk's number.
- StorageDeviceProtocolSpecificProperty, protocol NVMe: the health log (log page 02h) and Identify Controller.
- The PCIe link: the disk's parent is its NVMe controller; DEVPKEY_PciDevice_*Link* of that and of its port.
- The volumes: FindFirstVolume, their mount paths and the disks they lie on (IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS).

Windows' StorageReliabilityCounter has the same values but needs administrator rights (tested 07-12-2026)."""

from __future__ import annotations

import ctypes
import struct
import uuid
from ctypes import wintypes
from dataclasses import dataclass, field

DISK_INTERFACE = uuid.UUID("53f56307-b6bf-11d0-94f2-00a0c91efb8b")     # GUID_DEVINTERFACE_DISK
INSTANCE_ID = (uuid.UUID("78c34fc8-104a-4aca-9ea4-524d52996e57"), 256)  # DEVPKEY_Device_InstanceId
PCI_LINK = uuid.UUID("3ab22e31-8264-4b4e-9af5-a8d2d8e33e62")            # DEVPKEY_PciDevice_*
CURRENT_SPEED, CURRENT_WIDTH, MAX_SPEED, MAX_WIDTH = 9, 10, 11, 12

IOCTL_STORAGE_QUERY_PROPERTY = 0x2D1400
IOCTL_STORAGE_GET_DEVICE_NUMBER = 0x2D1080
IOCTL_DISK_GET_DRIVE_GEOMETRY_EX = 0x700A0
IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS = 0x560000
STORAGE_DEVICE_PROPERTY = 0
STORAGE_DEVICE_PROTOCOL_SPECIFIC = 50
PROTOCOL_NVME = 3
NVME_IDENTIFY, NVME_LOG_PAGE = 1, 2
IDENTIFY_CONTROLLER, HEALTH_LOG = 1, 2
HEALTH_SIZE, IDENTIFY_SIZE = 512, 4096
SPECIFIC_SIZE = 40                      # STORAGE_PROTOCOL_SPECIFIC_DATA
SHARE_READ_WRITE, OPEN_EXISTING = 3, 3
CR_SUCCESS = 0
DEVPROP_TYPE_UINT32 = 7


class DiskError(OSError):
    pass


@dataclass
class Link:
    """A PCIe device's link as Windows gives it: the speed as its generation's number (3 is PCIe 3.0), the width in
    lanes; None where Windows reports none."""

    speed: int | None = None
    width: int | None = None
    max_speed: int | None = None
    max_width: int | None = None


@dataclass
class Disk:
    number: int
    descriptor: bytes = b""                 # STORAGE_DEVICE_DESCRIPTOR
    size: int = 0
    health: bytes | None = None             # the NVMe health log; None: not read
    health_error: str = ""
    identify: bytes | None = None           # NVMe Identify Controller
    controller: Link = field(default_factory=Link)     # the drive's side of its PCIe link
    port: Link = field(default_factory=Link)           # the board's port it sits in


def protocol_query(kind: int, value: int, size: int) -> bytes:
    """STORAGE_PROPERTY_QUERY for an NVMe command, its STORAGE_PROTOCOL_SPECIFIC_DATA after it."""
    spec = struct.pack("<IIIIII", PROTOCOL_NVME, kind, value, 0, SPECIFIC_SIZE, size) + b"\0" * 16
    return struct.pack("<II", STORAGE_DEVICE_PROTOCOL_SPECIFIC, 0) + spec


def protocol_data(answer: bytes) -> bytes:
    """The data of a protocol answer: STORAGE_PROTOCOL_DATA_DESCRIPTOR is Version, Size, then the specific data,
    whose ProtocolDataOffset counts from its start."""
    offset, length = struct.unpack_from("<II", answer, 8 + 16)
    return answer[8 + offset:8 + offset + length]


class Windows:
    """The real source: Windows' own answers."""

    def __init__(self) -> None:
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.cm = ctypes.WinDLL("cfgmgr32")
        self.k.CreateFileW.restype = wintypes.HANDLE
        self.k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        self.k.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                           ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                                           ctypes.c_void_p]
        self.k.CloseHandle.argtypes = [wintypes.HANDLE]
        self.k.FindFirstVolumeW.restype = wintypes.HANDLE
        self.k.FindFirstVolumeW.argtypes = [wintypes.LPWSTR, wintypes.DWORD]
        self.k.FindNextVolumeW.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD]
        self.k.FindVolumeClose.argtypes = [wintypes.HANDLE]
        self.k.GetVolumePathNamesForVolumeNameW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
                                                            ctypes.POINTER(wintypes.DWORD)]

    # kernel32

    def _open(self, path: str) -> int:
        handle = self.k.CreateFileW(path, 0, SHARE_READ_WRITE, None, OPEN_EXISTING, 0, None)
        if handle in (None, wintypes.HANDLE(-1).value):
            raise DiskError(ctypes.get_last_error(), f"Windows did not open the disk (error {ctypes.get_last_error()})")
        return handle

    def _ioctl(self, handle: int, code: int, query: bytes = b"", size: int = 4096) -> bytes:
        buffer = ctypes.create_string_buffer(max(size, len(query)))
        ctypes.memmove(buffer, query, len(query))
        got = wintypes.DWORD()
        if not self.k.DeviceIoControl(handle, code, buffer, len(query), buffer, len(buffer), ctypes.byref(got),
                                      None):
            error = ctypes.get_last_error()
            raise DiskError(error, f"Windows did not answer (error {error})")
        return buffer.raw[:got.value]

    # cfgmgr32

    def _interfaces(self) -> list[str]:
        guid = (ctypes.c_byte * 16).from_buffer_copy(DISK_INTERFACE.bytes_le)
        size = wintypes.ULONG()
        if self.cm.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), guid, None, 0) != CR_SUCCESS:
            raise DiskError(0, "Windows did not list the disks")
        buffer = ctypes.create_unicode_buffer(size.value)
        if self.cm.CM_Get_Device_Interface_ListW(guid, None, buffer, size.value, 0) != CR_SUCCESS:
            raise DiskError(0, "Windows did not list the disks")
        return [path for path in buffer[:size.value].split("\0") if path]

    def _key(self, fmtid: uuid.UUID, pid: int):
        return (ctypes.c_byte * 20).from_buffer_copy(fmtid.bytes_le + struct.pack("<I", pid))

    def _instance(self, interface: str) -> str:
        kind, size = wintypes.ULONG(), wintypes.ULONG(512)
        buffer = ctypes.create_string_buffer(512)
        if self.cm.CM_Get_Device_Interface_PropertyW(interface, self._key(*INSTANCE_ID), ctypes.byref(kind), buffer,
                                                     ctypes.byref(size), 0) != CR_SUCCESS:
            return ""
        return buffer.raw[:size.value].decode("utf-16-le").rstrip("\0")

    def _node(self, instance: str) -> int:
        node = wintypes.DWORD()
        return node.value if instance and self.cm.CM_Locate_DevNodeW(ctypes.byref(node), instance, 0) == CR_SUCCESS \
            else 0

    def _parent(self, node: int) -> int:
        parent = wintypes.DWORD()
        return parent.value if node and self.cm.CM_Get_Parent(ctypes.byref(parent), node, 0) == CR_SUCCESS else 0

    def _number(self, node: int, pid: int) -> int | None:
        kind, value, size = wintypes.ULONG(), wintypes.DWORD(), wintypes.ULONG(4)
        if not node or self.cm.CM_Get_DevNode_PropertyW(node, self._key(PCI_LINK, pid), ctypes.byref(kind),
                                                        ctypes.byref(value), ctypes.byref(size), 0) != CR_SUCCESS:
            return None
        return value.value if kind.value == DEVPROP_TYPE_UINT32 else None

    def _link(self, node: int) -> Link:
        return Link(*(self._number(node, pid) for pid in (CURRENT_SPEED, CURRENT_WIDTH, MAX_SPEED, MAX_WIDTH)))

    # the source

    def disks(self) -> list[Disk]:
        """Every disk Windows lists, its own answers each; a disk that does not open is left out."""
        found = []
        for interface in self._interfaces():
            try:
                handle = self._open(interface)
            except DiskError:
                continue
            try:
                number = struct.unpack_from("<I", self._ioctl(handle, IOCTL_STORAGE_GET_DEVICE_NUMBER), 4)[0]
                disk = Disk(number, self._ioctl(handle, IOCTL_STORAGE_QUERY_PROPERTY,
                                                struct.pack("<II", STORAGE_DEVICE_PROPERTY, 0) + b"\0" * 4))
                try:
                    disk.size = struct.unpack_from("<q", self._ioctl(handle, IOCTL_DISK_GET_DRIVE_GEOMETRY_EX), 24)[0]
                except DiskError:
                    pass
                try:
                    disk.health = protocol_data(self._ioctl(handle, IOCTL_STORAGE_QUERY_PROPERTY, protocol_query(
                        NVME_LOG_PAGE, HEALTH_LOG, HEALTH_SIZE), 8 + SPECIFIC_SIZE + HEALTH_SIZE))
                except DiskError as exc:
                    disk.health_error = exc.strerror or str(exc)
                try:
                    disk.identify = protocol_data(self._ioctl(handle, IOCTL_STORAGE_QUERY_PROPERTY, protocol_query(
                        NVME_IDENTIFY, IDENTIFY_CONTROLLER, IDENTIFY_SIZE), 8 + SPECIFIC_SIZE + IDENTIFY_SIZE))
                except DiskError:
                    pass
            except DiskError:
                continue
            finally:
                self.k.CloseHandle(handle)
            controller = self._parent(self._node(self._instance(interface)))
            disk.controller, disk.port = self._link(controller), self._link(self._parent(controller))
            found.append(disk)
        return found

    def volumes(self) -> list[tuple[list[str], list[int]]]:
        """Each volume's mount paths (C:\\, a folder) and the numbers of the disks it lies on."""
        found: list[tuple[list[str], list[int]]] = []
        name = ctypes.create_unicode_buffer(260)
        search = self.k.FindFirstVolumeW(name, 260)
        if search in (None, wintypes.HANDLE(-1).value):
            return found
        try:
            while True:
                paths, got = ctypes.create_unicode_buffer(1024), wintypes.DWORD()
                mounts = []
                if self.k.GetVolumePathNamesForVolumeNameW(name.value, paths, 1024, ctypes.byref(got)):
                    mounts = [path for path in paths[:got.value].split("\0") if path]
                disks: list[int] = []
                try:
                    handle = self._open(name.value.rstrip("\\"))
                    try:
                        extents = self._ioctl(handle, IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS)
                        disks = [struct.unpack_from("<I", extents, 8 + 24 * i)[0]
                                 for i in range(struct.unpack_from("<I", extents)[0])]
                    finally:
                        self.k.CloseHandle(handle)
                except DiskError:
                    pass
                if mounts and disks:
                    found.append((mounts, disks))
                if not self.k.FindNextVolumeW(search, name, 260):
                    break
        finally:
            self.k.FindVolumeClose(search)
        return found
