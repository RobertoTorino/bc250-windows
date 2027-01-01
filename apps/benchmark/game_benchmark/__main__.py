# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m game_benchmark"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bc250_core import __version__ as CORE_VERSION, applog, instance
from bc250_core.app import create_app, exec_app
from bc250_core.full.keys import Keys
from bc250_core.gaming import THEME

from . import APP_ID, APP_NAME, INFO, __version__, warm_up_logs
from .main_window import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(prog="game_benchmark", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("--driver-logs", nargs=2, metavar=("APP", "FILE"), help="turn the driver's logs on and off as FILE "
                        "says, while the app with the process ID APP runs. The driver test starts this as administrator")
    args, qt_args = parser.parse_known_args()
    if args.driver_logs is not None:
        applog.setup(APP_ID, private=True)
        return warm_up_logs.hold(int(args.driver_logs[0]), Path(args.driver_logs[1]))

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
