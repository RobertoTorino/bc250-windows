# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m logwatch_manager. Six other ways in, none of them with the window: --service is started by
Windows (service.py), --set <action> is the copy Windows' prompt starts as administrator (control.py), --notify is started
by the service for a message, --failed by Windows' Task Scheduler when the service failed (notify.py), --watch by the service, for what happens to the
windows (windows.py), and --check-logs by
hand, to see which logs the board has and which are read (coverage.py)."""

from __future__ import annotations

import argparse
import sys


def main() -> int:
    if sys.argv[1:] == ["--service"]:
        from .service import main as service_main           # without Qt
        return service_main()
    if sys.argv[1:] == ["--watch"]:
        from .windows import main as watch_main            # without Qt
        return watch_main()
    if sys.argv[1:2] == ["--set"]:
        from .control import elevated_main
        return elevated_main(sys.argv[2:])
    if sys.argv[1:] == ["--notify"]:
        from .notify import main as notify_main
        return notify_main()
    if sys.argv[1:2] == ["--failed"]:
        from .notify import failed
        return failed(sys.argv[2:])
    if sys.argv[1:] == ["--check-logs"]:
        from .coverage import main as check_main
        return check_main()
    from bc250_core import __version__ as CORE_VERSION, instance
    from bc250_core.app import create_app, exec_app
    from bc250_core.full.keys import Keys
    from bc250_core.gaming import THEME

    from . import APP_NAME, INFO, __version__
    from .main_window import MainWindow

    parser = argparse.ArgumentParser(prog="logwatch_manager", description=f"{APP_NAME} {__version__}")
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
