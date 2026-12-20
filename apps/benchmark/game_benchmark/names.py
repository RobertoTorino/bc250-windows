# SPDX-License-Identifier: GPL-3.0-or-later
"""One name for a game whose program has another name on each system (owner, 16-12-2026). Shadow of the Tomb Raider is
ShadowOfTheTombRaider on Linux and SOTTR.exe on Windows. GOG and Steam know the titles of the installed games and
their folders, so a program in such a folder gives the title. Another program matches a title that is spelled the same,
or whose initials it is. Nothing is joined when two games fit."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core import pc_games
from bc250_core.steam import windows_steam

DEPTH = 5                       # how deep a game's folder is searched for its programs (Binaries/Win64)
INITIALS = 3                    # shorter initials fit too many games
# What a program's name has after the game's: Unreal's Win64-Shipping, the graphics API, the architecture
_TAIL = re.compile(r"(?:[-_ .]*(?:win(?:64|32|gdk)|linux|shipping|dx1[12]|d3d1[12]|vulkan|x64|x86_64))+$", re.I)
_WORD = re.compile(r"\d+|[A-Z]+(?![a-z])|[A-Z]?[a-z]+")
_PAIR = re.compile(r'"((?:[^"\\]|\\.)+)"\s+"((?:[^"\\]|\\.)*)"')       # Steam's files: "name" "value"


@dataclass
class Titles:
    """The installed games: their titles, and the title of each program in their folders."""
    titles: list[str] = field(default_factory=list)
    programs: dict[str, str] = field(default_factory=dict)      # "" for a program of more than one game


def key(name: str) -> str:
    """*name* as it is compared: its letters and digits, without what a build adds at the end."""
    return re.sub(r"[\W_]+", "", _TAIL.sub("", name) or name).lower()


def initials(title: str) -> str:
    """SOTTR of Shadow of the Tomb Raider, RDR2 of Red Dead Redemption 2; "" when they are too short."""
    words = _WORD.findall(re.sub(r"['’]", "", title))
    found = "".join(word if word.isdigit() else word[0] for word in words).lower()
    return found if len(words) >= INITIALS else ""


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _pairs(path: Path) -> list[tuple[str, str]]:
    """The names and values of one of Steam's files, without its escapes, as BC-250 Board Test reads them."""
    return [(name, re.sub(r"\\(.)", r"\1", value)) for name, value in _PAIR.findall(_text(path))]


def _json(path: Path) -> object:
    try:
        return json.loads(_text(path))
    except ValueError:
        return None


def _steam(home: Path) -> Iterable[tuple[str, Path]]:
    seen = set()
    for steam in [found for found in [windows_steam()] if found]:
        named = [value for name, value in _pairs(steam / "steamapps/libraryfolders.vdf") if name == "path"]
        for library in [steam, *map(Path, named)]:
            apps = (library / "steamapps").resolve()
            if apps in seen:
                continue
            seen.add(apps)
            for manifest in sorted(apps.glob("appmanifest_*.acf")):
                values = dict(reversed(_pairs(manifest)))        # the first of a name counts
                if values.get("name") and values.get("installdir"):
                    yield values["name"], apps / "common" / values["installdir"]


def _programs(folder: Path) -> set[str]:
    """The keys of the programs in a game's folder: Windows' .exe files, and Linux programs, which have no suffix."""
    found = set()
    for place, folders, files in os.walk(folder):
        if len(Path(place).relative_to(folder).parts) >= DEPTH:
            folders.clear()
        for name in files:
            stem, dot, suffix = name.rpartition(".")
            if suffix.lower() == "exe" and dot:
                found.add(key(stem))
            elif (not dot or suffix == "x86_64") and os.access(Path(place) / name, os.X_OK):
                found.add(key(stem if dot else name))
    return found - {""}


def installed(home: Path) -> Titles:
    """The games GOG and Steam installed. Read off the GUI thread: it goes through their folders."""
    found = Titles()
    for title, folder in [*((game.title, game.root) for game in pc_games.gog()), *_steam(home)]:
        if title not in found.titles:
            found.titles.append(title)
        for program in _programs(folder):
            found.programs[program] = title if found.programs.get(program, title) == title else ""
    return found


def _one(titles: Iterable[str]) -> str:
    """The title when there is only one."""
    found = set(titles)
    return found.pop() if len(found) == 1 else ""


def _title(program: str, titles: list[str], programs: dict[str, str]) -> str:
    mine = key(program)
    return (programs.get(mine) or _one(title for title in titles if key(title) == mine)
            or _one(title for title in titles if initials(title) == mine))


def games(programs: Iterable[str], known: Titles) -> dict[str, str]:
    """The game of each program in the logs. One that no installed game explains is matched with the other programs, so
    the two names of a game that is not installed here come together as well."""
    names = list(dict.fromkeys(programs))
    found = {name: _title(name, known.titles, known.programs) for name in names}
    others: dict[str, str] = {}                         # one spelling for each game that is left
    for name in names:
        if not found[name]:
            others.setdefault(key(name), name)
    for name in names:
        if not found[name]:
            found[name] = (_one(other for other in others.values() if initials(other) == key(name))
                           or others[key(name)])
    return found
