# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m ppsspp_manager, or --play <PPSSPP's arguments> (a game, as Win Game Loader starts it)"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bc250_core import __version__ as CORE_VERSION, applog, exit_keys, instance, play
from bc250_core.app import create_app, exec_app
from bc250_core.platform import private

from . import APP_ID, APP_NAME, INFO, __version__, style


def play_game(args: list[str], run=play.run) -> int:
    """The play mode: PPSSPP with *args* (--fullscreen --pause-menu-exit "<game>") from its folder, with its log
    (emulator.log_args), closed on View, LB and RB held (core's play.run), without a window of the app's; PPSSPP's
    exit code. Never the app's one window: it runs beside it. While it runs, its log goes to the emulator log and
    Alt+F8 to Alt+F11 record it (record.py)."""
    applog.setup(APP_ID, private=True)
    log = applog.logger(APP_ID)
    from bc250_core import gone
    from . import emulator
    from .record import game_of
    game = game_of(args)                            # the game, the last argument
    if game is not None and play.missing(game):     # deleted, moved or on a drive that is not in
        log.error(f"Play: {private(game)} is no longer there; PPSSPP was not started.")
        return gone.show_dialog(INFO, APP_NAME, game)
    try:
        command = emulator.command(emulator.emulator_home(), *emulator.log_args(), *args)
        from . import record
        run_log, keys = record.for_game(args, log.info)
        return run(command, Path(command[0]).parent, log=log.info, gamelog=run_log, recorder=keys)
    except (emulator.EmulatorError, OSError) as error:
        log.error(f"Play: PPSSPP could not start: {error}")
        return 1


def main() -> int:
    if play.FLAG in sys.argv[1:]:
        return play_game(sys.argv[sys.argv.index(play.FLAG) + 1:])
    parser = argparse.ArgumentParser(prog="ppsspp_manager", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()
    app = create_app(INFO, qt_args, theme=style.THEME)     # the black design of core's gaming.py, whatever the theme
    exit_keys.install(app)                  # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):       # a second launch brings the open window to the front
        return 0
    log_path = applog.setup(APP_ID, private=True)   # no user name in a line
    applog.logger(APP_ID).info(f"{APP_NAME} {__version__} started.")
    from .main_window import MainWindow
    window = MainWindow(log_path=log_path)
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
