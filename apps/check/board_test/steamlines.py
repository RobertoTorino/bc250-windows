# SPDX-License-Identifier: GPL-3.0-or-later
"""Steam's launch options that start the game monitor (gamemon) from a place that is no longer there, and the games
in Steam's libraries. Only reads Steam's files.

The Game details page hands out a launch line that names the app's program (a release) or a python with the app's
and core's folders (a checkout). When the program or a folder goes, Steam's start of the game fails at once and the
game never starts, with nothing pointing to the cause. Steam keeps the launch options per user in
userdata\\<user>\\config\\localconfig.vdf, under apps\\<appid>\\LaunchOptions, in its text key-value format. Steam's
folder is the one its registry key names (core's steam.find_steam(): HKCU\\Software\\Valve\\Steam, SteamPath, only
read), as test 38 finds it. A game's name and folder come from the appmanifest_<appid>.acf in one of Steam's
libraries (steamapps\\libraryfolders.vdf)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

PACKAGE = "board_test"
SWITCH = "--gamemon"
_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])')
_WORD = r'(?:"[^"]+"|[^\s"]+)'
# A launch line's gamemon part: the app's program and --gamemon (a release), or a python running the monitor from
# the folders in its -c code (a checkout)
_GAMEMON = re.compile(rf'(?P<exe>{_WORD})\s+{SWITCH}(?=\s|$)'
                      rf'|(?P<python>{_WORD})\s+-c\s+"(?P<code>[^"]*\bfrom\s+(?P<package>[A-Za-z_]\w*)\.gamemon\s+'
                      r'import\s+main\b[^"]*)"')
_FOLDERS = re.compile(r"r'([^']*)'")
_FIELD = r'^\s*"{0}"\s+"((?:[^"\\]|\\.)*)"'
_NAME, _INSTALLDIR, _PATH = (re.compile(_FIELD.format(name), re.MULTILINE) for name in ("name", "installdir", "path"))


@dataclass(frozen=True)
class StaleLine:
    appid: str
    name: str
    line: str           # the launch options as Steam has them
    reason: str         # what is missing, for the page
    fixed: str          # the same options with the current gamemon part


@dataclass(frozen=True)
class SteamGame:
    appid: str
    name: str
    folder: Path        # steamapps\common\<installdir>


def _unescape(text: str) -> str:
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m[1], m[1]), text)


def launch_options(text: str) -> dict[str, str]:
    """appid -> LaunchOptions of a localconfig.vdf, for each app that has them (an empty value is left out)."""
    found: dict[str, str] = {}
    path: list[str] = []
    key: str | None = None
    for match in _TOKEN.finditer(text):
        string, brace = match.groups()
        if brace == "{":
            path.append(key or "")
            key = None
        elif brace == "}":
            if path:
                path.pop()
            key = None
        elif key is None:
            key = _unescape(string)
        else:
            value = _unescape(string)
            if (key.lower() == "launchoptions" and value.strip() and len(path) >= 2
                    and path[-2].lower() == "apps" and path[-1].isdigit()):
                found[path[-1]] = value
            key = None
    return found


def _unquote(word: str) -> str:
    return word[1:-1] if len(word) > 1 and word[0] == word[-1] == '"' else word


def gamemon_problem(line: str) -> str | None:
    """Why the gamemon part of a launch line cannot start, or None when it can or the line has none."""
    match = _GAMEMON.search(line)
    if not match:
        return None
    if match["exe"]:
        program = _unquote(match["exe"])
        return None if Path(program).is_file() else f"its program is gone ({program})"
    python = _unquote(match["python"])
    if not Path(python).is_file():
        return f"its python is gone ({python})"
    if match["package"] != PACKAGE:
        return f"it names the package {match['package']}, now {PACKAGE}"
    folders = [Path(folder) for folder in _FOLDERS.findall(match["code"])]
    for folder in folders:
        if not folder.is_dir():
            return f"its folder is gone ({folder})"
    if folders and not any((folder / PACKAGE / "gamemon.py").is_file() for folder in folders):
        return f"its folders have no {PACKAGE}"
    return None


def fixed_line(line: str, prefix: str) -> str:
    """The launch options with their gamemon part replaced by *prefix* (the current one); the rest stays."""
    return _GAMEMON.sub(lambda _m: prefix, line, count=1)


def libraries(steam: Path) -> list[Path]:
    """The steamapps folder of each of Steam's libraries, Steam's own first."""
    folders = [steam / "steamapps"]
    try:
        text = (steam / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return folders
    for raw in _PATH.findall(text):
        folder = Path(_unescape(raw)) / "steamapps"
        if folder not in folders:
            folders.append(folder)
    return folders


def game_name(steam: Path, appid: str) -> str:
    for library in libraries(steam):
        try:
            text = (library / f"appmanifest_{appid}.acf").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if match := _NAME.search(text):
            return _unescape(match[1])
    return f"AppID {appid}"


def installed_games(steam: Path | None) -> list[SteamGame]:
    """Each game in Steam's libraries with its name and folder, from its appmanifest_<appid>.acf."""
    if steam is None:
        return []
    found: list[SteamGame] = []
    for library in libraries(steam):
        try:
            manifests = sorted(library.glob("appmanifest_*.acf"))
        except OSError:
            continue
        for manifest in manifests:
            appid = manifest.stem.removeprefix("appmanifest_")
            try:
                text = manifest.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            name, folder = _NAME.search(text), _INSTALLDIR.search(text)
            if appid.isdigit() and folder:
                found.append(SteamGame(appid, _unescape(name[1]) if name else f"AppID {appid}",
                                       library / "common" / _unescape(folder[1])))
    return found


def game_of(program: Path, games: list[SteamGame]) -> SteamGame | None:
    """The Steam game whose folder holds *program*."""
    target = Path(str(program).lower())
    for game in games:
        if Path(str(game.folder).lower()) in target.parents:
            return game
    return None


def stale_lines(steam: Path | None, prefix: str) -> list[StaleLine]:
    """Each Steam user's launch options whose gamemon cannot start, each with the current line in its place."""
    if steam is None:
        return []
    found: dict[str, StaleLine] = {}
    for config in sorted((steam / "userdata").glob("*/config/localconfig.vdf")):
        try:
            text = config.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for appid, line in launch_options(text).items():
            reason = gamemon_problem(line)
            if reason and appid not in found:
                found[appid] = StaleLine(appid, game_name(steam, appid), line, reason, fixed_line(line, prefix))
    return sorted(found.values(), key=lambda s: s.name.lower())


def from_checkout(root: Path) -> bool:
    """Whether the app runs from a git checkout rather than its installed folder: a launch line copied then names the
    checkout, and stops working when it moves or its python goes."""
    return any((folder / ".git").exists() for folder in (root, *root.parents))
