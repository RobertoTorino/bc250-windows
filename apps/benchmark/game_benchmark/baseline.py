# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings of Windows and of the GPU driver that a fair series needs, looked at when Play is pressed (owner, 20-12-2026:
they are the fixed base of a board for games, and nobody has to remember them). FIXED ones have one right value, and so
have the desktop's size and scale. The others, such as the screen's refresh rate and every setting of the GPU driver that is not its factory value, must be as they were
at the last series, so two series compare. So must the GPU's speed, which vkpeak measures once after each start of Windows:
it falls when a CU is off. The app changes none of them. Read without an administrator, but for Defender's exclusions."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from bc250_core.platform import NO_WINDOW, SUITE, outside_bundle, powershell_argv, suite_data
from bc250_core.sensors import DriverTool

STATE = "last-settings.json"                            # in the app's folder: what the last series ran with
DESKTOP, SCALE = "1920x1080", "100%"                    # as on Bazzite (owner, 21-12-2026)
DRIVER = "GPU driver setting "                          # before its name, among the ones to remember
SPEED, SPEED_STATE = "GPU speed", "gpu-speed.json"      # GFLOPS, and the start of Windows it was measured in
SPEED_OFF = 0.03                                        # two CUs are 5%, and two runs of vkpeak differ by 0.1%
NO_VKPEAK = "vkpeak did not measure the GPU's speed. Win Quickfix installs it, under Binaries."
UNREAD = "Windows did not give its settings."
UNREAD_DRIVER = "The GPU driver did not give its settings."
# Each is true when it is as it should be. AppliedDPI is 96 at 100%. GameBarPresenceWriter is no sign of Game Bar: Windows
# starts it with every game, also without Game Bar (20-12-2026).
_QUERY = r"""
$ErrorActionPreference = 'SilentlyContinue'
$control = 'HKLM:\SYSTEM\CurrentControlSet\Control'
$search = Get-Service WSearch
$names = (Get-Process).Name
$until = (Get-ItemProperty 'HKLM:\SOFTWARE\amdgpu-wddm\Diagnostics').GameLogUntil
$gpu = Get-CimInstance Win32_VideoController | Where-Object { $_.CurrentHorizontalResolution } | Select-Object -First 1
$os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$memory = Get-ItemProperty "$control\Session Manager\Memory Management"
$mitigations = 'default'
if ($null -ne $memory.FeatureSettingsOverride) {
  $mitigations = "$($memory.FeatureSettingsOverride) mask $($memory.FeatureSettingsOverrideMask)"
}
@{hypervisor = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent -eq $false
  hibernation = (Get-ItemProperty "$control\Power").HibernateEnabled -eq 0
  search = -not $search -or ($search.Status -ne 'Running' -and $search.StartType -eq 'Disabled')
  game_bar = $names -notcontains 'GameBar' -and $names -notcontains 'GameBarFTServer'
  capture = (Get-ItemProperty 'HKCU:\System\GameConfigStore').GameDVR_Enabled -eq 0
  ds4windows = $names -notcontains 'DS4Windows'
  game_logs = -not $until -or $until -le (Get-Date).ToFileTimeUtc()
  keep = [ordered]@{
    'Screen' = "$($gpu.CurrentHorizontalResolution)x$($gpu.CurrentVerticalResolution) at $($gpu.CurrentRefreshRate) Hz"
    'Display scale' = "$([math]::Round((Get-ItemProperty 'HKCU:\Control Panel\Desktop\WindowMetrics').AppliedDPI / 0.96))%"
    'Windows' = "$($os.DisplayVersion) build $($os.CurrentBuild).$($os.UBR)"
    'GPU driver' = "$($gpu.DriverVersion)"
    'Defender real-time protection' = "$((Get-MpComputerStatus).RealTimeProtectionEnabled)"
    'GPU time limit (TdrDelay)' = "$((Get-ItemProperty "$control\GraphicsDrivers").TdrDelay)"
    'Processor mitigations' = $mitigations
  }} | ConvertTo-Json -Compress
"""
FIXED = {
    "hypervisor": "The Windows hypervisor is on.",
    "hibernation": "Hibernation is on.",
    "search": "Windows Search is on.",
    "game_bar": "Game Bar is running.",
    "capture": "Game Bar's recording is on.",
    "ds4windows": "DS4Windows is running.",
    "game_logs": "The GPU driver records game logs.",
}


def query(run=subprocess.run) -> dict:
    """Windows' answers, or {} when PowerShell gives none."""
    try:
        out = run(powershell_argv(_QUERY), capture_output=True, text=True, timeout=60, creationflags=NO_WINDOW).stdout
        found = json.loads(out or "")
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def desktop(mode: str, scale: str) -> dict[str, str]:
    """A line for the screen's size and one for its scale, by their names, when they are not the ones of a series. What
    Windows does not say is left to the comparison with the last series."""
    wrong = {}
    if re.match(r"\d+x\d+ ", mode) and mode.partition(" at ")[0] != DESKTOP:
        wrong["Screen"] = f"Screen is {mode}. It must be {DESKTOP}."
    if re.fullmatch(r"[1-9]\d*%", scale) and scale != SCALE:
        wrong["Display scale"] = f"Display scale is {scale}. It must be {SCALE}."
    return wrong


