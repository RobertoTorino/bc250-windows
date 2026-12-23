# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows' services and the updaters that stop for a game or a series, and come back after it (owner, 20-12-2026).

Both need an administrator. One small cmd.exe asks once: it stops them, waits until the app removes a file, and puts
them back. A restart of Windows starts the services too. The updaters are tasks of Windows, which stay off after a
restart, so a task of our own turns them on again: after the game, or when Windows starts. It then removes itself.

Windows Update goes along with the updaters when an app asks for it (windows_update): a search of it took 10 s of a run in a
series (20-12-2026). Its two services stop and cannot start, and the same task gives them back the start they had. Windows
turned one on again by itself after three minutes, and installed an update in a run (23-12-2026): the cmd.exe that waits
stops them again at every look.

Only an administrator sees the browsers' tasks, so the app itself cannot tell which are on. One that the user turned off
stays off."""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from . import elevated, programs
from .programs import Program

SERVICES = {"DiagTrack": "Stop Windows telemetry", "Spooler": "Stop the print spooler",
            "Everything": "Stop Everything (file search)"}
UPDATERS = "updaters"                                   # their key in the list
# The program that brings each task, under the folder of the environment variable
MAKERS = {"Brave": ("ProgramFiles(x86)", "BraveSoftware/Update"), "Edge": ("ProgramFiles(x86)", "Microsoft/EdgeUpdate"),
          "Google": ("ProgramFiles(x86)", "Google/GoogleUpdater"), "OneDrive": ("LOCALAPPDATA", "Microsoft/OneDrive")}
TASKS = "BraveSoftwareUpdate|MicrosoftEdgeUpdate|GoogleUpdate|OneDrive "
UPDATE = {"UsoSvc", "wuauserv"}                          # Windows Update: its planner and its worker
TASK = "BC250 updaters back"
WAITING = "services-stopped"                            # the file, in the app's folder
LOOKS, HOURS = 10, 8                                    # s between cmd.exe's looks at the file, and how long at most
STOP_WAIT = 30                                          # s for the services to stop

# No double quote and no percent sign: it goes through cmd.exe. A name with another character than these is left alone,
# because it becomes a part of a command. Our own task is there before a task is turned off.
_PAUSE = (
    "$v=@();{update}$t=@(Get-ScheduledTask|Where-Object{$_.State -ne 'Disabled' -and $_.TaskName -match '^(" + TASKS + ")' "
    "-and ($_.TaskPath+$_.TaskName) -match '^[A-Za-z0-9_ .{}()\\\\-]+$'});"
    "if($t -or $v){$q=[string][char]34;$s=$env:SystemRoot+'\\System32\\schtasks.exe';"
    "$a=@((Get-ScheduledTask -TaskName '" + TASK + "' -ErrorAction SilentlyContinue).Actions|"
    "Where-Object{$_.Arguments -match '^(/change|config|start) '});"
    "$a+=@($t|ForEach-Object{New-ScheduledTaskAction -Execute $s -Argument ('/change /tn '+$q+$_.TaskPath+$_.TaskName+$q+' /enable')});"
    "$c=$env:SystemRoot+'\\System32\\sc.exe';"
    "$a+=@($v|ForEach-Object{$m=if($_.StartMode -eq 'Manual'){'demand'}elseif($_.DelayedAutoStart){'delayed-auto'}else{'auto'};"
    "New-ScheduledTaskAction -Execute $c -Argument ('config '+$_.Name+' start= '+$m)});"
    "$a+=@($v|Where-Object{$_.StartMode -eq 'Auto'}|ForEach-Object{New-ScheduledTaskAction -Execute $c -Argument ('start '+$_.Name)});"
    "$a+=New-ScheduledTaskAction -Execute $s -Argument ('/delete /tn '+$q+'" + TASK + "'+$q+' /f');"
    "Register-ScheduledTask -TaskName '" + TASK + "' -Action $a -Trigger (New-ScheduledTaskTrigger -AtStartup) "
    "-User 'SYSTEM' -RunLevel Highest -Force -ErrorAction Stop|Out-Null;"
    "$t|Disable-ScheduledTask|Out-Null;"
    "$v|ForEach-Object{Set-Service $_.Name -StartupType Disabled;Stop-Service $_.Name -Force -NoWait}}")
# One that is disabled already stays so: the user did that, or a series that was cut off, whose task is still there
_UPDATE = ("$v=@(Get-CimInstance Win32_Service|Where-Object{$_.Name -match '^(" + "|".join(sorted(UPDATE)) + ")$' "
           "-and $_.StartMode -ne 'Disabled'});")


def pause(windows_update: bool = False) -> str:
    """The PowerShell script that pauses the updaters."""
    return _PAUSE.replace("{update}", _UPDATE if windows_update else "")


def makers() -> list[str]:
    """Whose updaters this PC has."""
    return [name for name, (variable, place) in MAKERS.items()
            if os.environ.get(variable) and (Path(os.environ[variable]) / place).is_dir()]


def command(services: list[str], flag: Path, updaters: bool = False, first: str = "",
            windows_update: bool = False) -> str:
    """What cmd.exe does as administrator. *services* are names of SERVICES only. *first* is a PowerShell script of the
    app's own, with no double quote and no percent sign, that runs before the rest."""
    steps = [f'powershell -NoProfile -NonInteractive -Command "{first}"'] if first else []
    steps += [f"net stop {name} /y" for name in services]
    if updaters:
        steps.append(f'powershell -NoProfile -NonInteractive -Command "{pause(windows_update)}"')
    # No pipe here: each would start two more copies of cmd.exe at every look
    hold = "".join(f"&sc config {name} start= disabled >nul&sc stop {name} >nul"
                   for name in sorted(UPDATE) if updaters and windows_update)
    steps.append(f'(for /l %i in (1,1,{HOURS * 3600 // LOOKS}) do @if exist "{flag}" '
                 f'(ping -n {LOOKS + 1} 127.0.0.1 >nul{hold}))')
    if updaters:
        steps.append(f'schtasks /run /tn "{TASK}"')
    return f'/d /s /c "{" & ".join(steps + [f"net start {name}" for name in services])}"'


