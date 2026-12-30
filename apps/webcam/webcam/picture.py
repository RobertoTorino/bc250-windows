# SPDX-License-Identifier: GPL-3.0-or-later
"""The camera's picture: Auto Exposure, kept while the app is open. In its own default exposure mode, Shutter Priority,
the camera keeps a short exposure and the picture is close to black (1920 x 1080 at 30 fps: an average of 0 of 255 in
a dim room); in Auto it is a normal picture (112). The BC250 Bazzite Suite's Webcam Manager sets Auto once after the load.
On Windows that does not last: Windows' webcam driver powers the camera down as soon as no program has it open (D3,
within seconds, whatever the power plan's USB selective suspend says), and the camera, which has no memory, wakes in
Shutter Priority again (the owner's ROG XBOX Ally X, 01-11-2026). So the app sets Auto through the driver and keeps
the camera's driver open, without taking its picture, while it runs: every app that shows the camera meanwhile gets
the bright picture.

The exposure is the kernel streaming property DirectShow's IAMCameraControl uses (PROPSETID_VIDCAP_CAMERACONTROL,
KSPROPERTY_CAMERACONTROL_EXPOSURE, IOCTL_KS_PROPERTY on the camera's KSCATEGORY_VIDEO_CAMERA interface), with the
standard library only. controls.py reads and sets the picture settings through the same open driver. Nothing here needs an administrator."""

from __future__ import annotations

import ctypes
import threading
import time
import uuid
from collections.abc import Callable
from ctypes import wintypes as w

from . import devices

KSCATEGORY_VIDEO_CAMERA = "E5323777-F976-4F5B-9B55-B94699C46E44"
PROPSETID_VIDCAP_CAMERACONTROL = "C6E13370-30AC-11D0-A18C-00A0C9118956"
IOCTL_KS_PROPERTY = 0x2F0003
KSPROPERTY_TYPE_GET, KSPROPERTY_TYPE_SET = 0x1, 0x2
KSPROPERTY_TYPE_BASICSUPPORT, KSPROPERTY_TYPE_DEFAULTVALUES = 0x200, 0x10000
KSPROPERTY_CAMERACONTROL_EXPOSURE = 4
EXPOSURE = (PROPSETID_VIDCAP_CAMERACONTROL, KSPROPERTY_CAMERACONTROL_EXPOSURE)
SUPPORT_BYTES = 512                         # room for a property's description: its range and step, or its default
FLAGS_AUTO, FLAGS_MANUAL = 0x1, 0x2
GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
TRIES, PAUSE_S = 6, 0.5                     # the camera may answer with its old mode while it wakes


class _Property(ctypes.Structure):
    _fields_ = [("Set", ctypes.c_ubyte * 16), ("Id", w.ULONG), ("Flags", w.ULONG)]


class _CameraControl(ctypes.Structure):
    """KSPROPERTY_CAMERACONTROL_S, and KSPROPERTY_VIDEOPROCAMP_S, which is the same; 40 bytes on 64-bit Windows (KSPROPERTY's union aligns it to 8)."""
    _fields_ = [("Property", _Property), ("Value", w.LONG), ("Flags", w.ULONG), ("Capabilities", w.ULONG),
                ("Padding", w.ULONG)]


def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = w.HANDLE
    kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    kernel.DeviceIoControl.argtypes = [w.HANDLE, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, w.DWORD,
                                       ctypes.POINTER(w.DWORD), ctypes.c_void_p]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    return kernel


class Driver:
    """The camera's driver, opened: the exposure mode read and set. *video* is the instance ID of the camera's video
    interface (camera.Camera.video)."""

    def __init__(self, video: str, kernel=None):
        self.kernel = kernel or _kernel()
        self.busy = threading.Lock()        # close() waits for a call on another thread: its handle must stay
        paths = devices.interfaces(video, KSCATEGORY_VIDEO_CAMERA)
        if not paths:
            raise OSError(None, "Windows has not set the webcam up yet.", None, 2)
        self.handle = self.kernel.CreateFileW(paths[0], GENERIC_READ | GENERIC_WRITE, 0x3, None, 3, 0, None)
        if not self.handle or self.handle == devices.INVALID_HANDLE:
            code = ctypes.get_last_error()
            raise OSError(None, f"The webcam could not be opened: {ctypes.FormatError(code).strip()}", None, code)

    def _call(self, which: tuple[str, int], kind: int, out, value: int = 0, flags: int = 0) -> int:
        """Property *which* (its set and number) asked or set; the answer goes into *out*, and its size is returned."""
        request = _CameraControl()
        request.Property.Set[:] = list(uuid.UUID(which[0]).bytes_le)
        request.Property.Id, request.Property.Flags = which[1], kind
        request.Value, request.Flags = value, flags
        out = request if out is None else out
        got = w.DWORD()
        with self.busy:
            if not self.handle:
                raise OSError(None, "The webcam is gone.", None, 0)
            if not self.kernel.DeviceIoControl(self.handle, IOCTL_KS_PROPERTY, ctypes.byref(request),
                                               ctypes.sizeof(request), ctypes.byref(out), ctypes.sizeof(out),
                                               ctypes.byref(got), None):
                code = ctypes.get_last_error()
                raise OSError(None, f"The webcam did not answer: {ctypes.FormatError(code).strip()}", None, code)
        return got.value

    def read(self, which: tuple[str, int]) -> tuple[int, int, int]:
        """The property's value, its flags (automatic or not) and the flags it can have."""
        answer = _CameraControl()
        self._call(which, KSPROPERTY_TYPE_GET, answer)
        return answer.Value, answer.Flags, answer.Capabilities

    def write(self, which: tuple[str, int], value: int, flags: int) -> None:
        self._call(which, KSPROPERTY_TYPE_SET, None, value, flags)

    def describe(self, which: tuple[str, int], kind: int = KSPROPERTY_TYPE_BASICSUPPORT) -> bytes:
        """What the driver says of the property: a KSPROPERTY_DESCRIPTION with its members, here the range."""
        answer = (ctypes.c_ubyte * SUPPORT_BYTES)()
        size = self._call(which, kind, answer)
        return bytes(answer)[:size]

    def defaults(self, which: tuple[str, int]) -> bytes:
        """The same with the default; empty when the driver gives none."""
        try:
            return self.describe(which, KSPROPERTY_TYPE_DEFAULTVALUES)
        except OSError:
            return b""

    def auto(self) -> bool:
        """Whether the exposure is automatic now."""
        return bool(self.read(EXPOSURE)[1] & FLAGS_AUTO)

    def set_auto(self) -> None:
        self.write(EXPOSURE, 0, FLAGS_AUTO)

    def close(self) -> None:
        with self.busy:
            if self.handle:
                self.kernel.CloseHandle(self.handle)
                self.handle = None


def keep(video: str, open_driver: Callable[[str], Driver] = Driver,
         sleep: Callable[[float], None] = time.sleep) -> Driver:
    """The camera's driver, opened and kept open by the caller, with Auto Exposure set and read back. Raises OSError
    with what went wrong (the driver closed again)."""
    driver = open_driver(video)
    try:
        for _ in range(TRIES):
            driver.set_auto()
            sleep(PAUSE_S)
            if driver.auto():
                return driver
        raise OSError(None, "The webcam kept its own exposure.", None, 0)
    except OSError:
        driver.close()
        raise
