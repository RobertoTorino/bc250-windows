# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's files on Windows: its graphics settings in the registry or in a settings file, its log, and the results
its own benchmark writes, in the user's Documents folder. A GOG game starts directly, without GOG Galaxy or Steam (owner,
19-12-2026: the lowest load beside it). A game only Steam has installed starts through Steam."""

from __future__ import annotations

import ctypes
import json
import os
import re
import tempfile
import winreg
from dataclasses import dataclass, field, replace
from pathlib import Path

from bc250_core import pc_games
from bc250_core.steam import windows_steam

from .measures import FRAMETIMES            # in the name of the results file's twin with every frame
from .names import _pairs
from .profiles import Profile

SUMMARY, FRAMES = "summary.json", "frames.csv"     # in a folder per run
_AVERAGE = re.compile(r"^\s*Average FPS:\s*([\d.]+)", re.M)
_FRAMES = re.compile(r"^\s*Num Frames:\s*(\d+)", re.M)
_DATED = re.compile(r"^(.*)_(\d{4}-\d{2}-\d{2}_[\d.]+)$")


class GameError(RuntimeError):
    """Why a game's files cannot be used, as the window says it."""


@dataclass
class Result:
    """One run, as the game's results file has it."""
    path: Path
    frametimes: Path | None
    average: float
    frames: int
    settings: dict[str, str] = field(repr=False)


def libraries(home: Path) -> list[Path]:
    """Every steamapps folder of Steam's libraries."""
    found: list[Path] = []
    for steam in [found for found in [windows_steam()] if found]:
        named = [value for name, value in _pairs(steam / "steamapps/libraryfolders.vdf") if name == "path"]
        for library in [steam, *map(Path, named)]:
            apps = (library / "steamapps").resolve()
            if apps.is_dir() and apps not in found:
                found.append(apps)
    return found


def gog_game(profile: Profile) -> pc_games.Game | None:
    """The game as GOG installed it, with what it starts with in a series; None when GOG has not installed it."""
    game = next((game for game in pc_games.gog() if game.key == f"gog:{profile.gog}"), None)
    if game is None:
        return None
    more = [argument for argument in profile.arguments if argument not in game.arguments]
    return replace(game, arguments=game.arguments + more)


def steam_library(home: Path, profile: Profile) -> Path | None:
    """Steam's library that has the game; None when Steam has not installed it."""
    return next((apps for apps in libraries(home) if (apps / f"appmanifest_{profile.steam_id}.acf").is_file()), None)


def place(home: Path, profile: Profile) -> Path | None:
    """Where the game is installed, for the drive it is on; None when it is not installed."""
    game = gog_game(profile)
    return game.root if game else steam_library(home, profile)


def source(home: Path, profile: Profile) -> str:
    return "GOG" if gog_game(profile) else "Steam" if steam_library(home, profile) else "Not installed"


def picture(profile: Profile) -> Path | None:
    """The game's picture: the icon GOG keeps beside it, or Steam's."""
    if game := gog_game(profile):
        return game.icon
    steam = windows_steam()
    cache = steam / f"appcache/librarycache/{profile.steam_id}" if steam else None
    return next(iter(sorted(cache.rglob("library_600x900.jpg"))), None) if cache else None


def documents_folder(home: Path) -> Path:
    """The user's Documents folder, where Windows keeps it, also when it was moved (SHGetKnownFolderPath)."""
    try:
        guid = (ctypes.c_byte * 16).from_buffer_copy(bytes.fromhex("D0 9A D3 FD 8F 23 AF 46 AD B4 6C 85 48 03 69 C7"))
        found = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(found)) == 0:  # type: ignore[attr-defined]
            path = Path(found.value or "")
            ctypes.windll.ole32.CoTaskMemFree(found)  # type: ignore[attr-defined]
            if path.is_dir():
                return path
    except (AttributeError, OSError, ValueError):
        pass
    return home / "Documents"


def documents(home: Path, profile: Profile) -> Path:
    return documents_folder(home) / profile.documents


def launch_address(profile: Profile) -> str:
    """What starts the game in Steam: its number."""
    return f"steam://rungameid/{profile.steam_id}"


