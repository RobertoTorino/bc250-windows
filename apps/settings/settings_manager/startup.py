# SPDX-License-Identifier: GPL-3.0-or-later
"""What starts with Windows, found on this PC: the programs of the Run keys and the Startup folders, the apps of the
Microsoft Store, and the updaters of the browsers and Ubisoft Connect. Each becomes a Setting of the page Startup.

A program goes off as Task Manager does it, with Windows' own value beside its entry: the entry itself stays. An updater
is its services, its tasks and its entry together. Windows Security and the suite's own apps are never listed."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from bc250_core import applog

from .catalog import DISABLED, SERVICES, STARTUP, Setting

EXPLORER = r"Software\Microsoft\Windows\CurrentVersion\Explorer"
APPROVED = rf"{EXPLORER}\StartupApproved"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN32 = r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"
STORE_APPS = (r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\SystemAppData")
OURS = "bc250-windows"                  # in the command of each of our own: the suite, its driver and a checkout
NEVER = {"securityhealth", "windowsdefender"}
NAMES = {"goggalaxy": "GOG Galaxy", "ds4windows": "DS4Windows", "gamingapp": "XBOX app", "msteams": "Teams",
         "steam": "Steam"}
LOSS = "it does not start with Windows"
UPDATES = "no updates and security fixes by itself"


@dataclass(frozen=True)
class Updater:
    key: str
    name: str
    loss: str
    services: str = ""                  # an expression for the services' whole names, in lower case
    tasks: tuple[str, ...] = ()         # how the tasks' paths start
    entry: str = ""                     # its entry in the user's Run key
    hidden: bool = False                # only an administrator sees its tasks


UPDATERS = (
    Updater("update-chrome", "Chrome updates", UPDATES, r"googleupdater(internal)?service.*|gupdatem?",
            ("\\GoogleSystem\\GoogleUpdater\\", "\\GoogleUser\\", "\\GoogleUpdater", "\\GoogleUpdateTask"), hidden=True),
    Updater("update-brave", "Brave updates", UPDATES, r"bravem?|braveupdater(internal)?service.*",
            ("\\BraveSoftwareUpdateTask", "\\BraveSoftware"), entry="BraveSoftware Update"),
    Updater("update-edge", "Edge updates", UPDATES, r"edgeupdatem?", ("\\MicrosoftEdgeUpdate",), hidden=True),
    Updater("update-ubisoft", "Ubisoft Connect updates", "it updates only when you open it",
            tasks=("\\Ubisoft\\Ubisoft Connect Background Update",)),
)


@dataclass(frozen=True)
class Part:
    """A service or a task of an updater. *start*: how the service starts now; a task has 1 on and 0 off."""
    kind: str
    name: str
    start: int

    @property
    def on(self) -> bool:
        return self.start != (DISABLED if self.kind == "service" else 0)


def _key(kind: str, *words: str) -> str:
    """A key of plain letters, so that a program's name never goes in a command."""
    return f"{kind}-{hashlib.sha256('|'.join(words).lower().encode()).hexdigest()[:12]}"


def shown_name(entry: str) -> str:
    """The name of an entry for the user: without its file ending and the number that some programs add."""
    name = re.sub(r"\.(lnk|url|exe|cmd|bat|vbs)$", "", entry, flags=re.I)
    if name.lower().startswith("microsoftedgeautolaunch"):
        return "Microsoft Edge"
    name = re.sub(r"_[0-9A-Fa-f]{8,}$", "", name).strip() or entry
    return NAMES.get(name.lower(), name)


def run_setting(entry: str, list_name: str, user: bool) -> Setting:
    """*list_name*: Windows' own list of what the user approved: Run, Run32 or StartupFolder."""
    return Setting(_key("run", list_name, str(user), entry), shown_name(entry), LOSS, rf"{APPROVED}\{list_name}", entry, 0, 1,
                   (None, 0, 1), user=user, no_restart=True, page=STARTUP, startup="run")


def app_setting(package: str, task: str) -> Setting:
    """Windows' states of an app's own start: 2 on, 1 turned off by the user."""
    name = package.partition("_")[0].rpartition(".")[2]
    return Setting(_key("app", package, task), shown_name(name), LOSS, rf"{STORE_APPS}\{package}\{task}", "State", 1, 2, (1, 2),
                   user=True, no_restart=True, page=STARTUP, startup="app")


def updater_setting(updater: Updater) -> Setting:
    return Setting(updater.key, updater.name, updater.loss, "", "", 0, 1, (0, 1), no_restart=True, page=STARTUP,
                   updater=updater.key)


