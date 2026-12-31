# SPDX-License-Identifier: GPL-3.0-or-later
"""The driver's own settings the app can change: the GPU clock limit, the CUs and the fan (owner, 31-12-2026). The driver
reads them when it starts, so a change counts after the next restart of Windows.

The driver's own tool, bc250kmd_cli.exe, reads and writes them. Reading needs no administrator. Writing does, so the
window starts a second copy of the app for it (core's elevated.py), and that copy runs apply(). It writes down first
what was set, for Undo, and what this start of Windows runs with. Both are in HKLM, where only an administrator writes:
the elevated copy trusts what it finds there.

The CUs are 24, or the ones this board already ran with: the driver keeps in CuDisableWgp which ones stay off. The app
never chooses CUs itself."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core import applog

CLOCK, CUS, FAN, UNDO = "clock", "cus", "fan", "undo"
NAMES = ("DpmMaxMHz", "CuDisableWgp", "CuMode", "FanProfile", "FanMode")    # in the order they are written
IDLE, POWER, OVERCLOCK, CPU_HEAT = "DpmIdleMHz", "DpmPowerCapW", "OcTier", "CpuTempC"
SHOWN = (IDLE, POWER, OVERCLOCK, CPU_HEAT)  # the app shows these and never writes them (owner, 31-12-2026)
TIERS = {None: "Off", 0: "Off", 1: "Air cooling", 2: "Liquid cooling"}
CPU_CELSIUS = 87                            # what the driver takes when nobody set CpuTempC
CLOCKS = tuple(range(2000, 999, -50))       # MHz. The driver takes more only with its overclock setting
BIOS_CURVE = "bios"
FANS = {BIOS_CURVE: "BIOS curve", "quiet": "Quiet", "standard": "Standard", "performance": "Performance"}
PROFILES = {"standard": 1, "quiet": 2, "performance": 3}                    # FanProfile. 0 is a curve of the user's own
STOCK_CUS, ALL_CUS = 24, 40                 # the two values of CuMode. CuDisableWgp has a bit for each two CUs that stay off
KEY = r"SOFTWARE\bc250-windows-suite\win-gpu-driver"                        # HKLM
RUNNING = KEY + r"\Running"                 # volatile: Windows forgets it at a restart, as the driver starts again
TOOL_SECONDS = 20
DONE, BAD_REQUEST, NOT_READ, NOT_KEPT, NOT_SET, NOT_BACK = 0, 2, 3, 4, 5, 6 # the elevated copy's exit codes
WORDS = {BAD_REQUEST: "The app was asked for a value it does not know.",
         NOT_READ: "The driver did not say what is set now.",
         NOT_KEPT: "Windows did not keep what was set before, so nothing was changed.",
         NOT_SET: "The driver did not take the value. What was set before is back.",
         NOT_BACK: "The driver did not take the value, and what was set before could not be put back."}


@dataclass(frozen=True)
class Settings:
    own: dict[str, int | None] = field(default_factory=dict)                # what someone set; None: the driver's own value
    values: dict[str, int | None] = field(default_factory=dict)             # what the driver takes at its next start
    shown: dict[str, int | None] = field(default_factory=dict)              # SHOWN, those this driver has


# --- What the values mean ------------------------------------------------------------------------------------

def cus(values: dict[str, int | None]) -> int:
    if values.get("CuMode") != ALL_CUS:
        return STOCK_CUS
    return ALL_CUS - 2 * (values.get("CuDisableWgp") or 0).bit_count()


def fan(values: dict[str, int | None]) -> str:
    if values.get("FanMode") == 0:
        return FANS[BIOS_CURVE]
    return {number: FANS[name] for name, number in PROFILES.items()}.get(values.get("FanProfile"), "Own curve")


def words(what: str, values: dict[str, int | None]) -> str:
    """The value of one setting, as the window shows it."""
    if what == CLOCK:
        return f"{values.get('DpmMaxMHz')} MHz"
    return f"{cus(values)} Compute Units" if what == CUS else fan(values)


def shown_words(name: str, shown: dict[str, int | None]) -> str:
    """The value of one of SHOWN. A dash when this driver does not have the setting."""
    if name not in shown:
        return "—"
    value = shown[name]
    if name == OVERCLOCK:
        return TIERS.get(value, "—")
    if name == CPU_HEAT:
        return f"{value or CPU_CELSIUS} °C"
    return f"{value} {'MHz' if name == IDLE else 'W'}" if value else "Off"


def cu_choices(now: Settings) -> tuple[int, ...]:
    """24, and the number this board already ran with. After a change to 24 the driver still has CuDisableWgp."""
    known = now.own.get("CuDisableWgp") is not None or now.values.get("CuMode") == ALL_CUS
    return (cus({**now.values, "CuMode": ALL_CUS}), STOCK_CUS) if known else (STOCK_CUS,)


def plan(what: str, value: str, now: Settings) -> dict[str, int | None] | None:
    """The driver's settings that *value* needs, or None for a value the app does not offer."""
    if what == CLOCK and value in {str(clock) for clock in CLOCKS}:
        return {"DpmMaxMHz": int(value)}
    if what == CUS and value in {str(number) for number in cu_choices(now)}:
        return {"CuMode": STOCK_CUS if value == str(STOCK_CUS) else ALL_CUS}
    if what == FAN and value == BIOS_CURVE:
        return {"FanMode": 0}
    if what == FAN and value in PROFILES:
        return {"FanProfile": PROFILES[value], "FanMode": 1}
    return None


def waiting(now: Settings, running: dict[str, int | None]) -> list[str]:
    """What changes at the next restart, in words."""
    return [words(what, now.values) for what in (CLOCK, CUS, FAN)
            if running and words(what, now.values) != words(what, running)]


