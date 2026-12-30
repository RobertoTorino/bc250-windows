# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_garbage_remover [--hourly] (run.ps1 starts it with the checkout's Windows venv).

--hourly shows no window: the hourly check (core's hourly.py) that the shortcut in the Startup folder starts at
sign-in. From 1 GB of garbage on, a notification says how much and where, once a day; a click opens the window."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time

from bc250_core import __version__ as CORE_VERSION, applog, instance
from bc250_core.nexus import checkout_stamp

from . import APP_ID, APP_NAME, CHECKOUT, INFO, LOGO_PATH, ROOT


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
    """The window, through run.ps1 as the Start-menu entry opens it."""
    from bc250_core.hourly import detached
    from bc250_core.platform import powershell_env
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "run.ps1")],
                     creationflags=detached(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, env=powershell_env())


def main() -> int:
    stamp = checkout_stamp(CHECKOUT)  # never released: the commit says which code runs
    parser = argparse.ArgumentParser(prog="nexus_garbage_remover", description=f"{APP_NAME} {stamp}".strip())
    parser.add_argument("--version", action="version", version=f"%(prog)s {stamp} (core {CORE_VERSION})")
    parser.add_argument("--hourly", action="store_true", help="no window: check once an hour and say when there is "
                                                              "much garbage (the Startup folder's shortcut starts this)")
    args, qt_args = parser.parse_known_args()
    if args.hourly:
        from bc250_core import hourly
        return hourly.run(INFO.app_id, APP_NAME, check, open_window, LOGO_PATH)

    from bc250_core.app import create_app, exec_app
    from bc250_core.nexus import NEXUS

    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    if instance.already_running(INFO.app_id):              # a second launch brings the running window to the front
        return 0
    applog.setup(APP_ID, private=True)          # what was deleted, with no user name in a line
    from .main_window import MainWindow
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
