# SPDX-License-Identifier: GPL-3.0-or-later
"""The screen: finding it, its serial port and its protocol. No Qt, so it is tested on its own.

Turzx's USB IPS screens (the Turing Smart Screen 3.5" and the UsbMonitor 3.5", 5" and 7" of the same family) are USB
serial devices (CDC-ACM, USB ID 1a86:5722): Windows' own driver for them (usbser) makes them a COM port, so they need
no driver of their own. find() reads the USB devices Windows lists (cfgmgr32) and the port name Windows gave each
one, as a user without administrator rights may.

Each command is 6 bytes: four 10-bit values (x, y, end x, end y) packed into the first five bytes, then the command.
A picture is a DISPLAY_BITMAP command for a rectangle followed by its pixels, RGB565 little-endian, row by row, so a
part of the screen can be redrawn on its own. On the owner's Turing 3.5" (22-10-2026): no answer to HELLO, a full
screen of 320x480 takes 1.85 s (about 166 KB/s), a partial update works, and brightness runs from 0 (brightest)
to 255 (darkest).

The screen does not resynchronize by itself: a picture cut off halfway (the app killed while sending, on the owner's
board 22-10-2026) leaves it waiting for the rest, and everything sent after that, commands included, lands in that
picture, shifted. reset() floods the port with the RESET command byte, as much as the largest picture: while the
screen still waits for pixels the bytes fill them, and then whatever 6 bytes it reads as a command are RESET. The
screen restarts (it leaves USB and is back about 2 s later) in a clean state.

A command must be a USB transfer of its own: the screen takes the command from the start of a 64-byte USB packet and
drops the rest of that packet. With a picture's pixels in the same write, its first 58 bytes (29 pixels) were lost:
the picture showed 29 columns to the left, wrapped around, and the screen then took the next command as the missing
pixels, so every update after it landed wrong (the owner's Turing 3.5", 22-10-2026). Port.write therefore waits until
each write has gone out (FlushFileBuffers), and draw() writes the command and the pixels apart."""

from __future__ import annotations

import ctypes
import re
import uuid
from collections.abc import Callable
from ctypes import wintypes
from dataclasses import dataclass

VENDOR, PRODUCT = "1a86", "5722"
USB_ID = re.compile(r"^USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})(?:&[^\\]*)?\\(.+)$", re.IGNORECASE)

RESET, CLEAR, SCREEN_OFF, SCREEN_ON, SET_BRIGHTNESS, SET_ORIENTATION, DISPLAY_BITMAP, HELLO = (
    101, 102, 108, 109, 110, 121, 197, 69)
PORTRAIT = 0                                    # the screen's own orientation; the app turns its picture itself
HELLO_TIMEOUT_S = 1.0


@dataclass(frozen=True)
class Model:
    name: str
    short: str                                  # for the window's header
    width: int                                  # in the screen's portrait orientation
    height: int


TURING_35 = Model('Turing Smart Screen 3.5"', 'Turing 3.5"', 320, 480)
# The UsbMonitor screens answer HELLO with six times their size code; the Turing 3.5" does not answer.
MODELS = {bytes([1] * 6): Model('UsbMonitor 3.5"', 'UsbMonitor 3.5"', 320, 480),
          bytes([2] * 6): Model('UsbMonitor 5"', 'UsbMonitor 5"', 480, 800),
          bytes([3] * 6): Model('UsbMonitor 7"', 'UsbMonitor 7"', 600, 1024)}


FLOOD_BYTES = max(m.width * m.height for m in MODELS.values()) * 2 + 6     # the largest picture, with its command


def model_for(reply: bytes) -> Model:
    return MODELS.get(reply[:6], TURING_35)


@dataclass(frozen=True)
class Found:
    """A screen on USB: its port and what it says about itself."""
    port: str                                   # COM<n>
    product: str
    serial: str


# A USB device as Windows lists it: its instance ID (USB\VID_1A86&PID_5722\<serial>), the COM port Windows gave it
# ("" for none) and the name the device reports for itself
UsbPort = tuple[str, str, str]
GETIDLIST_PRESENT_USB = 0x00000101          # CM_GETIDLIST_FILTER_ENUMERATOR | CM_GETIDLIST_FILTER_PRESENT
KEY_QUERY_VALUE, OPEN_EXISTING_KEY, HARDWARE_KEY = 0x0001, 1, 0
BUS_REPORTED_NAME = (uuid.UUID("540b947e-8b40-45bc-a8a2-6a0b894cbda2"), 4)     # DEVPKEY_Device_BusReportedDeviceDesc


def _text(buffer, size: int) -> str:
    return buffer.raw[:size].decode("utf-16-le").split("\0", 1)[0]


