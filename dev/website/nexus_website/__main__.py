# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_website (run.ps1 starts it with the checkout's Windows venv)."""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION, instance
from bc250_core.nexus import checkout_stamp

from . import APP_NAME, CHECKOUT, INFO


def main() -> int:
    stamp = checkout_stamp(CHECKOUT)  # never released: the commit says which code runs
    parser = argparse.ArgumentParser(prog="nexus_website", description=f"{APP_NAME} {stamp}".strip())
    parser.add_argument("--version", action="version", version=f"%(prog)s {stamp} (core {CORE_VERSION})")
    parser.add_argument("--check", action="store_true", help="only say why the website is behind this checkout, "
                        "and exit with 1. When it is up to date, say nothing and exit with 0")
    args, qt_args = parser.parse_known_args()
    if args.check:                          # Nexus Release Tool's website banner asks this
        from bc250_core.settings import open_settings
        from .main_window import behind, website_folder
        reasons = behind(website_folder(open_settings(INFO)))
        print("\n".join(reasons))
        return 1 if reasons else 0

    from bc250_core.app import create_app, exec_app
    from bc250_core.nexus import NEXUS

    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    if instance.already_running(INFO.app_id):              # a second launch brings the running window to the front
        return 0
    from .main_window import MainWindow
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
