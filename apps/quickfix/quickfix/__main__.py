# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m quickfix [QUICKFIX | --rescue]: the list of quickfixes, or one quickfix's window (the portal's
tiles). --rescue is Rescue's controller service, which runs without a window and without Qt."""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION

from . import APP_NAME, INFO, __version__
from .catalog import BY_KEY


def main() -> int:
    parser = argparse.ArgumentParser(prog="quickfix", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("quickfix", nargs="?", choices=sorted(BY_KEY), help="open this quickfix's window")
    parser.add_argument("--rescue", action="store_true",
                        help="watch the controllers for PS and Create (the shortcut Rescue's Turn on adds runs this)")
    args, qt_args = parser.parse_known_args()
    if args.rescue:
        from . import rescue
        return rescue.run()

    from bc250_core import instance
    from bc250_core.app import create_app, exec_app

    app = create_app(INFO, qt_args)
    # One window per quickfix: a second launch of the same one brings its window to the front.
    name = f"{INFO.app_id}-{args.quickfix}" if args.quickfix else INFO.app_id
    if instance.already_running(name):
        return 0
    if args.quickfix:
        from .windows import WINDOWS
        window = WINDOWS[args.quickfix]()
    else:
        from .main_window import MainWindow
        window = MainWindow()
    window.show()
    server = instance.serve(name, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
