# SPDX-License-Identifier: GPL-3.0-or-later
"""What can go from this Windows machine: the places that fill up with files nobody needs again, their size, and how
each is emptied. Every place is the user's own, so nothing needs an administrator. Every folder is found when the app
runs, from Windows' variables (%LOCALAPPDATA%, %TEMP%) and Steam's registry key, which is only read: the owner moves
between machines, so no folder of one machine is written here (owner, 07-12-2026). Our own tools' leftovers (old CI venvs,
pytest's runs and an assistant's scratch folders in %TEMP%) are not here: tools/clean_caches.py removes those before
every local CI run (owner, 22-11-2026: "handled by that app only", the rest in this app). The local CI's whole cache
is a place here (owner, 13-12-2026): emptying it takes the venvs still in use too, and the next run builds them again.

The app deletes nothing on its own: the window lists the places on core's keep page first (workspace rule 54), and
remove() empties only the places the user left marked Delete. A place's folder stays; what is in it goes.

Qt-free: reminder() is the hourly check's measure, for a background check without a window."""

from __future__ import annotations

import ctypes
import getpass
import json
import os
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core import keep
from bc250_core.platform import app_data, local_data, roaming_config

from . import APP_ID

SHOWN_FROM = 1 << 20                    # a place with less than this is left out of the list
ALWAYS_SHOWN = ("recycle",)             # but these show whenever they hold a file
NOTIFY_FROM = 1 << 30                   # a background check says so from this much garbage on
NOTIFY_AGAIN = 24 * 3600                # and again a day later, or sooner when it grew by NOTIFY_FROM
TEMP_AGE = 24 * 3600                    # what in %TEMP% changed within this time may be in use: it stays
CLEAN_CACHES = ("claude",)              # %TEMP%'s folders that tools/clean_caches.py looks after, with pytest-of-<user>

# SHEmptyRecycleBinW's flags (shellapi.h): no question, no progress window, no sound
SHERB_NOCONFIRMATION, SHERB_NOPROGRESSUI, SHERB_NOSOUND = 0x1, 0x2, 0x4


@dataclass
class Garbage:
    """One place that can be emptied: *entries* are the files and folders in *where* that go (its folder stays). The
    Recycle Bin has no entries: the Shell empties it on every drive."""
    key: str
    what: str
    where: Path | None
    why: str
    entries: tuple[Path, ...] = ()
    size: int = 0
    files: int = 0
    errors: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------------------------- measuring
def real(path: Path) -> bool:
    """A file or folder of its own: never a link or a junction, which would lead out of the place."""
    try:
        return not path.is_symlink() and not path.is_junction()
    except OSError:
        return False


def tree(path: Path) -> tuple[int, int, float]:
    """The bytes and files under *path* (or of the file), and the time its newest file was written; what cannot be read
    counts as nothing. Links and junctions are not followed."""
    try:
        info = path.lstat()
    except OSError:
        return 0, 0, 0.0
    if not path.is_dir():
        return info.st_size, 1, info.st_mtime
    size = files = 0
    newest = info.st_mtime
    for folder, dirs, names in os.walk(path, onerror=lambda _error: None):
        dirs[:] = [name for name in dirs if real(Path(folder, name))]
        for name in names:
            try:
                found = os.lstat(os.path.join(folder, name))
            except OSError:
                continue
            size += found.st_size
            files += 1
            newest = max(newest, found.st_mtime)
    return size, files, newest


def children(folder: Path, keep_out: Callable[[Path], bool] = lambda _path: False) -> list[Path]:
    """What is directly in *folder*, without links, junctions and what *keep_out* names; nothing when it is not
    there."""
    try:
        return sorted(path for path in folder.iterdir() if real(path) and not keep_out(path))
    except OSError:
        return []


class _RecycleBinInfo(ctypes.Structure):
    """SHQUERYRBINFO (shellapi.h)."""
    _fields_ = [("cbSize", ctypes.c_uint32), ("i64Size", ctypes.c_int64), ("i64NumItems", ctypes.c_int64)]


def recycle_bin() -> tuple[int, int]:
    """The bytes and items in the Recycle Bin of every drive (the Shell's SHQueryRecycleBinW); (0, 0) off Windows or
    when the Shell does not answer."""
    if sys.platform != "win32":
        return 0, 0
    info = _RecycleBinInfo()
    info.cbSize = ctypes.sizeof(info)
    if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) != 0:
        return 0, 0
    return int(info.i64Size), int(info.i64NumItems)


