# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_deps [--fix | --hourly | --sync-upstreams] (run.ps1 starts it with the checkout's
Windows venv).

--fix opens the window and offers Fix as soon as the check is done.
--hourly shows no window: the hourly check (core's hourly.py) that the shortcut in the Startup folder starts at
sign-in. Once an hour it checks the suite's dependencies, the machine's updates (winget, Rust, the development venv),
the emulators and the pinned releases (each new version once). When something needs the user, a notification says
so, and a click opens the window, offering Fix when Fix can help.
--sync-upstreams writes catalogs/upstreams.json again from the portal's apps.toml (upstreams.py)."""

from __future__ import annotations

import argparse
import subprocess
import sys

from bc250_core import __version__ as CORE_VERSION, instance
from bc250_core.nexus import checkout_stamp

from . import APP_NAME, CATALOG, CHECKOUT, INFO, LOGO_PATH, ROOT
from .dependencies import DependencyCatalogError, load_apps, load_catalog, load_tools


def check():
    """One hourly check, off the GUI thread: the note to show, "" when all is well."""
    from .dependencies import DependencyCheckError, check_all
    from .fixes import reminder
    from .pins import read as read_pins
    from .system import read_sources
    from .upstreams import read as read_upstreams
    try:
        result = check_all(load_catalog(CATALOG), load_tools(CATALOG), load_apps(CATALOG), INFO.user_agent)
    except (DependencyCatalogError, DependencyCheckError, OSError):
        result = None
    return reminder(result, read_sources() + read_upstreams("notified") + read_pins("notified"))


def open_window(fix: bool) -> None:
    """The window, through run.ps1 as the Start-menu entry opens it; with --fix when the note offers a fix."""
    from bc250_core.hourly import detached
    from bc250_core.platform import powershell_env
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "run.ps1"),
                      *(["--fix"] if fix else [])], creationflags=detached(), stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=powershell_env())


def main() -> int:
    stamp = checkout_stamp(CHECKOUT)  # never released: the commit says which code runs
    parser = argparse.ArgumentParser(prog="nexus_deps", description=f"{APP_NAME} {stamp}".strip())
    parser.add_argument("--version", action="version", version=f"%(prog)s {stamp} (core {CORE_VERSION})")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fix", action="store_true", help="offer Fix as soon as the check is done")
    mode.add_argument("--hourly", action="store_true", help="check once an hour without a window, and say what "
                                                            "needs you. The shortcut in the Startup folder starts "
                                                            "this")
    mode.add_argument("--sync-upstreams", action="store_true", help="bring catalogs/upstreams.json in line with "
                                                                    "the portal's apps.toml and the emulator "
                                                                    "managers' emulator.py, without a window")
    args, qt_args = parser.parse_known_args()
    if args.hourly:
        from bc250_core import hourly
        return hourly.run(INFO.app_id, APP_NAME, check, open_window, LOGO_PATH)
    if args.sync_upstreams:
        from .upstreams import write
        print(f"{APP_NAME}: upstreams.json " + ("updated." if write() else "was in sync."))
        return 0

    from bc250_core.app import create_app, exec_app
    from bc250_core.nexus import NEXUS
    from PyQt6.QtWidgets import QMessageBox

    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    path = CATALOG
    try:
        apps = load_apps(path)
        dependencies = load_catalog(path)
        tools = load_tools(path)
    except DependencyCatalogError as exc:
        QMessageBox.critical(None, APP_NAME, f"The dependency catalog could not be read:\n\n{exc}")
        return 1
    # One instance: a second launch (a double-click on the Desktop icon) brings the running window to the front.
    if instance.already_running(INFO.app_id):
        return 0
    from .main_window import DependencyWindow
    window = DependencyWindow(dependencies, tools, apps, offer_fix=args.fix)
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
