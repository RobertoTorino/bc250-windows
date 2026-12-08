# SPDX-License-Identifier: GPL-3.0-or-later
"""The controller's input reports, read beside Steam and games (Windows passes every input report to every program that
has the controller open), for the drawing to show what is pressed and for the battery. The layout is the one
hid-playstation reads: over USB report 0x01, over Bluetooth report 0x31 with one byte more in front. Bytes from the
report's start: the sticks (left x, y, right x, y), the triggers (L2, R2), a counter, then three bytes of buttons:
the d-pad as a hat (0 up, clockwise to 7, 8 none) with Square, Cross, Circle, Triangle; L1, R1, L2, R2, Create,
Options, L3, R3; PS, the touchpad's click, Mute and, on the DualSense Edge, the left and right Fn and back buttons
(those four bits as SDL reads them; the left Fn's read on the owner's Edge, 23-10-2026). On the Edge byte 49 of the
USB report (in the part hid-playstation leaves reserved) holds the active profile in its upper four bits: 1 Fn +
Triangle, 2 Square, 3 Cross, 4 Circle (read on the owner's Edge, 23-10-2026: 1 and 2; over Bluetooth one byte
further, not yet read). Byte 53 of the USB report, the status, holds the battery (controller.battery_from)."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from . import hid
from .controller import Battery, battery_from
from .profiles import SLOTS

REPORT_USB = 0x01
REPORT_BT = 0x31
STATUS = 52                         # the status byte, from the report's data
READ_MS = 100                       # a read waits this long, so that closing never waits longer
HAT = {0: ("up",), 1: ("up", "right"), 2: ("right",), 3: ("down", "right"), 4: ("down",), 5: ("down", "left"),
       6: ("left",), 7: ("up", "left")}
BITS = (
    (0, 0x10, "square"), (0, 0x20, "cross"), (0, 0x40, "circle"), (0, 0x80, "triangle"),
    (1, 0x01, "l1"), (1, 0x02, "r1"), (1, 0x04, "l2"), (1, 0x08, "r2"), (1, 0x10, "create"), (1, 0x20, "options"),
    (1, 0x40, "l3"), (1, 0x80, "r3"),
    (2, 0x01, "ps"), (2, 0x02, "touchpad"), (2, 0x04, "mute"),
    (2, 0x10, "fn_left"), (2, 0x20, "fn_right"), (2, 0x40, "back_left"), (2, 0x80, "back_right"),
)


@dataclass(frozen=True)
class Reading:
    pressed: frozenset[str] = field(default_factory=frozenset)
    sticks: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)    # -1 (left, up) to 1 (right, down)
    triggers: tuple[float, float] = (0.0, 0.0)                          # 0 to 1
    profile: str = ""                                                   # the DualSense Edge's active slot, SLOTS
    battery: Battery | None = None


def _axis(value: int) -> float:
    return max(-1.0, (value - 128) / 127)


def parse(data: bytes) -> Reading | None:
    """A reading from an input report; None for another report, or one too short."""
    if len(data) >= 12 and data[0] == REPORT_USB:
        base = 1
    elif len(data) >= 13 and data[0] == REPORT_BT:
        base = 2
    else:
        return None
    sticks = tuple(_axis(value) for value in data[base:base + 4])
    triggers = (data[base + 4] / 255, data[base + 5] / 255)
    buttons = data[base + 7:base + 10]
    pressed = set(HAT.get(buttons[0] & 0x0F, ()))
    pressed |= {name for index, bit, name in BITS if buttons[index] & bit}
    profile = data[base + 48] >> 4 if len(data) > base + 48 else 0
    battery = battery_from(data[base + STATUS]) if len(data) > base + STATUS else None
    return Reading(frozenset(pressed), sticks, triggers, SLOTS[profile - 1] if 1 <= profile <= len(SLOTS) else "",
                   battery)


class Reader:
    """The controller opened for its input reports, read in a thread of its own: read() gives the newest reading
    since the last call, or None when none came. The window asks it about 30 times a second. The battery is the
    latest one a report gave."""

    def __init__(self, info: hid.Info, open_device=hid.Device):
        self.device = open_device(info)
        self.count = 0                      # input reports read: the window's report rate
        self.battery: Battery | None = None
        self.failed = False                 # the controller left
        self._newest: Reading | None = None
        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while self._running:
            try:
                data = self.device.read(READ_MS)
            except OSError:
                self.failed = True
                return
            if not data:
                continue
            reading = parse(data)
            with self._lock:
                self.count += 1
                if reading is not None:
                    self._newest = reading
                    self.battery = reading.battery or self.battery

    def read(self) -> Reading | None:
        if self.failed:
            raise OSError("The controller left")
        with self._lock:
            newest, self._newest = self._newest, None
        return newest

    def close(self) -> None:
        if self._running:
            self._running = False
            self._thread.join(2 * READ_MS / 1000)
            self.device.close()
