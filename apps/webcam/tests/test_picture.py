# SPDX-License-Identifier: GPL-3.0-or-later
"""Auto Exposure kept (picture.py): set and read back, again while the camera wakes with its old mode, and the
driver closed again when the camera keeps its own exposure. The kernel streaming request has the size the driver
expects."""

from __future__ import annotations

import ctypes

import pytest

from webcam import picture


class FakeDriver:
    def __init__(self, auto_after: int):
        self.sets, self.auto_after, self.closed = 0, auto_after, False

    def set_auto(self):
        self.sets += 1

    def auto(self):
        return self.sets >= self.auto_after

    def close(self):
        self.closed = True


def test_auto_exposure_is_set_and_read_back():
    driver = FakeDriver(auto_after=1)
    assert picture.keep("video", open_driver=lambda video: driver, sleep=lambda s: None) is driver
    assert driver.sets == 1 and not driver.closed


def test_a_camera_that_is_waking_is_asked_again():
    """It may answer with its old mode while it wakes (the owner's Ally X, 01-11-2026)."""
    driver = FakeDriver(auto_after=3)
    picture.keep("video", open_driver=lambda video: driver, sleep=lambda s: None)
    assert driver.sets == 3 and not driver.closed


def test_a_camera_that_keeps_its_exposure_is_let_go():
    driver = FakeDriver(auto_after=99)
    with pytest.raises(OSError, match="kept its own exposure"):
        picture.keep("video", open_driver=lambda video: driver, sleep=lambda s: None)
    assert driver.sets == picture.TRIES and driver.closed


def test_the_request_is_the_size_the_driver_expects():
    """KSPROPERTY_CAMERACONTROL_S is 40 bytes on 64-bit Windows: 36 gave ERROR_INSUFFICIENT_BUFFER."""
    assert ctypes.sizeof(picture._CameraControl) == (40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 36)


class Kernel:
    """DeviceIoControl that notes the request and answers with *data*."""

    def __init__(self, data: bytes = b""):
        self.data, self.asked, self.closed = data, [], 0

    def DeviceIoControl(self, _handle, _code, request, size, out, room, got, _overlapped):  # noqa: N802 (Windows' name)
        self.asked.append(bytes(ctypes.string_at(request, size)))
        ctypes.memmove(out, self.data[:room], min(room, len(self.data)))
        got._obj.value = len(self.data)
        return True

    def CloseHandle(self, _handle):  # noqa: N802 (Windows' name)
        self.closed += 1


def driver(kernel) -> picture.Driver:
    opened = picture.Driver.__new__(picture.Driver)
    opened.kernel, opened.handle, opened.busy = kernel, 7, picture.threading.Lock()
    return opened


def test_a_property_is_asked_by_its_set_and_number():
    kernel = Kernel(b"\x01\x02\x03")
    camera = driver(kernel)
    assert camera.describe((picture.PROPSETID_VIDCAP_CAMERACONTROL, 4)) == b"\x01\x02\x03"
    assert kernel.asked[0][:24] == (bytes.fromhex("7033e1c6ac30d011a18c00a0c9118956") + b"\x04\0\0\0" + b"\0\x02\0\0")


def test_a_closed_driver_is_not_asked():
    kernel = Kernel()
    camera = driver(kernel)
    camera.close()
    camera.close()
    with pytest.raises(OSError):
        camera.auto()
    assert kernel.closed == 1 and kernel.asked == []
