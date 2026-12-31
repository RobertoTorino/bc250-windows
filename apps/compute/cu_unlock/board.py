# SPDX-License-Identifier: GPL-3.0-or-later
"""What the GPU's driver says about the Compute Units (CUs): whether the board is stock or unlocked. Read only.

The driver's own tool, bc250kmd_cli.exe, answers without an administrator. CuModeLastApplied is what the driver put on when
Windows started: 24 for a stock board, 40 for an unlocked one. In that mode CuDisableWgp has a bit for each WGP that stays
off, 5 bits for each row."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .results import Masks

STOCK, UNLOCKED = 24, 40
TOOL_SECONDS = 20


@dataclass(frozen=True)
class Board:
    unlocked: bool
    masks: Masks | None = None              # what is on. None for a stock board: only the results file says which 24


def tool() -> Path:
    """From the registry and not from the environment, which any program of the user can change."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion", 0,
                        winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
        return Path(winreg.QueryValueEx(key, "ProgramFilesDir")[0]) / "amdgpu-wddm" / "tools" / "bc250kmd_cli.exe"


def ask() -> str:
    """The driver's settings and records. OSError when the tool is not there, hangs or says no."""
    try:
        done = subprocess.run([str(tool()), "state", "snapshot"], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=TOOL_SECONDS, stdin=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as error:
        raise OSError(f"the driver's tool gave no answer in {TOOL_SECONDS} seconds") from error
    if done.returncode:
        raise OSError(f"the driver's tool ended with code {done.returncode}")
    return done.stdout


def read(answer: Callable[[], str] = ask) -> Board:
    """OSError when the driver does not say."""
    try:
        items = {item["name"]: item for item in json.loads(answer())["items"] if not item["path"]}

        def value(name: str, part: str) -> int | None:
            found = items[name][part]
            return found["value"] if found["status"] == "ok" else None
        mode, off = value("CuModeLastApplied", "record"), value("CuDisableWgp", "effective") or 0
    except (ValueError, KeyError, TypeError) as error:
        raise OSError("the driver's tool gave an answer the app does not know") from error
    if mode == STOCK:
        return Board(False)
    if mode == UNLOCKED:
        return Board(True, tuple(31 & ~(off >> 5 * row) for row in range(4)))
    raise OSError("the driver did not say how many Compute Units it put on")
