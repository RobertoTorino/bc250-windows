# SPDX-License-Identifier: GPL-3.0-or-later
"""Finding the controllers: each DualSense and DualSense Edge is a HID device Windows lists with Sony's vendor ID,
the controller's product ID and the gamepad usage. Its connection (USB or Bluetooth) comes from the device it hangs
under. The battery comes from the controller's input reports, read as hid-playstation reads them. The firmware
report (0x20) says which firmware runs."""

from __future__ import annotations

from dataclasses import dataclass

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
