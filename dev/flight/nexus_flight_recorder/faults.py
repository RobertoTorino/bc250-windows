# SPDX-License-Identifier: GPL-3.0-or-later
"""The faults Windows wrote in its System log, read without an administrator by one PowerShell query that returns
JSON. Windows writes them at the next start, so the recording before one shows what led up to it:

* EventLog 6008, an unexpected shutdown: its data holds the time Windows last knew it was running, as a SYSTEMTIME,
  read here instead of its message, which is in Windows' language;
* Kernel-Power 41, a start without a clean shutdown;
* WER-SystemErrorReporting 1001, a stop error (a blue screen).

Windows writes two or three of them for one fault; the events logged within 2 minutes of each other are one fault
here, at 6008's time when it has one, else at the time the first event was logged."""

from __future__ import annotations

import base64
import datetime
import json
import struct
import subprocess
from collections.abc import Callable
from dataclasses import dataclass

from bc250_core import platform

SHUTDOWN, START, STOP_ERROR = 6008, 41, 1001
DAYS = 8                                        # a fault older than the recordings has no lines
SAME_FAULT = datetime.timedelta(minutes=2)
SCRIPT = """$kinds = @{ 41 = 'Microsoft-Windows-Kernel-Power'; 6008 = 'EventLog'; 1001 = 'Microsoft-Windows-WER-SystemErrorReporting' }
$found = Get-WinEvent -FilterHashtable @{ LogName = 'System'; Id = 41, 6008, 1001; StartTime = (Get-Date).AddDays(-%DAYS%) } -ErrorAction SilentlyContinue |
    Where-Object { $kinds[$_.Id] -eq $_.ProviderName }
ConvertTo-Json -Compress -InputObject @($found | ForEach-Object {
    $data = @($_.Properties | Where-Object { $_.Value -is [byte[]] } | ForEach-Object { [Convert]::ToBase64String($_.Value) })
    [pscustomobject]@{ logged = $_.TimeCreated.ToString('s'); id = $_.Id; data = ($data -join ' ') } })
""".replace("%DAYS%", str(DAYS))


@dataclass(frozen=True)
class Fault:
    when: datetime.datetime                     # local time: the last moment Windows knew of, or when it was logged
    kind: str
    exact: bool                                 # *when* is 6008's time of the shutdown


def shutdown_time(data: str) -> datetime.datetime | None:
    """The first SYSTEMTIME (local time) in 6008's data; None when there is none."""
    try:
        raw = base64.b64decode(data.split()[0])
        year, month, _weekday, day, hour, minute, second, _ms = struct.unpack_from("<8H", raw)
        return datetime.datetime(year, month, day, hour, minute, second)
    except (IndexError, ValueError, struct.error):
        return None


def parse(text: str) -> list[Fault]:
    """The faults in the query's JSON, newest first."""
    try:
        events = json.loads(text or "[]")
    except ValueError:
        return []
    found = []
    for event in events if isinstance(events, list) else [events]:
        try:
            found.append((datetime.datetime.fromisoformat(event["logged"]), int(event["id"]), event.get("data") or ""))
        except (KeyError, TypeError, ValueError):
            continue
    found.sort()
    groups: list[list[tuple[datetime.datetime, int, str]]] = []
    for event in found:
        if groups and event[0] - groups[-1][0][0] <= SAME_FAULT:
            groups[-1].append(event)
        else:
            groups.append([event])
    faults = []
    for group in groups:
        ids = {event[1] for event in group}
        exact = next((t for _logged, number, data in group if number == SHUTDOWN
                      for t in [shutdown_time(data)] if t), None)
        kind = "Stop error" if STOP_ERROR in ids else "Unexpected shutdown"
        faults.append(Fault(exact or group[0][0], kind, exact is not None))
    return sorted(faults, key=lambda fault: fault.when, reverse=True)


def read(run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> list[Fault]:
    """The faults of the last days; none when the log cannot be read. Takes about half a second."""
    if not platform.WINDOWS:
        return []
    try:
        result = run(platform.powershell_argv(SCRIPT), capture_output=True, text=True, timeout=60,
                     creationflags=platform.NO_WINDOW, env=platform.powershell_env())
    except (OSError, subprocess.SubprocessError):
        return []
    return parse(result.stdout.strip()) if result.returncode == 0 else []