# --- The driver's tool ---------------------------------------------------------------------------------------

def tool() -> Path:
    """From the registry and not from the environment, which any program of the user can change."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion", 0,
                        winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
        return Path(winreg.QueryValueEx(key, "ProgramFilesDir")[0]) / "amdgpu-wddm" / "tools" / "bc250kmd_cli.exe"


def run(*arguments: str) -> str:
    """What the tool prints. OSError when it is not there, hangs or says no."""
    try:
        done = subprocess.run([str(tool()), "state", *arguments], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=TOOL_SECONDS, stdin=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as error:
        raise OSError(f"the driver's tool gave no answer in {TOOL_SECONDS} seconds") from error
    if done.returncode:
        raise OSError(f"the driver's tool ended with code {done.returncode}")
    return done.stdout


def read(ask: Callable[..., str] = run) -> Settings:
    """What is set now, in one call. OSError when the driver does not say."""
    try:
        items = {item["name"]: item for item in json.loads(ask("snapshot"))["items"]
                 if item["name"] in NAMES + SHOWN and not item["path"] and item["kind"] == "setting"}
        parts = [{name: items[name][part]["value"] if items[name][part]["status"] == "ok" else None for name in NAMES}
                 for part in ("override", "effective")]
        shown = {name: items[name]["effective"]["value"] if items[name]["effective"]["status"] == "ok" else None
                 for name in SHOWN if name in items}
    except (ValueError, KeyError, TypeError) as error:
        raise OSError("the driver's tool gave an answer the app does not know") from error
    return Settings(*parts, shown)


def write(values: dict[str, int | None], ask: Callable[..., str] = run) -> None:
    for name in NAMES:
        if name in values:
            ask("clear", name) if values[name] is None else ask("set", name, str(values[name]))


# --- What the app writes down --------------------------------------------------------------------------------

def _load(path: str, name: str) -> dict:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            found = json.loads(winreg.QueryValueEx(key, name)[0])
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError) as error:
        applog.unreadable(f"The value {name}", error)
        return {}
    good = isinstance(found, dict) and all(one in NAMES and (value is None or type(value) is int)
                                           for one, value in found.items())
    return found if good else {}


def _volatile_key() -> None:
    """Makes RUNNING, a key that is gone after a restart. winreg has no way to ask for that."""
    import ctypes
    from ctypes import wintypes as w
    create = ctypes.WinDLL("advapi32").RegCreateKeyExW
    create.argtypes = [w.HKEY, w.LPCWSTR, w.DWORD, w.LPWSTR, w.DWORD, w.DWORD, ctypes.c_void_p,
                       ctypes.POINTER(w.HKEY), ctypes.POINTER(w.DWORD)]
    handle = w.HKEY()
    # HKEY_LOCAL_MACHINE, REG_OPTION_VOLATILE, KEY_SET_VALUE | KEY_WOW64_64KEY
    code = create(w.HKEY(0x80000002), RUNNING, 0, None, 1, 0x0102, None, ctypes.byref(handle), None)
    if code:
        raise ctypes.WinError(code)
    ctypes.WinDLL("advapi32").RegCloseKey(handle)


class Records:
    """What the app keeps between two starts of it: what Undo puts back, and what this start of Windows runs with."""

    def undo(self) -> dict[str, int | None]:
        return _load(KEY, "Undo")

    def running(self) -> dict[str, int | None]:
        """Empty while nothing changed since Windows started: then what is set is what runs."""
        return _load(RUNNING, "Values")

    def keep_running(self, values: dict[str, int | None]) -> None:
        import winreg
        winreg.CloseKey(winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, KEY, 0,
                                           winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY))
        _volatile_key()
        self._save(RUNNING, "Values", values)

    def keep_undo(self, own: dict[str, int | None]) -> None:
        self._save(KEY, "Undo", own)

    @staticmethod
    def _save(path: str, name: str, values: dict[str, int | None]) -> None:
        """Without *values* the value goes."""
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as key:
            if values:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, json.dumps(values))
            else:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass


# --- The elevated copy ---------------------------------------------------------------------------------------

def _failed(what: str, error: OSError) -> None:
    """Nobody sees what the elevated copy prints, so the reason is in the app's log."""
    print(error, file=sys.stderr)
    applog.result(f"{what}: {error.strerror or error}.", logging.ERROR)


def apply(what: str, value: str = "", ask: Callable[..., str] = run, records: Records | None = None) -> int:
    """What the elevated copy does: one setting, or Undo of the last one. Returns the exit code."""
    records = records or Records()
    try:
        now = read(ask)
    except OSError as error:
        _failed("The driver's settings could not be read", error)
        return NOT_READ
    old_undo = records.undo()
    wanted = old_undo if what == UNDO else plan(what, value, now)
    if not wanted:
        return BAD_REQUEST
    before = {name: now.own[name] for name in wanted}
    try:
        if not records.running():
            records.keep_running(now.values)
        if what != UNDO:
            records.keep_undo(before)
    except OSError as error:
        _failed("Windows did not keep what was set before", error)
        return NOT_KEPT
    try:
        write(wanted, ask)
        own = read(ask).own
        if any(own[name] != wanted[name] for name in wanted):
            raise OSError("the driver holds another value")
        if what == UNDO:
            records.keep_undo({})
    except OSError as error:
        _failed("The driver did not take the setting", error)
        try:
            write(before, ask)
            records.keep_undo(old_undo)
        except OSError as again:
            _failed("What was set before could not be put back", again)
            return NOT_BACK
        return NOT_SET
    return DONE
