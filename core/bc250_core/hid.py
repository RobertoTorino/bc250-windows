# SPDX-License-Identifier: GPL-3.0-or-later
"""HID devices through Windows' own HID class driver (hid.dll, cfgmgr32 and kernel32), as a user without
administrator rights may use them: the device interfaces of the HID class, each one's vendor, product and top-level
usage, its connection (the parent device's enumerator: USB, or Bluetooth's BTHENUM), and its feature, input and
output reports. Windows passes every input report to every program that has the device open, so the app reads
beside Steam and games.

Windows wants a report buffer exactly as long as the device's longest report of its kind (HIDP_CAPS), with the
report ID first; the HID class driver then sends the report at the length the device declares for that ID."""

from __future__ import annotations

import ctypes
import uuid
from ctypes import wintypes
from dataclasses import dataclass

GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
SHARE_READ_WRITE, OPEN_EXISTING = 3, 3
FILE_FLAG_OVERLAPPED = 0x40000000
ERROR_IO_PENDING, ERROR_SHARING_VIOLATION = 997, 32
WAIT_TIMEOUT = 0x102
HIDP_STATUS_SUCCESS = 0x00110000
CR_SUCCESS = 0
INSTANCE_ID = (uuid.UUID("78c34fc8-104a-4aca-9ea4-524d52996e57"), 256)  # DEVPKEY_Device_InstanceId
BUSES = {"USB": "usb", "BTHENUM": "bluetooth", "BTHLEDEVICE": "bluetooth", "BTHLE": "bluetooth"}


class _Attributes(ctypes.Structure):           # HIDD_ATTRIBUTES
    _fields_ = [("size", wintypes.ULONG), ("vendor", wintypes.USHORT), ("product", wintypes.USHORT),
                ("version", wintypes.USHORT)]


class _Caps(ctypes.Structure):                 # HIDP_CAPS
    _fields_ = [("usage", wintypes.USHORT), ("usage_page", wintypes.USHORT), ("input_length", wintypes.USHORT),
                ("output_length", wintypes.USHORT), ("feature_length", wintypes.USHORT),
                ("reserved", wintypes.USHORT * 17), ("rest", wintypes.USHORT * 10)]


class _Overlapped(ctypes.Structure):
    _fields_ = [("internal", ctypes.c_void_p), ("internal_high", ctypes.c_void_p), ("offset", wintypes.DWORD),
                ("offset_high", wintypes.DWORD), ("event", wintypes.HANDLE)]


@dataclass(frozen=True)
class Info:
    """One HID device interface as Windows lists it."""

    path: str                       # the interface's path, to open it
    instance: str                   # the device's instance ID: the same while it stays connected
    vendor: int
    product: int
    usage_page: int
    usage: int
    bus: str                        # "usb", "bluetooth" or ""
    input_length: int
    output_length: int
    feature_length: int


def _libraries():
    hid, k, cm = ctypes.WinDLL("hid"), ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("cfgmgr32")
    k.CreateFileW.restype = wintypes.HANDLE
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                              wintypes.DWORD, wintypes.HANDLE]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                           ctypes.c_void_p]
    k.WriteFile.argtypes = k.ReadFile.argtypes
    k.GetOverlappedResult.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD),
                                      wintypes.BOOL]
    k.CancelIoEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    k.CreateEventW.restype = wintypes.HANDLE
    k.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.WaitForSingleObject.restype = wintypes.DWORD
    for name in ("HidD_GetAttributes", "HidD_GetPreparsedData", "HidD_FreePreparsedData", "HidD_GetFeature",
                 "HidD_SetFeature", "HidD_FlushQueue"):
        getattr(hid, name).restype = wintypes.BOOLEAN
    hid.HidD_GetAttributes.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Attributes)]
    hid.HidD_GetPreparsedData.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
    hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
    hid.HidD_GetFeature.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
    hid.HidD_SetFeature.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
    hid.HidD_FlushQueue.argtypes = [wintypes.HANDLE]
    hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Caps)]
    hid.HidP_GetCaps.restype = ctypes.c_long
    return hid, k, cm


