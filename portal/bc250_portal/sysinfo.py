# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal's system information (owner, 20-10-2026): the board, BIOS, CPU, GPU, memory, drives, displays, audio,
network, USB devices, input devices (owner, 26-10-2026) and OS, as Windows reports them, in the window the Sys info
symbol opens. Everything is read when the window opens, with one question to Windows' own management service (CIM,
through PowerShell), without administrator rights; what a system does not report is left out. There is no Sensors
section: Windows' thermal zones (MSAcpi_ThermalZoneTemperature) answered nothing on the BC-250 (02-12-2026).

Nothing personal is shown: no host or user name, no serial number, no MAC or IP address. A device's ID as Windows has
it ends in a number of that one device, so only its vendor and product numbers leave PowerShell. The text can go
into an issue as it is."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from bc250_core import applog
from bc250_core.platform import NO_WINDOW, WINDOWS, powershell_argv, powershell_env

PLACEHOLDERS = {"", "default string", "to be filled by o.e.m.", "not specified", "system product name",
                "system manufacturer", "none", "unknown"}
QUERY_TIMEOUT = 60                      # seconds: the question takes about four on a BC-250
ADAPTER_RAM_LIMIT = 2**32 - 1           # Win32_VideoController's AdapterRAM is 32 bits: this says "4 GiB or more"
GENERIC_USB = ("USB Composite Device", "USB Input Device", "USB Root Hub", "Generic USB Hub")
Mode = tuple[int, int, float, float]    # a screen in use, as Qt reports it: width, height (pixels), refresh (Hz), scale
# What is asked of Windows, as JSON. Dates and IDs are cut down here, so nothing of one device or one user leaves it.
QUERY = r"""
$ErrorActionPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'
function Rows($class, $props) { @(Get-CimInstance -ClassName $class | Select-Object -Property $props) }
function Ids($id) { if ($id -match 'VEN_([0-9A-F]{4})&DEV_([0-9A-F]{4})') { "$($Matches[1]):$($Matches[2])" } else { '' } }
$bios = @(Get-CimInstance Win32_BIOS | ForEach-Object { [pscustomobject]@{ Version = $_.SMBIOSBIOSVersion
    Vendor = $_.Manufacturer; Date = $(if ($_.ReleaseDate) { $_.ReleaseDate.ToString('MM/dd/yyyy') } else { '' }) } })
$secure = ''
try { $secure = $(if (Confirm-SecureBootUEFI -ErrorAction Stop) { 'on' } else { 'off' }) } catch { $secure = '' }
$gpu = @(Get-CimInstance Win32_VideoController | ForEach-Object { [pscustomobject]@{ Name = $_.Name
    Processor = $_.VideoProcessor; Driver = $_.DriverVersion; Memory = $_.AdapterRAM; Ids = (Ids $_.PNPDeviceID) } })
$net = @(Get-CimInstance Win32_NetworkAdapter | Where-Object { $_.PhysicalAdapter } | ForEach-Object {
    [pscustomobject]@{ Name = $_.Name; Speed = $_.Speed; Enabled = $_.NetEnabled; Ids = (Ids $_.PNPDeviceID) } })
$usb = @(Get-CimInstance Win32_PnPEntity | Where-Object { $_.PNPDeviceID -match '^USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})' } |
    ForEach-Object { [pscustomobject]@{ Name = $_.Name; Ids = "$($Matches[1]):$($Matches[2])" } })
$monitors = @(Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorID | Where-Object { $_.Active } | ForEach-Object {
    [pscustomobject]@{ Name = -join ($_.UserFriendlyName | Where-Object { $_ } | ForEach-Object { [char]$_ }) } })
[ordered]@{
  board = Rows Win32_BaseBoard Manufacturer, Product, Version
  system = Rows Win32_ComputerSystem Manufacturer, Model, TotalPhysicalMemory
  bios = $bios
  firmware = $env:firmware_type
  secure_boot = $secure
  cpu = Rows Win32_Processor Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, CurrentClockSpeed
  gpu = $gpu
  os = Rows Win32_OperatingSystem Caption, Version, OSArchitecture
  pagefile = Rows Win32_PageFileUsage AllocatedBaseSize
  dimms = Rows Win32_PhysicalMemory Capacity
  disks = @(Get-PhysicalDisk | Select-Object FriendlyName, MediaType, BusType, Size)
  monitors = $monitors
  sound = Rows Win32_SoundDevice Name
  net = $net
  usb = $usb
  keyboards = Rows Win32_Keyboard Description
  pointers = Rows Win32_PointingDevice Name
} | ConvertTo-Json -Depth 4 -Compress
"""

Section = tuple[str, list[tuple[str, str]]]
Run = Callable[..., subprocess.CompletedProcess]