def write_settings(path: Path, profile: Profile) -> int:
    """Writes the profile's values into the game's settings file at *path* and returns how many changed. A value of
    a list gets its place in the list too, where the file names the list. GameError when the file or a value is not
    there: the game writes them at its first start."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        options = {f"{group['group_name']}/{option['name']}": option
                   for group in data["data"] for option in group["options"]}
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise GameError("Start the game once first: its settings are not there yet") from error
    if missing := [name for name in profile.values if name not in options]:
        raise GameError(f"The game's settings lack {', '.join(missing)}")
    changed = 0
    for name, value in profile.values.items():
        option = options[name]
        if option.get("value") != value:
            option["value"] = value
            if isinstance(option.get("values"), list) and value in option["values"]:
                option["index"] = option["values"].index(value)
            changed += 1
    if changed:
        handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
        try:
            with os.fdopen(handle, "w", encoding="utf-8", newline="") as fh:
                json.dump(data, fh, indent=4)
            os.replace(temporary, path)
        except OSError as error:
            Path(temporary).unlink(missing_ok=True)
            raise GameError("The game's settings cannot be written") from error
    return changed


def write_values(profile: Profile, registry=winreg) -> int:
    """Writes the profile's values as DWORDs into the game's key under HKEY_CURRENT_USER and returns how many changed.
    A value the key lacks is added. GameError when the key is not there: the game writes it at its first start.
    *registry* is winreg; tests bring their own."""
    try:
        key = registry.OpenKey(registry.HKEY_CURRENT_USER, profile.registry, 0,
                               registry.KEY_READ | registry.KEY_SET_VALUE)
    except OSError as error:
        raise GameError("Start the game once first: its settings are not there yet") from error
    changed = 0
    try:
        for name, value in profile.values.items():
            try:
                now = registry.QueryValueEx(key, name)
            except OSError:
                now = None
            if now != (value, registry.REG_DWORD):
                registry.SetValueEx(key, name, 0, registry.REG_DWORD, value)
                changed += 1
    except OSError as error:
        raise GameError("The game's settings cannot be written") from error
    finally:
        registry.CloseKey(key)
    return changed


_ended: set[str] = set()                            # the folders of runs that ended


def run_folders(folder: Path) -> tuple[int, int]:
    """How many runs a game with a folder per run began, and how many ended: the folder comes when a run starts, its
    summary.json when it ends. It is asked every second beside the game, so a run that ended is not looked at again."""
    try:
        with os.scandir(folder) as entries:
            found = [entry.path for entry in entries if entry.is_dir()]
    except OSError:
        return 0, 0
    _ended.update(path for path in found if path not in _ended and os.path.isfile(os.path.join(path, SUMMARY)))
    return len(found), sum(path in _ended for path in found)


def results(folder: Path, since: float, per_run: bool = False) -> list[Path]:
    """The results files written at *since* or later, the oldest first; their twins with every frame left out. With
    *per_run*, the summary.json in a folder per run."""
    if per_run:
        try:
            found = [path for path in folder.glob(f"*/{SUMMARY}") if path.stat().st_mtime >= since]
        except OSError:
            return []
        return sorted(found, key=lambda path: path.stat().st_mtime)
    try:
        found = [path for path in folder.glob("*.txt") if FRAMETIMES not in path.name
                 and path.stat().st_mtime >= since]
    except OSError:
        return []
    return sorted(found, key=lambda path: path.stat().st_mtime)


def _text(value: object) -> str:
    """A value of a summary.json as a results file would write it: false, 1920, Custom."""
    return str(value).lower() if isinstance(value, bool) else str(value)


def read_result(path: Path) -> Result:
    """The results file at *path*. GameError says why it cannot be used."""
    if path.name == SUMMARY:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))["Data"]
            average, frames = float(data["averageFps"]), int(data["frameNumber"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise GameError("No results in the file") from error
        twin = path.with_name(FRAMES)
        return Result(path, twin if twin.is_file() else None, average, frames,
                      {name: _text(value) for name, value in data.items()})
    try:
        text = path.read_bytes().decode("utf-8", errors="replace").replace("\x00", "")
    except OSError as error:
        raise GameError("The results cannot be read") from error
    average, frames = _AVERAGE.search(text), _FRAMES.search(text)
    if not average or not frames:
        raise GameError("No results in the file")
    settings = {}
    for line in text.split("Settings:", 1)[-1].splitlines():
        name, equal, value = line.strip().partition("=")
        if equal:
            settings[name] = value
    twin = _twin(path)
    return Result(path, twin if twin.is_file() else None, float(average.group(1)), int(frames.group(1)), settings)


def _twin(path: Path) -> Path:
    """SOTTR_<host>_<date>_<time>.txt has SOTTR_<host>_frametimes_<date>_<time>.txt beside it."""
    found = _DATED.match(path.stem)
    return path.with_name(f"{found[1]}{FRAMETIMES}{found[2]}{path.suffix}" if found else f"{path.stem}{FRAMETIMES}")


def differences(result: Result, profile: Profile) -> list[str]:
    """The checked settings the run had otherwise than agreed."""
    return [name for name, value in profile.checked.items() if result.settings.get(name) != value]
