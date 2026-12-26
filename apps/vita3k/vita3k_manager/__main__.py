# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m vita3k_manager, or --play <Vita3K's arguments> (a game, as Win Game Loader starts it)"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bc250_core import __version__ as CORE_VERSION, applog, exit_keys, instance, play
from bc250_core.app import create_app, exec_app

from . import APP_ID, APP_NAME, INFO, __version__, style


def play_game(args: list[str], run=play.run) -> int:
    """The play mode: Vita3K with *args* (--frontend sdl -r <the game's folder name>) from its folder, closed on
    View, LB and RB held (core's play.run), without a window of the app's; Vita3K's exit code. Never the app's one
    window: it runs beside it. While it runs, its log goes to the emulator log and Alt+F8 to Alt+F11 record it
    (record.py)."""
    applog.setup(APP_ID, private=True)
    log = applog.logger(APP_ID)
    from . import emulator
    try:
        command = emulator.command(emulator.emulator_home(), *args)
        from . import record
        run_log, keys = record.for_game(args, log.info)
        return run(command, Path(command[0]).parent, log=log.info, gamelog=run_log, recorder=keys)
    except (emulator.EmulatorError, OSError) as error:
        log.error(f"Play: Vita3K could not start: {error}")
        return 1


def main() -> int:
    if play.FLAG in sys.argv[1:]:
        return play_game(sys.argv[sys.argv.index(play.FLAG) + 1:])
    parser = argparse.ArgumentParser(prog="vita3k_manager", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()
    app = create_app(INFO, qt_args, theme=style.THEME)     # the black design of core's gaming.py, whatever the theme
    exit_keys.install(app)                  # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):       # a second launch brings the open window to the front
        return 0
    log_path = applog.setup(APP_ID, private=True)         # the user's folders as ~: no user name in the log
    applog.logger(APP_ID).info("%s %s started (core %s)", APP_NAME, __version__, CORE_VERSION)
    from .main_window import MainWindow
    window = MainWindow(log_path=log_path)
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
