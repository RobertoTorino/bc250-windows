# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings the window changes and the service follows. They are in the app's own .ini, in the user's folder. The
service only takes the values below from it, so nothing else in that file can change what it does."""

from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path

from .records import SOURCES

WEEKS = (1, 2, 3, 4)
FULL, RETENTION, NOTIFY = "full", "weeks", "notify"


@dataclass(frozen=True)
class Options:
    full: bool = True                   # every line, the counters each second and the connections; else from WARNING up
    sources: frozenset[str] = frozenset(SOURCES)
    weeks: int = 4
    notify: bool = True                 # a message for a CRITICAL line, after the game


def _on(values, key: str) -> bool:
    return str(values.get(key, "true")).lower() != "false"


def from_values(values) -> Options:
    """*values*: what get(key, default) gives, a section of the .ini or a dict."""
    try:
        weeks = int(values.get(RETENTION, 4))
    except (TypeError, ValueError):
        weeks = 4
    return Options(_on(values, FULL), frozenset(key for key in SOURCES if _on(values, key)),
                   weeks if weeks in WEEKS else 4, _on(values, NOTIFY))


def read(path: Path) -> Options:
    """The options in the .ini Qt writes; every one at its default when there is none."""
    parser = configparser.RawConfigParser(strict=False)
    try:
        parser.read_string(path.read_text(encoding="utf-8", errors="replace"))
        return from_values(parser["General"])
    except (OSError, configparser.Error, KeyError):
        return Options()
