# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app sends to the controller besides a firmware update: the vibration test and the light bar's color,
each as an output report (core's dualsense.py has the layout). The light bar: valid flag 1 bit 0x04 turns it on, its
red, green and blue at bytes 44 to 46.

The light bar keeps the color while the controller is connected, until Steam or a game sets another; the controller
forgets it when it disconnects."""

from __future__ import annotations

from bc250_core import hid
from bc250_core.dualsense import output_report, rumble_report

STRONG = 0xC0                       # three quarters: clearly felt, not harsh
RUMBLE_MS = 900
LIGHTBAR_CONTROL = 0x04             # valid flag 1
LIGHTBAR_OFFSET = 44                # in the common part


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
