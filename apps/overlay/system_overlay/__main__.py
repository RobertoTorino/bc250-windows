# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m system_overlay"""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION, instance
from bc250_core.app import create_app, exec_app
from bc250_core import exit_keys
from bc250_core.gaming import THEME

from . import APP_NAME, INFO, __version__
from .overlay import OverlayWindow


def main() -> int:
    parser = argparse.ArgumentParser(prog="system_overlay", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=THEME)
    exit_keys.install(app, controller=False)    # Escape closes the window; not B:
                                                # the controller is the game's under the overlay
    app.setQuitOnLastWindowClosed(True)
    # One instance: a second launch brings the running window to the front and exits.
    if instance.already_running(INFO.app_id):
        return 0
    window = OverlayWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