def empty_recycle_bin() -> int:
    """Empties the Recycle Bin of every drive (the Shell's SHEmptyRecycleBinW), without the Shell's own question: the
    keep page asked already. The HRESULT, 0 when it went."""
    if sys.platform != "win32":
        return 0
    flags = SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
    return ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags) & 0xFFFFFFFF


# --------------------------------------------------------------------------------------------- the places
STEAM_KEY, STEAM_VALUE = r"Software\Valve\Steam", "SteamPath"   # the user's own key, as core's steam.py reads it


def steam_folder() -> Path | None:
    """Steam's folder, as Steam's registry key names it (only read); None without Steam or off Windows. No folder is
    guessed: a Steam that never wrote its key here is not looked for."""
    if sys.platform != "win32":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STEAM_KEY) as key:
            folder = str(winreg.QueryValueEx(key, STEAM_VALUE)[0])
    except OSError:
        return None
    return Path(os.path.realpath(folder)) if folder else None


def pip_cache(local: Path) -> Path:
    """pip's cache: PIP_CACHE_DIR when it is set, else pip's own folder in *local* (%LOCALAPPDATA%)."""
    return Path(os.environ["PIP_CACHE_DIR"]) if os.environ.get("PIP_CACHE_DIR") else local / "pip" / "cache"


def uv_cache(local: Path) -> Path:
    """uv's cache: UV_CACHE_DIR when it is set, else uv's own folder in *local* (%LOCALAPPDATA%)."""
    return Path(os.environ["UV_CACHE_DIR"]) if os.environ.get("UV_CACHE_DIR") else local / "uv" / "cache"


def places(local: Path | None = None, temp: Path | None = None, steam: Path | None = None,
           user: str | None = None, now: float | None = None, roaming: Path | None = None) -> list[Garbage]:
    """Every place the app looks at that is on this machine, with what in it would go, not measured yet. *local* is
    %LOCALAPPDATA%, *temp* the user's %TEMP%, *steam* Steam's folder (None: none here) and *roaming* %APPDATA%.
    Claude Code's conversations are no place here: without them an old conversation cannot be continued (owner,
    19-12-2026)."""
    local = local or local_data()
    roaming = roaming or roaming_config()
    temp = temp or Path(tempfile.gettempdir())
    user = user or getpass.getuser()
    now = time.time() if now is None else now
    found = []

    dumps = local / "CrashDumps"
    found.append(Garbage("dumps", "Crash dumps", dumps,
                         "Windows keeps a dump of a program of yours that crashed, for its developer to read. You do "
                         "not need them to use the machine. A program that crashes again and again can leave "
                         "gigabytes.",
                         tuple(path for path in children(dumps) if path.is_file() and path.suffix.lower() == ".dmp")))

    wer = local / "Microsoft" / "Windows" / "WER"
    reports = tuple(path for name in ("ReportArchive", "ReportQueue") for path in children(wer / name))
    if wer.is_dir():
        found.append(Garbage("reports", "Windows' error reports", wer,
                             "Windows Error Reporting keeps a report of each crash of your programs, sent or waiting "
                             "to be sent. Windows does not need them again.", reports))

    if steam is not None and (steam / "dumps").is_dir():
        found.append(Garbage("steam-dumps", "Steam's crash dumps", steam / "dumps",
                             "Steam writes a dump when it or a game crashes, for Valve to read. Steam does not need "
                             "them again.", tuple(children(steam / "dumps"))))

    def ours_or_new(path: Path) -> bool:
        """tools/clean_caches.py's folders, and what changed within TEMP_AGE: a program may still use it."""
        if path.name in (*CLEAN_CACHES, f"pytest-of-{user}"):
            return True
        return now - tree(path)[2] < TEMP_AGE
    found.append(Garbage("temp", "Temporary files", temp,
                         "Files programs left in your temporary folder. Only what did not change for a day is listed. "
                         "A program that still uses a file keeps it.", tuple(children(temp, ours_or_new))))

    pip = pip_cache(local)
    found.append(Garbage("pip", "pip's download cache", pip,
                         "Python packages pip downloaded once. pip downloads them again the next time you install "
                         "them.", tuple(children(pip))))

    uv = uv_cache(local)
    found.append(Garbage("uv", "uv's download cache", uv,
                         "Python packages uv downloaded and built once. uv gets them again when it needs them.",
                         tuple(children(uv))))

    vsix = roaming / "Code" / "CachedExtensionVSIXs"
    found.append(Garbage("vscode-extensions", "VS Code's extension downloads", vsix,
                         "The installers of the extensions VS Code installed. The extensions stay, and VS Code "
                         "downloads an installer again when it needs it.", tuple(children(vsix))))

    for ci in children(local, lambda path: not (path.is_dir() and path.name.endswith("-ci-local"))):
        found.append(Garbage(f"ci-{ci.name}", f"The local CI's cache ({ci.name})", ci,
                             "The venvs and the downloads the local CI keeps between runs. The next run builds them "
                             "again, which takes a while. Keep it while a run is going.", tuple(children(ci))))

    found.append(Garbage("recycle", "Recycle Bin", None,
                         "Files you deleted in Explorer, on every drive. Emptying the Recycle Bin removes them for "
                         "good."))
    return found


