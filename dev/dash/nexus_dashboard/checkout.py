# SPDX-License-Identifier: GPL-3.0-or-later
"""What the dashboard finds in the checkout: the suite (the repository itself: its name, as its portal calls itself),
and the development apps in dev/ with their names, icons and start scripts (run.sh, on Windows run.ps1). An app
starts in its own session, so it keeps running when the dashboard closes; its output goes to a log in the cache
folder, on Windows in the dashboard's folder in the suite's."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import app_data

from . import APP_ID, CHECKOUT

WINDOWS = sys.platform == "win32"
# %LOCALAPPDATA%\bc250-windows-suite\<app id> on Windows (workspace rule 52), the cache folder elsewhere
LOG_HOME = app_data(APP_ID) if WINDOWS else Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / APP_ID
LOG_DIR = LOG_HOME / "apps"
_CONSTANT = re.compile(r'^(APP_NAME|APP_ID)\s*=\s*"([^"]+)"', re.M)


def suite_name(root: Path = CHECKOUT) -> str:
    """The suite's name, as its portal calls itself (APP_NAME in portal/<package>/__init__.py); the folder's name
    without one."""
    for init in sorted((root / "portal").glob("*/__init__.py")):
        consts = dict(_CONSTANT.findall(init.read_text(encoding="utf-8")))
        if "APP_NAME" in consts:
            return consts["APP_NAME"]
    return root.name


@dataclass(frozen=True)
class DevApp:
    """One development app of dev/, started with its run script."""

    folder: Path                        # dev/<name>/
    app_id: str
    name: str
    icon: Path | None

    @property
    def key(self) -> str:
        return self.folder.name

    @property
    def script(self) -> Path:
        return self.folder / ("run.ps1" if WINDOWS else "run.sh")

    @property
    def runs_here(self) -> bool:
        return self.script.is_file()

    @property
    def log(self) -> Path:
        return LOG_DIR / f"{self.key}.log"


def dev_apps(root: Path = CHECKOUT, me: str = APP_ID) -> list[DevApp]:
    """Every development app in dev/ but this one, in the order of the dashboard: the release tool first, then the
    rest by name. An app is a folder with a package with APP_NAME."""
    found = []
    for folder in sorted(p for p in (root / "dev").iterdir() if p.is_dir()):
        for init in sorted(folder.glob("*/__init__.py")):
            consts = dict(_CONSTANT.findall(init.read_text(encoding="utf-8")))
            if "APP_NAME" not in consts or consts.get("APP_ID") == me:
                continue
            icon = folder / "images" / f"{consts.get('APP_ID', '')}.webp"
            found.append(DevApp(folder, consts.get("APP_ID", folder.name), consts["APP_NAME"],
                                icon if icon.is_file() else None))
            break
    return sorted(found, key=lambda app: (app.key != "nrt", app.name))


def start(app: DevApp, args: tuple[str, ...] = ()) -> subprocess.Popen:
    """Starts *app* with its run script in its own session; its output goes to its log."""
    app.log.parent.mkdir(parents=True, exist_ok=True)
    if WINDOWS:
        command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(app.script), *args]
    else:
        command = ["bash", str(app.script), *args]
    with open(app.log, "wb") as out:
        if WINDOWS:
            # No console window, in a group of its own. Not DETACHED_PROCESS: PowerShell without a console exits
            # at once with code 0 and never runs the script.
            return subprocess.Popen(command, cwd=app.folder, stdin=subprocess.DEVNULL, stdout=out,
                                    stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
        return subprocess.Popen(command, cwd=app.folder, stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.STDOUT, start_new_session=True)