def as_administrator(arguments: str) -> None:
    cmd = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe"
    elevated.ElevatedProcess([str(cmd)], arguments)


class Pauses:
    """Tests give functions of their own for what touches Windows."""

    def __init__(self, folder: Path, administrator: Callable[[str], None] = as_administrator,
                 services: Callable[[], list[str]] = programs.services, updaters: Callable[[], list[str]] = makers,
                 windows_update: bool = False) -> None:
        self.folder, self.administrator, self.services, self.updaters = folder, administrator, services, updaters
        self.windows_update = windows_update

    def rows(self, note: str, names: Iterable[str] = tuple(SERVICES)) -> list[Program]:
        """The services of *names* that run, and the updaters. Not checked until the user does."""
        running = set(self.services())
        found = [Program(name, SERVICES[name], False, note=note) for name in names if name in running]
        if listed := self.updaters() + ["Windows Update"] * self.windows_update:
            found.append(Program(UPDATERS, f"Pause the updaters of {', '.join(listed)}", False, note=note))
        return found

    def stop(self, keys: set[str], wait: float = STOP_WAIT, first: str = "") -> list[str]:
        """Stops what *keys* has of them, and gives a line for the log of each. *first* goes along with the one question
        (command()), and is no reason to ask it."""
        chosen, updaters = [name for name in SERVICES if name in keys], UPDATERS in keys
        if not chosen and not updaters:
            return []
        flag = self.folder / WAITING
        self.folder.mkdir(parents=True, exist_ok=True)
        flag.write_text("", encoding="utf-8")
        try:
            self.administrator(command(chosen, flag, updaters, first, self.windows_update))
        except (elevated.Declined, OSError):
            flag.unlink(missing_ok=True)
            return [f"Not stopped, no administrator: {', '.join(chosen + [UPDATERS] * updaters)}"]
        update = UPDATE if updaters and self.windows_update else set()
        lines, until = [], time.monotonic() + wait
        while (left := (set(chosen) | update) & set(self.services())) and time.monotonic() < until:
            time.sleep(0.5)
        if chosen or left:
            lines.append(f"Still running: {', '.join(sorted(left))}" if left else f"Services stopped: {', '.join(chosen)}")
        if update and not left & update:
            lines.append("Windows Update stopped")
        return lines + ["Asked Windows to pause the updaters"] * updaters

    def updating(self) -> bool:
        """Windows Update runs, while it should be paused."""
        return self.windows_update and bool(UPDATE & set(self.services()))

    def back(self) -> None:
        """cmd.exe sees that the file is gone and puts them back. A second time is fine."""
        (self.folder / WAITING).unlink(missing_ok=True)
