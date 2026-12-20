# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import pytest

from conftest import FIRMWARE_REPORT, machine, plug
from bc250_core import dualsense as controller


def test_parse_info_as_hid_playstation_reads_it():
    info = controller.parse_info(FIRMWARE_REPORT)
    assert (info.build_date, info.build_time) == ("Jun 21 2024", "19:09:17")
    assert info.target == 0x0044
    assert info.hardware == 0x01000216 and info.firmware == 0x01000078
    assert info.update == 0x0200


@pytest.mark.parametrize("data", [b"", FIRMWARE_REPORT[:40], b"\x21" + FIRMWARE_REPORT[1:]])
def test_parse_info_refuses_another_report(data):
    with pytest.raises(ValueError):
        controller.parse_info(data)


def test_find_the_edge_on_usb(tmp_path):
    node = plug(tmp_path)
    [found] = controller.find(machine(tmp_path).devices)
    assert (found.name, found.edge, found.connection, found.node) == ("DualSense Edge", True, "USB cable", node)
    assert found.info.feature_length == 64 and found.battery is None    # the battery comes from its input reports


def test_find_a_dualsense_over_bluetooth_and_lists_usb_first(tmp_path):
    bluetooth = plug(tmp_path, product=0x0CE6, bus="bluetooth", instance=1)
    usb = plug(tmp_path, instance=3)
    found = controller.find(machine(tmp_path).devices)
    assert [(c.node, c.bus) for c in found] == [(usb, "usb"), (bluetooth, "bluetooth")]
    assert found[1].name == "DualSense" and not found[1].edge


def test_find_skips_other_devices_and_other_parts_of_the_controller(tmp_path):
    plug(tmp_path, product=0x250A, vendor=0x413C, bus="bluetooth", instance=0)    # another maker's gamepad
    plug(tmp_path, instance=4, usage=(0x0C, 0x01))                               # not the gamepad usage
    plug(tmp_path, instance=5, bus="")                                            # neither USB nor Bluetooth
    node = plug(tmp_path, instance=2)
    assert [c.node for c in controller.find(machine(tmp_path).devices)] == [node]


def test_find_nothing(tmp_path):
    assert controller.find(machine(tmp_path).devices) == []


@pytest.mark.parametrize("status, battery", [
    (0x07, controller.Battery(75, "Discharging")),
    (0x13, controller.Battery(35, "Charging")),
    (0x1A, controller.Battery(100, "Charging")),        # hid-playstation caps it at 100
    (0x20, controller.Battery(100, "Full")),
    (0xA0, controller.Battery(0, "Not charging")),
    (0xB5, controller.Battery(0, "Not charging")),
    (0xF0, controller.Battery(None, "Unknown")),
])
def test_the_battery_as_hid_playstation_reads_it(status, battery):
    assert controller.battery_from(status) == battery


def test_vibration_version_2_from_firmware_2_21_and_on_every_edge(tmp_path):
    edge = plug(tmp_path, instance=1)
    plug(tmp_path, product=0x0CE6, instance=2)
    first, second = sorted(controller.find(machine(tmp_path).devices), key=lambda c: c.node != edge)
    old = controller.parse_info(FIRMWARE_REPORT)                    # update 0x0200
    new = controller.FirmwareInfo("", "", 0x000B, 0, 0, 0x0215)
    assert first.node == edge and controller.vibration_v2(first, old)
    assert not controller.vibration_v2(second, old) and controller.vibration_v2(second, new)
    assert not controller.vibration_v2(second, None)
