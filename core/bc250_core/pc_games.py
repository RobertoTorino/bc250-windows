# SPDX-License-Identifier: GPL-3.0-or-later
"""The games the suite starts directly. gog(): the GOG games installed on this PC, read from Windows' registry and from GOG's own file beside each game, so a game
starts without GOG Galaxy, Steam or Heroic open (owner, 19-12-2026: the lowest load on the system). Nothing is changed.
Epic games are left out: they ask the Epic Games Launcher to sign them in. running() knows a game's processes by the
folder it is installed in, whoever started it."""

from __future__ import annotations

import json
import os
import re
import shlex
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from . import processes

GOG = r"SOFTWARE\GOG.com\Games"         # in the registry's 32-bit half, where GOG's installers write


@dataclass
class Game:
    key: str
    title: str
    source: str                         # "GOG", "Added", or the console an emulator plays, such as "PS4"
    program: Path | None
    arguments: list[str] = field(default_factory=list)
    folder: Path | None = None          # where it starts; its program's folder when not given
    root: Path | None = None            # the folder it is installed in; None: only its program is known
    build: str = ""
    icon: Path | None = None
    file: Path | None = None            # what an emulator plays, or the name it knows the game by: of the programs under
    #                                     root, only those started with it
    needs: str = ""                     # what to do before it can start

    @property
    def problem(self) -> str:
        """Why it cannot start, as the list says it; "" when it can."""
        return self.needs or ("" if self.program and self.program.is_file() else "Its program is not there")

    @property
    def command(self) -> list[str]:
        return [str(self.program), *self.arguments]

    @property
    def starts_in(self) -> Path:
        return self.folder or self.program.parent


def words(text: object) -> list[str]:
    """A line of arguments as a list. Quotes keep words together; a backslash is a path's, not an escape."""
    if not isinstance(text, str):
        return []
    lexer = shlex.shlex(text, posix=True)
    lexer.whitespace_split, lexer.escape, lexer.commenters = True, "", ""
    try:
        return list(lexer)
    except ValueError:                  # a quote without its end
        return text.split()


def _info(folder: Path, number: str) -> dict:
    try:
        data = json.loads((folder / f"goggame-{number}.info").read_text(encoding="utf-8-sig", errors="replace"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _task(info: dict) -> dict:
    """GOG's own line for the game's program: the game itself before a launcher, then the main one."""
    listed = info.get("playTasks")
    tasks = [task for task in (listed if isinstance(listed, list) else []) if isinstance(task, dict)
             and task.get("type") == "FileTask" and str(task.get("path", "")).lower().endswith(".exe")]
    tasks.sort(key=lambda task: (task.get("category") != "game", not task.get("isPrimary")))
    return tasks[0] if tasks else {}


def registered() -> list[dict[str, str]]:
    """What GOG's installers wrote in the registry about each game and each addition, read only."""
    try:
        import winreg
    except ImportError:
        return []
    found, number = [], 0
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, GOG, 0, winreg.KEY_READ | winreg.KEY_WOW64_32KEY) as games:
            while True:
                try:
                    name = winreg.EnumKey(games, number)
                except OSError:
                    return found
                number += 1
                with winreg.OpenKey(games, name) as key:
                    values = {}
                    for index in range(winreg.QueryInfoKey(key)[1]):
                        value, data, _kind = winreg.EnumValue(key, index)
                        values[value.lower()] = str(data)
                    found.append({"gameid": name, **values})
    except OSError:
        return found


def _inside(folder: Path, name: object) -> Path:
    """A path of GOG's file under the game's folder."""
    return folder.joinpath(*str(name).replace("\\", "/").split("/"))


def gog(entries: Iterable[dict[str, str]] | None = None) -> list[Game]:
    """The installed GOG games. An addition to a game, such as a story, has no program and is left out."""
    games = []
    for entry in registered() if entries is None else entries:
        number, where = entry.get("gameid", ""), entry.get("path", "")
        if not number or not where or entry.get("dependson", "").strip() or not Path(where).is_dir():
            continue
        folder = Path(where)
        info = _info(folder, number)
        task, program = _task(info), entry.get("exe", "")
        if not task and not program:
            continue
        icon = folder / f"goggame-{number}.ico"
        games.append(Game(
            key=f"gog:{number}", title=str(info.get("name") or entry.get("gamename") or folder.name), source="GOG",
            program=_inside(folder, task["path"]) if task else Path(program),
            arguments=words(task.get("arguments") if task else entry.get("launchparam")),
            folder=_inside(folder, task["workingDir"]) if task.get("workingDir") else None, root=folder,
            build=str(info.get("buildId") or ""), icon=icon if icon.is_file() else None))
    return games


def _same(path: str | Path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def _plays(line: str, file: Path) -> bool:
    """Whether *file* is one of the arguments in a command line, whole: the folder "Game 2" is not the game "Game"."""
    return _same(file) in {os.path.normcase(quoted or bare) for quoted, bare in re.findall(r'"([^"]*)"|(\S+)', line)}


def running(games: Iterable[Game], take: Callable[[], list[processes.Detail]] = processes.details,
            program: Callable[[int], str] = processes.program,
            line: Callable[[int], str] = processes.command_line) -> dict[str, list[processes.Detail]]:
    """The processes of each game that runs, by the game's key: those in its folder, or for an added program its own
    and what that started. An emulator plays more than one game, so there the command line says which."""
    games, listed = list(games), take()
    paths = {detail.pid: _same(found) for detail in listed if detail.pid != os.getpid() and (found := program(detail.pid))}
    known, runs = {detail.pid: detail for detail in listed}, {}
    for game in games:
        if game.root:
            inside = _same(game.root).rstrip("\\/") + os.sep
            pids = [pid for pid, path in paths.items() if path.startswith(inside)
                    and (not game.file or _plays(line(pid), game.file))]
        else:
            pids = [pid for pid, path in paths.items() if game.program and path == _same(game.program)]
            pids = processes.tree(pids, lambda: [(one.pid, one.parent, one.name) for one in listed]) if pids else []
        if pids:
            runs[game.key] = [known[pid] for pid in pids if pid in known]
    return runs


def paused(found: Iterable[processes.Detail]) -> bool:
    """Whether a game is held: at least one process of it is, and Windows' own helpers of it may go on."""
    return any(detail.held for detail in found)


def pause(found: Iterable[processes.Detail], on: bool) -> None:
    """Holds the processes of a game where they are, or lets them go on. One that is in that state already is left."""
    processes.hold([detail.pid for detail in found if detail.held != on], on)