def driver(lines: list[str]) -> dict[str, str] | None:
    """The settings of the GPU driver that somebody changed, from its tool's snapshot; None when there is none."""
    try:
        items = json.loads("".join(lines))["items"]
        return {DRIVER + item["name"]: str(item["override"]["value"]) for item in items
                if item["kind"] == "setting" and item["override"]["status"] == "ok"}
    except (ValueError, KeyError, TypeError):
        return None


def vkpeak(run=subprocess.run) -> float | None:
    """The GPU's speed in GFLOPS, in 8 s: the CUs that work x 0.128 x the clock in MHz. None when vkpeak gives none."""
    tools = suite_data(SUITE) / "tools"                 # where Win Quickfix puts it
    program = shutil.which("vkpeak.exe") or next((str(path) for path in sorted(tools.rglob("vkpeak.exe"))), "")
    if not program:
        return None
    try:
        with outside_bundle():
            out = run([program, "0", "fp32-scalar"], capture_output=True, text=True, timeout=60, creationflags=NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"fp32-scalar\s*=\s*([\d.]+)", out or "")
    return float(found[1]) if found and float(found[1]) > 0 else None


def excluded(game: Path, exclusions: list[str]) -> bool:
    """Whether Defender leaves the folder *game* alone: it or a folder above it is in the list."""
    place = os.path.normcase(str(game))
    return any(place == entry or place.startswith(entry + os.sep)
               for entry in (os.path.normcase(line.rstrip("\\/")) for line in exclusions) if entry)


class Baseline:
    """Tests give functions of their own for what touches Windows."""

    def __init__(self, folder: Path, ask: Callable[[], dict] = query, tool: DriverTool | None = None,
                 speed: Callable[[], float | None] = vkpeak) -> None:
        self.folder, self.file, self.ask, self.tool, self.speed = folder, folder / STATE, ask, tool or DriverTool(), speed
        self.now: dict[str, str] = {}                   # what check() found last, for remember()
        self.shown: tuple[str, str] | None = None       # a change of Defender that stopped a series once

    def check(self, boot: str | None = None) -> list[str]:
        """A line for each setting that is not right. None means that a series can start. With *boot*, this start of
        Windows, the GPU's speed too."""
        found, changed = self.ask(), driver(self.tool.lines("state", "snapshot"))
        kept = found.get("keep")
        if not isinstance(kept, dict):
            return [UNREAD]
        wrong = [text for key, text in FIXED.items() if found.get(key) is not True]
        self.now, last = {name: str(value) for name, value in kept.items()}, _read(self.file)
        desk = desktop(self.now.get("Screen", ""), self.now.get("Display scale", ""))
        wrong += desk.values()
        # One that a newer app looks at has nothing to compare, and the desktop is named once
        names = [name for name in self.now if name in last and name not in desk]
        if changed is None:
            wrong.append(UNREAD_DRIVER)
        else:
            self.now.update(changed)
            if last:
                names += dict.fromkeys(name for name in [*last, *changed] if name.startswith(DRIVER))
        for name in names:
            before, now = last.get(name, "factory value"), self.now.get(name, "factory value")
            if before != now:
                wrong.append(f"{name} is {now}. In the last series: {before}.")
        return wrong + (self._speed(boot, last.get(SPEED, "")) if boot is not None else [])

    def _speed(self, boot: str, last: str) -> list[str]:
        """Only a speed that is right is kept for the rest of this start, so one that was put right is measured again."""
        measured = _read(self.folder / SPEED_STATE)
        speed = float(measured[SPEED]) if boot and measured.get("boot") == boot and SPEED in measured else self.speed()
        if speed is None:
            return [NO_VKPEAK]
        self.now[SPEED] = f"{speed:.0f}"
        if last and abs(speed / float(last) - 1) > SPEED_OFF:
            return [f"The GPU's speed is {speed:.0f} GFLOPS. In the last series: {last}."]
        self.now[SPEED] = last or self.now[SPEED]       # the first one stays, so small steps never add up
        _write(self.folder / SPEED_STATE, {"boot": boot, SPEED: str(speed)})
        return []

    def defender(self, title: str, game: Path, exclusions: list[str]) -> str:
        """Why the series of *title* stops: Defender checks the game's files and did not in its last series, or the other way
        around. Only an administrator sees that, so it comes after the question. The next Play goes on with it."""
        name, now = f"Defender and {title}", "excluded" if excluded(game, exclusions) else "not excluded"
        before = _read(self.file).get(name, now)
        if before != now and self.shown != (name, now):
            self.shown = name, now
            return f"Windows Defender: {title} is {now}. In its last series it was {before}. Play again to start with this."
        self.now[name] = now
        return ""

    def remember(self) -> list[str]:
        """A series starts with what check() found: the next one is compared with it. A line for the log."""
        if not self.now:
            return []
        kept = {name: value for name, value in _read(self.file).items() if not name.startswith(DRIVER)}
        _write(self.file, {**kept, **self.now})
        return ["Settings: " + ", ".join(f"{name} {value}" for name, value in self.now.items())]


def _read(path: Path) -> dict[str, str]:
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(name): str(value) for name, value in found.items()} if isinstance(found, dict) else {}


def _write(path: Path, values: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(values, indent=1), encoding="utf-8")
