# SPDX-License-Identifier: AGPL-3.0-or-later
"""Whether a Sony controller is genuine or fake: "Genuine DS4v1" or "Fake DS4" (owner's decision, 13-10-2026: a
controller that fails the check is shown as fake, faulty or not).

A DualShock 4 or DualSense answers HID feature reports that many copies answer wrongly or not at all: its firmware
information (build date, hardware and firmware version) and the calibration of its motion sensors. The layouts are
those the Linux kernel's driver reads (hid-playstation), which logs the same versions when a controller connects.
The check reads these reports through Windows' HID class driver (hid.py; reading only, nothing is sent to the
controller) and looks whether they make sense: a build date of the controller's era, versions that are not empty, a calibration that is
there and symmetric (a sensor's plus and minus about as large).

The check is built from genuine controllers' answers; what fakes answer is to be learned from a fake on the owner's
board. A real proof would be the console's own challenge, which a genuine controller signs with Sony's key; that is
not done here."""

from __future__ import annotations

import datetime
import struct
from dataclasses import dataclass
from typing import Callable

from bc250_core import hid

SONY = 0x054C
DUALSHOCK4 = {0x05C4: "DualShock 4 v1 (CUH-ZCT1)", 0x09CC: "DualShock 4 v2 (CUH-ZCT2)",
              0x0BA0: "DualShock 4 USB wireless adapter"}
DUALSENSE = {0x0CE6: "DualSense", 0x0DF2: "DualSense Edge"}
SHORT = {0x05C4: "DS4v1", 0x09CC: "DS4v2", 0x0BA0: "DS4 adapter", 0x0CE6: "DualSense", 0x0DF2: "DualSense Edge"}
FAKE = {0x05C4: "DS4", 0x09CC: "DS4", 0x0BA0: "DS4 adapter", 0x0CE6: "DualSense", 0x0DF2: "DualSense Edge"}
BUS_USB, BUS_BLUETOOTH = 3, 5

DS4_FIRMWARE, DS4_FIRMWARE_SIZE = 0xA3, 49
DS4_CALIBRATION_USB, DS4_CALIBRATION_USB_SIZE = 0x02, 37
DS4_CALIBRATION_BT, DS4_CALIBRATION_BT_SIZE = 0x05, 41
DS_FIRMWARE, DS_FIRMWARE_SIZE = 0x20, 64
DS_CALIBRATION, DS_CALIBRATION_SIZE = 0x05, 41
EARLIEST_YEAR = 2013                     # the DualShock 4 came out in 2013
# The controller writes its build date in English ("Mar 05 2025"). strptime's %b reads the window's locale, where
# Mar, May and Oct are no month in Dutch, so the names are read and written from this table.
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

ReadFeature = Callable[[int, int], bytes | None]        # (report id, size) -> the report, or None when refused


@dataclass
class Check:
    name: str
    ok: bool
    detail: str


@dataclass
class Result:
    model: str
    checks: list[Check]
    product: int = 0

    @property
    def passed(self) -> bool:
        return all(check.ok for check in self.checks)

    def label(self) -> str:
        """"Genuine DS4v2" or "Fake DS4"."""
        if self.passed:
            return f"Genuine {SHORT.get(self.product, self.model)}"
        return f"Fake {FAKE.get(self.product, self.model)}"

    def verdict(self) -> str:
        if self.passed:
            return f"{self.label()}: it answers as a genuine {self.model} does."
        failed = ", ".join(check.name.lower() for check in self.checks if not check.ok)
        return f"{self.label()}: it does not answer as a genuine {self.model} does ({failed})."


def _date(text: bytes, today: datetime.date) -> datetime.date | None:
    try:
        month, day, year = text.split(b"\0")[0].decode("ascii").split()
        date = datetime.date(int(year), MONTHS.index(month.capitalize()) + 1, int(day))
    except (UnicodeDecodeError, ValueError):
        return None
    return date if EARLIEST_YEAR <= date.year and date <= today else None


def _firmware(report: bytes | None, date_at: slice | None, hw_at: int, fw_at: int, wide: bool,
              today: datetime.date) -> list[Check]:
    """The build date (where its place is known) and the hardware and firmware versions."""
    if report is None:
        return [Check("Firmware information", False, "The controller does not answer the request for it.")]
    unpack = "<I" if wide else "<H"
    size = 4 if wide else 2
    hw, = struct.unpack_from(unpack, report, hw_at)
    fw, = struct.unpack_from(unpack, report, fw_at)
    checks = []
    if date_at is not None:
        date = _date(report[date_at], today)
        checks.append(Check("Build date", date is not None, f"Built {date.day:02d} {MONTHS[date.month - 1]} {date.year}." if date else
                            "No build date of the controller's era in its answer."))
    checks.append(Check("Versions", bool(hw and fw) and hw != (1 << 8 * size) - 1 and fw != (1 << 8 * size) - 1,
                        f"Hardware {hw:#06x}, firmware {fw:#06x}."))
    return checks


