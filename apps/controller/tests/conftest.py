# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings and the app's data folder in a temp folder, a fake machine
whose HID list has the controllers a test plugs in, and a fake controller that answers feature reports, with the
reports of the owner's DualSense Edge (23-10-2026)."""

from __future__ import annotations

import importlib
import os
import sys
import zlib
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the app and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtNetwork",):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass
CORE = Path(__file__).resolve().parents[3] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))           # bc250_core from the checkout, as the installer bundles it

from bc250_core import dualsense as controller, hid  # noqa: E402

FIRMWARE_REPORT = bytes.fromhex(
    "204a756e203231203230323431393a30393a313703004400160200017800000151c8000000000000000000000002000014000000090002"
    "000600000000000000")
DEFAULT_PROFILE = (
    bytes.fromhex("700001000000440065006600610075006c0074002000500072006f00660069006c006500000000000000000000000000"
                  "00000000000000000000000000000000"),
    bytes.fromhex("71010000" + "00" * 60),
    bytes.fromhex("7202000000ff00ff0000000102030405060708090a0b0c0d0e0f0000c000000000000000000000000000000000000000"
                  "0000000000000000fe6c831800000000"),
)


def empty_slot(first: int) -> tuple[bytes, bytes, bytes]:
    return tuple(bytes([first + part, 0x10]) + bytes(62) for part in range(3))


def profile_reports(first: int, name: str, third: bytes | None = None) -> tuple[bytes, bytes, bytes]:
    """A profile as the controller holds it, with its CRC: *third* replaces part 2's bytes 2 to 55."""
    encoded = name.encode("utf-16-le").ljust(54 + 26, b"\0")
    part0 = bytes([first, 0, 1, 0, 0, 0]) + encoded[:54] + bytes(4)
    part1 = bytes([first + 1, 1]) + encoded[54:80] + bytes(36)
    body = third if third is not None else DEFAULT_PROFILE[2][2:56]
    part2 = bytes([first + 2, 2]) + body
    crc = zlib.crc32(part0[2:60] + part1[2:60] + part2[2:56])
    return part0, part1, part2 + crc.to_bytes(4, "little") + bytes(4)


class FakeDevice:
    """An open controller: answers the firmware report and the profile reports, records what is sent, and
    keeps a profile written or cleared as the owner's Edge did (23-10-2026): a part written with 0x60 to 0x63 reads
    back under its slot's read report with bytes 60 to 63 zero, and 0x68 empties the slot byte 1 names."""

    def __init__(self, reports: dict[int, bytes] | None = None):
        self.reports = {0x20: FIRMWARE_REPORT}
        for first, report in zip((0x70, 0x71, 0x72), DEFAULT_PROFILE):
            self.reports[first] = report
        for index in (1, 2, 3):
            for part, report in enumerate(empty_slot(0x70 + 3 * index)):
                self.reports[0x70 + 3 * index + part] = report
        self.reports.update(reports or {})
        self.sent: list[bytes] = []
        self.inputs: list[bytes] = []       # input reports read() gives, oldest first
        self.written: list[bytes] = []      # output reports
        self.closed = False

    def get_feature(self, report_id: int) -> bytes:
        if report_id not in self.reports:
            raise OSError(32, "Broken pipe")
        return self.reports[report_id]

    def set_feature(self, data: bytes) -> None:
        self.sent.append(bytes(data))
        if 0x60 <= data[0] <= 0x63:
            first = 0x70 + 3 * {0x63: 0, 0x60: 1, 0x61: 2, 0x62: 3}[data[0]]
            self.reports[first + data[1]] = bytes([first + data[1]]) + bytes(data[1:60]) + bytes(4)
        elif data[0] == 0x68:
            first = 0x70 + 3 * (data[1] - 1)
            self.reports.update(zip(range(first, first + 3), empty_slot(first)))

    def read(self, _timeout_ms: int = 100) -> bytes:
        return self.inputs.pop(0) if self.inputs else b""

    def write(self, data: bytes) -> None:
        self.written.append(bytes(data))

    def close(self) -> None:
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def settings_dir(tmp_path, monkeypatch):
    """The app keeps an .ini (AppInfo.settings_ini), so this also keeps the tests out of the Windows registry. The
    firmware and profile folders go to the temp folder too."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setattr("bc250_core.platform.app_data", lambda app_id: tmp_path / "data" / app_id)
    MACHINES.clear()
    return tmp_path / "settings"


class Machine:
    """The HID devices Windows lists, and each controller's battery as its input reports give it."""

    def __init__(self):
        self.infos: dict[str, hid.Info] = {}
        self.batteries: dict[str, controller.Battery | None] = {}

    def devices(self) -> list[hid.Info]:
        return list(self.infos.values())


MACHINES: dict[Path, Machine] = {}


def machine(root: Path) -> Machine:
    return MACHINES.setdefault(root, Machine())


def instance_id(product: int = 0x0DF2, instance: int = 3) -> str:
    return f"HID\\VID_054C&PID_{product:04X}\\7&1A2B3C4D&0&{instance:04d}"


def plug(root: Path, product: int = 0x0DF2, bus: str = "usb", instance: int = 3,
         battery: tuple[int, str] | None = (100, "Full"), vendor: int = 0x054C, usage: tuple[int, int] = (1, 5),
         input_length: int = 64) -> str:
    """A controller as Windows lists it, its HID device's instance ID returned: Sony's vendor ID, the gamepad usage,
    the lengths of the owner's Edge on USB (64-byte input and feature reports, 48-byte output reports), and the
    battery its input reports give."""
    node = instance_id(product, instance) if vendor == 0x054C else f"HID\\VID_{vendor:04X}\\{instance}"
    machine(root).infos[node] = hid.Info(f"\\\\?\\{node}", node, vendor, product, usage[0], usage[1], bus,
                                         input_length, 48, 64)
    machine(root).batteries[node] = controller.Battery(*battery) if battery else None
    return node


def unplug(root: Path, node: str | None = None) -> None:
    infos = machine(root).infos
    del infos[node or next(iter(infos))]


def find(root: Path):
    """The window's find: the controllers of the fake machine at *root*."""
    return lambda: controller.find(machine(root).devices)
