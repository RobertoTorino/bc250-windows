# SPDX-License-Identifier: GPL-3.0-or-later
"""What the board runs with, read before every run of a series: a run counts only on the board the series started on.
Everything is read without an administrator: the processor and the GPU from Windows' own management data, the memory
split from the GPU driver's settings, the CPU's limit from the power plan, and a waiting restart from Windows Update. The
GPU's clock limit comes from the GPU driver itself (core's kmd). Neither shows how many CUs run, so the CUs are not read."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable

from bc250_core import kmd, powerplan
from bc250_core.platform import NO_WINDOW, powershell_argv

NONE = "—"
# One PowerShell call for all of it: the processor, the GPU, the power plan's name and a restart Windows Update waits for
_QUERY = r"""
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$gpu = Get-CimInstance Win32_VideoController | Where-Object { $_.Name -like '*BC-250*' -or $_.AdapterCompatibility -like '*AMD*' } | Select-Object -First 1
$key = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
$memory = (Get-ChildItem $key -ErrorAction SilentlyContinue | ForEach-Object { Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue } |
           Where-Object { $_.DriverDesc -eq $gpu.Name } | Select-Object -First 1).'HardwareInformation.qwMemorySize'
$plan = (powercfg /getactivescheme) -replace '.*\((.*)\).*', '$1'
$os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$sys = (Get-CimInstance Win32_SystemDriver -Filter "Name='bc250kmd'").PathName
$file = if ($sys) { (Get-FileHash -LiteralPath $sys -Algorithm SHA256 -ErrorAction SilentlyContinue).Hash }
$waiting = Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired'
@{cores=$cpu.NumberOfCores; threads=$cpu.NumberOfLogicalProcessors; clock=$cpu.MaxClockSpeed; gpu=$gpu.Name;
  driver=$gpu.DriverVersion; memory=$memory; plan=$plan; build="$($os.CurrentBuild).$($os.UBR)";
  version=$os.DisplayVersion; waiting=$waiting; file=$file} | ConvertTo-Json -Compress
"""


def query(run=subprocess.run) -> dict:
    """Windows' answers, or {} when PowerShell gives none. No console window: without a console of its own, the app had
    one open over the game before every run, and the game was minimized (18-12-2026)."""
    try:
        out = run(powershell_argv(_QUERY), capture_output=True, text=True, timeout=60,
                  creationflags=NO_WINDOW).stdout
        found = json.loads(out or "")
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def _number(value: object) -> int | None:
    try:
        return int(value)                   # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def cpu(found: dict) -> str:
    cores, threads = _number(found.get("cores")), _number(found.get("threads"))
    return f"{cores} cores, {threads} threads" if cores and threads else NONE


def cpu_limit() -> int | None:
    """The power plan's highest processor state, in %."""
    return powerplan.plugged_in(powerplan.PROCESSOR, powerplan.HIGHEST_STATE)


def cpu_clock(found: dict, limit: int | None) -> str:
    """The power plan's highest processor state, and the processor's own top clock."""
    clock = _number(found.get("clock"))
    if limit is None or not clock:
        return NONE
    return f"{limit}% of {clock} MHz, {found.get('plan') or 'power plan'}"


def memory_split(found: dict) -> str:
    value = _number(found.get("memory"))
    return f"{value // 2**20} MB" if value else NONE


def gpu_clock(found: kmd.Governor | None) -> str:
    """The highest clock the GPU driver goes to, from its governor's answer."""
    return f"{found.max_mhz} MHz" if found and found.max_mhz else NONE


def read(run=subprocess.run, driver: kmd.Driver | None = None, limit: Callable[[], int | None] = cpu_limit) -> dict[str, str]:
    """The board's values, by their names in the window. Without a *driver* of the caller's, one is opened for this
    read alone."""
    found = query(run)
    own = driver or kmd.Driver()
    governor = own.governor()
    if driver is None:
        own.close()
    waiting = found.get("waiting")
    return {
        "Cores": cpu(found),
        "GPU clock limit": gpu_clock(governor),
        "Memory split": memory_split(found),
        "CPU clock limit": cpu_clock(found, limit()),
        "Windows": f"{found['version']} build {found['build']}" if found.get("build") and found.get("version") else NONE,
        "GPU driver": str(found.get("driver") or NONE),
        "Driver file": str(found.get("file") or NONE)[:12].lower(),     # two builds can have one version (the Driver page)
        "Update waiting": NONE if waiting is None else ("Yes" if waiting else "No"),
    }


UNCHANGING = ("Update waiting",)          # an update that arrives during a series changes nothing until a restart


def changed(start: dict[str, str], now: dict[str, str]) -> list[str]:
    return [name for name, value in start.items() if name not in UNCHANGING and now.get(name) != value]
