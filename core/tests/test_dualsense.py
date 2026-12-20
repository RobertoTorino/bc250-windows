# SPDX-License-Identifier: GPL-3.0-or-later
"""The DualSense and the DualSense Edge as every app reads them. Win Controller Manager's tests hold its own recorded
reports and the fake machine; here is what the other users of the module need."""

from __future__ import annotations

import zlib

from bc250_core import dualsense, hid


def info(product=0x0DF2, bus="usb", vendor=0x054C, usage=(0x01, 0x05), instance="HID\\1"):
    return hid.Info(f"\\\\?\\{instance}", instance, vendor, product, *usage, bus, 64, 48, 64)


def test_find_gives_the_sony_gamepads_usb_first():
    listed = [info(0x0CE6, "bluetooth", instance="b"), info(instance="u"), info(vendor=0x045E, instance="x"),
              info(usage=(0x0C, 0x01), instance="other part"), info(bus="", instance="virtual")]
    assert [(found.node, found.name) for found in dualsense.find(lambda: listed)] == [
        ("u", "DualSense Edge"), ("b", "DualSense")]


def test_ps_and_create_on_usb_and_bluetooth():
    usb = bytes([0x01, 128, 128, 128, 128, 0, 0, 0, 0x08, 0x10, 0x01]).ljust(64, b"\0")
    bluetooth = bytes([0x31, 0, 128, 128, 128, 128, 0, 0, 0, 0x08, 0x10, 0x01]).ljust(78, b"\0")
    assert dualsense.parse(usb).pressed == dualsense.parse(bluetooth).pressed == {"ps", "create"}
    assert dualsense.parse(b"\x05" + bytes(63)) is None


def test_a_rumble_on_usb_and_bluetooth():
    usb = dualsense.rumble_report("usb", 200, 100, v2=True)
    assert len(usb) == 63 and (usb[3], usb[4]) == (100, 200)
    bluetooth = dualsense.rumble_report("bluetooth", 200, 100, v2=True, sequence=2)
    assert len(bluetooth) == 78 and int.from_bytes(bluetooth[-4:], "little") == zlib.crc32(b"\xa2" + bluetooth[:-4])


def test_latest_drops_what_waited():
    class Library:
        def __init__(self):
            self.asked = []

        def HidD_FlushQueue(self, handle):
            self.asked.append(handle)
    device = hid.Device.__new__(hid.Device)
    device.hid, device.handle = Library(), 7
    device.read = lambda timeout_ms: bytes([len(device.hid.asked), timeout_ms])
    assert device.latest(60) == bytes([1, 60]) and device.hid.asked == [7]
    device.handle = None