def query(run: Run | None = None) -> dict:
    """What Windows reports, as QUERY asks it; {} off Windows and when PowerShell or its answer fails."""
    if not WINDOWS and run is None:
        return {}
    try:
        done = (run or subprocess.run)(powershell_argv(QUERY), capture_output=True, text=True, timeout=QUERY_TIMEOUT,
                                       creationflags=NO_WINDOW, env=powershell_env())
        found = json.loads(done.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        # not exc itself: a time limit's text holds the whole script
        applog.once(f"Windows did not report the system's parts ({type(exc).__name__}).")
        return {}
    return found if isinstance(found, dict) else {}


def _rows(data: dict, key: str) -> list[dict]:
    """The objects under *key*: PowerShell writes a list of one as the object itself, and none as null."""
    found = data.get(key)
    return [row for row in (found if isinstance(found, list) else [found]) if isinstance(row, dict)]


def _text(value: object) -> str:
    return " ".join(str(value).split()) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""


def _number(value: object) -> float:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0


def _real(*values: object) -> str:
    """The values that say something, joined: the firmware's placeholders ("Default string") left out."""
    return " ".join(v for v in map(_text, values) if v.lower() not in PLACEHOLDERS)


def _size(n_bytes: float) -> str:
    for unit, scale in (("TB", 1e12), ("GB", 1e9), ("MB", 1e6)):
        if n_bytes >= scale:
            return f"{n_bytes / scale:.1f} {unit}".replace(".0 ", " ")
    return f"{n_bytes:.0f} B"


def _gib(n_bytes: float) -> str:
    return f"{n_bytes / 2**30:.1f} GiB".replace(".0 ", " ")


def _numbered(title: str, values: list[str]) -> list[tuple[str, str]]:
    """A row each: "Card" for one, "Card 1", "Card 2" for more."""
    return [(title if len(values) == 1 else f"{title} {n}", value) for n, value in enumerate(values, 1)]


def board(data: dict) -> Section:
    rows = [("Board", _real(b.get("Manufacturer"), b.get("Product"), b.get("Version"))) for b in _rows(data, "board")]
    rows += [("Product", _real(s.get("Manufacturer"), s.get("Model"))) for s in _rows(data, "system")]
    return "Board", rows


def bios(data: dict) -> Section:
    rows: list[tuple[str, str]] = []
    for found in _rows(data, "bios"):
        rows += [("Version", _real(found.get("Version"))), ("Vendor", _real(found.get("Vendor"))),
                 ("Date", _real(found.get("Date")))]
    firmware = _text(data.get("firmware"))
    rows.append(("Boot", {"uefi": "UEFI", "legacy": "Legacy BIOS"}.get(firmware.lower(), "")))
    rows.append(("Secure Boot", secure if (secure := _text(data.get("secure_boot"))) in ("on", "off") else ""))
    return "BIOS", rows


def cpu(data: dict) -> Section:
    rows: list[tuple[str, str]] = []
    for found in _rows(data, "cpu"):
        cores, threads = int(_number(found.get("NumberOfCores"))), int(_number(found.get("NumberOfLogicalProcessors")))
        top, now = _number(found.get("MaxClockSpeed")), _number(found.get("CurrentClockSpeed"))
        rows += [("Model", _real(found.get("Name"))),
                 ("Online", f"{cores} cores, {threads} threads" if cores and threads else ""),
                 ("Max clock", f"{top / 1e3:.2f} GHz" if top else ""),
                 ("Clock now", f"{now / 1e3:.2f} GHz" if now else "")]
    return "CPU", rows


def gpus(data: dict) -> list[Section]:
    """A section per display controller, in Windows' order."""
    found = _rows(data, "gpu")
    sections = []
    for n, gpu in enumerate(found, 1):
        memory = _number(gpu.get("Memory"))
        sections.append(("GPU" if len(found) == 1 else f"GPU {n}", [
            ("Model", _real(gpu.get("Name"))), ("Chip", _real(gpu.get("Processor"))),
            ("PCI ID", _text(gpu.get("Ids")).lower()), ("Driver", _real(gpu.get("Driver"))),
            # 32 bits hold no more than 4 GiB: at the limit the figure says nothing, so it is left out
            ("VRAM", _gib(memory) if 0 < memory < ADAPTER_RAM_LIMIT else "")]))
    return sections


def memory(data: dict) -> Section:
    rows: list[tuple[str, str]] = []
    usable = sum(_number(s.get("TotalPhysicalMemory")) for s in _rows(data, "system"))
    installed = sum(_number(d.get("Capacity")) for d in _rows(data, "dimms"))
    paging = sum(_number(p.get("AllocatedBaseSize")) for p in _rows(data, "pagefile")) * 2**20
    rows.append(("RAM", _gib(usable) if usable else ""))
    # What the firmware lists as installed: more than Windows can use where the GPU's memory comes out of it
    rows.append(("Installed", _gib(installed) if installed > usable else ""))
    rows.append(("Page file", _gib(paging) if paging else ""))
    return "Memory", rows


def drives(data: dict, home: Path) -> Section:
    values = []
    for disk in _rows(data, "disks"):
        bus, media, size = _real(disk.get("BusType")), _real(disk.get("MediaType")), _number(disk.get("Size"))
        kind = "NVMe" if bus == "NVMe" else "USB" if bus == "USB" else media if media in ("SSD", "HDD") else bus
        values.append(", ".join(v for v in (_real(disk.get("FriendlyName")) or "unknown model",
                                            " ".join(v for v in (_size(size) if size else "", kind) if v)) if v))
    rows = _numbered("Disk", values)
    try:
        usage = shutil.disk_usage(home)
    except OSError:
        usage = None
    if usage and usage.total:
        rows.append(("Home free", f"{_size(usage.free)} of {_size(usage.total)} ({usage.free / usage.total:.0%})"))
    return "Drives", rows


def mode_text(mode: Mode) -> str:
    """A screen in use: its resolution, refresh rate and scale."""
    width, height, hz, scale = mode
    return ", ".join(v for v in (f"{width} × {height}", f"{hz:.0f} Hz" if hz > 0 else "", f"scale {scale:.0%}") if v)


def displays(data: dict, in_use: dict[str, Mode] | None = None) -> Section:
    """The monitors Windows has in use, by name, then the screens the desktop shows now with their current mode.
    *in_use*: those screens by Qt's name for them (\\\\.\\DISPLAY1), from the portal's window."""
    rows = _numbered("Monitor", [_real(m.get("Name")) or "connected" for m in _rows(data, "monitors")])
    for name, mode in sorted((in_use or {}).items()):
        rows.append((f"{name.removeprefix(chr(92) * 2 + '.' + chr(92))} now", mode_text(mode)))
    return "Display", rows


def audio(data: dict) -> Section:
    return "Audio", _numbered("Card", [v for v in (_real(s.get("Name")) for s in _rows(data, "sound")) if v])


def network(data: dict) -> Section:
    """The adapters Windows calls physical; one that is in use with its link speed."""
    values = []
    for adapter in _rows(data, "net"):
        speed = _number(adapter.get("Speed")) if adapter.get("Enabled") is True else 0
        link = f"{speed / 1e9:g} Gbit/s" if speed >= 1e9 else f"{speed / 1e6:g} Mbit/s" if speed else ""
        values.append(", ".join(v for v in (_real(adapter.get("Name")), _text(adapter.get("Ids")).lower(), link) if v))
    return "Network", _numbered("Adapter", [v for v in values if v])


def usb(data: dict) -> Section:
    """Each USB device once, by its vendor and product numbers, with the name that says most: Windows lists a device
    with several functions once for each."""
    names: dict[str, str] = {}
    for device in _rows(data, "usb"):
        ids, name = _text(device.get("Ids")).lower(), _real(device.get("Name"))
        if ids and (ids not in names or (names[ids] in GENERIC_USB and name not in GENERIC_USB)):
            names[ids] = name
    return "USB", [(ids, name or "unknown device") for ids, name in names.items()]


def inputs(data: dict) -> Section:
    rows = _numbered("Keyboard", [v for v in (_real(k.get("Description")) for k in _rows(data, "keyboards")) if v])
    return "Input", rows + _numbered("Pointer", [v for v in (_real(p.get("Name")) for p in _rows(data, "pointers")) if v])


def os_version(data: dict) -> Section:
    rows: list[tuple[str, str]] = []
    for found in _rows(data, "os"):
        rows += [("System", _real(found.get("Caption"))), ("Version", _real(found.get("Version"))),
                 ("Architecture", _real(found.get("OSArchitecture")))]
    return "OS", rows or [("System", " ".join(v for v in (platform.system(), platform.release()) if v))]


def collect(data: dict | None = None, home: Path | None = None,
            in_use: dict[str, Mode] | None = None) -> list[Section]:
    """Every section with the rows the system reports: one without any is left out. *data*: Windows' answer (asked
    now when None). *in_use*: see displays()."""
    data = query() if data is None else data
    sections = [board(data), bios(data), cpu(data), *gpus(data), memory(data), drives(data, home or Path.home()),
                displays(data, in_use), audio(data), network(data), usb(data), inputs(data), os_version(data)]
    shown = [(title, [(k, v) for k, v in rows if v.strip()]) for title, rows in sections]
    return [(title, rows) for title, rows in shown if rows]


def as_text(sections: list[Section]) -> str:
    """The sections as plain text, for the clipboard."""
    lines: list[str] = []
    for title, rows in sections:
        lines.append(title)
        lines.extend(f"  {key}: {value}" for key, value in rows)
    return "\n".join(lines)
