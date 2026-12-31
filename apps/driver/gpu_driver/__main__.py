# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m gpu_driver"""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION, applog, driver_logs, instance
from bc250_core.app import create_app, exec_app
from bc250_core.full.keys import Keys
from bc250_core.gaming import THEME

from . import APP_ID, APP_NAME, INFO, __version__, driver_settings
from .main_window import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(prog="gpu_driver", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("--game-logs", metavar="MINUTES", help="turn the driver's game logs on for so many minutes, or "
                        "off with 0; the window starts this as administrator")
    parser.add_argument("--driver-setting", nargs=2, metavar=("SETTING", "VALUE"), help="change one setting of the "
                        "driver, or put the last change back with undo last; the window starts this as administrator")
    args, qt_args = parser.parse_known_args()
    if args.game_logs is not None:
        applog.setup(APP_ID, private=True)
        return driver_logs.apply(args.game_logs)
    if args.driver_setting is not None:
        applog.setup(APP_ID, private=True)
        return driver_settings.apply(*args.driver_setting)

    app = create_app(INFO, qt_args, theme=THEME)
    keys = Keys(app)                        # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):       # a second launch brings the open window to the front
        return 0
    window = MainWindow()
    window.moved.connect(keys.move)         # the arrow keys move the focus as the d-pad does
    window.open()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
