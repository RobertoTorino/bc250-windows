# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_release_tool (run.ps1 starts it with the checkout's Windows venv).

The settings are %APPDATA%\\bc250-windows-suite\\nexus-release-tool.ini (core's open_settings)."""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION, instance
from bc250_core.app import create_app, exec_app
from bc250_core.nexus import checkout_stamp
from bc250_core.settings import open_settings

from . import APP_NAME, CHECKOUT, INFO
from .style import NEXUS


def main() -> int:
    stamp = checkout_stamp(CHECKOUT)
    parser = argparse.ArgumentParser(prog="nexus_release_tool", description=f"{APP_NAME} {stamp}".strip())
    parser.add_argument("--version", action="version", version=f"%(prog)s {stamp} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    if instance.already_running(INFO.app_id):       # a double-click on the Desktop icon starts it twice
        return 0
    from .main_window import ReleaseWindow
    window = ReleaseWindow(settings=open_settings(INFO))
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
