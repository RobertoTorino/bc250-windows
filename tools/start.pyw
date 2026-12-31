# SPDX-License-Identifier: GPL-3.0-or-later
"""Starts an app of this checkout without a terminal, for a shortcut: the dev venv's pythonw runs this file, which has
no window of its own, and it starts the app as run.ps1 does, with a console that is never on the screen.

  .venv-windows\\Scripts\\pythonw.exe tools\\start.pyw dev\\dash                  # the app's folder, then its options
  .venv-windows\\Scripts\\pythonw.exe tools\\start.pyw --wait apps\\xenia --play   # stay until the app ends, with its exit code

PowerShell with -WindowStyle Hidden showed its terminal for a moment at each start (owner, 31-12-2026). --wait is for
Steam, which takes a game for ended when what it started has ended."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)              # Windows only


def main(arguments: list[str]) -> int:
    wait = arguments[:1] == ["--wait"]
    folder, *options = arguments[wait:]
    app = Path(folder).resolve()
    package = next(app.glob("*/__main__.py")).parent.name
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(REPO / "core"), str(app)]))
    # python.exe with a console nobody sees, not pythonw: what the app starts then uses that console, and opens none
    python = Path(sys.executable).with_name("python.exe" if sys.platform == "win32" else "python")
    started = subprocess.Popen([str(python), "-m", package, *options], cwd=app, env=env, creationflags=NO_WINDOW)
    return started.wait() if wait else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
