# SPDX-License-Identifier: GPL-3.0-or-later
"""The decision about every log the log check (coverage.py) finds on a board: read, or left out and why. The first one
that fits counts. A name is written as the check gives it: for a file its folder without the drive, with * for the user
and # for a number that differs from run to run. Decided on Windows on BC-250, 29-12-2026.

A line here says what the service does, it does not make it so: a log is read by sources.py, events.py or startlog.py."""

from __future__ import annotations

import re
from dataclasses import dataclass

WINDOWS, DRIVER, FILES = "windows", "driver", "files"


@dataclass(frozen=True, slots=True)
class Known:
    kind: str
    pattern: str                        # a regular expression for the whole name
    read: bool
    why: str

    def fits(self, name: str) -> bool:
        return re.fullmatch(self.pattern, name, re.IGNORECASE) is not None


_BROWSER = "a browser's own database, no log"
_SUITE = r"\\Users\\\*\\AppData\\Local\\bc250-windows-suite"
_DATA = r"\\ProgramData"

KNOWN: tuple[Known, ...] = (
    # --- Windows' event logs that events.py does not read ---
    Known(WINDOWS, r"tracing .+", False, "a trace for developers, thousands of events a second, and off in Windows"),
    Known(WINDOWS, r"\w+ Security", False, "about who signs in and who may do what, not about what goes wrong"),
    Known(WINDOWS, r"\w+ .*PowerShell.*", False, "whole scripts, thousands of lines a day. The errors are read from PowerShell's own log"),
    Known(WINDOWS, r"off .+", False, "off in Windows, so nothing is written. The service reads it by itself once it is on"),

    # --- The log settings in the GPU driver's files ---
    Known(DRIVER, r"GameLogUntil|AMDGPU_WDDM_GAMELOG|amdgpu-wddm\\logs\\games", True,
          "the driver's log per program, while Record in Win GPU Driver is on"),
    Known(DRIVER, r"AMDGPU_WDDM_LOG", False, "the same lines in a file of one's own choice, for the driver's developer"),
    Known(DRIVER, r"(?:MESA|LIBGL|ST|LP|GALLIUM|GALLIVM|RADV|VKD3D|VK_LOADER|VULKAN)_.*", False,
          "a setting for the driver's developer, off. What the driver says without it is in its log per program"),
    Known(DRIVER, r"PIPELINE_LIBRARY_LOG|EXTENDED_DEBUG_UTILS|BREADCRUMBS_TRACE|APP_DEBUG_MARKER_ONLY|AMD_CS_BLIT_LOG_KEYS_FILE|"
          r"AS_SECURE_LOG_FILE|LLVM_.*|JUMP_TABLE_DEBUG_INFO", False, "an option for the driver's developer, off"),
    Known(DRIVER, r"(?:GL|VK_STRUCTURE_TYPE|VK_OBJECT_TYPE|D3D1\d|PIPE|PRAGMA|SHT|WGL|[GS])_.*", False,
          "a name from a graphics standard or a compiler, no log"),
    Known(DRIVER, r"(?:SQ|SQG|CP|GRBM|IA|PA|SC|SPI|SU|VGT|XTRA|COMPUTE|THREAD)_.*", False,
          "a register or a command of the chip, no log"),

    # --- Log files that the service reads ---
    Known(FILES, _DATA + r"\\amdgpu-wddm\\logs\\games\\\*\.log", True, "the driver's log per program"),
    Known(FILES, _SUITE + r"\\([^\\]+)\\(?:\1|emulator|rescue)\.log", True, "the log of an app of ours or of an emulator"),
    Known(FILES, _SUITE + r"\\win-game-benchmark-runs\\steps\.log", True, "the steps of a benchmark series"),
    Known(FILES, _DATA + r"\\Microsoft\\Windows\\WER\\Report\w+\\Kernel_.*\\\*\.wer", True, "Windows' report of a crash"),
    Known(FILES, _SUITE + r"\\win-logwatch\\windows\.log", True, "what the helper sees of the windows, the screen and the devices"),
    Known(FILES, r"\\Users\\\*\\Documents\\3DMark\\\*\.log", True, "3DMark's log, with the reason when a test fails"),
    Known(FILES, r"\\Windows\\INF\\\*\.log", True, "setupapi.dev.log: the GPU driver's install, and each driver that failed"),
    Known(FILES, _DATA + r"\\bc250-windows-driver\\\*\.log", True, "the GPU driver's installer"),
    # Of these the last lines, once that program fails (programs.LastLines has the same places)
    Known(FILES, r"\\Users\\\*\\Documents\\(?:My Games\\Far Cry 6\\\*\.txt|(?:Rise|Shadow) of the Tomb Raider\\\*\.log)", True,
          "the last lines, when that game fails"),
    Known(FILES, r"\\Program Files \(x86\)\\(?:Steam|Ubisoft\\Ubisoft Game Launcher)\\logs\\\*\.txt", True,
          "the last lines, when the store or a game from it fails"),
    Known(FILES, r"\\Users\\\*\\AppData\\Local\\Temp\\\*\.(?:log|txt)", True, "the last lines, when an installer fails"),

    # --- Ours, not read ---
    Known(FILES, _DATA + r"\\bc250-windows-suite\\logwatch\\service\.log", False, "Logwatch Service's own"),
    Known(FILES, _SUITE + r"\\[^\\]+\\crash-[^\\]+\.log", False, "an app that ended by itself writes it into its own log at its next start"),
    Known(FILES, _DATA + r"\\bc250-windows-driver-library\\logs\\.*", False, "a copy that the GPU driver's installer kept"),
    Known(FILES, r"\\bc250\\.*", False, "a copy that a script of ours kept"),
    Known(FILES, r"\\Projects\\.*|\\msys64\\.*", False, "the developer's own folders"),

    Known(FILES, _SUITE + r"\\nexus-[^\\]+\\.+", False, "what a developer's tool printed or brought along"),
    Known(FILES, r"\\Users\\\*\\(?:amdgpu-evidence|freeze-watch|Desktop\\bc250-board-test)\\.*", False, "a copy that a test of ours kept"),

    # --- Windows ---
    Known(FILES, _DATA + r"\\Microsoft\\Windows\\WER\\.*\\\*\.wer", False, "a program's crash, which is in the Application log"),
    Known(FILES, r".*\\\*\.(?:m|h)?dmp", False, "a memory dump, no lines"),
    Known(FILES, r".*\\\*\.etl", False, "a trace in Windows' own form, no lines"),
    Known(FILES, r"\\(?:\$Recycle\.Bin|\$SysReset|Windows\.old|\$Windows\..*?|System Volume Information|Recovery)\\.*", False,
          "of a Windows that is gone, or thrown away"),
    Known(FILES, r"\\Windows\\(?:\*\.log|(?:Logs|Microsoft\.NET|Panther|Performance|ServiceProfiles|SoftwareDistribution|"
          r"SystemTemp|Temp|debug|security)\\.*|System32\\(?:LogFiles|Microsoft|MsDtc|SleepStudy|WDI|config|sru|"
          r"drivers\\DriverData)\\.*)", False, "Windows' setup, updates and databases. What goes wrong there is in the event logs"),
    Known(FILES, r"(?:\\ProgramData|\\Users\\\*\\AppData\\Local)\\Microsoft\\.*", False,
          "a part of Windows, its faults are in the event logs"),
    Known(FILES, r"\\Users\\\*\\AppData\\Local\\Packages\\.*", False, "an app of the Microsoft Store, its own file"),
    Known(FILES, r"\\\*\.log", False, "Windows' own note of a memory dump, in the root of the drive"),

    # --- Other programs ---
    Known(FILES, r".*\\(?:User Data|EBWebView|WebView2|htmlcache|http2|leveldb|[^\\]+\.leveldb|IndexedDB|Session Storage|Service Worker|"
          r"shared_proto_db)\\.*", False, _BROWSER),
    Known(FILES, r"\\Users\\\*\\AppData\\Local\\Temp\\.+\\.*", False, "a folder that a program unpacked for itself"),
    Known(FILES, r"\\Program Files \(x86\)\\(?:Common Files\\Steam|Steam\\bin\\cef\\[^\\]+)\\\*\.\w+", False,
          "of Steam's service and its browser. What fails there is in Steam's own logs"),
    Known(FILES, r"\\Program Files \(x86\)\\Steam\\steamapps\\common\\3DMark Demo\\.*", False,
          "of the 3DMark from Steam, which gives no score. The full 3DMark has its own log"),
    Known(FILES, r"\\AMD\\.*|\\Program Files(?: \(x86\))?\\(?:Google|Git|VulkanRT)\\.*", False, "an installer or an updater"),
    Known(FILES, r".*\\NVIDIA Corporation\\.*", False, "a library inside a game, which finds no card of NVIDIA here"),
    Known(FILES, r"\\Users\\\*\\(?:\.[^\\]+\\.*|AppData\\Local\\uv\\.*|\*\.txt)", False, "a developer's tool or a file of the user's own"),
)
