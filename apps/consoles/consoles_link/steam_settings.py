# SPDX-License-Identifier: AGPL-3.0-or-later
"""Steam's "Guide Button Focus Steam" (Settings > Controller > Show Advanced Settings), from the app: with it on,
Steam comes to the front when the PS button is pressed, while the press also goes to the console.

Steam keeps it per Steam user as "Controller_CheckGuideButton" ("1" on, "0" off; on when it is missing) in
userdata/<user>/config/localconfig.vdf. Steam holds its settings in memory and writes that file when it exits, so a
change while it runs would be lost: set_guide_focus() closes Steam first (steam -shutdown), changes every user's
file, and starts Steam again (core's with_steam_closed)."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Callable

# Steam itself (finding it, closing it for a change) is core's; named here as before.
from bc250_core.steam import (SHUTDOWN_TIMEOUT, Run, SteamError, _run, find_steam,  # noqa: F401
                              steam_running, with_steam_closed)

KEY = "Controller_CheckGuideButton"
_LINE = re.compile(rf'^(\t*)"{KEY}"([ \t]+)"(\d)"[ \t]*(\r?)$', re.MULTILINE)


def user_configs(steam: Path) -> list[Path]:
    """Every Steam user's localconfig.vdf."""
    return sorted(p for p in (steam / "userdata").glob("*/config/localconfig.vdf") if p.is_file())


def _read(config: Path) -> str:
    """The file's text with its line ends as they are: Steam writes LF on Windows too, and gets them back."""
    with config.open(encoding="utf-8", errors="replace", newline="") as file:
        return file.read()


def guide_focus(configs: list[Path]) -> bool | None:
    """Whether the PS button brings Steam to the front: True when it does for any Steam user (it is on when the key
    is missing), None without users."""
    if not configs:
        return None
    for config in configs:
        match = _LINE.search(_read(config))
        if match is None or match.group(3) != "0":
            return True
    return False


def write_guide_focus(config: Path, on: bool) -> None:
    """Sets the key in one localconfig.vdf: the line replaced, or added at the end of the top block."""
    text = _read(config)
    value = "1" if on else "0"
    if _LINE.search(text):
        text = _LINE.sub(lambda m: f'{m.group(1)}"{KEY}"{m.group(2)}"{value}"{m.group(4)}', text, count=1)
    else:
        end = text.rstrip().rfind("}")
        if end < 0:
            raise SteamError(f"{config} is not a Steam configuration file.")
        line_end = "\r\n" if "\r\n" in text else "\n"
        text = text[:end] + f'\t"{KEY}"\t\t"{value}"{line_end}' + text[end:]
    temporary = config.with_name(config.name + ".bc250-tmp")
    with temporary.open("w", encoding="utf-8", newline="") as file:
        file.write(text)
    temporary.replace(config)


def set_guide_focus(on: bool, steam: Path, run: Run = _run, running: Callable[[], bool] = steam_running,
                    timeout: float = SHUTDOWN_TIMEOUT, sleep: Callable[[float], None] = time.sleep) -> bool:
    """Changes the setting for every Steam user; Steam is closed first and started again when it was running.
    Returns whether Steam was restarted."""
    configs = user_configs(steam)
    if not configs:
        raise SteamError("Steam has no users on this system yet.")

    def change() -> None:
        for config in configs:
            write_guide_focus(config, on)
    return with_steam_closed(change, run, running, timeout, sleep)
