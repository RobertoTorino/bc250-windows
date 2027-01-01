# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m controller [--info | --idle-watch]

Without options it opens the window. --info prints each controller's connection, battery, firmware and (on the
DualSense Edge) profiles, without a window and without the network. --idle-watch is the idle watch (idle.py): it
switches a controller on Bluetooth off after the minutes chosen in the window without use."""

from __future__ import annotations

import argparse
import sys
import time

from bc250_core import __version__ as CORE_VERSION, dualsense as controller, hid, instance

from . import APP_NAME, INFO, __version__, firmware, inputs, profiles

BATTERY_S = 1.0                     # how long --info waits for an input report with the battery


def battery_of(device: hid.Device, clock=time.monotonic) -> controller.Battery | None:
    """The battery from the controller's input reports; None when none came within BATTERY_S."""
    deadline = clock() + BATTERY_S
    while clock() < deadline:
        reading = inputs.parse(device.read(inputs.READ_MS))
        if reading is not None and reading.battery is not None:
            return reading.battery
    return None


def describe(found: controller.Controller, open_device=hid.Device, clock=time.monotonic) -> list[str]:
    lines = [f"{found.name} on {found.connection}"]
    try:
        with open_device(found.info) as device:
            info = controller.read_info(device)     # first: on Bluetooth it turns on the full input reports
            battery = battery_of(device, clock)
            lines += [f"  Battery: {battery.capacity if battery and battery.capacity is not None else '?'} %, "
                      f"{battery.status if battery else 'not reported'}",
                      f"  Firmware: {firmware.version_text(info.update)} (built {info.build_date} {info.build_time}, "
                      f"target {info.target:04X}, hardware 0x{info.hardware:08x}, firmware 0x{info.firmware:08x})"]
            if found.edge:
                for profile in profiles.read(device):
                    lines.append(f"  {profile.label}: " + ("empty" if profile.empty else
                                 f"{profile.name}, sticks {profile.left_curve} and {profile.right_curve}"))
    except (OSError, ValueError) as exc:
        lines.append(f"  Could not be read: {getattr(exc, 'strerror', None) or exc}")
    return lines


def print_info(find=controller.find, open_device=hid.Device) -> int:
    found = find()
    if not found:
        print(f"No controller found. {controller.NOT_FOUND}")
        return 1
    for each in found:
        print("\n".join(describe(each, open_device)))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="controller", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--info", action="store_true",
                        help="print each controller's battery, firmware and profiles, without a window")
    parser.add_argument("--idle-watch", action="store_true",
                        help="switch off a controller on Bluetooth that is unused for the time chosen in the window. "
                             "The Startup shortcut install.ps1 adds runs this.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    args, qt_args = parser.parse_known_args()
    if args.info:
        return print_info()
    if args.idle_watch:
        from . import idle
        return idle.run()

    from bc250_core.app import create_app, exec_app
    from bc250_core.full.keys import Keys
    from bc250_core.gaming import THEME

    from .main_window import MainWindow
    app = create_app(INFO, qt_args, theme=THEME)
    keys = Keys(app, controller=False)          # Escape closes the window; not B:
                                                # the controller is what the app shows and tests
    if instance.already_running(INFO.app_id):
        return 0
    window = MainWindow()
    window.moved.connect(keys.move)             # the arrow keys move the focus
    window.open()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    app.aboutToQuit.connect(window.shut_down)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
