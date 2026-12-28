# SPDX-License-Identifier: GPL-3.0-or-later
"""Reads and writes the settings, and remembers how each was before the app changed it.

The app writes the user's own values itself, and removes a package or puts it back. A second copy of it writes the others
as administrator (elevated_main), and makes the task for a program that Windows starts all the same. That copy takes only
a setting of the catalog with a value the catalog allows."""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from bc250_core import applog, processes, programs
from bc250_core.platform import outside_bundle, powershell_argv, powershell_env

from .catalog import BY_KEY, SETTINGS, Setting

MISSING = "-"                           # in an argument: the value is not there
SAME_START = 120                        # s: Windows sets its clock, so the start's time moves a little
TASK = "BC250 settings"                 # our tasks: this name and the setting's key
DELAY = "0000:30"                       # after the sign-in, so that the program has started
WAIT = 180                              # s for Windows to remove a package or put it back
APPX = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Appx\AppxAllUserStore\Applications"     # what Windows keeps itself
OWN_APPX = (r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages")
TASKS = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Schedule\TaskCache\Tree"
ON, OFF, ON_LATER, OFF_LATER, STAYS, ABSENT = "on", "off", "on later", "off later", "stays", "absent"


def _has_package(place: int, path: str, family: str) -> bool:
    """Whether a key under *path* is a version of the package: name_version_..._publisher."""
    import winreg
    name, _, publisher = family.partition("_")
    try:
        with winreg.OpenKey(place, path) as key:
            names = [winreg.EnumKey(key, number) for number in range(winreg.QueryInfoKey(key)[0])]
    except OSError:
        return False
    return any(one.startswith(f"{name}_") and one.endswith(f"_{publisher}") for one in names)


def change_package(family: str, there: bool) -> None:
    """Puts the package back from the copy that Windows keeps, or removes it for this user."""
    script = (f"Add-AppxPackage -RegisterByFamilyName -MainPackage '{family}' -ErrorAction Stop" if there else
              f"Get-AppxPackage -Name '{family.partition('_')[0]}' | Remove-AppxPackage -ErrorAction Stop")
    try:
        with outside_bundle():
            subprocess.run(powershell_argv(script), env=powershell_env(), timeout=WAIT, check=True, capture_output=True,
                           stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.SubprocessError as error:
        raise OSError(str(error)) from error


def powercfg(*words: str) -> str:
    """powercfg's answer. OSError when it fails."""
    system = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    done = subprocess.run([os.path.join(system, "powercfg.exe"), *words], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    if done.returncode:
        raise OSError(done.returncode, "powercfg")
    return done.stdout


def power_value(answer: str) -> int | None:
    """The plugged-in value in powercfg's answer to /qh: "Current AC Power Setting Index: 0x00000001"."""
    found = re.search(r"Current AC Power Setting Index:\s*0x([0-9a-fA-F]+)", answer)
    return int(found.group(1), 16) if found else None


def task_command(setting: Setting, on: bool) -> list[str]:
    """The task that ends the setting's program once after every sign-in, as Windows' own account: no window shows."""
    system = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    start = [os.path.join(system, "schtasks.exe")]
    name = f"{TASK} {setting.key}"
    if not on:
        return [*start, "/delete", "/tn", name, "/f"]
    return [*start, "/create", "/tn", name, "/sc", "onlogon", "/delay", DELAY, "/ru", "SYSTEM", "/f", "/tr",
            f"{os.path.join(system, 'taskkill.exe')} /f /im {setting.ends}"]


class Registry:
    """The two parts of the registry. *root* puts both under a key of the user's own, for the tests."""

    def __init__(self, root: str = "") -> None:
        self.root = root

    def _place(self, setting: Setting) -> tuple[int, str]:
        import winreg
        if self.root:
            return winreg.HKEY_CURRENT_USER, rf"{self.root}\{setting.path or 'power'}"
        return (winreg.HKEY_CURRENT_USER if setting.user else winreg.HKEY_LOCAL_MACHINE), setting.path

    def _power(self, setting: Setting) -> bool:
        """A value of the power plan, through powercfg. In the tests it is a value under *root*."""
        return bool(setting.power[0]) and not self.root

    def there(self, setting: Setting) -> bool:
        """A service or a package can be missing. The key of another value is made when it is needed."""
        import winreg
        if self._power(setting):
            return self.read(setting) is not None
        if setting.package:
            return bool(self.read(setting)) or _has_package(winreg.HKEY_LOCAL_MACHINE, APPX, setting.package)
        if not setting.service:
            return True
        try:
            winreg.CloseKey(winreg.OpenKey(*self._place(setting)))
            return True
        except OSError:
            return False

    def read(self, setting: Setting) -> int | None:
        import winreg
        if setting.package:
            return int(_has_package(winreg.HKEY_CURRENT_USER, OWN_APPX, setting.package))
        if self._power(setting):                # /qh: Windows hides the power button's setting from /q
            try:
                return power_value(powercfg("/qh", "SCHEME_CURRENT", *setting.power))
            except OSError:
                return None
        try:
            with winreg.OpenKey(*self._place(setting)) as key:
                found = winreg.QueryValueEx(key, setting.value)[0]
        except OSError:
            return None
        return found if isinstance(found, int) else None

    def has_task(self, setting: Setting) -> bool:
        import winreg
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{TASKS}\{TASK} {setting.key}"))
        except PermissionError:                 # it is there: only an administrator may read a task of Windows' account
            return True
        except OSError:
            return False
        return True

    def write_task(self, setting: Setting, on: bool) -> None:
        if not on and not self.has_task(setting):
            return
        done = subprocess.run(task_command(setting, on), capture_output=True, stdin=subprocess.DEVNULL,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        if done.returncode:
            raise OSError(done.returncode, "schtasks")

    def write(self, setting: Setting, value: int | None) -> None:
        import winreg
        if setting.package:
            change_package(setting.package, bool(value))
            return
        if self._power(setting):                # plugged in and on battery alike, then the plan reads them again
            if value is None:
                return
            for which in ("/setacvalueindex", "/setdcvalueindex"):
                powercfg(which, "SCHEME_CURRENT", *setting.power, str(value))
            powercfg("/setactive", "SCHEME_CURRENT")
            return
        place, path = self._place(setting)
        if value is not None:
            make = winreg.OpenKey if setting.service else winreg.CreateKeyEx       # never makes a service
            with make(place, path, 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, setting.value, 0, winreg.REG_DWORD, value)
            return
        try:
            with winreg.OpenKey(place, path, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, setting.value)
        except FileNotFoundError:
            pass


def started() -> float:
    """When Windows started, in seconds."""
    import ctypes
    ticks = ctypes.windll.kernel32.GetTickCount64  # type: ignore[attr-defined]
    ticks.restype = ctypes.c_ulonglong
    return time.time() - ticks() / 1000


def running() -> set[str]:
    """The services and the programs that run now, in lower case."""
    return {name.lower() for name in programs.services()} | {detail.name.lower() for detail in processes.details()}


def needs_administrator(key: str) -> bool:
    return not BY_KEY[key].user or bool(BY_KEY[key].ends)


def arguments(changes: dict[str, int | None]) -> list[str]:
    return [f"{key}={MISSING if value is None else value}" for key, value in changes.items()]


def parse(words: Iterable[str]) -> dict[str, int | None]:
    """The changes in *words*. ValueError on anything the catalog does not allow."""
    found: dict[str, int | None] = {}
    for word in words:
        key, _, text = word.partition("=")
        value = None if text == MISSING else int(text)
        if key not in BY_KEY or not needs_administrator(key) or value not in BY_KEY[key].allowed:
            raise ValueError(word)
        found[key] = value
    return found


def elevated_main(words: list[str], registry: Registry | None = None) -> int:
    """The administrator's copy. A setting that Windows refuses does not hold back the others. The exit code says whether
    one was refused, and the app reads which."""
    registry, refused = registry or Registry(), 0
    try:
        changes = parse(words)
    except ValueError as error:
        applog.result(f"As administrator: a change that is not allowed: {error}", logging.ERROR)
        return 1
    for key, value in changes.items():
        setting = BY_KEY[key]
        try:
            if setting.user:                    # its value is the user's own: here only the task
                registry.write_task(setting, value == setting.off)
            else:
                registry.write(setting, value)
        except OSError as error:
            applog.result(f"As administrator: Windows refused {setting.name}: {error}", logging.ERROR)
            refused = 1
    return refused


class Board:
    """The settings on this PC. Tests give functions of their own for what touches Windows."""

    def __init__(self, folder: Path, registry: Registry | None = None, start: Callable[[], float] = started,
                 runs: Callable[[], set[str]] = running) -> None:
        self.file, self.registry, self.start, self.runs = folder / "before.json", registry or Registry(), start, runs
        self.before: dict[str, int | None] = {}         # how each was before the app turned it off
        self.changed: dict[str, float] = {}             # in which start of Windows the app changed it
        try:
            kept = json.loads(self.file.read_text(encoding="utf-8"))
            self.before = {key: value for key, value in kept["before"].items()
                           if key in BY_KEY and value in BY_KEY[key].allowed}
            self.changed = {key: float(value) for key, value in kept["changed"].items() if key in BY_KEY}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            applog.unreadable(self.file, error)

    def _keep(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        new = self.file.with_suffix(".new")
        new.write_text(json.dumps({"before": self.before, "changed": self.changed}, indent=1), encoding="utf-8")
        new.replace(self.file)

    def is_on(self, setting: Setting) -> bool:
        return self.registry.read(setting) != setting.off

    def states(self) -> dict[str, str]:
        """What each setting is now. One that the app changed counts after a restart. One that is off and still runs
        after a restart says so."""
        start, runs, found = self.start(), self.runs(), {}
        for setting in SETTINGS:
            later = abs(self.changed.get(setting.key, 0) - start) < SAME_START
            if not self.registry.there(setting):
                found[setting.key] = ABSENT
            elif self.is_on(setting):
                found[setting.key] = ON_LATER if later else ON
            elif later:
                found[setting.key] = OFF_LATER
            else:
                own = {setting.service.lower(), *setting.programs} - {""}      # Windows has a process without a name
                found[setting.key] = STAYS if runs & own else OFF
        return found

    def target(self, setting: Setting, on: bool) -> int | None:
        """The value to write: off, or how it was before."""
        return self.before.get(setting.key, setting.normal) if on else setting.off

    def prepare(self, wanted: dict[str, bool]) -> dict[str, int | None]:
        """The values to write for *wanted*. How each was is in the file before anything is written."""
        changes = {}
        for key, on in wanted.items():
            setting = BY_KEY[key]
            if self.registry.there(setting) and on != self.is_on(setting):
                if not on:
                    now = self.registry.read(setting)
                    self.before[key] = now if now in setting.allowed else setting.normal
                changes[key] = self.target(setting, on)
        for setting in SETTINGS:                # turned off before, and its task is not there
            if (setting.ends and setting.key in self.before and setting.key not in wanted
                    and not self.is_on(setting) and not self.registry.has_task(setting)):
                changes[setting.key] = setting.off
        if changes:
            self._keep()
        return changes

    def write_own(self, changes: dict[str, int | None]) -> None:
        """The user's own values. One that Windows refuses shows in finish()."""
        for key, value in changes.items():
            if BY_KEY[key].user:
                try:
                    self.registry.write(BY_KEY[key], value)
                except OSError as error:
                    applog.result(f"Windows refused {BY_KEY[key].name}: {error}", logging.ERROR)

    def tidy(self) -> None:
        """Forgets how a setting was that is on: nothing is left to put back."""
        self.before = {key: value for key, value in self.before.items() if not self.is_on(BY_KEY[key])}
        self._keep()

    def finish(self, changes: dict[str, int | None]) -> list[str]:
        """Reads the settings again, and gives the names of those that Windows did not take."""
        wrong, start = [], self.start()
        for key, value in changes.items():
            setting = BY_KEY[key]
            if self.registry.read(setting) == value:
                # One that counts at once, and one put back in the same start: nothing is left to wait for
                if setting.at_once:
                    self.changed.pop(key, None)
                elif self.is_on(setting) and abs(self.changed.get(key, 0) - start) < SAME_START:
                    del self.changed[key]
                else:
                    self.changed[key] = start
            else:
                wrong.append(setting.name)
        self.tidy()
        return wrong
