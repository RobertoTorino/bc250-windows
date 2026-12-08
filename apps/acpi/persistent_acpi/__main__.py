# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m persistent_acpi. --engine <action> <output> is the elevated copy an action starts
(engine.py): it runs the script's action, writes what the script prints to the output file and ends, without a
window."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bc250_core import __version__ as CORE_VERSION, exit_keys, instance
from bc250_core.app import create_app, exec_app

from . import APP_NAME, INFO, __version__


def main() -> int:
    parser = argparse.ArgumentParser(prog="persistent_acpi", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("--engine", nargs=2, metavar=("ACTION", "OUTPUT"), help=argparse.SUPPRESS)
    args, qt_args = parser.parse_known_args()
    if args.engine:
        from . import engine
        return engine.run_request(args.engine[0], Path(args.engine[1]))

    app = create_app(INFO, qt_args)
    exit_keys.install(app)                  # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):       # a second launch brings the open window to the front
        return 0
    from .main_window import MainWindow
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
