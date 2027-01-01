# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m bc250_portal [--manifest FILE]"""

from __future__ import annotations

import argparse
import logging
import sys
import traceback
from pathlib import Path

from PyQt6.QtWidgets import QMessageBox

from bc250_core import __version__ as CORE_VERSION, applog, instance
from bc250_core.app import create_app, exec_app
from bc250_core.theme import PORTAL_THEMES, theme_name
from bc250_core.updates import repo_slug

from . import APP_NAME, INFO, MANIFEST, ROOT, __version__, state_dir
from . import portal_update, wallpaper
from .main_window import MainWindow
from .manifest import ManifestError, load
from .sources import Records, Sources, http_download


def _show_error(kind, value, tb) -> None:
    text = "".join(traceback.format_exception(kind, value, tb))
    print(text, file=sys.stderr)
    QMessageBox.critical(None, APP_NAME, f"Something went wrong in the portal:\n\n{value}\n\n{text[-1500:]}")


def main() -> int:
    parser = argparse.ArgumentParser(prog="bc250_portal", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--manifest", default=str(MANIFEST), help="the apps.toml to use. The default is the bundled one")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=PORTAL_THEMES[theme_name()])     # its own design, not the apps'
    # PyQt6 ends the whole app on an exception in a slot. The portal may be mid-install: show it and carry on.
    applog.on_error(_show_error)
    try:
        entries = load(Path(args.manifest))
    except (OSError, ManifestError) as exc:
        applog.result(f"The app list could not be read: {exc}", logging.ERROR)
        QMessageBox.critical(None, APP_NAME, f"The app list could not be read:\n\n{exc}")
        return 1
    sources = Sources(state_dir() / "releases", download=http_download(INFO.user_agent),
                      suite=state_dir().parent)
    # One instance: a second launch brings the running window to the front and exits.
    if instance.already_running(INFO.app_id):
        return 0

    # The newest portal release on GitHub, and which app releases it pins differently, checked once in the
    # background; offline it simply finds nothing.
    def portal_check():
        return portal_update.check(repo_slug(INFO.repo_url), INFO.tag_prefix, entries, INFO.user_agent)

    try:
        wallpaper.prepare()                         # the Wallpapers folder, with the shipped pictures in it
    except OSError as exc:                          # the picker says the folder has no pictures
        applog.once(f"The Wallpapers folder could not be prepared: {exc}")
    exe = sys.executable if getattr(sys, "frozen", False) else ""     # the installed program; "" from a checkout
    window = MainWindow(entries, sources, Records(state_dir() / "installed.json"), portal_check=portal_check,
                        exe=exe, build=portal_update.running_build(exe), local_build=None if exe else ROOT.parent)
    window.showFullScreen()                          # the portal's one view is fullscreen; the intro first
    window.start_up()
    server = instance.serve(INFO.app_id, window, busy=window.busy,  # noqa: F841 (kept alive while the app runs)
                            on_quit=window.quit_when_asked)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
