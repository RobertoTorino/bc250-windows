# SPDX-License-Identifier: GPL-3.0-or-later
"""A controller's Bluetooth connection on Windows: its address, from the device property Windows keeps on the
Bluetooth device the controller's HID device hangs under (DEVPKEY_Bluetooth_DeviceAddress), and ending the
connection through the Bluetooth radio (IOCTL_BTH_DISCONNECT_DEVICE), which a user without administrator rights may
send. A DualSense switches itself off when its Bluetooth connection ends. The app never shows the address."""

from __future__ import annotations

import ctypes
import uuid
from ctypes import wintypes

ADDRESS_KEY = (uuid.UUID("2bd67d8b-8beb-48d5-87e0-6cda3428040a"), 1)    # DEVPKEY_Bluetooth_DeviceAddress
DISCONNECT = 0x41000C               # IOCTL_BTH_DISCONNECT_DEVICE: CTL_CODE(FILE_DEVICE_BLUETOOTH, 3, BUFFERED, ANY)
PARENTS = 3                         # the HID device, its Bluetooth service and the Bluetooth device


def _key(key: tuple[uuid.UUID, int]):
    return (ctypes.c_byte * 20).from_buffer_copy(key[0].bytes_le + key[1].to_bytes(4, "little"))


def address(instance: str) -> str:
    """The Bluetooth address of the device with this instance ID, as Windows writes it (12 hex digits), or "" when
    neither it nor its parents carry one: then it is not on Bluetooth."""
    cm = ctypes.WinDLL("cfgmgr32")
    node = wintypes.DWORD()
    if not instance or cm.CM_Locate_DevNodeW(ctypes.byref(node), instance, 0):
        return ""
    for _step in range(PARENTS + 1):
        kind, size = wintypes.ULONG(), wintypes.ULONG(256)
        buffer = ctypes.create_string_buffer(256)
        if not cm.CM_Get_DevNode_PropertyW(node, _key(ADDRESS_KEY), ctypes.byref(kind), buffer, ctypes.byref(size),
                                           0):
            text = buffer.raw[:size.value].decode("utf-16-le").rstrip("\0")
            if len(text) == 12 and all(c in "0123456789abcdefABCDEF" for c in text):
                return text.upper()
        parent = wintypes.DWORD()
        if cm.CM_Get_Parent(ctypes.byref(parent), node, 0):
            return ""
        node = parent
    return ""


class _RadioParams(ctypes.Structure):           # BLUETOOTH_FIND_RADIO_PARAMS
    _fields_ = [("size", wintypes.DWORD)]


def disconnect(device_address: str) -> str:
    """Asks each Bluetooth radio to end the connection to *device_address*; what went wrong, or ""."""
    try:
        bt = ctypes.WinDLL("bthprops.cpl", use_last_error=True)
    except OSError:
        return "Windows has no Bluetooth on this PC."
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    bt.BluetoothFindFirstRadio.restype = wintypes.HANDLE
    bt.BluetoothFindFirstRadio.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.HANDLE)]
    bt.BluetoothFindNextRadio.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HANDLE)]
    bt.BluetoothFindRadioClose.argtypes = [wintypes.HANDLE]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                  ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    value = ctypes.c_ulonglong(int(device_address, 16))
    params, radio = _RadioParams(ctypes.sizeof(_RadioParams)), wintypes.HANDLE()
    search = bt.BluetoothFindFirstRadio(ctypes.byref(params), ctypes.byref(radio))
    if not search:
        return "Windows found no Bluetooth radio."
    problem = "Bluetooth did not let go of the controller."
    try:
        while True:
            done = wintypes.DWORD()
            try:
                if k.DeviceIoControl(radio, DISCONNECT, ctypes.byref(value), 8, None, 0, ctypes.byref(done), None):
                    return ""
                code = ctypes.get_last_error()
                problem = f"Bluetooth did not let go of the controller: {ctypes.FormatError(code).strip()}"
            finally:
                k.CloseHandle(radio)
            if not bt.BluetoothFindNextRadio(search, ctypes.byref(radio)):
                return problem
    finally:
        bt.BluetoothFindRadioClose(search)
