# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m quickfix [QUICKFIX | --rescue]: the window, on a quickfix's page with its key (the portal's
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
    parser.add_argument("quickfix", nargs="?", choices=sorted(BY_KEY), help="open the window on this quickfix's page")
    parser.add_argument("--rescue", action="store_true",
                        help="watch the controllers for PS and Create. The shortcut that Rescue's Turn on adds runs this")
    args, qt_args = parser.parse_known_args()
    if args.rescue:
        from . import rescue
        return rescue.run()

    from bc250_core import instance
    from bc250_core.app import create_app, exec_app
    from bc250_core.full.keys import Keys
    from bc250_core.gaming import THEME

    from .main_window import MainWindow

    app = create_app(INFO, qt_args, theme=THEME)
    keys = Keys(app)                        # Escape and a controller's B close the window
    # A second launch brings the open window to the front, on the page of the quickfix it names.
    if instance.already_running(INFO.app_id, [args.quickfix] if args.quickfix else []):
        return 0
    window = MainWindow(args.quickfix or "")
    window.moved.connect(keys.move)         # the arrow keys move the focus as the d-pad does
    window.open()
    server = instance.serve(INFO.app_id, window, lambda given: window.open_quickfix(given[0]))  # noqa: F841 (kept alive)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
