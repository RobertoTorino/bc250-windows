# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m settings_manager"""

from __future__ import annotations

import argparse
import sys

from bc250_core import __version__ as CORE_VERSION, applog, instance
from bc250_core.app import create_app, exec_app
from bc250_core.gaming import THEME
from bc250_core.platform import app_data

from . import APP_ID, APP_NAME, INFO, __version__, keepoff
from .board import Board, elevated_main
from .keepoff import ARGUMENT
from .keys import Keys
from .main_window import MainWindow


def main() -> int:
    if sys.argv[1:2] == ["--set"]:          # the copy that Windows started as administrator: no window
        applog.setup(APP_ID, private=True)
        return elevated_main(sys.argv[2:])
    if sys.argv[1:2] == [ARGUMENT]:         # after a sign-in: one look, no window
        applog.setup(APP_ID, private=True)
        return keepoff.run(Board(app_data(APP_ID)))
    parser = argparse.ArgumentParser(prog="settings_manager", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    applog.setup(APP_ID, private=True)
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
