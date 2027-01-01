# SPDX-License-Identifier: GPL-3.0-or-later
"""The GPU driver's command for HDMI-CEC: BC250_ESCAPE_RUN_CEC of bc250-windows-driver, which has it since 39v10. The
messages go through the DP-to-HDMI cable to the TV. Any user may read the state. Switching CEC on, sending and receiving
need an administrator."""

from __future__ import annotations

import ctypes
import struct
from ctypes import wintypes as w
from dataclasses import dataclass

INFO, CONFIG, SEND, RECEIVE = 1, 2, 3, 4                    # what the command does
SUPPORTED, ENABLED, ADDRESS, CONNECTED = 1 << 0, 1 << 1, 1 << 5, 1 << 6     # Reply.flags
SENT = 1                                                    # Reply.sent: something at that address took the message
NOBODY = 2                                                  # nothing at that address answered
NOT_ADMIN = 3                                               # Reply.status
MAGIC, COMMAND, VERSION = 0x30353242, 40, 1
LAYOUT = struct.Struct("<16I16s2I2Q4I2I")                   # BC250_ESCAPE_CEC, 128 bytes
HARDWARE, ALONE = 1, 8                                      # D3DDDI_ESCAPEFLAGS: HardwareAccess, NoAdapterSynchronization
MOST = 16                                                   # bytes of a message, and adapters


class _Adapter(ctypes.Structure):
    _fields_ = [("handle", w.UINT), ("low", w.DWORD), ("high", w.LONG), ("sources", w.ULONG), ("precise", w.BOOL)]


class _Adapters(ctypes.Structure):
    _fields_ = [("count", w.ULONG), ("list", ctypes.POINTER(_Adapter))]


class _Escape(ctypes.Structure):
    _fields_ = [("adapter", w.UINT), ("device", w.UINT), ("kind", ctypes.c_int), ("flags", w.UINT),
                ("data", ctypes.c_void_p), ("size", w.UINT), ("context", w.UINT)]


@dataclass(frozen=True)
class Reply:
    """The driver's answer. *status* 0 when it did what was asked, else *error* has Windows' code for why not."""
    status: int = 0
    error: int = 0
    flags: int = 0
    physical: int = 0xFFFF              # the board's place: 0x1000 for the TV's first input
    sent: int = 0
    message: bytes = b""


def request(what: int, mask: int = 0, enable: bool = False, message: bytes = b"", tries: int = 0) -> bytes:
    return LAYOUT.pack(MAGIC, COMMAND, 0, 0, 0, VERSION, what, 0, 0, 0, 0, mask, int(enable), tries, 0, len(message),
                       message.ljust(MOST, b"\0"), *(0,) * 10)


def answer(data: bytes) -> Reply:
    v = LAYOUT.unpack(data)
    return Reply(v[2], v[4], v[7], v[10], v[14], v[16][:min(v[15], MOST)])


class Driver:
    """The graphics card whose driver knows CEC. OSError when there is none."""

    def __init__(self) -> None:
        self._gdi = ctypes.WinDLL("gdi32")
        for name in ("D3DKMTEnumAdapters2", "D3DKMTEscape", "D3DKMTCloseAdapter"):
            getattr(self._gdi, name).argtypes = [ctypes.c_void_p]
        found = (_Adapter * MOST)()
        every = _Adapters(MOST, found)
        if self._gdi.D3DKMTEnumAdapters2(ctypes.byref(every)):
            raise OSError("Windows did not list its graphics cards.")
        self._handles = [one.handle for one in found[:every.count]]
        self._handle = next((one for one in self._handles if self._knows(one)), None)
        if self._handle is None:
            self.close()
            raise OSError("The GPU driver does not support HDMI-CEC. Install the suite's GPU driver, 39v10 or newer.")

    def _knows(self, handle: int) -> bool:
        try:
            reply = self._ask(handle, request(INFO), ALONE)
        except OSError:
            return False
        return reply.status == 0 and bool(reply.flags)

    def _ask(self, handle: int, data: bytes, flags: int) -> Reply:
        buffer = ctypes.create_string_buffer(data, LAYOUT.size)
        escape = _Escape(handle, 0, 0, flags, ctypes.cast(buffer, ctypes.c_void_p), LAYOUT.size, 0)
        code = self._gdi.D3DKMTEscape(ctypes.byref(escape)) & 0xFFFFFFFF
        if code:
            raise OSError(f"The GPU driver refused the command (0x{code:08X}).")
        return answer(buffer.raw)

    def __call__(self, what: int, **rest) -> Reply:
        return self._ask(self._handle, request(what, **rest), ALONE if what in (INFO, RECEIVE) else HARDWARE)

    def close(self) -> None:
        for handle in self._handles:
            self._gdi.D3DKMTCloseAdapter(ctypes.byref(w.UINT(handle)))
        self._handles = []


def state() -> Reply | None:
    """What the driver says of the cable and the TV, without an administrator and without a message to the TV."""
    try:
        driver = Driver()
    except OSError:
        return None
    try:
        return driver(INFO)
    except OSError:
        return None
    finally:
        driver.close()
