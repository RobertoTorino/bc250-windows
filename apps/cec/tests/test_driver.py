# SPDX-License-Identifier: GPL-3.0-or-later
"""The driver's command is a structure of 128 bytes, laid out as in its bc250kmd_escape.h."""

from __future__ import annotations

from hdmi_cec import driver


def test_a_request_has_the_drivers_layout():
    data = driver.request(driver.SEND, message=b"\x40\x8f", tries=3)
    assert len(data) == 128 and data[:4] == b"B250" and data[4] == 40
    assert (data[20], data[24], data[52], data[60], data[64:66]) == (1, driver.SEND, 3, 2, b"\x40\x8f")
    data = driver.request(driver.CONFIG, mask=0x8010, enable=True)
    assert (data[24], data[44:46], data[48]) == (driver.CONFIG, b"\x10\x80", 1)


def test_an_answer_is_read_back():
    data = bytearray(driver.request(driver.RECEIVE, message=b"\x04\x90\x00"))
    data[28], data[40:42], data[56] = 0x77, b"\x00\x10", 1
    assert driver.answer(bytes(data)) == driver.Reply(0, 0, 0x77, 0x1000, 1, b"\x04\x90\x00")
