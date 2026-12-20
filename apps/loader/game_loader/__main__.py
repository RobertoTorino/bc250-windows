# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m game_loader"""

from __future__ import annotations

import argparse
import sys

from . import APP_NAME, INFO, __version__


def main() -> int:
    if sys.argv[1:2] == ["--session"]:      # beside a game: no window, so none of the window's parts are loaded
        from . import session
        return session.main(sys.argv[2])
    from bc250_core import __version__ as CORE_VERSION, instance
    from bc250_core.app import create_app, exec_app
    from bc250_core.full.keys import Keys
    from bc250_core.gaming import THEME

    from .main_window import MainWindow

    parser = argparse.ArgumentParser(prog="game_loader", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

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
