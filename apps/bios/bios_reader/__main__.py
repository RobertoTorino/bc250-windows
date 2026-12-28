# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m bios_reader [--dump FILE] [--build-table DUMP]. --read-variables <request> <result> is the
elevated copy that Read values starts (device.py): it reads the board's UEFI variables the request names, writes them
to the result and ends, without a window. It never writes a variable."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bc250_core import __version__ as CORE_VERSION, applog, instance
from bc250_core.app import create_app, exec_app
from bc250_core import exit_keys

from . import APP_ID, APP_NAME, INFO, __version__


def build_table(dump: Path, out_dir: Path | None) -> int:
    from . import bios, table
    name, data = bios.build_table(dump)
    folder = out_dir or table.TABLES_DIR
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(data)
    print(f"{folder / name}: {len(data)} bytes")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="bios_reader", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--dump", type=Path, metavar="FILE", help="open this BIOS image instead of the running board")
    parser.add_argument("--build-table", type=Path, metavar="DUMP",
                        help="make the built-in table of a stock BIOS release from a dump of it, and exit")
    parser.add_argument("--out", type=Path, metavar="DIR", help="folder for --build-table (default: the app's)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("--read-variables", nargs=2, type=Path, metavar=("REQUEST", "RESULT"), help=argparse.SUPPRESS)
    args, qt_args = parser.parse_known_args()
    if args.read_variables:
        from . import device
        applog.setup(APP_ID, private=True)      # the administrator's copy, without a window
        return device.run_request(*args.read_variables)
    if args.build_table:
        return build_table(args.build_table, args.out)

    app = create_app(INFO, qt_args)
    exit_keys.install(app)                  # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):
        return 0
    from .main_window import MainWindow
    window = MainWindow()
    if args.dump is None or not window.load_dump_file(args.dump):
        window.load_board()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
