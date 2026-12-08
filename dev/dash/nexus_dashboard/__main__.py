# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_dashboard (run.ps1 starts it with the checkout's dev venv)."""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION, instance
from bc250_core.app import create_app, exec_app
from bc250_core.nexus import NEXUS, checkout_stamp

from . import APP_NAME, CHECKOUT, INFO, replace


def main() -> int:
    stamp = checkout_stamp(CHECKOUT)  # never released: the commit says which code runs
    parser = argparse.ArgumentParser(prog="nexus_dashboard", description=f"{APP_NAME} {stamp}".strip())
    parser.add_argument("--version", action="version", version=f"%(prog)s {stamp} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    # One instance, and the newest: a launch closes the open dashboard and takes its place. Two launches at the same
    # moment (a double-click on the Desktop icon) still give one window: the second shows the first's.
    if not replace.close_running(INFO.app_id) or instance.already_running(INFO.app_id):
        return 0
    from .main_window import MainWindow
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)
    replace.serve(server, window)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
