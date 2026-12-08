# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app sends to the controller besides a firmware update: the vibration test and the light bar's color,
each as an output report in the layout hid-playstation sends it (struct dualsense_output_report_common). Over USB that
is report 0x02 (63 bytes), over Bluetooth report 0x31 (78 bytes), with a sequence number and the CRC-32 of 0xA2 and
the report in its last four bytes.

The motors: valid flag 0 bit 0x02 selects the rumble a DualShock 4 has, and bit 0x01 turns it on (vibration version
1), or valid flag 2 bit 0x04 does (version 2: the DualSense Edge, and a DualSense from firmware 2.21 on). The right
motor's strength is byte 2 of the common part, the left motor's byte 3, each 0 to 255. They run until the next report
stops them. The light bar: valid flag 1 bit 0x04 turns it on, its red, green and blue at bytes 44 to 46.

The light bar keeps the color while the controller is connected, until Steam or a game sets another; the controller
forgets it when it disconnects."""

from __future__ import annotations

import zlib

from . import hid

STRONG = 0xC0                       # three quarters: clearly felt, not harsh
RUMBLE_MS = 900
OUTPUT_USB = 0x02
OUTPUT_USB_SIZE = 63
OUTPUT_BT = 0x31
OUTPUT_BT_SIZE = 78
OUTPUT_BT_TAG = 0x10
CRC_SEED = b"\xa2"
COMPATIBLE_VIBRATION = 0x01         # valid flag 0
HAPTICS_SELECT = 0x02               # valid flag 0
COMPATIBLE_VIBRATION2 = 0x04        # valid flag 2
VALID_FLAG2 = 38                    # in the common part
MOTOR_RIGHT, MOTOR_LEFT = 2, 3      # in the common part
LIGHTBAR_CONTROL = 0x04             # valid flag 1
LIGHTBAR_OFFSET = 44                # in the common part


def output_report(bus: str, common: bytes, sequence: int = 0) -> bytes:
    """The 47-byte common part as the output report of the controller's connection."""
    if bus == "usb":
        return (bytes([OUTPUT_USB]) + bytes(common)).ljust(OUTPUT_USB_SIZE, b"\0")
    report = bytearray(OUTPUT_BT_SIZE)
    report[0], report[1], report[2] = OUTPUT_BT, (sequence & 0x0F) << 4, OUTPUT_BT_TAG
    report[3:3 + len(common)] = common
    report[-4:] = zlib.crc32(CRC_SEED + bytes(report[:-4])).to_bytes(4, "little")
    return bytes(report)


def rumble_report(bus: str, strong: int, weak: int, v2: bool, sequence: int = 0) -> bytes:
    """*strong* runs the left motor, *weak* the right one, as hid-playstation maps a rumble."""
    common = bytearray(47)
    common[0] = HAPTICS_SELECT | (0 if v2 else COMPATIBLE_VIBRATION)
    if v2:
        common[VALID_FLAG2] = COMPATIBLE_VIBRATION2
    common[MOTOR_RIGHT], common[MOTOR_LEFT] = weak, strong
    return output_report(bus, common, sequence)


def lightbar_report(bus: str, rgb: tuple[int, int, int], sequence: int = 0) -> bytes:
    common = bytearray(47)
    common[1] = LIGHTBAR_CONTROL
    common[LIGHTBAR_OFFSET:LIGHTBAR_OFFSET + 3] = bytes(rgb)
    return output_report(bus, common, sequence)


class Rumble:
    """The controller opened for the vibration test. play() starts the motors, play(0, 0) stops them, and closing
    stops them too."""

    def __init__(self, info: hid.Info, bus: str, v2: bool, open_device=hid.Device):
        self.device = open_device(info)
        self.bus, self.v2 = bus, v2
        self.sequence = 0

    def play(self, strong: int, weak: int) -> None:
        self.sequence = (self.sequence + 1) % 16
        self.device.write(rumble_report(self.bus, strong, weak, self.v2, self.sequence))

    def close(self) -> None:
        if self.device is not None:
            device, self.device = self.device, None
            try:
                device.write(rumble_report(self.bus, 0, 0, self.v2, (self.sequence + 1) % 16))
            except OSError:
                pass                        # the controller left: its motors stopped with it
            finally:
                device.close()


# The vibration test: the left motor, a pause, then the right one, each to be felt on its own side.
# (when in ms, side, strong, weak); the window plays them on its timers, so the drawing shakes in step.
VIBRATION_STEPS = ((0, "left", STRONG, 0), (RUMBLE_MS, "", 0, 0), (RUMBLE_MS + 300, "right", 0, STRONG),
                   (2 * RUMBLE_MS + 300, "", 0, 0))


def set_lightbar(info: hid.Info, bus: str, rgb: tuple[int, int, int], sequence: int = 0,
                 open_device=hid.Device) -> None:
    with open_device(info) as device:
        device.write(lightbar_report(bus, rgb, sequence))


def parse_colour(text: str) -> tuple[int, int, int] | None:
    """"#rrggbb" -> (r, g, b); None for anything else (no color chosen)."""
    if len(text) == 7 and text.startswith("#"):
        try:
            return tuple(bytes.fromhex(text[1:]))
        except ValueError:
            return None
    return None
