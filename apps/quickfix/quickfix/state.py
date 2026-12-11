# SPDX-License-Identifier: GPL-3.0-or-later
"""What the quickfixes read, as your own user. Quickfix: the optional tools of Win Board Test's tests and Win Core
Unlock, where the engine finds them (board-test.ps1's Find-Tool), and the script that installs them (install-tools.ps1,
beside the program)."""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

SUITE = "bc250-windows-suite"
SCRIPT = "install-tools.ps1"


@dataclass(frozen=True)
class Tool:
    command: str                # the program's name without .exe, as the tests look for it
    package: str                # what the installer installs
    used_by: str                # the tests that use it


@dataclass(frozen=True)
class Group:
    option: str                 # install-tools.ps1's option for it
    name: str
    what: str                   # how it is installed, in a few words
    tools: tuple[Tool, ...]


# The groups of install-tools.ps1, in its order (tests/test_state.py reads the script and keeps the two the same).
GROUPS: tuple[Group, ...] = (
    Group("-Bins", "Binaries", "The latest releases from their GitHub projects, checked against GitHub's SHA-256.", (
        Tool("memtest_vulkan", "memtest_vulkan", "41 (GPU load and a VRAM error check)"),
        Tool("vkpeak", "vkpeak", "42 (GPU score), 41 (GPU load, when memtest_vulkan is missing)"),
        Tool("PresentMon", "PresentMon", "Game details (a game's frame rate)"),
    )),
    Group("-SpeedTest", "Speed test", "Ookla's CLI. Running it accepts Ookla's license and privacy terms.", (
        Tool("speedtest", "Ookla speedtest", "44 (Internet Speed)"),
    )),
    Group("-StressNg", "stress-ng", "Cygwin's build, only its 12 files, checked against the SHA-512 Cygwin lists.", (
        Tool("stress-ng", "stress-ng", "no test: Win Core Unlock's load"),
    )),
    Group("-Prime95", "Prime95", "The latest release from mersenne.org, checked against the SHA-256 listed there.", (
        Tool("prime95", "Prime95", "no test: Win Core Unlock's longer burn-in (load tool prime95)"),
    )),
)
# Not installed here: vkcube comes with LunarG's Vulkan SDK, which has an installer and a license of its own.
VULKAN_SDK = Tool("vkcube", "Vulkan SDK", "60 (VKCube), 41 (light GPU load, the last resort)")
VULKAN_SDK_URL = "https://vulkan.lunarg.com/sdk/home#windows"
# Comes with the GPU driver's package, in its tools folder.
BUILT_IN = (Tool("vulkaninfo", "GPU driver", "47 (Vulkan feature matrix)"),)


def tools_dir(local: Path | None = None) -> Path:
    """%LOCALAPPDATA%\\bc250-windows-suite\\tools, where install-tools.ps1 puts the tools."""
    return (local or Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))) / SUITE / "tools"


def driver_tools(program_files: Path | None = None) -> Path:
    """The GPU driver's tools folder, where test 47 also looks for vulkaninfo."""
    return (program_files or Path(os.environ.get("ProgramFiles", r"C:\Program Files"))) / "amdgpu-wddm" / "tools"


def find_tool(command: str, folder: Path | None = None, path: str | None = None,
              program_files: Path | None = None) -> str:
    """Where the tests would find *command*: PATH, then anywhere under the tools folder (Find-Tool); vulkaninfo also in
    the driver's tools folder. "" when it is not there."""
    found = shutil.which(f"{command}.exe", path=path if path is not None else os.environ.get("PATH", ""))
    if found:
        return found
    folder = folder or tools_dir()
    if folder.is_dir():
        for candidate in sorted(folder.rglob(f"{command}.exe")):
            if candidate.is_file():
                return str(candidate)
    if command == "vulkaninfo":
        candidate = driver_tools(program_files) / "vulkaninfo.exe"
        if candidate.is_file():
            return str(candidate)
    return ""


def script(beside: Path | None = None) -> Path | None:
    """install-tools.ps1: beside the program in a release (PyInstaller's folder), else in the app's folder."""
    if beside:
        folders = [beside]
    else:
        folders = [Path(sys._MEIPASS)] if hasattr(sys, "_MEIPASS") else []
        folders.append(Path(__file__).resolve().parent.parent)
    for folder in folders:
        candidate = folder / SCRIPT
        if candidate.is_file():
            return candidate
    return None
