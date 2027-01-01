# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m garbage_remover [--hourly]

--hourly shows no window: the hourly check (core's hourly.py) that the shortcut in the Startup folder starts at
sign-in. From 1 GB of garbage on, a notification says how much and where, once a day; a click opens the window."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time

from bc250_core import __version__ as CORE_VERSION, instance

from . import APP_NAME, INFO, LOGO_PATH, ROOT, __version__


def check():
    """One hourly check, off the GUI thread: the note to show, "" below NOTIFY_FROM and when the user was told within
    a day (should_notify)."""
    from bc250_core.hourly import Note
    from .garbage import read_state, reminder, should_notify, write_state
    total, text = reminder()
    now = time.time()
    if not text or not should_notify(total, now, read_state()):
        return Note()
    write_state(total, now)
    return Note(f"{text} Click to open {APP_NAME}.")


def open_window(_fix: bool) -> None:
    """The app itself, as the Start-menu entry opens it."""
    from bc250_core import elevated
    from bc250_core.hourly import detached
    subprocess.Popen(elevated.command(__package__, ROOT), creationflags=detached(), stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    parser = argparse.ArgumentParser(prog="garbage_remover", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("--hourly", action="store_true", help="Show no window. Check once an hour and say when there is "
                                                              "1 GB of garbage or more. The shortcut in the Startup "
                                                              "folder starts this.")
    args, qt_args = parser.parse_known_args()
    if args.hourly:
        from bc250_core import hourly
        return hourly.run(INFO.app_id, APP_NAME, check, open_window, LOGO_PATH)

    from bc250_core.app import create_app, exec_app     # the hourly check loads none of the window's parts
    from bc250_core.full.keys import Keys
    from bc250_core.gaming import THEME

    from .main_window import MainWindow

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
