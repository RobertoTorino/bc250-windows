# SPDX-License-Identifier: GPL-3.0-or-later
"""Reads and writes the settings, and remembers how each was before the app changed it.

The app writes the user's own values itself, and removes a package or puts it back. A second copy of it writes the others
as administrator (elevated_main), and makes the task for a program that Windows starts all the same. That copy takes only
a setting of the catalog, or one it finds on the PC itself, with a value the setting allows. What only an administrator
can read, it keeps as a note for the app: the start of the hypervisor, and which tasks and services it turned off."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import struct
import time
import uuid
from collections.abc import Callable, Iterable
from pathlib import Path

from bc250_core import applog, powerplan, processes, programs
from bc250_core.platform import outside_bundle, powershell_argv, powershell_env

from . import startup
from .catalog import BALANCED, BY_KEY, DISABLED, HIGH_PERFORMANCE, POWER_SAVER, SETTINGS, ULTIMATE, Setting

MISSING = "-"                           # in an argument: the value is not there
SAME_START = 120                        # s: Windows sets its clock, so the start's time moves a little
TASK = "BC250 settings"                 # our tasks: this name and the setting's key
DELAY = "0000:30"                       # after the sign-in, so that the program has started
WAIT = 180                              # s for Windows to remove a package or put it back
APPX = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Appx\AppxAllUserStore\Applications"     # what Windows keeps itself
OWN_APPX = (r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages")
NOTES = r"SOFTWARE\bc250-windows-suite\win-settings"     # in the PC's part of the registry
PLANS = r"SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes"
CLASSES = r"Software\Classes"
MADE = "Win Settings Manager"           # marks a link's key that the app made
HYPERVISOR = 91                         # NtQuerySystemInformation's class of the hypervisor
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


def change_package(family: str, there: bool, everyone: bool = False) -> None:
    """Puts the package back from the copy that Windows keeps, or removes it for this user, or for *everyone*."""
    all_users = " -AllUsers" if everyone else ""
    script = (f"Add-AppxPackage -RegisterByFamilyName -MainPackage '{family}' -ErrorAction Stop" if there else
              f"Get-AppxPackage{all_users} -Name '{family.partition('_')[0]}' | "
              f"Remove-AppxPackage{all_users} -ErrorAction Stop")
    try:
        with outside_bundle():
            subprocess.run(powershell_argv(script), env=powershell_env(), timeout=WAIT, check=True, capture_output=True,
                           stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.SubprocessError as error:
        raise OSError(str(error)) from error


def _tool(name: str, *words: str) -> None:
    """One of Windows' own programs. OSError when it fails."""
    system = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    done = subprocess.run([os.path.join(system, f"{name}.exe"), *words], capture_output=True, stdin=subprocess.DEVNULL,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    if done.returncode:
        raise OSError(done.returncode, name)


def powercfg(*words: str) -> None:
    _tool("powercfg", *words)


def hypervisor_runs() -> bool:
    """Whether Windows itself runs on its hypervisor now."""
    import ctypes
    answer = (ctypes.c_ubyte * 16)()
    failed = ctypes.windll.ntdll.NtQuerySystemInformation(HYPERVISOR, answer, 16, None)  # type: ignore[attr-defined]
    return not failed and bool(answer[0])


def approval(on: bool) -> bytes:
    """Windows' value for a program that starts with it, as Task Manager writes it: off has the time beside it."""
    if on:
        return struct.pack("<IQ", 2, 0)
    return struct.pack("<IQ", 3, int((time.time() + 11644473600) * 10_000_000))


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
        self.parts: dict[str, tuple[startup.Part, ...]] = {}       # what find() saw of each updater

    def find(self) -> tuple[Setting, ...]:
        """What starts with Windows on this PC. It takes a third of a second."""
        found = startup.programs()
        try:
            listed = startup.tasks()
        except OSError as error:
            applog.result(f"Windows did not list its tasks: {error}", logging.ERROR)
            listed = {}
        starts = startup.service_starts()
        self.parts = {updater.key: startup.parts(updater, listed, starts) for updater in startup.UPDATERS}
        found += [startup.updater_setting(updater) for updater in startup.UPDATERS
                  if self.parts[updater.key] or self._entry(updater) is not None]
        return tuple(sorted(found, key=lambda setting: setting.name.lower()))

    # --- The notes of the administrator's copy ----------------------------------------------------------------

    def _notes(self) -> tuple[int, str]:
        import winreg
        return (winreg.HKEY_CURRENT_USER, rf"{self.root}\notes") if self.root else (winreg.HKEY_LOCAL_MACHINE, NOTES)

    def note(self, key: str) -> int | list[str] | None:
        import winreg
        try:
            with winreg.OpenKey(*self._notes()) as place:
                return winreg.QueryValueEx(place, key)[0]
        except OSError:                         # silent: there is no note
            return None

    def write_note(self, key: str, value: int | list[str] | None) -> None:
        import winreg
        place, path = self._notes()
        with winreg.CreateKeyEx(place, path, 0, winreg.KEY_SET_VALUE) as notes:
            if value is not None:
                winreg.SetValueEx(notes, key, 0, winreg.REG_DWORD if isinstance(value, int) else winreg.REG_MULTI_SZ, value)
            elif self.note(key) is not None:
                winreg.DeleteValue(notes, key)

    # --- An updater, and the tasks beside a service -----------------------------------------------------------

    def _entry(self, updater: startup.Updater) -> Setting | None:
        """The updater's own entry in the user's Run key, when it is there."""
        import winreg
        names = [name for name, _command in startup._values(winreg.HKEY_CURRENT_USER, startup.RUN)] if updater.entry else []
        return startup.run_setting(updater.entry, "Run", True) if updater.entry in names else None

    def write_entry(self, setting: Setting, on: bool) -> None:
        """The updater's entry, which is the user's own."""
        entry = next((self._entry(updater) for updater in startup.UPDATERS if updater.key == setting.updater), None)
        if entry is not None:
            self.write(entry, int(on))

    def _updater_on(self, setting: Setting) -> bool:
        updater = next(one for one in startup.UPDATERS if one.key == setting.updater)
        entry = self._entry(updater)
        return (any(part.on for part in self.parts.get(updater.key, ())) or (entry is not None and self.read(entry) != 0)
                or (updater.hidden and self.note(updater.key) is None))

    def _change_parts(self, key: str, parts: Iterable[startup.Part], on: bool) -> None:
        """Turns *parts* off and keeps a note of each, or puts back what the note says. Without a note everything goes
        on. One that Windows refuses does not hold back the others."""
        parts, noted, refused = tuple(parts), self.note(key), []
        kept = list(noted) if isinstance(noted, list) else []
        wanted = {part.name: part.start for part in parts if part.on} if not on else {}
        if on:
            for part in parts:
                before = [line.rpartition("=")[2] for line in kept if line.startswith(f"{part.kind} {part.name}=")]
                if noted is None or before:
                    wanted[part.name] = int(before[0]) if before else 2 if part.kind == "service" else 1
        else:
            names = {line.rpartition("=")[0] for line in kept}
            kept += [f"{part.kind} {part.name}={part.start}" for part in parts
                     if part.on and f"{part.kind} {part.name}" not in names]
            self.write_note(key, kept)
        for part in parts:
            if part.name in wanted:
                try:
                    if part.kind == "task":
                        startup.set_task(part.name, on)
                    else:
                        self._write_start(part.name, wanted[part.name] if on else DISABLED)
                except OSError as error:
                    refused.append(f"{part.name}: {error}")
        if refused:
            raise OSError("; ".join(refused))
        if on:
            self.write_note(key, None)

    def _write_start(self, service: str, start: int) -> None:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{startup.SERVICES}\{service}", 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "Start", 0, winreg.REG_DWORD, start)

    def _data_tasks(self, setting: Setting) -> list[startup.Part]:
        """The tasks beside a service. A Windows without one of them just has fewer."""
        listed = startup.tasks()
        return [startup.Part("task", task, int(listed[task])) for task in setting.tasks if task in listed]

    def _links(self, setting: Setting, needed: bool) -> None:
        """Without its package Windows asks for a program to open these links with. A command that does nothing stops
        that question. A link that has a command of its own is left alone."""
        import winreg
        system = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
        for link in setting.links:
            path = rf"{CLASSES}\{link}"
            made = dict(startup._values(winreg.HKEY_CURRENT_USER, path)).get(MADE)
            if needed and not startup._keys(winreg.HKEY_CURRENT_USER, path):
                for name in ("URL Protocol", "NoOpenWith", MADE):
                    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
                        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, "")
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, rf"{path}\shell\open\command", 0, winreg.KEY_SET_VALUE) as key:
                    winreg.SetValueEx(key, "", 0, winreg.REG_SZ, os.path.join(system, "systray.exe"))
            elif not needed and made is not None:
                for part in (r"\shell\open\command", r"\shell\open", r"\shell", ""):
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path + part)

    # --- A setting --------------------------------------------------------------------------------------------

    def _place(self, setting: Setting) -> tuple[int, str]:
        import winreg
        if self.root:
            return winreg.HKEY_CURRENT_USER, rf"{self.root}\{setting.path or 'power'}"
        return (winreg.HKEY_CURRENT_USER if setting.user else winreg.HKEY_LOCAL_MACHINE), setting.path

    def _power(self, setting: Setting) -> bool:
        """A value of the power plan. In the tests it is a value under *root*."""
        return bool(setting.power[0]) and not self.root

    def there(self, setting: Setting) -> bool:
        """A service or a package can be missing. The key of another value is made when it is needed."""
        import winreg
        if self._power(setting):
            return self.read(setting) is not None
        if setting.package:
            return bool(self.read(setting)) or bool(setting.store) or _has_package(winreg.HKEY_LOCAL_MACHINE, APPX, setting.package)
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
        if self._power(setting):
            return powerplan.plugged_in(*setting.power)
        if setting.plan:
            return self._plan()
        if setting.updater:
            return int(self._updater_on(setting))
        if setting.hypervisor:                  # Windows' own start options are for an administrator only
            noted = self.note(setting.key)
            return noted if isinstance(noted, int) else int(self.hypervisor_runs())
        try:
            with winreg.OpenKey(*self._place(setting)) as key:
                found = winreg.QueryValueEx(key, setting.value)[0]
        except OSError:
            return setting.missing
        if setting.startup == "run":            # an odd first byte is off
            return int(not found[0] & 1) if isinstance(found, bytes) and found else None
        return found if isinstance(found, int) else None

    def hypervisor_runs(self) -> bool:
        return hypervisor_runs()

    def _plan(self) -> int | None:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, PLANS) as key:
                active = uuid.UUID(winreg.QueryValueEx(key, "ActivePowerScheme")[0]).int
        except (OSError, ValueError, TypeError, AttributeError):
            return None
        return HIGH_PERFORMANCE if active == ULTIMATE else active       # it saves no power either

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
            change_package(setting.package, bool(value), setting.everyone)
            if setting.links:
                self._links(setting, not value)
            return
        if setting.plan:
            powercfg("/setactive", str(uuid.UUID(int=value or BALANCED)))
            return
        if setting.updater:
            self._change_parts(setting.key, self.parts.get(setting.updater, ()), bool(value))
            return
        if setting.hypervisor:
            _tool("bcdedit", "/set", "hypervisorlaunchtype", "auto" if value else "off")
            self.write_note(setting.key, int(bool(value)))
            return
        if self._power(setting):                # plugged in and on battery alike, then the plan reads them again
            if value is None:
                return
            for which in ("/setacvalueindex", "/setdcvalueindex"):
                powercfg(which, "SCHEME_CURRENT", *setting.power, str(value))
                for plan in (BALANCED, HIGH_PERFORMANCE, POWER_SAVER):      # so it stays with another plan
                    try:
                        powercfg(which, str(uuid.UUID(int=plan)), *setting.power, str(value))
                    except OSError as error:
                        applog.once(f"A power plan is not on this PC: {error}")
            powercfg("/setactive", "SCHEME_CURRENT")
            return
        place, path = self._place(setting)
        if value is not None:
            make = winreg.OpenKey if setting.service else winreg.CreateKeyEx       # never makes a service
            with make(place, path, 0, winreg.KEY_SET_VALUE) as key:
                if setting.startup == "run":
                    winreg.SetValueEx(key, setting.value, 0, winreg.REG_BINARY, approval(bool(value)))
                else:
                    winreg.SetValueEx(key, setting.value, 0, winreg.REG_DWORD, value)
            if setting.tasks and not self.root:
                self._change_parts(setting.key, self._data_tasks(setting), value != setting.off)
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
    """The services and the programs that run now, in lower case, and the hypervisor."""
    return ({name.lower() for name in programs.services()} | {detail.name.lower() for detail in processes.details()}
            | ({"hypervisor"} if hypervisor_runs() else set()))