_LIBS = None


def libraries():
    global _LIBS
    if _LIBS is None:
        _LIBS = _libraries()
    return _LIBS


def _invalid(handle) -> bool:
    return handle in (None, wintypes.HANDLE(-1).value)


def _error(text: str) -> OSError:
    code = ctypes.get_last_error()
    return OSError(code, f"{text} ({ctypes.FormatError(code).strip()})" if code else text)


def _bus(cm, interface: str) -> tuple[str, str]:
    """(the device's instance ID, its connection from its parent's enumerator)."""
    key = (ctypes.c_byte * 20).from_buffer_copy(INSTANCE_ID[0].bytes_le + INSTANCE_ID[1].to_bytes(4, "little"))
    kind, size = wintypes.ULONG(), wintypes.ULONG(1024)
    buffer = ctypes.create_string_buffer(1024)
    if cm.CM_Get_Device_Interface_PropertyW(interface, key, ctypes.byref(kind), buffer, ctypes.byref(size), 0):
        return "", ""
    instance = buffer.raw[:size.value].decode("utf-16-le").rstrip("\0")
    node, parent = wintypes.DWORD(), wintypes.DWORD()
    if cm.CM_Locate_DevNodeW(ctypes.byref(node), instance, 0) or cm.CM_Get_Parent(ctypes.byref(parent), node, 0):
        return instance, ""
    name = ctypes.create_unicode_buffer(1024)
    if cm.CM_Get_Device_IDW(parent, name, 1024, 0):
        return instance, ""
    return instance, BUSES.get(name.value.split("\\", 1)[0].upper(), "")


def paths() -> list[str]:
    """The path of every HID device interface Windows lists now. No device is opened."""
    hid, _k, cm = libraries()
    guid = (ctypes.c_byte * 16)()
    hid.HidD_GetHidGuid(guid)
    size = wintypes.ULONG()
    if cm.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), guid, None, 0) or not size.value:
        return []
    names = ctypes.create_unicode_buffer(size.value)
    if cm.CM_Get_Device_Interface_ListW(guid, None, names, size.value, 0):
        return []
    return [name for name in names[:size.value].split("\0") if name]


def devices() -> list[Info]:
    """Every HID device interface Windows lists now; one that does not answer is left out."""
    hid, k, cm = libraries()
    found = []
    for path in paths():
        handle = k.CreateFileW(path, 0, SHARE_READ_WRITE, None, OPEN_EXISTING, 0, None)
        if _invalid(handle):
            continue
        try:
            attributes = _Attributes(ctypes.sizeof(_Attributes))
            preparsed, caps = ctypes.c_void_p(), _Caps()
            if not hid.HidD_GetAttributes(handle, ctypes.byref(attributes)) or \
                    not hid.HidD_GetPreparsedData(handle, ctypes.byref(preparsed)):
                continue
            try:
                if hid.HidP_GetCaps(preparsed, ctypes.byref(caps)) & 0xFFFFFFFF != HIDP_STATUS_SUCCESS:
                    continue
            finally:
                hid.HidD_FreePreparsedData(preparsed)
        finally:
            k.CloseHandle(handle)
        instance, bus = _bus(cm, path)
        found.append(Info(path, instance, attributes.vendor, attributes.product, caps.usage_page, caps.usage, bus,
                          caps.input_length, caps.output_length, caps.feature_length))
    return found


def in_use(path: str) -> bool:
    """Whether another program has the device open: Windows refuses to open it for this program alone then."""
    _hid, k, _cm = libraries()
    handle = k.CreateFileW(path, GENERIC_READ, 0, None, OPEN_EXISTING, 0, None)
    if _invalid(handle):
        return ctypes.get_last_error() == ERROR_SHARING_VIOLATION
    k.CloseHandle(handle)
    return False


