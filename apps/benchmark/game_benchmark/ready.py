# SPDX-License-Identifier: GPL-3.0-or-later
"""The board made ready for a series, and put back after it (owner, 20-12-2026: the steps of their game-test-prep script). The
question before a series has a row for each step that is open, and only a checked one is done. What to put back is in a
file, so an app that closed or a board that restarted puts it back at its next start. The services and the updaters are
core's pauses."""

from __future__ import annotations

import json
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from bc250_core import flight, instance, pauses, processes, programs
from bc250_core.full.before import RECORDER
from bc250_core.platform import NO_WINDOW, SUITE
from bc250_core.programs import Program

WSL, PLAN, TRANSPARENCY, WIDGETS = "wsl", "power-plan", "transparency", "widgets"
HIGH = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"           # Windows' own High performance plan
THEME = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
WIDGET_PROGRAMS = ("widgets.exe", "widgetboard.exe", "widgetservice.exe")
WSL_PROGRAMS = ("vmmemwsl", "vmmemwsl.exe")
# The portal closes on request, and an app that was opened from it stays (owner, 20-12-2026)
PORTAL, PORTAL_NAME, PORTAL_PROGRAM = SUITE, "BC250 Windows Suite", "windows-suite.exe"
STATE = "ready.json"                                    # in the app's folder
BACK = "Back after the series"
EXCLUSIONS, END = "defender.txt", "end"                 # in the app's folder: what Defender leaves alone, and its last line
EXCLUSIONS_WAIT = 30                                    # s for Windows to write it
# Only an administrator sees them, so this goes along with the question for the services. CreateNew never writes over a file.
_EXCLUSIONS = ("$p=Get-MpPreference -ErrorAction Stop;$f=[IO.File]::Open('{file}','CreateNew');$w=New-Object IO.StreamWriter $f;"
               "@($p.ExclusionPath)+@($p.ExclusionProcess)+'" + END + "'|ForEach-Object{{$w.WriteLine($_)}};$w.Close()")
_GUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.IGNORECASE)


def _run(*command: str) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=60,
                              creationflags=NO_WINDOW).stdout or ""
    except (OSError, subprocess.SubprocessError):
        return ""


