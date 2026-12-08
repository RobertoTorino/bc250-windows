# SPDX-License-Identifier: GPL-3.0-or-later
"""The devices' batteries in the header (owner, 22-11-2026): read from Windows' device properties, one upright
battery each left of ☰."""

from __future__ import annotations

import pytest

from bc250_portal import batteries
from bc250_portal.batteries import Device

# As Windows lists the owner's mouse (07-12-2026), with a keyboard, a controller and a device of no known kind added
DEVICES = [
    {"name": "MX Master 3S", "percent": 90, "categories": ["Input.Mouse"]},
    {"name": "Slim X1 Keyboard", "percent": 100, "categories": ["Input.Keyboard"]},
    {"name": "Xbox Wireless Controller", "percent": 15, "categories": ["Input.Gaming"]},
    {"name": "Tracker", "percent": 64, "categories": ["Other.Thing"]},
]


def test_read_gives_each_device_with_a_battery_in_windows_order():
    assert batteries.read(lambda: DEVICES) == [Device("Mouse", "MX Master 3S", 90, False),
                                               Device("Keyboard", "Slim X1 Keyboard", 100, False),
                                               Device("Controller", "Xbox Wireless Controller", 15, False),
                                               Device("Device", "Tracker", 64, False)]


def test_read_without_a_device_gives_nothing():
    assert batteries.read(list) == []


@pytest.mark.parametrize("properties, expected", [
    ({"name": "Headset", "percent": 70, "categories": ["Audio.Headset"]}, Device("Headset", "Headset", 70, False)),
    ({"name": "", "percent": 101, "categories": [], "charging": True}, Device("Device", "", 100, True)),
    ({"name": "No level", "categories": ["Input.Mouse"]}, None),
])
def test_device_reads_the_kind_from_windows_category(properties, expected):
    assert batteries.device(properties) == expected


def test_the_query_answers_in_its_form():
    """This machine's devices with a battery, as Windows lists them: a level from 0 to 100 each."""
    for found in batteries.pnp_query():
        assert 0 <= found["percent"] <= 100 and isinstance(found["name"], str)
        assert all(isinstance(name, str) for name in found["categories"])


def test_tooltip_names_the_kind_the_model_and_the_level():
    assert Device("Controller", "DualSense", 15, True).tooltip() == "Controller: DualSense, 15 %, charging"
    assert Device("Mouse", "", 52, False).tooltip() == "Mouse, 52 %"


def test_the_header_shows_a_battery_per_device_left_of_the_settings_symbol(qapp, home, settings_dir, tmp_path,
                                                                           monkeypatch):
    from test_bigpicture import make_window

    monkeypatch.setattr(batteries, "pnp_query", lambda: DEVICES[:3])
    window, _pad = make_window(tmp_path)
    marks = window.big.batteries
    assert [mark.toolTip() for mark in marks] == ["Mouse: MX Master 3S, 90 %", "Keyboard: Slim X1 Keyboard, 100 %",
                                                  "Controller: Xbox Wireless Controller, 15 %"]
    upper = window.big.upper
    assert upper.indexOf(window.big.battery_row) < upper.indexOf(window.settings_button)
    assert all(mark.focusPolicy().name == "NoFocus" for mark in marks)
    window.big.set_scale(0.5)
    assert marks[0].width() == round(58 * 0.5)
    monkeypatch.setattr(batteries, "pnp_query", list)
    window.show_batteries()
    assert window.big.batteries == []
    window.close()
