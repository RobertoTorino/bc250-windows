# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m datstation"""

from __future__ import annotations

import argparse
import sys

from PyQt6.QtCore import QTimer

from bc250_core import __version__ as CORE_VERSION, instance
from bc250_core.app import create_app, exec_app
from bc250_core.gaming import THEME

from . import APP_ID, APP_NAME, INFO, KEYS, __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=APP_ID, description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    # The page to open instead of the first one: the portal's PlayStation News symbol opens news (owner, 29-11-2026).
    parser.add_argument("--page", choices=KEYS, help="open this page. With guides, Sony's manuals open in the browser")
    return parser


def open_pages(window, keys: list[str]) -> None:
    """The page a launch named, in the open window too; a key DatStation does not know is ignored."""
    for key in keys:
        if key in KEYS:
            window.open_key(key)


def main() -> int:
    args, qt_args = build_parser().parse_known_args()
    pages = [args.page] if args.page else []

    app = create_app(INFO, qt_args, theme=THEME)
    from .text import TextKeys
    keys = TextKeys(app)                    # Escape and a controller's B close the window
    # A second launch (the Start-menu entry, the Desktop shortcut, the Steam shortcut) shows the open window, on the
    # page it names.
    if instance.already_running(INFO.app_id, pages):
        return 0

    from .main_window import MainWindow
    window = MainWindow()
    window.moved.connect(keys.move)         # the arrow keys and a controller move the focus
    window.open()
    if pages:
        QTimer.singleShot(0, lambda: open_pages(window, pages))
    server = instance.serve(INFO.app_id, window,  # noqa: F841  (kept alive while the app runs)
                            on_args=lambda forwarded: open_pages(window, forwarded))
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
