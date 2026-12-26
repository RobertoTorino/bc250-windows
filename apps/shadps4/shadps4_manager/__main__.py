# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m shadps4_manager [a.pkg ...], or --play <shadPS4's arguments> (a game's Steam shortcut)"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PyQt6.QtCore import QTimer

from bc250_core import __version__ as CORE_VERSION, applog, instance, play
from bc250_core.app import create_app, exec_app
from bc250_core.platform import private

from . import APP_ID, APP_NAME, INFO, __version__, style


def game_of(args: list[str]) -> Path | None:
    """The game in shadPS4's arguments: what follows -g (or --game)."""
    for option, value in zip(args, args[1:]):
        if option in ("-g", "--game"):
            return Path(value)
    return None


def play_game(args: list[str], run=play.run) -> int:
    """The play mode: shadPS4 with *args* (-f true -g "<eboot.bin>"), started in the folder that holds its user
    folder, closed on View, LB and RB held (core's play.run), without a window of the app's; shadPS4's exit code.
    Never the app's one window: it runs beside it. While it runs, its log goes to the emulator log and Alt+F8 to Alt+F11
    record it (record.py)."""
    applog.setup(APP_ID, private=True)
    log = applog.logger(APP_ID)
    from bc250_core import gone
    from . import emulator
    game = game_of(args)
    if game is not None and play.missing(game):     # renamed or moved after it was put in Steam
        log.error(f"Play: {private(game)} is no longer there; shadPS4 was not started.")
        return gone.show_dialog(INFO, APP_NAME, game)
    try:
        command = emulator.command(emulator.emulator_home(), *args)
        from . import record
        run_log, keys = record.for_game(game, log.info)
        # shadPS4 asks before it quits on a close, so Enter answers it (core's play.run: confirm)
        return run(command, emulator.start_folder(), log=log.info, confirm=play.press_enter, gamelog=run_log,
                   recorder=keys)
    except (emulator.EmulatorError, OSError) as error:
        log.error(f"Play: shadPS4 could not start: {error}")
        return 1


def main() -> int:
    if play.FLAG in sys.argv[1:]:
        return play_game(sys.argv[sys.argv.index(play.FLAG) + 1:])
    parser = argparse.ArgumentParser(prog="shadps4_manager", description=f"{APP_NAME} {__version__}")
    parser.add_argument("pkg_file", nargs="*", help="packages (.pkg) to open in Extract PKG, one after the other")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    args, qt_args = parser.parse_known_args()
    # Absolute, as the folder they were given in: the open window of a second launch runs elsewhere.
    args.pkg_file = [os.path.abspath(f) for f in args.pkg_file]

    from bc250_core.full.keys import Keys
    app = create_app(INFO, qt_args, theme=style.THEME)     # the black design of core's gaming.py, whatever the theme
    keys = Keys(app)                        # Escape and a controller's B close the window
    # A second launch (opening a package with the app from Explorer) hands its package to the open window.
    if instance.already_running(INFO.app_id, args.pkg_file):
        return 0
    log_path = applog.setup(APP_ID, private=True)   # no user name in a line
    applog.logger(APP_ID).info(f"{APP_NAME} {__version__} started (core {CORE_VERSION}).")
    from .main_window import MainWindow
    window = MainWindow(log_path=log_path)
    window.moved.connect(keys.move)         # the arrow keys and a controller move the focus
    window.open()
    if args.pkg_file:
        QTimer.singleShot(0, lambda: window.open_extract(args.pkg_file))
    server = instance.serve(INFO.app_id, window,  # noqa: F841 (kept alive while the app runs)
                            on_args=lambda forwarded: window.open_extract(list(forwarded)))
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