def transparency() -> int | None:
    """1 while Windows draws its transparency effects; None when it does not say."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME) as key:  # type: ignore[attr-defined]
            return int(winreg.QueryValueEx(key, "EnableTransparency")[0])  # type: ignore[attr-defined]
    except (ImportError, OSError, ValueError):
        return None


def set_transparency(value: int) -> None:
    import ctypes
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME, 0, winreg.KEY_SET_VALUE) as key:  # type: ignore[attr-defined]
        winreg.SetValueEx(key, "EnableTransparency", 0, winreg.REG_DWORD, value)  # type: ignore[attr-defined]
    # Every window hears of it: WM_SETTINGCHANGE, without waiting for one that hangs
    ctypes.WinDLL("user32").SendMessageTimeoutW(0xFFFF, 0x001A, 0, ctypes.c_wchar_p("ImmersiveColorSet"), 2, 1000,  # type: ignore[attr-defined]
                                                None)


class Ready:
    """Tests give functions of their own for what touches Windows."""

    def __init__(self, folder: Path, run: Callable[..., str] = _run, effects: Callable[[], int | None] = transparency,
                 set_effects: Callable[[int], None] = set_transparency,
                 administrator: Callable[[str], None] = pauses.as_administrator,
                 services: Callable[[], list[str]] = programs.services,
                 updaters: Callable[[], list[str]] = pauses.makers,
                 listed: Callable[[], list[processes.Detail]] = processes.details,
                 end: Callable[[list[int]], object] = processes.end,
                 ask: Callable[[str, str], str | None] = instance.ask) -> None:
        self.folder, self.run, self.effects, self.set_effects = folder, run, effects, set_effects
        self.listed, self.end, self.ask = listed, end, ask
        self.pauses = pauses.Pauses(folder, administrator, services, updaters, windows_update=True)

    def plan(self) -> str:
        found = _GUID.search(self.run("powercfg", "/getactivescheme"))
        return found[0].lower() if found else ""

    def _pids(self, names: tuple[str, ...]) -> list[int]:
        return [detail.pid for detail in self.listed() if detail.name.lower() in names]

    def rows(self) -> list[Program]:
        """The steps that are open. One with closes is checked at every series: without it the series does not compare.
        The portal is not checked while it is busy, and stays open then."""
        found = []
        busy = {"yes": True, "no": False}.get(self.ask(PORTAL, instance.BUSY) or "")
        if busy is not None:
            found.append(Program(PORTAL, f"Close {PORTAL_NAME}", not busy,
                                 note="Busy with an install or a download" if busy else "Open it again after the series"))
        if self._pids(WSL_PROGRAMS):
            found.append(Program(WSL, "Shut down WSL (Linux)", False, note="What runs in it stops"))
        if self.plan() not in ("", HIGH):
            found.append(Program(PLAN, "Set the power plan to High performance", True, note=BACK))
        if self.effects() == 1:
            found.append(Program(TRANSPARENCY, "Turn off transparency effects", True, note=BACK))
        if self._pids(WIDGET_PROGRAMS):
            found.append(Program(WIDGETS, "Close Widgets", True, note="Opens again by itself"))
        return found + [replace(row, closes=True) for row in self.pauses.rows(f"Asks for an administrator. {BACK}")]

    def undone(self, keys: set[str]) -> list[str]:
        """The steps of *keys* that prepare() could not do. Widgets may open again by itself, and the portal
        may take a moment to close. Nobody but an administrator
        sees the updaters' tasks, so they count as paused when Windows let the app ask for it. Windows Update it does see."""
        asked = (self.folder / pauses.WAITING).is_file()
        return [row.name for row in self.rows() if row.key in keys and row.key not in (WIDGETS, PORTAL)
                and not (row.key == pauses.UPDATERS and asked and not self.pauses.updating())]

    # --- Before and after a series -------------------------------------------------------------------------------

    def _state(self) -> dict:
        try:
            found = json.loads((self.folder / STATE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return found if isinstance(found, dict) else {}

    def _keep(self, state: dict) -> None:
        path = self.folder / STATE
        if state:
            self.folder.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(state), encoding="utf-8")
        else:
            path.unlink(missing_ok=True)

    def prepare(self, keys: set[str]) -> list[str]:
        """Does the steps of *keys*, and gives a line for the log of each. What to put back is kept before it changes."""
        state, lines = self._state(), []
        if PORTAL in keys:
            lines.append(f"{PORTAL_NAME} closed" if self.ask(PORTAL, instance.QUIT) == "yes" else
                         f"{PORTAL_NAME} is busy, so it stays open")
        if RECORDER in keys and (again := flight.stop()):
            state["recorder"] = again
            self._keep(state)
            lines.append("Nexus Flight Recorder stopped")
        if WSL in keys:
            self.run("wsl", "--shutdown")
            lines.append("WSL is still running" if self._pids(WSL_PROGRAMS) else "WSL shut down")
        if PLAN in keys and (plan := self.plan()) not in ("", HIGH):
            state.setdefault("plan", plan)
            self._keep(state)
            self.run("powercfg", "/setactive", HIGH)
            lines.append("Power plan: High performance" if self.plan() == HIGH else "The power plan did not change")
        if TRANSPARENCY in keys and (effects := self.effects()) is not None:
            state.setdefault("transparency", effects)
            self._keep(state)
            self.set_effects(0)
            lines.append("Transparency effects off")
        if WIDGETS in keys:
            self.end(self._pids(WIDGET_PROGRAMS))
            lines.append("Widgets closed")
        (self.folder / EXCLUSIONS).unlink(missing_ok=True)
        place = str(self.folder / EXCLUSIONS).replace("'", "''")
        return lines + self.pauses.stop(keys, first=_EXCLUSIONS.format(file=place))

    def exclusions(self, wait: float = EXCLUSIONS_WAIT) -> list[str] | None:
        """What Windows Defender leaves alone, as prepare() let the administrator write it; None when it was not asked or
        Windows did not say."""
        path, until = self.folder / EXCLUSIONS, time.monotonic() + wait
        while (self.folder / pauses.WAITING).is_file():
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                lines = []
            if lines[-1:] == [END]:
                path.unlink(missing_ok=True)
                return [line for line in lines[:-1] if line]
            if time.monotonic() >= until:
                break
            time.sleep(0.2)
        return None

    def restore(self) -> None:
        """Puts back what prepare() changed. Nothing to put back is fine, and so is a second time."""
        self.pauses.back()
        state = self._state()
        if plan := _GUID.fullmatch(str(state.get("plan", ""))):
            self.run("powercfg", "/setactive", plan[0])
        if state.get("transparency") == 1:
            self.set_effects(1)
        if state.get("recorder") and not flight.runs():
            flight.start(str(state["recorder"]))
        self._keep({})
