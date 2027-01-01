# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m sftp_tools"""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION, instance
from bc250_core.app import create_app, exec_app
from bc250_core.full.keys import Keys
from bc250_core.gaming import THEME

from . import APP_NAME, INFO, __version__


def main() -> int:
    parser = argparse.ArgumentParser(prog="sftp_tools", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=THEME)
    keys = Keys(app)                        # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):
        return 0
    from . import app_logging, settings
    settings.load_settings()
    kept = settings.current_settings()
    app_logging.setup_logging(settings.log_file(), kept.logging_max_mb, kept.log_level)
    from .main_window import MainWindow
    window = MainWindow()
    window.moved.connect(keys.move)         # the arrow keys and a controller move the focus
    window.open()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
