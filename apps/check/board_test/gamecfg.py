# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings of each game the game monitor (gamemon) has seen, shared by the monitor and the Game details page.

One .ini file, games.ini in the app's folder (platform.app_data()), one section per game, beside the sessions in
game-logs. A Steam game's key is "steam-<appid>", any other game's a slug of its program's name, so the monitor and
the page always agree. Plain configparser, no Qt and never the registry: the monitor starts without a window."""

from __future__ import annotations

import configparser
import re
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import app_data

from . import APP_ID

CONFIG_PATH = app_data(APP_ID) / "games.ini"
LOG_DIR = app_data(APP_ID) / "game-logs"

DEFAULT_INTERVAL_S = 2.0
MIN_INTERVAL_S = 1.0
MAX_INTERVAL_S = 60.0


def slug(text: str) -> str:
    """A name safe for a file and a section: lower case, each run of other characters one dash."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "game"


def game_key(appid: str | None, name: str) -> str:
    return f"steam-{appid}" if appid else slug(name)


@dataclass
class GameConfig:
    key: str
    title: str = ""
    enabled: bool = True
    interval_s: float = DEFAULT_INTERVAL_S
    last_runtime_s: float = 0.0     # the newest session's length, written by the monitor
    total_runtime_s: float = 0.0    # every session together, also when recording is off


def _clamp(value: float) -> float:
    return max(MIN_INTERVAL_S, min(MAX_INTERVAL_S, value))


def _parser() -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(CONFIG_PATH, encoding="utf-8")
    except (OSError, configparser.Error):
        pass
    return parser


def load(key: str) -> GameConfig:
    parser = _parser()
    cfg = GameConfig(key)
    if parser.has_section(key):
        section = parser[key]
        cfg.title = section.get("title", "")
        try:
            cfg.enabled = section.getboolean("enabled", fallback=True)
        except ValueError:
            pass
        try:
            cfg.interval_s = _clamp(section.getfloat("interval_s", fallback=DEFAULT_INTERVAL_S))
        except ValueError:
            pass
        try:
            cfg.last_runtime_s = max(0.0, section.getfloat("last_runtime_s", fallback=0.0))
            cfg.total_runtime_s = max(0.0, section.getfloat("total_runtime_s", fallback=0.0))
        except ValueError:
            pass
    return cfg


def load_all() -> list[GameConfig]:
    return [load(section) for section in _parser().sections()]


def save(cfg: GameConfig) -> None:
    parser = _parser()
    if not parser.has_section(cfg.key):
        parser.add_section(cfg.key)
    section = parser[cfg.key]
    section["title"] = cfg.title
    section["enabled"] = "true" if cfg.enabled else "false"
    section["interval_s"] = f"{_clamp(cfg.interval_s):g}"
    section["last_runtime_s"] = f"{max(0.0, cfg.last_runtime_s):.0f}"
    section["total_runtime_s"] = f"{max(0.0, cfg.total_runtime_s):.0f}"
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATH.open("w", encoding="utf-8") as fh:
        parser.write(fh)


def remember(key: str, title: str) -> GameConfig:
    """The game's settings, with a section written for it, so the page lists the game."""
    cfg = load(key)
    if title and cfg.title != title:
        cfg.title = title
    save(cfg)
    return cfg


def add_runtime(key: str, title: str, seconds: float) -> None:
    """A finished session's length: the newest session and the total (the monitor, when the game ends)."""
    cfg = load(key)
    if title and not cfg.title:
        cfg.title = title
    cfg.last_runtime_s = max(0.0, seconds)
    cfg.total_runtime_s += max(0.0, seconds)
    save(cfg)


def session_files(key: str, folder: Path | None = None) -> list[Path]:
    """A game's recorded sessions, newest first."""
    try:
        return sorted((folder or LOG_DIR).glob(f"bc250-game-{key}-*.csv"), reverse=True)
    except OSError:
        return []
