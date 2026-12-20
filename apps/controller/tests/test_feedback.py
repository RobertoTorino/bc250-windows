# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import zlib

import pytest

from conftest import FakeDevice
from bc250_core import dualsense
from controller import feedback


def test_rumble_over_usb_as_hid_playstation_sends_it():
    report = dualsense.rumble_report("usb", 0xC0, 0x10, v2=False)
    assert len(report) == 63 and report[0] == 0x02
    assert report[1] == dualsense.HAPTICS_SELECT | dualsense.COMPATIBLE_VIBRATION
    assert report[3] == 0x10 and report[4] == 0xC0         # the right motor, then the left
    assert report[1 + dualsense.VALID_FLAG2] == 0


def test_rumble_version_2_sets_its_own_flag():
    report = dualsense.rumble_report("usb", 0xC0, 0, v2=True)
    assert report[1] == dualsense.HAPTICS_SELECT
    assert report[1 + dualsense.VALID_FLAG2] == dualsense.COMPATIBLE_VIBRATION2


def test_rumble_over_bluetooth_with_its_crc():
    report = dualsense.rumble_report("bluetooth", 0, 0xC0, v2=True, sequence=5)
    assert len(report) == 78 and report[:3] == bytes((0x31, 0x50, 0x10))
    assert report[5] == 0xC0 and report[6] == 0
    assert int.from_bytes(report[-4:], "little") == zlib.crc32(b"\xa2" + report[:-4])


def test_rumble_plays_and_stops_the_motors_when_closed():
    device = FakeDevice()
    rumble = feedback.Rumble("info", "usb", False, open_device=lambda info: device)
    rumble.play(feedback.STRONG, 0)
    rumble.close()
    rumble.close()
    assert [(report[3], report[4]) for report in device.written] == [(0, feedback.STRONG), (0, 0)]
    assert device.closed


def test_rumble_closes_even_when_the_controller_left():
    class Gone(FakeDevice):
        def write(self, data):
            raise OSError(1167, "The device is not connected")
    device = Gone()
    feedback.Rumble("info", "usb", False, open_device=lambda info: device).close()
    assert device.closed


def test_the_vibration_test_runs_left_then_right():
    steps = feedback.VIBRATION_STEPS
    assert [(side, strong > 0, weak > 0) for _when, side, strong, weak in steps] == [
        ("left", True, False), ("", False, False), ("right", False, True), ("", False, False)]
    assert [when for when, *_rest in steps] == sorted(when for when, *_rest in steps)


def test_the_light_bar_over_usb():
    report = feedback.lightbar_report("usb", (10, 20, 30))
    assert len(report) == 63 and report[0] == 0x02
    assert report[1] == 0 and report[2] == feedback.LIGHTBAR_CONTROL
    assert report[45:48] == bytes((10, 20, 30)) and report[48:] == bytes(15)


def test_the_light_bar_over_bluetooth_with_its_crc():
    report = feedback.lightbar_report("bluetooth", (10, 20, 30), sequence=3)
    assert len(report) == 78 and report[:3] == bytes((0x31, 0x30, 0x10))
    assert report[4] == feedback.LIGHTBAR_CONTROL and report[47:50] == bytes((10, 20, 30))
    assert int.from_bytes(report[-4:], "little") == zlib.crc32(b"\xa2" + report[:-4])


def test_set_lightbar_writes_one_report_and_closes():
    device = FakeDevice()
    feedback.set_lightbar("info", "usb", (1, 2, 3), open_device=lambda info: device)
    assert device.written == [feedback.lightbar_report("usb", (1, 2, 3))] and device.closed


@pytest.mark.parametrize("text, color", [("#ff2020", (255, 32, 32)), ("#000000", (0, 0, 0)), ("", None),
                                          ("red", None), ("#zzzzzz", None)])
def test_parse_colour(text, color):
    assert feedback.parse_colour(text) == color
