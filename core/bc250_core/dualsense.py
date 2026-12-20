# SPDX-License-Identifier: GPL-3.0-or-later
"""The DualSense and the DualSense Edge, for every app that reads one: finding them, their input reports and their
output reports.

Each is a HID device Windows lists with Sony's vendor ID, the controller's product ID and the gamepad usage. Its
connection (USB or Bluetooth) comes from the device it hangs under. The battery comes from the controller's input
reports, read as hid-playstation reads them. The firmware report (0x20) says which firmware runs.

The input reports have the layout hid-playstation reads: over USB report 0x01, over Bluetooth report 0x31 with one
byte more in front. Bytes from the report's start: the sticks (left x, y, right x, y), the triggers (L2, R2), a counter, then three bytes of buttons:
the d-pad as a hat (0 up, clockwise to 7, 8 none) with Square, Cross, Circle, Triangle; L1, R1, L2, R2, Create,
Options, L3, R3; PS, the touchpad's click, Mute and, on the DualSense Edge, the left and right Fn and back buttons
(those four bits as SDL reads them; the left Fn's read on the owner's Edge, 23-10-2026). On the Edge byte 49 of the
USB report (in the part hid-playstation leaves reserved) holds the active profile in its upper four bits: 1 Fn +
Triangle, 2 Square, 3 Cross, 4 Circle (read on the owner's Edge, 23-10-2026: 1 and 2; over Bluetooth one byte
further, not yet read). Byte 53 of the USB report, the status, holds the battery (battery_from).

The output reports have the layout hid-playstation sends (struct dualsense_output_report_common). Over USB that is
report 0x02 (63 bytes), over Bluetooth report 0x31 (78 bytes), with a sequence number and the CRC-32 of 0xA2 and the
report in its last four bytes. The motors: valid flag 0 bit 0x02 selects the rumble a DualShock 4 has, and bit 0x01
turns it on (vibration version 1), or valid flag 2 bit 0x04 does (version 2: the DualSense Edge, and a DualSense from
firmware 2.21 on). The right motor's strength is byte 2 of the common part, the left motor's byte 3, each 0 to 255.
They run until the next report stops them."""

from __future__ import annotations

import zlib
from dataclasses import dataclass, field

from . import hid

VENDOR = 0x054C
MODELS = {0x0CE6: "DualSense", 0x0DF2: "DualSense Edge"}
EDGE = 0x0DF2
GAMEPAD = (0x01, 0x05)              # the usage page and usage of the controller's HID device
CONNECTIONS = {"usb": "USB cable", "bluetooth": "Bluetooth"}
REPORT_FIRMWARE = 0x20
VIBRATION_V2 = 0x0215               # hid-playstation: a DualSense from firmware 2.21 on takes vibration version 2
NOT_FOUND = ("Plug the controller in with a USB cable, or pair it over Bluetooth. To pair it, hold Create and the PS "
             "button until the light bar flashes. Then pair it in the Bluetooth settings of Windows.")


@dataclass(frozen=True)
class Battery:
    capacity: int | None            # percent; the controller reports it in steps of 10
    status: str                     # "Charging", "Discharging", "Full", "Not charging", "Unknown"


def battery_from(status: int) -> Battery:
    """The battery from the status byte of an input report, as hid-playstation reads it: the low four bits are the
    level in tenths, the high four bits the charging state."""
    level, state = status & 0x0F, status >> 4
    if state in (0x0, 0x1):
        return Battery(min(level * 10 + 5, 100), "Discharging" if state == 0x0 else "Charging")
    if state == 0x2:
        return Battery(100, "Full")
    if state in (0xA, 0xB):
        return Battery(0, "Not charging")
    return Battery(None, "Unknown")


@dataclass(frozen=True)
class Controller:
    node: str                       # the HID device's instance ID: the same while the controller stays connected
    product: int
    bus: str                        # CONNECTIONS
    info: hid.Info
    battery: Battery | None = None

    @property
    def name(self) -> str:
        return MODELS[self.product]

    @property
    def edge(self) -> bool:
        return self.product == EDGE

    @property
    def connection(self) -> str:
        return CONNECTIONS.get(self.bus, self.bus)


@dataclass(frozen=True)
class FirmwareInfo:
    """Report 0x20, as hid-playstation reads it: the update version is what Sony's server lists and the update
    image carries (0x0217), the target is the image's FWUPDATE<target> (the DualSense Edge's is 0x0044)."""
    build_date: str
    build_time: str
    target: int
    hardware: int
    firmware: int
    update: int


def _ascii(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("ascii", "replace").strip()


def parse_info(data: bytes) -> FirmwareInfo:
    if len(data) < 46 or data[0] != REPORT_FIRMWARE:
        raise ValueError("the controller's firmware report is too short")
    word = lambda offset, size: int.from_bytes(data[offset:offset + size], "little")  # noqa: E731
    return FirmwareInfo(_ascii(data[1:12]), _ascii(data[12:20]), word(22, 2), word(24, 4), word(28, 4), word(44, 2))


def read_info(device: hid.Device) -> FirmwareInfo:
    """SDL's DualSense driver reads this report to make a controller on Bluetooth send its full input reports, with
    the battery; the app reads it first for the same reason."""
    return parse_info(device.get_feature(REPORT_FIRMWARE))


def vibration_v2(found: Controller, info: FirmwareInfo | None) -> bool:
    return found.edge or (info is not None and info.update >= VIBRATION_V2)


def find(devices=hid.devices) -> list[Controller]:
    """Every DualSense and DualSense Edge, USB ones first (only they take a firmware update)."""
    found = {}
    for info in devices():
        if info.vendor != VENDOR or info.product not in MODELS or info.bus not in CONNECTIONS:
            continue
        if (info.usage_page, info.usage) != GAMEPAD:
            continue
        found.setdefault(info.instance, Controller(info.instance, info.product, info.bus, info))
    return sorted(found.values(), key=lambda c: (c.bus != "usb", c.node))


# --- The input reports --------------------------------------------------------------------------------------------

REPORT_USB = 0x01
REPORT_BT = 0x31
STATUS = 52                         # the status byte, from the report's data
SLOTS = ("Triangle", "Square", "Cross", "Circle")      # the Edge's profiles: Fn + this button selects one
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


# --- The output reports -------------------------------------------------------------------------------------------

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