def measure(place: Garbage) -> None:
    if place.key == "recycle":
        place.size, place.files = recycle_bin()
        return
    place.size = place.files = 0
    for entry in place.entries:
        size, files, _newest = tree(entry)
        place.size += size
        place.files += files


def find(local: Path | None = None, temp: Path | None = None, steam: Path | None = None,
         user: str | None = None, now: float | None = None,
         steam_finder: Callable[[], Path | None] = steam_folder,
         roaming: Path | None = None) -> list[Garbage]:
    """The places that hold garbage now, measured, the largest first."""
    found = []
    steam = steam if steam is not None else steam_finder()
    for place in places(local, temp, steam, user, now, roaming):
        measure(place)
        if place.size >= SHOWN_FROM or (place.key in ALWAYS_SHOWN and place.files):
            found.append(place)
    return sorted(found, key=lambda place: place.size, reverse=True)


def size_text(size: int) -> str:
    return keep.human(size)


# --------------------------------------------------------------------------------------------- deleting
def items(found: list[Garbage]) -> list[keep.Item]:
    """The keep page's rows, one per place, each marked Delete at first. The Recycle Bin has no paths, so the page
    shows no size beside it: its label carries the size."""
    rows = []
    for place in found:
        label = place.what if place.entries else f"{place.what} ({size_text(place.size)})"
        rows.append(keep.Item(place.key, label, place.entries, size=place.size))
    return rows


def remove(chosen: list[Garbage], delete: Callable[[list[Path]], list[str]] = keep.delete,
           empty: Callable[[], int] | None = None, query: Callable[[], tuple[int, int]] | None = None) -> list[str]:
    """Empties the *chosen* places: their entries through core's keep.delete, the Recycle Bin through the Shell
    (*empty* and *query*: empty_recycle_bin and recycle_bin, or a test's own). Returns what went wrong, one line per
    place; empty when all went."""
    empty, query = empty or empty_recycle_bin, query or recycle_bin
    problems = []
    for place in chosen:
        if place.key == "recycle":
            result = empty()
            if result and query()[1]:               # the Shell answers an error for a bin that is empty already
                problems.append(f"{place.what}: the Shell answered {result:#010x}.")
            continue
        failed = delete(list(place.entries))
        if failed:
            more = f" and {len(failed) - 1} more" if len(failed) > 1 else ""
            problems.append(f"{place.what}: {failed[0]}{more} not deleted. A program may still use it.")
    return problems


# --------------------------------------------------------------------------------------------- a background check
def reminder_text(found: list[Garbage]) -> str:
    """One line for a notification: the total and the largest three places; "" when nothing was found."""
    if not found:
        return ""
    total = sum(place.size for place in found)
    parts = ", ".join(f"{place.what} {size_text(place.size)}" for place in found[:3])
    return f"{size_text(total)} of garbage can be removed: {parts}."


def reminder(found: list[Garbage] | None = None) -> tuple[int, str]:
    """The background check's measure, without a window: the bytes of garbage on this machine and the notification's
    text. A notification is worth it from NOTIFY_FROM bytes on."""
    found = find() if found is None else found
    return sum(place.size for place in found), reminder_text(found)


def should_notify(total: int, now: float, state: dict) -> bool:
    """Whether the hourly check tells the user about *total* bytes of garbage: from NOTIFY_FROM on, once a day, or
    sooner when it grew by NOTIFY_FROM since the last time."""
    if total < NOTIFY_FROM:
        return False
    last_time, last_size = float(state.get("time", 0)), int(state.get("size", 0))
    return now - last_time >= NOTIFY_AGAIN or total >= last_size + NOTIFY_FROM


def state_file() -> Path:
    """When the hourly check last told the user, and how much there was."""
    return app_data(APP_ID) / "notified.json"


def read_state(path: Path | None = None) -> dict:
    try:
        state = json.loads((path or state_file()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def write_state(total: int, now: float, path: Path | None = None) -> None:
    path = path or state_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"time": now, "size": total}), encoding="utf-8")
    except OSError:
        pass                                    # not written: the next hour tells it again
