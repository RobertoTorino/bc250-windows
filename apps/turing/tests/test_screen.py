# SPDX-License-Identifier: GPL-3.0-or-later
"""The protocol bytes, the models by their HELLO answer, finding the screen among Windows' USB devices, and
drawing on a fake port."""

from __future__ import annotations

import pytest

from turing_screen import screen
from conftest import FakePort


def test_command_packs_four_10_bit_values():
    # The whole 320x480 screen: x 0, y 0, end x 319, end y 479.
    assert screen.command(screen.DISPLAY_BITMAP, 0, 0, 319, 479) == bytes([0, 0, 4, 0xFD, 0xDF, 197])
    assert screen.bitmap_command(20, 20, 64, 64) == screen.command(197, 20, 20, 83, 83)
    assert screen.command(screen.SCREEN_ON) == bytes([0, 0, 0, 0, 0, 109])


@pytest.mark.parametrize("percent, value", [(100, 0), (0, 255), (50, 128), (150, 0), (-5, 255)])
def test_brightness_runs_from_255_darkest_to_0_brightest(percent, value):
    # On the owner's Turing 3.5" (22-10-2026) 25 was bright and 230 dim.
    assert screen.brightness_command(percent) == bytes([value >> 2, (value & 3) << 6, 0, 0, 0, 110])


def test_orientation_command_names_the_screen_size():
    data = screen.orientation_command(screen.Model("x", "x", 480, 800))
    assert len(data) == 16 and data[5] == 121 and data[6] == 100
    assert data[7:11] == bytes([480 >> 8, 480 & 255, 800 >> 8, 800 & 255])


@pytest.mark.parametrize("reply, name, size", [
    (b"", 'Turing Smart Screen 3.5"', (320, 480)),          # the owner's screen does not answer
    (bytes([1] * 6), 'UsbMonitor 3.5"', (320, 480)),
    (bytes([2] * 6), 'UsbMonitor 5"', (480, 800)),
    (bytes([3] * 6), 'UsbMonitor 7"', (600, 1024)),
    (b"\x07\x07", 'Turing Smart Screen 3.5"', (320, 480)),  # anything else
])
def test_hello_tells_the_model(reply, name, size):
    port = FakePort(reply)
    model = screen.Screen(port).hello()
    assert (model.name, (model.width, model.height)) == (name, size)
    assert port.writes == [bytes([69] * 6)]


def test_start_sets_portrait_and_switches_on():
    port = FakePort()
    lcd = screen.Screen(port)
    lcd.start()
    assert port.writes == [screen.orientation_command(screen.TURING_35), screen.command(109)]


def test_draw_sends_the_rectangle_row_by_row():
    port = FakePort()
    lcd = screen.Screen(port)
    lcd.model = screen.Model("tiny", "tiny", 4, 3)
    frame = bytes(range(24))                           # 4x3 pixels of 2 bytes
    lcd.draw(frame, (1, 1, 2, 2))
    # The command apart from its pixels: the screen drops whatever shares a USB packet with a command.
    assert port.writes == [screen.bitmap_command(1, 1, 2, 2), frame[10:14] + frame[18:22]]
    with pytest.raises(ValueError):
        lcd.draw(frame[:-2], (0, 0, 4, 3))


# USB devices as Windows lists them (instance ID, COM port, the name the device reports): the hub and the camera
# recorded on a PC (08-12-2026), the screens and another serial device made up from their USB IDs
USB = [(r"USB\ROOT_HUB30\4&276f1af8&0&0", "", ""),
       (r"USB\VID_32E6&PID_9211\4523335", "", "USB 2.0Camera"),
       (r"USB\VID_2E8A&PID_000A\E6614C311B4A2D37", "COM3", "Pico"),
       (r"USB\VID_1A86&PID_5722\USB35INCHIPSV2", "COM12", "UsbMonitor"),
       (r"USB\VID_1A86&PID_5722&MI_00\6&1dff55cc&0&0000", "COM4", "UsbMonitor"),
       (r"USB\VID_1A86&PID_5722\NOPORT", "", "UsbMonitor")]


def test_find_by_usb_id():
    found = screen.find(lambda: USB)
    # In the order of the ports; a serial number Windows made up (with an "&") is none; no port, no screen
    assert found == [screen.Found("COM4", "UsbMonitor", ""), screen.Found("COM12", "UsbMonitor", "USB35INCHIPSV2")]


def test_find_nothing():
    assert screen.find(lambda: []) == []


def test_windows_own_usb_list():
    """Every plugged-in USB device, without an administrator; a PC without them gives an empty list."""
    import sys
    if sys.platform != "win32":
        return
    ports = screen.usb_ports()
    assert all(instance.upper().startswith("USB" + "\\") for instance, _port, _name in ports)
    assert isinstance(screen.find(), list)


def test_a_port_windows_does_not_have():
    import sys
    if sys.platform != "win32":
        return
    with pytest.raises(OSError):
        screen.Port("COM255")


def test_reset_floods_the_command_byte():
    port = FakePort()
    screen.Screen(port).reset()
    assert set(port.data) == {screen.RESET}
    assert len(port.data) >= 600 * 1024 * 2 + 6                     # a whole picture of the largest model and more