def _calibration(report: bytes | None, bluetooth_order: bool) -> Check:
    """The gyro's and accelerometer's calibration: each axis's plus value positive, its minus value negative, both
    about as large, and the gyro's speed not zero (the kernel falls back to defaults when it is)."""
    if report is None:
        return Check("Motion calibration", False, "The controller does not answer the request for it.")
    values = struct.unpack_from("<17h", report, 1)
    gyro = values[3:9]
    if bluetooth_order:                  # plus, plus, plus, minus, minus, minus
        pairs = [(gyro[0], gyro[3]), (gyro[1], gyro[4]), (gyro[2], gyro[5])]
    else:                                # plus, minus for each axis
        pairs = [(gyro[0], gyro[1]), (gyro[2], gyro[3]), (gyro[4], gyro[5])]
    speed_plus, speed_minus = values[9], values[10]
    accel = values[11:17]
    pairs += [(accel[0], accel[1]), (accel[2], accel[3]), (accel[4], accel[5])]
    symmetric = all(plus > 0 > minus and 0.8 <= plus / -minus <= 1.25 for plus, minus in pairs)
    ok = symmetric and speed_plus + speed_minus != 0
    return Check("Motion calibration", ok,
                 "Calibrated, both directions of every axis alike." if ok else
                 "Missing, empty or lopsided. The motion sensors may be off or absent.")


def check(vendor: int, product: int, bus: int, read: ReadFeature, today: datetime.date | None = None) -> Result | None:
    """The checks for a Sony DualShock 4 or DualSense, or None for any other controller."""
    today = today or datetime.date.today()
    if vendor != SONY:
        return None
    if product in DUALSHOCK4:
        firmware = read(DS4_FIRMWARE, DS4_FIRMWARE_SIZE)
        checks = _firmware(firmware, slice(1, 17), 35, 41, False, today)
        if bus == BUS_BLUETOOTH:
            calibration = read(DS4_CALIBRATION_BT, DS4_CALIBRATION_BT_SIZE)
        else:
            calibration = read(DS4_CALIBRATION_USB, DS4_CALIBRATION_USB_SIZE)
        # Over Bluetooth and through Sony's USB adapter the gyro's values come in another order (the kernel's).
        checks.append(_calibration(calibration, bus == BUS_BLUETOOTH or product == 0x0BA0))
        return Result(DUALSHOCK4[product], checks, product)
    if product in DUALSENSE:
        firmware = read(DS_FIRMWARE, DS_FIRMWARE_SIZE)
        checks = _firmware(firmware, None, 24, 28, True, today)      # the kernel reads no build date from it
        checks.append(_calibration(read(DS_CALIBRATION, DS_CALIBRATION_SIZE), False))
        return Result(DUALSENSE[product], checks, product)
    return None


# --- The controller as Windows lists it -------------------------------------------------------------------------

PREFIX = "\\\\?\\hid#"             # a HID device interface's path, as SDL gives it for a controller it reads itself


def device_info(path: str, devices: Callable[[], list[hid.Info]] = hid.devices) -> hid.Info | None:
    """The HID device interface at *path* as Windows lists it, or None when it is not listed. Windows writes these
    paths in either case."""
    wanted = path.lower()
    return next((info for info in devices() if info.path.lower() == wanted), None)


def feature_reader(info: hid.Info, open_device: Callable[[hid.Info], hid.Device] = hid.Device) -> ReadFeature:
    """Reads feature reports from a HID device (HidD_GetFeature): None when the controller refuses one. Windows
    gives a report at the length of the device's longest one, so it can be longer than *size*."""
    def read(report_id: int, size: int) -> bytes | None:
        try:
            with open_device(info) as device:
                report = device.get_feature(report_id)
        except OSError:
            return None
        return report if len(report) >= size and report[0] == report_id else None
    return read


def check_device(path: str, devices: Callable[[], list[hid.Info]] = hid.devices,
                 open_device: Callable[[hid.Info], hid.Device] = hid.Device) -> Result | None:
    """The check for the controller at a HID path (as SDL gives it), or None when it is not a Sony controller or
    Windows does not list the device."""
    if not path.lower().startswith(PREFIX):
        return None
    info = device_info(path, devices)
    if info is None:
        return None
    bus = BUS_BLUETOOTH if info.bus == "bluetooth" else BUS_USB
    return check(info.vendor, info.product, bus, feature_reader(info, open_device))
