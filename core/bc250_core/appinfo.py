# SPDX-License-Identifier: GPL-3.0-or-later
"""AppInfo: the per-app constants that core code needs, passed in explicitly instead of imported from the app.

Each app builds one AppInfo from its own __init__ constants and hands it to run_app()/create_app(), which also
makes it the current one, so helpers such as window_title() can find the app name without an argument."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SUITE_REPO_URL = "https://github.com/RobertoTorino/bc250-windows"
SUITE_MANUAL_URL = "https://robertotorino.github.io/bc250-windows/"     # one chapter per app: apps/<key>/



_names: dict[str, str] = {}             # an app's ID: its name


@dataclass(frozen=True)
class AppInfo:
    app_id: str                         # "bc250-governor-manager": desktop file name, default settings names
    name: str                           # "BC-250 GPU Governor Manager"
    version: str
    logo: Path | None = None
    repo_url: str = SUITE_REPO_URL
    tag_prefix: str = ""                # "governor-v": this app's release tags in the suite repo
    settings_org: str = ""              # existing QSettings org/app, so no settings file moves (default: app_id)
    settings_app: str = ""
    settings_ini: bool = False          # an .ini in %APPDATA%: every app of the suite (the registry otherwise)
    private_messages: bool = False      # its messages can name an account, a host or a code: not in the log by themselves

    def __post_init__(self) -> None:
        _names[self.app_id] = self.name

    @property
    def display_name(self) -> str:
        return f"{self.name} {self.version}"

    @property
    def releases_url(self) -> str:
        return f"{self.repo_url}/releases"

    @property
    def user_agent(self) -> str:
        return f"{self.app_id}/{self.version}"

    @property
    def org(self) -> str:
        return self.settings_org or self.app_id

    @property
    def settings_name(self) -> str:
        return self.settings_app or self.app_id


def name_of(app_id: str) -> str:
    """An app's name, also before it has a window: win-pcsx2, Win PCSX2 Manager. An ID without an AppInfo gives its
    words."""
    return _names.get(app_id) or " ".join(part.capitalize() for part in app_id.split("-"))


_current: AppInfo | None = None


def set_current(info: AppInfo) -> None:
    global _current
    _current = info


def current() -> AppInfo | None:
    """The AppInfo of the running app (set by create_app), or None outside an app, e.g. in a bare test."""
    return _current