def arguments(changes: dict[str, int | None]) -> list[str]:
    return [f"{key}={MISSING if value is None else value}" for key, value in changes.items()]


def parse(words: Iterable[str], known: dict[str, Setting]) -> dict[str, int | None]:
    """The changes in *words*. ValueError on anything that the settings of *known* do not allow."""
    found: dict[str, int | None] = {}
    for word in words:
        key, _, text = word.partition("=")
        value = None if text == MISSING else int(text)
        if key not in known or not known[key].needs_administrator or not known[key].fits(value):
            raise ValueError(word)
        found[key] = value
    return found


def elevated_main(words: list[str], registry: Registry | None = None) -> int:
    """The administrator's copy. A setting that Windows refuses does not hold back the others. The exit code says whether
    one was refused, and the app reads which."""
    registry, refused = registry or Registry(), 0
    known = dict(BY_KEY)
    if any(word.partition("=")[0] not in known for word in words):
        known |= {setting.key: setting for setting in registry.find()}
    try:
        changes = parse(words, known)
    except ValueError as error:
        applog.result(f"As administrator: a change that is not allowed: {error}", logging.ERROR)
        return 1
    for key, value in changes.items():
        setting = known[key]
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
        self.settings, self.by_key = SETTINGS, dict(BY_KEY)
        self.before: dict[str, int | None] = {}         # how each was before the app turned it off
        self.changed: dict[str, float] = {}             # in which start of Windows the app changed it
        self.kept: set[str] = set()                     # what the user wants off, also when it comes back
        try:
            kept = json.loads(self.file.read_text(encoding="utf-8"))
            self.before = {key: value for key, value in kept["before"].items() if self._sound(key, value)}
            self.changed = {key: float(value) for key, value in kept["changed"].items()}
            self.kept = {key for key in kept.get("kept", ()) if isinstance(key, str)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            applog.unreadable(self.file, error)

    @staticmethod
    def _sound(key: str, value: object) -> bool:
        """What starts with Windows is not found yet when the file is read. finish() and prepare() look at it then."""
        if key in BY_KEY:
            return BY_KEY[key].fits(value)
        return key.startswith(("run-", "app-", "update-")) and value in (None, 0, 1, 2)

    def find(self) -> None:
        """What starts with Windows now, beside the settings of the catalog."""
        found = (*SETTINGS, *self.registry.find())
        self.settings, self.by_key = found, {setting.key: setting for setting in found}

    def _keep(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        new = self.file.with_suffix(".new")
        new.write_text(json.dumps({"before": self.before, "changed": self.changed, "kept": sorted(self.kept)}, indent=1),
                       encoding="utf-8")
        new.replace(self.file)

    def keep_off(self, key: str, on: bool) -> None:
        """Whether the app turns this setting off again after a sign-in."""
        (self.kept.add if on else self.kept.discard)(key)
        self._keep()

    def came_back(self) -> list[str]:
        """The settings to keep off that are on."""
        return [setting.key for setting in self.settings
                if setting.key in self.kept and self.registry.there(setting) and self.is_on(setting)]

    def is_on(self, setting: Setting) -> bool:
        return self.registry.read(setting) != setting.off

    def states(self) -> dict[str, str]:
        """What each setting is now. One that the app changed counts after a restart. One that is off and still runs
        after a restart says so."""
        start, runs, found = self.start(), self.runs(), {}
        for setting in self.settings:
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
            setting = self.by_key.get(key)      # a program that is gone has nothing to put back
            if setting and self.registry.there(setting) and on != self.is_on(setting):
                if not on:
                    now = self.registry.read(setting)
                    self.before[key] = now if setting.fits(now) else setting.normal
                changes[key] = self.target(setting, on)
        for setting in self.settings:           # turned off before, and its task is not there
            if (setting.ends and setting.key in self.before and setting.key not in wanted
                    and not self.is_on(setting) and not self.registry.has_task(setting)):
                changes[setting.key] = setting.off
        if changes:
            self._keep()
        return changes

    def write_own(self, changes: dict[str, int | None]) -> None:
        """The user's own values. One that Windows refuses shows in finish()."""
        for key, value in changes.items():
            setting = self.by_key[key]
            try:
                if setting.user:
                    self.registry.write(setting, value)
                elif setting.updater:
                    self.registry.write_entry(setting, value != setting.off)
            except OSError as error:
                applog.result(f"Windows refused {setting.name}: {error}", logging.ERROR)

    def tidy(self) -> None:
        """Forgets how a setting was that is on: nothing is left to put back."""
        self.before = {key: value for key, value in self.before.items()
                       if key not in self.by_key or not self.is_on(self.by_key[key])}
        self._keep()

    def finish(self, changes: dict[str, int | None]) -> list[Setting]:
        """Reads the settings again, and gives those that Windows did not take."""
        wrong, start = [], self.start()
        for key, value in changes.items():
            setting = self.by_key.get(key)
            if setting is None:                 # its program went away in the meantime
                continue
            if self.registry.read(setting) == (setting.missing if value is None else value):
                # One that counts at once, and one put back in the same start: nothing is left to wait for
                if setting.at_once:
                    self.changed.pop(key, None)
                elif self.is_on(setting) and abs(self.changed.get(key, 0) - start) < SAME_START:
                    del self.changed[key]
                else:
                    self.changed[key] = start
                if self.is_on(setting):         # the user wants it back
                    self.kept.discard(key)
            else:
                wrong.append(setting)
        self.tidy()
        return wrong