def _hardware_value(cm, advapi, node, name: str) -> str:
    """The text value *name* in the device's hardware key (Device Parameters), read only; "" when it has none."""
    hkey, found = wintypes.HANDLE(), ""
    if not cm.CM_Open_DevNode_Key(node, KEY_QUERY_VALUE, 0, OPEN_EXISTING_KEY, ctypes.byref(hkey), HARDWARE_KEY):
        value, length = ctypes.create_string_buffer(512), wintypes.DWORD(512)
        if not advapi.RegQueryValueExW(hkey, name, None, None, value, ctypes.byref(length)):
            found = _text(value, length.value)
        advapi.RegCloseKey(hkey)
    return found


def usb_ports() -> list[UsbPort]:
    """Every USB device Windows has plugged in now, with its COM port: the value PortName that Windows' Ports class
    writes into each serial device's hardware key."""
    try:
        cm, advapi = ctypes.WinDLL("cfgmgr32"), ctypes.WinDLL("advapi32")
    except (AttributeError, OSError):
        return []
    size = wintypes.ULONG()
    if cm.CM_Get_Device_ID_List_SizeW(ctypes.byref(size), "USB", GETIDLIST_PRESENT_USB) or not size.value:
        return []
    names = ctypes.create_unicode_buffer(size.value)
    if cm.CM_Get_Device_ID_ListW("USB", names, size.value, GETIDLIST_PRESENT_USB):
        return []
    guid, pid = BUS_REPORTED_NAME
    key = (ctypes.c_byte * 20).from_buffer_copy(guid.bytes_le + pid.to_bytes(4, "little"))
    found = []
    for instance in (name for name in names[:size.value].split("\0") if name):
        node = wintypes.DWORD()
        if cm.CM_Locate_DevNodeW(ctypes.byref(node), instance, 0):
            continue
        port = _hardware_value(cm, advapi, node, "PortName")
        kind, length = wintypes.ULONG(), wintypes.ULONG(512)
        value = ctypes.create_string_buffer(512)
        product = _text(value, length.value) if not cm.CM_Get_DevNode_PropertyW(
            node, key, ctypes.byref(kind), value, ctypes.byref(length), 0) else ""
        found.append((instance, port, product))
    return found


def find(ports: Callable[[], list[UsbPort]] = usb_ports) -> list[Found]:
    """The screens plugged in, by USB ID, in the order of their COM ports. The serial number is the last part of the
    instance ID; Windows makes one up, with an "&" in it, for a device without its own."""
    found = []
    for instance, port, product in ports():
        match = USB_ID.match(instance)
        if match and port and (match[1].lower(), match[2].lower()) == (VENDOR, PRODUCT):
            serial = match[3] if "&" not in match[3] else ""
            found.append(Found(port, product, serial))
    return sorted(found, key=lambda f: (len(f.port), f.port))


def command(cmd: int, x: int = 0, y: int = 0, ex: int = 0, ey: int = 0) -> bytes:
    return bytes([x >> 2, ((x & 3) << 6) + (y >> 4), ((y & 15) << 4) + (ex >> 6),
                  ((ex & 63) << 2) + (ey >> 8), ey & 255, cmd])


def brightness_command(percent: int) -> bytes:
    """0..100 % as the screen's 255 (darkest) .. 0 (brightest)."""
    percent = max(0, min(100, percent))
    return command(SET_BRIGHTNESS, round(255 - percent * 255 / 100))


def orientation_command(model: Model, orientation: int = PORTRAIT) -> bytes:
    buf = bytearray(16)
    buf[5] = SET_ORIENTATION
    buf[6] = orientation + 100
    buf[7:11] = bytes([model.width >> 8, model.width & 255, model.height >> 8, model.height & 255])
    return bytes(buf)


def bitmap_command(x: int, y: int, width: int, height: int) -> bytes:
    return command(DISPLAY_BITMAP, x, y, x + width - 1, y + height - 1)


