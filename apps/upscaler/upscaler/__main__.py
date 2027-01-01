# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m upscaler [--payload DIR] [--deployments FILE] [--work DIR]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bc250_core import instance
from bc250_core.app import create_app, exec_app
from bc250_core.full.keys import Keys
from bc250_core.gaming import THEME

from . import APP_ID, APP_NAME, DEPLOYMENTS_FILE, INFO, PAYLOAD_DIR, __version__
from .acquire import WORK_DIR
from .main_window import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(prog="upscaler", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--payload", metavar="DIR", default=None,
                        help=f"folder that holds the imported HelixSR release (default: {PAYLOAD_DIR})")
    parser.add_argument("--deployments", metavar="FILE", default=None,
                        help=f"file with the list of deployed games, in JSON (default: {DEPLOYMENTS_FILE})")
    parser.add_argument("--work", metavar="DIR", default=None,
                        help=f"folder for downloaded HelixSR releases (default: {WORK_DIR})")
    parser.add_argument("--no-update-check", action="store_true",
                        help="do not ask GitHub for the latest HelixSR release at start (overrides the saved setting)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=THEME)
    keys = Keys(app)                        # Escape and a controller's B close the window
    # One instance: a second launch brings the running window to the front and exits.
    if instance.already_running(APP_ID):
        return 0
    window = MainWindow(Path(args.payload).expanduser() if args.payload else PAYLOAD_DIR,
                        Path(args.deployments).expanduser() if args.deployments else DEPLOYMENTS_FILE,
                        Path(args.work).expanduser() if args.work else WORK_DIR,
                        check_updates=False if args.no_update_check else None)
    window.moved.connect(keys.move)         # the arrow keys and a controller move the focus
    window.open()
    server = instance.serve(APP_ID, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