def _values(place: int, path: str) -> list[tuple[str, object]]:
    import winreg
    try:
        with winreg.OpenKey(place, path) as key:
            return [winreg.EnumValue(key, number)[:2] for number in range(winreg.QueryInfoKey(key)[1])]
    except OSError:                     # silent: this PC has no such list
        return []


def _keys(place: int, path: str) -> list[str]:
    import winreg
    try:
        with winreg.OpenKey(place, path) as key:
            return [winreg.EnumKey(key, number) for number in range(winreg.QueryInfoKey(key)[0])]
    except OSError:                     # silent: this PC has no such list
        return []


def ours(command: bytes | str) -> bool:
    """Whether a command, or the bytes of a shortcut, start one of the suite's own programs."""
    if isinstance(command, str):
        return OURS in command.lower()
    lower = command.lower()
    return OURS.encode() in lower or OURS.encode("utf-16-le") in lower


def programs() -> list[Setting]:
    """The programs of the Run keys, the Startup folders and the Microsoft Store."""
    import winreg
    from bc250_core.hourly import startup_folder
    found, entries = [], {updater.entry.lower() for updater in UPDATERS} - {""}
    for place, path, list_name in ((winreg.HKEY_CURRENT_USER, RUN, "Run"), (winreg.HKEY_LOCAL_MACHINE, RUN, "Run"),
                                   (winreg.HKEY_LOCAL_MACHINE, RUN32, "Run32")):
        user = place == winreg.HKEY_CURRENT_USER
        for entry, command in _values(place, path):
            if entry and entry.lower() not in NEVER and not ours(str(command)) and not (user and entry.lower() in entries):
                found.append(run_setting(entry, list_name, user))
    everyone = Path(os.environ.get("ProgramData", r"C:\ProgramData"), r"Microsoft\Windows\Start Menu\Programs\Startup")
    for folder, user in ((startup_folder(), True), (everyone, False)):
        try:
            files = [file for file in sorted(folder.iterdir()) if file.is_file() and file.name.lower() != "desktop.ini"]
            found += [run_setting(file.name, "StartupFolder", user) for file in files if not ours(file.read_bytes())]
        except OSError as error:
            applog.unreadable(folder, error)
    for package in _keys(winreg.HKEY_CURRENT_USER, STORE_APPS):
        if package.startswith("Microsoft.SecHealthUI"):
            continue
        for task in _keys(winreg.HKEY_CURRENT_USER, rf"{STORE_APPS}\{package}"):
            state = dict(_values(winreg.HKEY_CURRENT_USER, rf"{STORE_APPS}\{package}\{task}")).get("State")
            if state in (1, 2):         # 0: the app never asked to start
                found.append(app_setting(package, task))
    return found


def schtasks(*words: str) -> bytes:
    """schtasks' answer. OSError when it fails."""
    system = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    done = subprocess.run([os.path.join(system, "schtasks.exe"), *words], capture_output=True, stdin=subprocess.DEVNULL,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    if done.returncode:
        raise OSError(done.returncode, "schtasks")
    return done.stdout


def parse_tasks(text: str) -> dict[str, bool]:
    """Each task's path and whether it is on, from `schtasks /query /xml ONE`. A user sees only some of the tasks."""
    pieces = re.split(r"<!-- (\\.*?) -->", text)
    found = {}
    for path, task in zip(pieces[1::2], pieces[2::2]):
        rules = re.search(r"<Settings>(.*?)</Settings>", task, re.S)
        found[path] = not (rules and re.search(r"<Enabled>\s*false\s*</Enabled>", rules[1], re.I))
    return found


def tasks() -> dict[str, bool]:
    return parse_tasks(schtasks("/query", "/xml", "ONE").decode("oem", "replace"))


def set_task(path: str, on: bool) -> None:
    schtasks("/change", "/tn", path, "/enable" if on else "/disable")


def service_starts() -> dict[str, int]:
    """How the services of the updaters start."""
    import winreg
    wanted = re.compile("|".join(f"({updater.services})" for updater in UPDATERS if updater.services))
    found = {}
    for name in _keys(winreg.HKEY_LOCAL_MACHINE, SERVICES):
        if wanted.fullmatch(name.lower()):
            start = dict(_values(winreg.HKEY_LOCAL_MACHINE, rf"{SERVICES}\{name}")).get("Start")
            if isinstance(start, int):
                found[name] = start
    return found


def parts(updater: Updater, listed: dict[str, bool], starts: dict[str, int]) -> tuple[Part, ...]:
    """The services and the tasks of *updater* on this PC."""
    services: Iterable[Part] = (Part("service", name, start) for name, start in starts.items()
                                if updater.services and re.fullmatch(updater.services, name.lower()))
    return (*services, *(Part("task", path, int(on)) for path, on in listed.items()
                         if any(path.lower().startswith(start.lower()) for start in updater.tasks)))
