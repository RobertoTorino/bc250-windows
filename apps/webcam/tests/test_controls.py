# SPDX-License-Identifier: GPL-3.0-or-later
"""The picture settings (controls.py): the camera's own ranges and defaults out of the driver's answer, a press that
stays on a step within the range, and values set and read back. A fake stands in for the camera's driver."""

from __future__ import annotations

import struct

from webcam import controls
from webcam.controls import AUTO, FLAGS_AUTO, FLAGS_MANUAL, Control, Range


def support(low: int, high: int, step: int, default: int | None) -> bytes:
    """A driver's answer: KSPROPERTY_DESCRIPTION, the stepped range, and the default when there is one."""
    members = struct.pack("<4I", 2, 16, 1, 0) + struct.pack("<IIii", step, 0, low, high)
    if default is not None:
        members += struct.pack("<4I", 3, 4, 1, 1) + struct.pack("<i", default)
    count = 1 if default is None else 2
    return struct.pack("<II16sIIII", 0x203, 40 + len(members), b"", 3, 0, count, 0) + members


class FakeDriver:
    """A camera with some of the settings: number -> [answer, value, flags, capabilities]."""

    def __init__(self, **have):
        self.have = {controls.IDS[key]: list(row) for key, row in have.items()}
        self.written, self.refuse = [], set()

    def describe(self, which):
        return self._row(which)[0]

    def defaults(self, _which):
        return b""                          # in the first answer here

    def read(self, which):
        return tuple(self._row(which)[1:])

    def write(self, which, value, flags):
        if which[1] in self.refuse:
            raise OSError("no")
        self.written.append((which[1], value, flags))
        self._row(which)[1:3] = [value, flags]

    def _row(self, which):
        assert which[0] == controls.PROPSETID_VIDCAP_VIDEOPROCAMP
        if which[1] not in self.have:
            raise OSError("not there")
        return self.have[which[1]]


def test_the_range_and_the_default_are_the_cameras_own():
    assert controls.parse(support(-64, 64, 2, 10)) == Range(-64, 64, 2, 10)
    assert controls.parse(support(0, 255, 1, None)) == Range(0, 255, 1, None)
    assert controls.parse(support(0, 255, 0, 999)) == Range(0, 255, 1, None)


IDENTITY = "a09be997eabdcf11a5d628db04c100000300000000000000" + "0100000000000000"


def real(low: int, high: int, step: int, default: int) -> tuple[bytes, bytes]:
    """The two answers as the PS5 HD Camera gave them on Windows on BC-250 (30-12-2026)."""
    return (bytes.fromhex("0300000048000000" + IDENTITY + "01000000100000000100000001000000")
            + struct.pack("<IIii", step, 0, low, high),
            bytes.fromhex("030000003c000000" + IDENTITY + "03000000040000000100000001000000") + struct.pack("<i", default))


def test_the_answers_of_the_real_camera():
    brightness, white_balance, flicker = real(0, 8, 1, 4), real(2800, 6500, 100, 4600), real(0, 2, 1, 1)
    assert [len(answer) for answer in brightness] == [72, 60]
    assert controls.parse(*brightness) == Range(0, 8, 1, 4)
    assert controls.parse(*white_balance) == Range(2800, 6500, 100, 4600)
    assert controls.parse(*flicker) == Range(0, 2, 1, 1)
    assert controls.parse(brightness[0], b"") == Range(0, 8, 1, None)
    assert Control("gain", controls.parse(*brightness), 4).moved(1) == 5


def test_an_answer_without_a_range_is_no_setting():
    assert controls.parse(b"") is None
    assert controls.parse(support(5, 5, 1, 5)) is None
    assert controls.parse(support(0, 255, 1, 8)[:50]) is None


def test_only_what_the_camera_has_is_read():
    camera = FakeDriver(gain=(support(0, 100, 1, 16), 20, FLAGS_MANUAL, FLAGS_MANUAL))
    assert controls.read(camera) == (Control("gain", Range(0, 100, 1, 16), 20),)


def test_a_press_stays_on_a_step_within_the_range():
    control = Control("brightness", Range(0, 255, 1, 128), 128)
    assert (control.moved(1), control.moved(-1)) == (141, 115)
    assert Control("brightness", Range(0, 255, 1, 128), 250).moved(1) == 255
    assert Control("brightness", Range(0, 255, 1, 128), 3).moved(-1) == 0
    assert Control("white_balance", Range(2800, 6500, 10, 4600), 4600).moved(1) == 4780
    assert Control("flicker", Range(0, 2, 1, 1), 1).moved(1) == 2
    assert Control("contrast", Range(0, 3, 1, 1), 1).moved(1) == 2


def test_the_words_of_a_value():
    kelvin, hertz = Range(2800, 6500, 10, 4600), Range(0, 2, 1, 1)
    assert Control("white_balance", kelvin, 4600).shown == "4600 K"
    assert Control("white_balance", kelvin, 4600, automatic=True, can_auto=True).shown == "Automatic"
    assert [Control("flicker", hertz, value).shown for value in (0, 1, 2)] == ["Off", "50 Hz", "60 Hz"]


def test_the_values_are_set_and_read_back():
    camera = FakeDriver(brightness=(support(0, 255, 1, 128), 128, FLAGS_MANUAL, FLAGS_MANUAL),
                        white_balance=(support(2800, 6500, 10, 4600), 5000, FLAGS_MANUAL, FLAGS_AUTO | FLAGS_MANUAL))
    answer = controls.apply(camera, {"brightness": 999, "white_balance": AUTO, "gain": 4})
    assert camera.written == [(0, 255, FLAGS_MANUAL), (7, 5000, FLAGS_AUTO)]
    assert [control.shown for control in answer.controls] == ["255", "Automatic"] and answer.refused == ()


def test_a_value_the_camera_refuses_is_named():
    camera = FakeDriver(gain=(support(0, 100, 1, 16), 20, FLAGS_MANUAL, FLAGS_MANUAL))
    camera.refuse = {controls.IDS["gain"]}
    answer = controls.apply(camera, {"gain": 40})
    assert answer.refused == ("gain",) and answer.controls[0].value == 20


def test_without_a_wish_nothing_is_written():
    camera = FakeDriver(gain=(support(0, 100, 1, 16), 20, FLAGS_MANUAL, FLAGS_MANUAL))
    assert controls.apply(camera, {}).controls[0].value == 20 and camera.written == []
