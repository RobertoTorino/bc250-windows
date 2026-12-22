# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m board_test. With --gamemon first, the game monitor Steam starts in front of a game
(gamemon.py): it starts before Qt loads, and Steam's game arguments never reach argparse."""

from __future__ import annotations

import argparse
import sys

from . import APP_NAME, INFO, __version__


def main() -> int:
    if sys.argv[1:2] == ["--gamemon"]:
        from .gamemon import main as gamemon_main
        return gamemon_main(sys.argv[2:])
    from bc250_core import __version__ as CORE_VERSION, instance
    from bc250_core.app import create_app, exec_app
    from bc250_core.full.keys import Keys
    from bc250_core.gaming import THEME

    from .main_window import MainWindow, engine_script
    from .runner import TestRunner
    parser = argparse.ArgumentParser(prog="board_test", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("--no-admin", action="store_true",
                        help="run the engine with this app's rights, without Windows' prompt (for development)")
    args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=THEME)
    keys = Keys(app)                                # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):       # a second launch brings the open window to the front
        return 0
    window = MainWindow(TestRunner(str(engine_script()), elevate=not args.no_admin))
    window.moved.connect(keys.move)                 # the arrow keys move the focus as the d-pad does
    window.open()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
