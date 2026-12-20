# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import time

from conftest import FakeDevice
from bc250_core import dualsense as controller
from controller import inputs

# Read from the owner's Edge at rest on USB (23-10-2026): sticks a hair off the middle, the hat at 8, nothing pressed.
AT_REST = bytes.fromhex("01807d7f7c00003008000000") + bytes(52)


def report(buttons=(0x08, 0, 0), sticks=(128, 128, 128, 128), triggers=(0, 0), bluetooth=False,
           status: int = 0) -> bytes:
    """An input report: 64 bytes over USB, 78 over Bluetooth, *status* at its place."""
    head = bytes([0x31, 0x00]) if bluetooth else bytes([0x01])
    data = bytearray(head + bytes(sticks) + bytes(triggers) + b"\x00" + bytes(buttons))
    data = data.ljust(78 if bluetooth else 64, b"\0")
    data[len(head) + controller.STATUS] = status
    return bytes(data)


def test_the_owners_edge_at_rest():
    reading = inputs.parse(AT_REST)
    assert reading.pressed == frozenset() and reading.triggers == (0.0, 0.0)
    assert all(abs(value) < 0.05 for value in reading.sticks)


def test_every_button_and_the_hat():
    assert inputs.parse(report((0x00, 0, 0))).pressed == {"up"}
    assert inputs.parse(report((0x05, 0, 0))).pressed == {"down", "left"}
    assert inputs.parse(report((0xF8, 0, 0))).pressed == {"square", "cross", "circle", "triangle"}
    assert inputs.parse(report((0x08, 0xFF, 0))).pressed == {"l1", "r1", "l2", "r2", "create", "options", "l3", "r3"}
    assert inputs.parse(report((0x08, 0, 0xF7))).pressed == {"ps", "touchpad", "mute", "fn_left", "fn_right",
                                                            "back_left", "back_right"}


def test_sticks_and_triggers():
    reading = inputs.parse(report(sticks=(0, 255, 128, 128), triggers=(255, 51)))
    assert reading.sticks[:2] == (-1.0, 1.0) and reading.sticks[2] == 0.0
    assert reading.triggers == (1.0, 0.2)


def test_bluetooth_has_one_byte_more_in_front():
    assert inputs.parse(report((0x08, 0x01, 0), bluetooth=True)).pressed == {"l1"}


def test_other_reports_are_skipped():
    assert inputs.parse(b"\x05" + bytes(40)) is None
    assert inputs.parse(b"\x01\x80") is None


def test_the_battery_from_the_status_byte():
    assert inputs.parse(report(status=0x14)).battery == controller.Battery(45, "Charging")
    assert inputs.parse(report(status=0x08, bluetooth=True)).battery == controller.Battery(85, "Discharging")
    assert inputs.parse(AT_REST[:12]).battery is None                   # too short to hold it


def test_the_reader_gives_the_newest_reading_and_the_battery():
    device = FakeDevice()
    device.inputs = [report((0x08, 0x01, 0), status=0x05), b"\x05" + bytes(40),
                     report((0x08, 0x02, 0), status=0x06)]
    reader = inputs.Reader("info", open_device=lambda info: device)
    end = time.monotonic() + 5
    while reader.count < 3 and time.monotonic() < end:
        time.sleep(0.01)
    assert reader.read().pressed == {"r1"} and reader.read() is None
    assert reader.count == 3 and reader.battery == controller.Battery(65, "Discharging")
    reader.close()
    assert device.closed


def test_the_reader_notices_a_controller_that_left():
    class Gone(FakeDevice):
        def read(self, _timeout_ms=100):
            raise OSError(1167, "The device is not connected")
    reader = inputs.Reader("info", open_device=lambda info: Gone())
    reader._thread.join(5)
    assert reader.failed
    try:
        reader.read()
    except OSError:
        pass
    else:
        raise AssertionError("read() must raise once the controller left")
    reader.close()


def test_the_edges_active_profile():
    """Byte 49 of the USB report, as the owner's Edge sent it (23-10-2026): 0x1c on Fn + Triangle, 0x2c on Square."""
    def with_byte_49(value, bluetooth=False):
        data = bytearray(report(bluetooth=bluetooth))
        data[49 + bluetooth] = value
        return bytes(data)
    assert inputs.parse(with_byte_49(0x1C)).profile == "Triangle"
    assert inputs.parse(with_byte_49(0x2C)).profile == "Square"
    assert inputs.parse(with_byte_49(0x4C)).profile == "Circle"
    assert inputs.parse(with_byte_49(0x3C, bluetooth=True)).profile == "Cross"
    assert inputs.parse(with_byte_49(0x00)).profile == "" and inputs.parse(with_byte_49(0x5C)).profile == ""
    assert inputs.parse(AT_REST).profile == ""                          # its recorded bytes end at byte 11