class _Dcb(ctypes.Structure):                  # DCB: the port's speed, byte format and handshake
    _fields_ = [("length", wintypes.DWORD), ("baud", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("reserved", wintypes.WORD), ("xon_limit", wintypes.WORD), ("xoff_limit", wintypes.WORD),
                ("byte_size", wintypes.BYTE), ("parity", wintypes.BYTE), ("stop_bits", wintypes.BYTE),
                ("xon", ctypes.c_char), ("xoff", ctypes.c_char), ("error", ctypes.c_char), ("eof", ctypes.c_char),
                ("event", ctypes.c_char), ("reserved2", wintypes.WORD)]


class _Timeouts(ctypes.Structure):             # COMMTIMEOUTS, in ms
    _fields_ = [("read_interval", wintypes.DWORD), ("read_multiplier", wintypes.DWORD),
                ("read_constant", wintypes.DWORD), ("write_multiplier", wintypes.DWORD),
                ("write_constant", wintypes.DWORD)]


GENERIC_READ_WRITE, OPEN_EXISTING = 0xC0000000, 3
PURGE_ALL = 0x000F                              # PURGE_TXABORT | PURGE_RXABORT | PURGE_TXCLEAR | PURGE_RXCLEAR
# DCB's flags: binary, the CTS handshake on output, DTR on and the RTS handshake (hardware flow control)
DCB_FLAGS = 0x0001 | 0x0004 | (1 << 4) | (2 << 12)


class Port:
    """The screen's serial port, raw, opened for this app alone (no sharing).
    A write returns once it has gone out to the screen, so the next write starts a new USB transfer (see above); an
    unplugged screen raises OSError."""

    def __init__(self, name: str):
        self.k = k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.restype = wintypes.HANDLE
        k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                  wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        for function in ("CloseHandle", "FlushFileBuffers", "PurgeComm", "SetCommState", "GetCommState",
                         "SetCommTimeouts", "WriteFile", "ReadFile"):
            getattr(k, function).restype = wintypes.BOOL
        k.CloseHandle.argtypes = k.FlushFileBuffers.argtypes = [wintypes.HANDLE]
        k.PurgeComm.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k.GetCommState.argtypes = k.SetCommState.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Dcb)]
        k.SetCommTimeouts.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Timeouts)]
        k.WriteFile.argtypes = k.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                                                      ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self.handle = k.CreateFileW("\\\\.\\" + name, GENERIC_READ_WRITE, 0, None, OPEN_EXISTING, 0, None)
        if self.handle in (None, wintypes.HANDLE(-1).value):
            raise self._error(f"Windows did not open {name}")
        try:
            dcb = _Dcb(length=ctypes.sizeof(_Dcb))
            if not k.GetCommState(self.handle, ctypes.byref(dcb)):
                raise self._error(f"{name} gave no settings")
            # CDC-ACM ignores the speed; set as the screen maker's app does. 8 data bits, no parity, 1 stop bit.
            dcb.baud, dcb.flags, dcb.byte_size, dcb.parity, dcb.stop_bits = 115200, DCB_FLAGS, 8, 0, 0
            if not k.SetCommState(self.handle, ctypes.byref(dcb)):
                raise self._error(f"{name} did not take its settings")
            k.PurgeComm(self.handle, PURGE_ALL)
        except OSError:
            k.CloseHandle(self.handle)
            raise

    def _error(self, text: str) -> OSError:
        code = ctypes.get_last_error()
        return OSError(code, f"{text}: {ctypes.FormatError(code).strip()}" if code else text)

    def write(self, data: bytes) -> None:
        """No time limit: a whole 7" picture takes several seconds."""
        self.k.SetCommTimeouts(self.handle, ctypes.byref(_Timeouts()))
        view = memoryview(bytes(data))
        while view:
            done = wintypes.DWORD()
            chunk = (ctypes.c_char * len(view)).from_buffer_copy(view)
            if not self.k.WriteFile(self.handle, chunk, len(view), ctypes.byref(done), None) or not done.value:
                raise self._error("The screen took no data")
            view = view[done.value:]
        if not self.k.FlushFileBuffers(self.handle):
            raise self._error("The screen took no data")

    def read(self, size: int, timeout: float) -> bytes:
        """Up to *size* bytes, waiting *timeout* seconds at most."""
        self.k.SetCommTimeouts(self.handle, ctypes.byref(_Timeouts(0, 0, max(1, round(timeout * 1000)), 0, 0)))
        buffer, done = ctypes.create_string_buffer(size), wintypes.DWORD()
        if not self.k.ReadFile(self.handle, buffer, size, ctypes.byref(done), None):
            raise self._error("The screen gave no answer")
        return buffer.raw[:done.value]

    def close(self) -> None:
        self.k.CloseHandle(self.handle)


class Screen:
    """The commands, on a Port (or anything with write and read whose every write is a transfer of its own)."""

    def __init__(self, port):
        self.port = port
        self.model = TURING_35

    def reset(self) -> None:
        """Restarts the screen, also from a picture cut off halfway. The port is gone afterward: the write usually
        ends with OSError as the screen leaves USB."""
        self.port.write(bytes([RESET]) * FLOOD_BYTES)

    def hello(self) -> Model:
        self.port.write(bytes([HELLO] * 6))
        self.model = model_for(self.port.read(6, HELLO_TIMEOUT_S))
        return self.model

    def start(self) -> None:
        """The screen in its portrait orientation and switched on."""
        self.port.write(orientation_command(self.model))
        self.port.write(command(SCREEN_ON))

    def brightness(self, percent: int) -> None:
        self.port.write(brightness_command(percent))

    def power(self, on: bool) -> None:
        self.port.write(command(SCREEN_ON if on else SCREEN_OFF))

    def draw(self, frame: bytes, rect: tuple[int, int, int, int]) -> None:
        """Sends *rect* (x, y, width, height) of *frame*, a whole screen of RGB565 little-endian."""
        x, y, width, height = rect
        stride = self.model.width
        if len(frame) != stride * self.model.height * 2:
            raise ValueError(f"a frame of {len(frame)} bytes for a screen of {stride}x{self.model.height}")
        rows = (frame[(row * stride + x) * 2:(row * stride + x + width) * 2] for row in range(y, y + height))
        self.port.write(bitmap_command(x, y, width, height))
        self.port.write(b"".join(rows))