class Device:
    """An open HID device: feature reports, output reports and input reports, each padded to the length Windows
    wants (Info's lengths)."""

    def __init__(self, info: Info):
        self.info = info
        self.hid, self.k, _cm = libraries()
        self.handle = self.k.CreateFileW(info.path, GENERIC_READ | GENERIC_WRITE, SHARE_READ_WRITE, None,
                                         OPEN_EXISTING, FILE_FLAG_OVERLAPPED, None)
        if _invalid(self.handle):
            raise _error("Windows did not open the controller")
        self.event = self.k.CreateEventW(None, True, False, None)

    def size(self, _report_id: int = 0) -> int:
        return self.info.feature_length or 64

    def get_feature(self, report_id: int) -> bytes:
        buffer = ctypes.create_string_buffer(self.size(report_id))
        buffer[0] = report_id
        if not self.hid.HidD_GetFeature(self.handle, buffer, len(buffer)):
            raise _error(f"The controller did not give report 0x{report_id:02x}")
        return buffer.raw

    def set_feature(self, data: bytes) -> None:
        if len(data) > self.size(data[0]):
            raise ValueError(f"report 0x{data[0]:02x} is {self.size(data[0])} bytes, but {len(data)} were given")
        buffer = ctypes.create_string_buffer(bytes(data).ljust(self.size(data[0]), b"\0"), self.size(data[0]))
        if not self.hid.HidD_SetFeature(self.handle, buffer, len(buffer)):
            raise _error(f"The controller did not take report 0x{data[0]:02x}")

    def _io(self, write: bool, buffer, timeout_ms: int) -> int:
        """One overlapped read or write; the bytes moved, 0 when nothing came within *timeout_ms*."""
        overlapped = _Overlapped(event=self.event)
        done = wintypes.DWORD()
        call = self.k.WriteFile if write else self.k.ReadFile
        if not call(self.handle, buffer, len(buffer), None, ctypes.byref(overlapped)):
            if ctypes.get_last_error() != ERROR_IO_PENDING:
                raise _error("The controller did not answer")
            if self.k.WaitForSingleObject(self.event, timeout_ms) == WAIT_TIMEOUT:
                self.k.CancelIoEx(self.handle, ctypes.byref(overlapped))
                self.k.GetOverlappedResult(self.handle, ctypes.byref(overlapped), ctypes.byref(done), True)
                return 0
        if not self.k.GetOverlappedResult(self.handle, ctypes.byref(overlapped), ctypes.byref(done), True):
            raise _error("The controller did not answer")
        return done.value

    def write(self, data: bytes, timeout_ms: int = 1000) -> None:
        """An output report, padded to the device's output length."""
        length = self.info.output_length or len(data)
        if len(data) > length:
            raise ValueError(f"the output report is {length} bytes, but {len(data)} were given")
        buffer = ctypes.create_string_buffer(bytes(data).ljust(length, b"\0"), length)
        if not self._io(True, buffer, timeout_ms):
            raise OSError(0, "The controller did not take the report in time")

    def read(self, timeout_ms: int = 100) -> bytes:
        """The next input report, with its ID first; b"" when none came within *timeout_ms*."""
        buffer = ctypes.create_string_buffer(self.info.input_length or 64)
        got = self._io(False, buffer, timeout_ms)
        return buffer.raw[:got]

    def latest(self, timeout_ms: int = 100) -> bytes:
        """The next input report from now on. The reports that waited are dropped, so a program that looks a few
        times a second need not read them all."""
        self.hid.HidD_FlushQueue(self.handle)
        return self.read(timeout_ms)

    def close(self) -> None:
        if self.handle is not None:
            handle, self.handle = self.handle, None
            self.k.CloseHandle(handle)
            self.k.CloseHandle(self.event)

    def __enter__(self) -> Device:
        return self

    def __exit__(self, *_exc) -> None:
        self.close()
