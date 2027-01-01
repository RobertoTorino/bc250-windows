#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A new app of the suite, written from the architecture chapter, so the template cannot drift from the checks:

    python3 tools/new_app.py <name> "<App Name>" [--id APP_ID] [--package PACKAGE] [--category CATEGORY]
                             [--summary TEXT] [--no-check]

It writes apps/<name>/ (the package with __main__.py and core's full-screen window, images/, tests/, install.ps1, run.ps1,
the requirements, VERSION 0.1.0, CHANGELOG, LICENSE, .gitignore and README.md), the installer test
tools/installer-tests/<name>.ps1 and the wiki chapter docs/apps/<name>.md, and lists the app wherever
the suite lists its apps: portal/apps.toml, icons/categories.toml (with the
icon copies, tools/sync_icons.py), mkdocs.yml, docs/apps/index.md and categories.md, the home page (docs/index.md),
the suite README, the bug report's App dropdown, the development venv's requirements-dev.txt and the Dependency
Checker's catalog.
The suite's CI needs no edit: its matrices come from the folders (tools/ci_matrix.py), its installer tests from
tools/installer-tests/.
Then it runs the checks on it (the layout test, the app's tests, the suite's installer, icon and manifest tests, the
catalog tests) unless --no-check. The portal bump the new entry asks for, the app's CHANGELOG and its release stay
the owner's.

The template is the suite's: a Windows app released as a zip with its program, with the suite's installer."""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = ("sustainable", "graphics", "system", "management", "gaming")   # the portal's, when it has none
_NAME = re.compile(r"^[a-z][a-z0-9-]*$")
_PREFIXES = ("Win ",)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@dataclass
class Suite:
    """What the template takes from the suite: its folder, its name and id (the portal's), its wiki's address, its
    categories and the core package every app bundles."""
    folder: Path                        # the repository
    name: str                           # "BC250 Windows Suite"
    app_id: str                         # "bc250-windows-suite": the shared venv's folder
    wiki: str                           # "https://robertotorino.github.io/bc250-windows/"
    categories: tuple[str, ...]
    core: str                           # "bc250_core"
    tag_prefix: str = ""                # the suite's TAG_PREFIX: "win-"
    pyqt: str = ""                      # core's PyQt6 specifier: ">=6.11,<7", which tools/move_requirement.py moves
    pygame: str = ""                    # the portal's of pygame-ce, which reads the controller for core's Keys

    @property
    def prefix(self) -> str:
        """The start of an app id: the tag prefix without its hyphen (win-<name>), else the first word of the
        suite's id."""
        return self.tag_prefix.rstrip("-") or self.app_id.split("-")[0]


def read_suite(root: Path) -> Suite:
    folder = root
    if not (folder / "portal" / "apps.toml").is_file():
        raise SystemExit(f"{root} is no suite: it has no portal/apps.toml")
    packages = [p for p in (folder / "portal").iterdir() if p.is_dir() and (p / "__init__.py").is_file()]
    if len(packages) != 1:
        raise SystemExit("portal/ has no portal package (one folder with __init__.py)")
    init = (packages[0] / "__init__.py").read_text(encoding="utf-8")
    consts = dict(re.findall(r'^(APP_NAME|APP_ID)\s*=\s*"([^"]+)"', init, re.M))
    if "APP_NAME" not in consts or "APP_ID" not in consts:
        raise SystemExit(f"{packages[0].relative_to(root).as_posix()}/__init__.py sets no APP_NAME and APP_ID")
    categories = CATEGORIES
    if (packages[0] / "manifest.py").is_file():
        categories = tuple(_load("new_app_manifest", packages[0] / "manifest.py").CATEGORIES)
    config = folder / "mkdocs.yml"
    site = re.search(r"^site_url:\s*(\S+)", config.read_text(encoding="utf-8"), re.M) if config.is_file() else None
    cores = [p.name for p in (root / "core").iterdir() if p.is_dir() and (p / "__init__.py").is_file()] \
        if (root / "core").is_dir() else []
    if len(cores) != 1:
        raise SystemExit(f"{root}/core has no core package (one folder with __init__.py)")
    tag_prefix = (folder / "TAG_PREFIX").read_text(encoding="utf-8").strip() if (folder / "TAG_PREFIX").is_file() else ""
    return Suite(folder, consts["APP_NAME"], consts["APP_ID"], site[1].rstrip("/") + "/" if site else "",
                 categories, cores[0], tag_prefix, pyqt_specifier(root), pygame_specifier(folder))


def pyqt_specifier(root: Path) -> str:
    """The PyQt6 specifier core requires (core/pyproject.toml): a new app asks the same, never a copy of it."""
    project = root / "core" / "pyproject.toml"
    if not project.is_file():
        raise SystemExit(f"{root}/core has no pyproject.toml")
    for requirement in tomllib.loads(project.read_text(encoding="utf-8"))["project"].get("dependencies", []):
        found = re.fullmatch(r"PyQt6([<>=!~,.\d\s]+)", requirement)
        if found:
            return found[1]
    raise SystemExit("core/pyproject.toml requires no PyQt6")


def pygame_specifier(folder: Path) -> str:
    """The pygame-ce specifier of the portal: without the package a controller does not work a new app."""
    found = re.search(r"^pygame-ce([<>=!~,.\d]+)", (folder / "portal" / "requirements.txt").read_text(encoding="utf-8"), re.M)
    if not found:
        raise SystemExit("portal/requirements.txt requires no pygame-ce")
    return found[1]


@dataclass
class NewApp:
    """The names of the app: the folder (its key), the shown name, the app id, the package, the category, the
    one-line summary."""
    name: str
    app_name: str
    app_id: str
    package: str
    category: str
    summary: str

    @property
    def category_title(self) -> str:
        return self.category.title()

    @property
    def exe(self) -> str:
        """The program's name in a release: the app's name with dashes ("Win Fan Control": Win-Fan-Control)."""
        return re.sub(r"[^A-Za-z0-9]+", "-", self.app_name).strip("-")



def default_package(app_name: str) -> str:
    """The app's name without its Win prefix, as a Python identifier: "Win Fan Control" ->
    fan_control."""
    for prefix in _PREFIXES:
        if app_name.startswith(prefix):
            app_name = app_name[len(prefix):]
    package = re.sub(r"[^a-z0-9]+", "_", app_name.lower()).strip("_")
    return package if package and not package[0].isdigit() else f"app_{package}"


def amsterdam_now() -> str:
    """The CHANGELOG's time, Europe/Amsterdam (CLAUDE.md)."""
    import zoneinfo
    now = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Amsterdam"))
    return now.strftime("%d-%m-%Y %H:%M:%S")


# --- The template of the BC250 Windows Suite -------------------------------------------------------------------
# Each file as the architecture chapter describes it; @WORD@ is replaced (fill()).

INIT_PY = '''# SPDX-License-Identifier: GPL-3.0-or-later
"""@SUMMARY_QUOTED@"""

APP_NAME = "@APP_NAME@"
APP_ID = "@APP_ID@"
EXE_NAME = "@EXE@"   # the program's file name in a release
SUITE = "@VENV_ID@"
__version__ = "0.1.0"

from pathlib import Path

from @CORE@ import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\\@VENV_ID@\\@APP_ID@.ini, the log in %LOCALAPPDATA%\\@VENV_ID@\\@APP_ID@
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="@TAG@-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
'''

MAIN_PY = '''# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m @PACKAGE@"""

from __future__ import annotations

import argparse
import sys

from @CORE@ import __version__ as CORE_VERSION, instance
from @CORE@.app import create_app, exec_app
from @CORE@.full.keys import Keys
from @CORE@.gaming import THEME

from . import APP_NAME, INFO, __version__
from .main_window import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(prog="@PACKAGE@", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=THEME)
    keys = Keys(app)                        # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):       # a second launch brings the open window to the front
        return 0
    window = MainWindow()
    window.moved.connect(keys.move)         # the arrow keys move the focus as the d-pad does
    window.open()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
'''

WINDOW_PY = '''# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py): the symbols of a page under the title, its boxes below them
and one short line at the bottom."""

from __future__ import annotations

from @CORE@ import applog
from @CORE@.appinfo import SUITE_MANUAL_URL
from @CORE@.full import glyphs
from @CORE@.full.pages import Page, PagedWindow, ValueBox, rows
from @CORE@.full.view import InfoSymbol, SymbolButton

from . import INFO, __version__

WIKI_URL = f"{SUITE_MANUAL_URL}apps/@NAME@/"
ABOUT = "@SUMMARY_QUOTED@" + f"<br><br>Version {__version__}. License: GPL-3.0-or-later."


class MainWindow(PagedWindow):
    def __init__(self) -> None:
        super().__init__(INFO, WIKI_URL)
        # The app's log, on by itself (core's applog.py): a line for each thing the user does and what came of it.
        # Never a password, a key or an account name.
        self.log = applog.logger(INFO.app_id)
        self.status_box = ValueBox("Status")
        self.refresh_button = SymbolButton(glyphs.refresh, "Read it again")
        self.refresh_button.clicked.connect(lambda _checked=False: self.refresh())
        # A second Page gets a button at the right end, and LB and RB go from page to page.
        self.set_pages(Page("Status", (self.refresh_button, InfoSymbol(ABOUT)), rows([self.status_box]),
                            "@SUMMARY_QUOTED@"))
        self.refresh()

    def refresh(self) -> None:
        """Reads what the window shows. The refresh symbol calls it."""
        self.status_box.set_value("Ready", "Nothing to show yet.")
        self.log.info("Status: ready.")
'''

CONFTEST_PY = '''# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, @CORE@ from the checkout and settings in a temp folder."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the app and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtNetwork",):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass
CORE = Path(__file__).resolve().parents[3] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))           # @CORE@ from the checkout, as the installer bundles it


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def settings_dir(tmp_path):
    """The app keeps an .ini (AppInfo.settings_ini), so this also keeps the tests out of the Windows registry."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    return tmp_path / "settings"
'''

TEST_WINDOW_PY = '''# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen; the version and the icons are where the checks expect them."""

from __future__ import annotations

import logging

from @PACKAGE@ import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from @PACKAGE@.main_window import MainWindow


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_opens(qapp):
    window = MainWindow()
    window.resize(1280, 720)
    window.show()
    assert window.windowTitle() == APP_NAME and window.footer.text() == ""
    window.refresh_button.click()
    assert (window.status_box.caption, window.status_box.value) == ("Status", "Ready")
    window.close()


def test_what_the_window_does_is_in_the_log(qapp, caplog):
    with caplog.at_level(logging.INFO, logger=APP_ID):
        MainWindow().refresh()
    assert caplog.messages[-1] == "Status: ready."
'''

INSTALL_PS1 = r'''# SPDX-License-Identifier: GPL-3.0-or-later
# Installs @APP_NAME@ from the extracted release (@TAG@-v<x.y.z>.zip):
#
#   powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
#   powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps settings and log
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings and log
#
# Run it as your own user, not as administrator: everything goes in your own folders.
#  * %LOCALAPPDATA%\@VENV_ID@\@APP_ID@\app: the program (@EXE@.exe with the Python, Qt and @CORE@ it was
#    tested with), its LICENSE and THIRD-PARTY-NOTICES.txt.
#  * %LOCALAPPDATA%\@VENV_ID@\@APP_ID@: the log.
#  * %APPDATA%\@VENV_ID@\@APP_ID@.ini: the settings.
#  * A Start-menu entry in the @SUITE_NAME@ folder, and a Desktop shortcut.
# Nothing goes in the registry.
# BC250_DESKTOP_DIR and BC250_ELEVATED stand in for the Desktop folder and the administrator check in the installer
# tests (tools/installer-tests/@NAME@.ps1).
$ErrorActionPreference = 'Stop'

$AppId = '@APP_ID@'
$AppName = '@APP_NAME@'
$Exe = '@EXE@.exe'
$Suite = '@VENV_ID@'
$SuiteName = '@SUITE_NAME@'
$AppHome = Join-Path $env:LOCALAPPDATA "$Suite\$AppId"
$AppDir = Join-Path $AppHome 'app'
$Settings = Join-Path $env:APPDATA "$Suite\$AppId.ini"
$MenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$SuiteName"
$MenuEntry = Join-Path $MenuDir "$AppName.lnk"
if ($env:BC250_DESKTOP_DIR) { $DesktopDir = $env:BC250_DESKTOP_DIR } else { $DesktopDir = [Environment]::GetFolderPath('Desktop') }
$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"
$Src = $PSScriptRoot

function Info($text) { Write-Host '==> ' -ForegroundColor Magenta -NoNewline; Write-Host $text }
function Die($text) { Write-Host "ERROR: $text" -ForegroundColor Red; exit 1 }
function Usage { Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 1 -First 6 | ForEach-Object { $_ -replace '^# ?', '' } }

function Elevated {
    if ($env:BC250_ELEVATED) { return $env:BC250_ELEVATED -eq '1' }
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Remove-IfThere($path) {
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
}

function Remove-IfEmpty($folder) {
    if ((Test-Path -LiteralPath $folder) -and -not (Get-ChildItem -LiteralPath $folder -Force)) {
        Remove-Item -LiteralPath $folder -Force
    }
}

function Install-Folder($new, $dir, $name) {
    # $new in the place of $dir, deleting nothing of $dir until $new is in place: a folder a process uses as its
    # working directory cannot be removed or renamed, so then its contents move instead, and the folder stays.
    $running = Get-Process -ErrorAction SilentlyContinue |
        Where-Object { ([string]$_.Path).StartsWith("$dir\", [StringComparison]::OrdinalIgnoreCase) }
    if ($running) { Remove-IfThere $new; Die "$dir could not be replaced. Close $name first." }
    $old = "$dir.old"
    try { Remove-IfThere $old } catch { $old = "$dir.old-" + [guid]::NewGuid().ToString('N').Substring(0, 8) }
    if (Test-Path -LiteralPath $dir) {
        try {
            Rename-Item -LiteralPath $dir -NewName (Split-Path -Leaf $old) -ErrorAction Stop
        } catch {
            New-Item -ItemType Directory -Force -Path $old | Out-Null
            $moved = @()
            try {
                foreach ($item in Get-ChildItem -LiteralPath $dir -Force) {
                    Move-Item -LiteralPath $item.FullName -Destination $old -ErrorAction Stop
                    $moved += $item.Name
                }
            } catch {
                foreach ($item in $moved) { Move-Item -LiteralPath (Join-Path $old $item) -Destination $dir }
                Remove-IfThere $new
                Die "$dir could not be replaced. Close $name first. ($_)"
            }
            foreach ($item in Get-ChildItem -LiteralPath $new -Force) {
                Move-Item -LiteralPath $item.FullName -Destination $dir
            }
            Remove-IfThere $new
            try { Remove-IfThere $old } catch { }
            return
        }
    }
    Rename-Item -LiteralPath $new -NewName (Split-Path -Leaf $dir)
    try { Remove-IfThere $old } catch { }
}

function Remove-Download {
    # After an install from a download: the zip, its SHA256SUMS and the unpacked folder, on a yes. Not asked when
    # the portal runs the installer (its releases are in the suite's folder), or when nobody can answer;
    # BC250_REMOVE_DOWNLOAD (y or n) answers in the installer tests.
    $suiteData = Join-Path $env:LOCALAPPDATA "$Suite\"
    if ($Src.StartsWith($suiteData, [StringComparison]::OrdinalIgnoreCase)) { return }
    $tag = Split-Path -Leaf $Src
    $downloads = Split-Path -Parent $Src
    $zip = Join-Path $downloads "$tag.zip"
    if (-not (Test-Path -LiteralPath $zip)) { return }
    $sums = @(Get-ChildItem -LiteralPath $downloads -File -Filter 'SHA256SUMS*' |
        Where-Object { (Get-Content -Raw -LiteralPath $_.FullName) -match "\s\*?$([regex]::Escape("$tag.zip"))\s*$" })
    $answer = $env:BC250_REMOVE_DOWNLOAD
    if (-not $answer) {
        if (-not [Environment]::UserInteractive -or [Console]::IsInputRedirected) { return }
        $names = (@("$tag.zip") + ($sums | ForEach-Object { $_.Name }) + @("$tag\")) -join ', '
        $answer = Read-Host "Remove the download from $downloads ($names)? [Y/n]"
    }
    if ($answer -and $answer -notmatch '^\s*y') { Info "Keeping the download in $downloads"; return }
    Set-Location -LiteralPath $downloads
    [Environment]::CurrentDirectory = $downloads           # out of the unpacked folder, so it can go
    Remove-IfThere $zip
    foreach ($file in $sums) { Remove-IfThere $file.FullName }
    try {
        Remove-IfThere $Src
        Info 'Removed the download'
    } catch {
        Info "Removed the zip and SHA256SUMS. Delete $Src yourself once no window is open in it"
    }
}

function New-Shortcut($link, $target) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $link) | Out-Null
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
    $shortcut.TargetPath = $target
    $shortcut.WorkingDirectory = Split-Path -Parent $target
    $shortcut.IconLocation = "$target,0"
    $shortcut.Description = $AppName
    $shortcut.Save()
}

$DesktopShortcut = $true
$Uninstall = $false
$Purge = $false
foreach ($arg in $args) {
    switch -CaseSensitive ($arg) {
        '--no-desktop-shortcut' { $DesktopShortcut = $false }
        '--uninstall' { $Uninstall = $true }
        '--purge' { $Purge = $true }
        { $_ -in '-h', '--help' } { Usage; exit 0 }
        default { Usage | Write-Host; Die "Unknown option: $arg" }
    }
}
if ($Purge -and -not $Uninstall) { Die '--purge only goes with --uninstall.' }

if (Elevated) { Die "Run this as your own user, not as administrator. The app and its shortcuts belong in your own folders." }

if ($Uninstall) {
    $left = @($AppDir, $MenuEntry, $DesktopIcon)
    if ($Purge) { $left += @($Settings, $AppHome) }
    if (-not ($left | Where-Object { Test-Path -LiteralPath $_ })) {
        Info "$AppName is not installed. There is nothing to remove."
        exit 0
    }
    Info 'Removing the Start-menu entry, the Desktop shortcut and the app'
    Remove-IfThere $MenuEntry
    Remove-IfThere $DesktopIcon
    Remove-IfEmpty $MenuDir
    try { Remove-IfThere $AppDir } catch { Die "$AppDir could not be removed. Close $AppName first. ($_)" }
    if ($Purge) {
        Info 'Removing the settings and the log'
        Remove-IfThere $Settings
        Remove-IfThere $AppHome
        Remove-IfEmpty (Split-Path -Parent $Settings)
    } else {
        Info "Keeping your settings in $Settings and the log in $AppHome"
        Remove-IfEmpty $AppHome
    }
    Remove-IfEmpty (Split-Path -Parent $AppHome)
    Info "$AppName is uninstalled."
    exit 0
}

# --- Checks ------------------------------------------------------------------------------------
$Program = Join-Path $Src 'program'
if (-not (Test-Path -LiteralPath (Join-Path $Program $Exe))) {
    Die ("No program\$Exe beside install.ps1: this installs a release (@TAG@-v<x.y.z>.zip, unpacked). From the " +
         'checkout, start the app with run.ps1, or build a release with tools/build_release.py.')
}

# --- The app -----------------------------------------------------------------------------------
Info "Installing $AppName in $AppDir"
$New = "$AppDir.new"
Remove-IfThere $New
# The portal's release folder is on the same disk: its program moves, so the files it shares with other programs stay
# shared. A download is copied, and so is a program that cannot move.
$Moved = $false
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $New) | Out-Null
if ($Src.StartsWith((Join-Path $env:LOCALAPPDATA "$Suite\"), [StringComparison]::OrdinalIgnoreCase)) {
    try { Move-Item -LiteralPath $Program -Destination $New -ErrorAction Stop; $Moved = $true } catch { Remove-IfThere $New }
}
if (-not $Moved) {
    New-Item -ItemType Directory -Force -Path $New | Out-Null
    Copy-Item -Path (Join-Path $Program '*') -Destination $New -Recurse -Force
}
foreach ($file in 'LICENSE', 'THIRD-PARTY-NOTICES.txt', 'MANUAL.md') {
    if (Test-Path -LiteralPath (Join-Path $Src $file)) { Copy-Item -LiteralPath (Join-Path $Src $file) -Destination $New }
}
Install-Folder $New $AppDir $AppName

# --- Shortcuts ---------------------------------------------------------------------------------
$Target = Join-Path $AppDir $Exe
Info "Adding $AppName to the Start menu ($SuiteName)"
New-Shortcut $MenuEntry $Target
if ($DesktopShortcut) {
    Info 'Adding a Desktop shortcut'
    New-Shortcut $DesktopIcon $Target
} else {
    Remove-IfThere $DesktopIcon
}
Info "$AppName is installed. Start it from the Start menu, or run $Target"
Remove-Download
'''

RUN_PS1 = r'''# SPDX-License-Identifier: GPL-3.0-or-later
# Starts @APP_NAME@ from the checkout, with the checkout's Windows venv and @CORE@ from core\.
#
#   powershell -ExecutionPolicy Bypass -File apps\@NAME@\run.ps1
$ErrorActionPreference = 'Stop'
$app = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $app '..\..')).Path
$python = Join-Path $repo '.venv-windows\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "No Windows venv in $repo. Create it from the repository's root:" -ForegroundColor Red
    Write-Host '  py -m venv .venv-windows; .venv-windows\Scripts\python.exe -m pip install -r requirements-dev.txt'
    exit 1
}
$env:PYTHONPATH = (Join-Path $repo 'core') + ';' + $app
& $python -m @PACKAGE@ @args
exit $LASTEXITCODE
'''

INSTALLER_TEST_PS1 = r'''# SPDX-License-Identifier: GPL-3.0-or-later
# Exercise apps/@NAME@/install.ps1: install from a release folder, an update without the Desktop shortcut, the
# refusals (administrator, --purge alone, an unknown option, the checkout without a built program), uninstall
# (settings and log kept) and --purge. The user's folders are a temp folder's: LOCALAPPDATA, APPDATA and the
# Desktop (BC250_DESKTOP_DIR); BC250_ELEVATED stands in for the administrator check, since CI's runner is one. Also a
# program running from the folder, which is refused with nothing changed, and an install by hand from a download
# (the download removed on a yes).
#
#   powershell -ExecutionPolicy Bypass -File tools\installer-tests\@NAME@.ps1
#   ... @NAME@.ps1 -Release dist\@TAG@-v0.1.0.zip     # the built release instead of a stand-in program
param([string]$Release = '')
$ErrorActionPreference = 'Stop'
$Suite = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$T = Join-Path ([IO.Path]::GetTempPath()) '@APP_ID@-installer'
if (Test-Path -LiteralPath $T) { Remove-Item -LiteralPath $T -Recurse -Force }
New-Item -ItemType Directory -Path $T | Out-Null
$script:fail = 0
function Check($label, [scriptblock]$test) {
    if (& $test) { Write-Host "  ok   $label" } else { Write-Host "  FAIL $label"; $script:fail = 1 }
}

$env:LOCALAPPDATA = Join-Path $T 'local'
$env:APPDATA = Join-Path $T 'roaming'
$env:BC250_DESKTOP_DIR = Join-Path $T 'desktop'
$env:BC250_ELEVATED = '0'
$AppId = '@APP_ID@'
$Exe = '@EXE@.exe'
$AppHome = Join-Path $env:LOCALAPPDATA "@VENV_ID@\$AppId"
$A = Join-Path $AppHome 'app'
$Ini = Join-Path $env:APPDATA "@VENV_ID@\$AppId.ini"
$MenuDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\@SUITE_NAME@'
$Menu = Join-Path $MenuDir '@APP_NAME@.lnk'
$Desk = Join-Path $env:BC250_DESKTOP_DIR '@APP_NAME@.lnk'

# The release folder: the built one, or a stand-in with the same layout (a program\ with the exe and _internal\).
if ($Release) {
    Expand-Archive -LiteralPath $Release -DestinationPath (Join-Path $T 'release')
    $R = (Get-ChildItem -LiteralPath (Join-Path $T 'release') -Directory | Select-Object -First 1).FullName
} else {
    $R = Join-Path $T 'release\@TAG@-v0.0.0'
    New-Item -ItemType Directory -Force -Path (Join-Path $R 'program\_internal') | Out-Null
    Set-Content -LiteralPath (Join-Path $R "program\$Exe") -Value 'stand-in' -Encoding ascii
    Set-Content -LiteralPath (Join-Path $R 'program\_internal\marker.txt') -Value 'marker' -Encoding ascii
    Copy-Item -LiteralPath (Join-Path $Suite 'apps\@NAME@\install.ps1'), (Join-Path $Suite 'apps\@NAME@\LICENSE') -Destination $R
}
$Installer = Join-Path $R 'install.ps1'

function Run($log, [string[]]$options, $installer = $Installer) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer @options *> (Join-Path $T $log)
    return $LASTEXITCODE
}
function Log($log) { Get-Content -Raw -LiteralPath (Join-Path $T $log) }
function Target($link) { (New-Object -ComObject WScript.Shell).CreateShortcut($link).TargetPath }

Write-Host '== 1. install from the release folder'
$rc = Run 'log1' @()
Check 'exit 0' { $rc -eq 0 }
Check 'program copied with its _internal folder' { (Test-Path (Join-Path $A $Exe)) -and (Test-Path (Join-Path $A '_internal')) }
Check 'LICENSE copied, install.ps1 not' { (Test-Path (Join-Path $A 'LICENSE')) -and -not (Test-Path (Join-Path $A 'install.ps1')) }
Check 'Start-menu entry starts the installed exe' { (Test-Path $Menu) -and ((Target $Menu) -eq (Join-Path $A $Exe)) }
Check 'Desktop shortcut' { (Test-Path $Desk) -and ((Target $Desk) -eq (Join-Path $A $Exe)) }

Write-Host '== 2. update without the Desktop shortcut'
Set-Content -LiteralPath (Join-Path $A 'stale.txt') -Value 'from an older release' -Encoding ascii
$rc = Run 'log2' @('--no-desktop-shortcut')
Check 'exit 0' { $rc -eq 0 }
Check 'the old program replaced, nothing left over' { -not (Test-Path (Join-Path $A 'stale.txt')) -and -not (Test-Path "$A.new") }
Check 'Desktop shortcut removed, Start-menu entry kept' { -not (Test-Path $Desk) -and (Test-Path $Menu) }

Write-Host '== 2b. a program running from the folder is not replaced'
Copy-Item -LiteralPath (Join-Path $env:WINDIR 'System32\PING.EXE') -Destination (Join-Path $A 'running.exe')
$running = Start-Process (Join-Path $A 'running.exe') -ArgumentList '-n', '60', '127.0.0.1' -WindowStyle Hidden -PassThru
Start-Sleep -Milliseconds 800
$rc = Run 'log2b' @('--no-desktop-shortcut')
Stop-Process -Id $running.Id -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 500
Check 'refused: close it first' { $rc -ne 0 -and (Log 'log2b') -match 'close .* first' }
Check 'the installed program untouched' { (Test-Path (Join-Path $A $Exe)) -and (Test-Path (Join-Path $A 'running.exe')) -and -not (Test-Path "$A.new") }
Remove-Item -LiteralPath (Join-Path $A 'running.exe') -Force

Write-Host '== 3. refusals'
$env:BC250_ELEVATED = '1'
$rc = Run 'log3' @()
$env:BC250_ELEVATED = '0'
Check 'administrator refused' { $rc -ne 0 -and (Log 'log3') -match 'not as administrator' }
$rc = Run 'log3' @('--purge')
Check '--purge alone refused' { $rc -ne 0 -and (Log 'log3') -match 'only goes with --uninstall' }
$rc = Run 'log3' @('--bogus')
Check 'unknown option refused' { $rc -ne 0 -and (Log 'log3') -match 'Unknown option: --bogus' }
$rc = Run 'log3' @() (Join-Path $Suite 'apps\@NAME@\install.ps1')
Check 'the checkout has no program to install' { $rc -ne 0 -and (Log 'log3') -match 'No program' }
$rc = Run 'log3' @('--help')
Check '--help shows the usage' { $rc -eq 0 -and (Log 'log3') -match '(?m)^Installs @APP_NAME@' -and (Log 'log3') -match '--uninstall --purge' }
Check 'the installed app untouched' { Test-Path (Join-Path $A $Exe) }

Write-Host '== 4. uninstall keeps the settings and the log'
New-Item -ItemType Directory -Force -Path $AppHome, (Split-Path -Parent $Ini) | Out-Null
Set-Content -LiteralPath $Ini, (Join-Path $AppHome "$AppId.log") -Value 'x' -Encoding ascii
$rc = Run 'log4' @('--uninstall')
Check 'exit 0' { $rc -eq 0 }
Check 'app gone' { -not (Test-Path $A) }
Check 'Start-menu entry and its folder gone' { -not (Test-Path $Menu) -and -not (Test-Path $MenuDir) }
Check 'settings and log kept' { (Test-Path $Ini) -and (Test-Path (Join-Path $AppHome "$AppId.log")) }

Write-Host '== 5. reinstall, then uninstall --purge'
$rc = Run 'log5' @()
if ($rc -eq 0) { $rc = Run 'log5b' @('--uninstall', '--purge') }
Check 'exit 0' { $rc -eq 0 }
Check 'Desktop shortcut removed' { -not (Test-Path $Desk) }
Check 'settings and log removed' { -not (Test-Path $Ini) -and -not (Test-Path $AppHome) }
Check 'the empty suite folders removed' { -not (Test-Path (Join-Path $env:LOCALAPPDATA '@VENV_ID@')) -and -not (Test-Path (Join-Path $env:APPDATA '@VENV_ID@')) }

Write-Host '== 6. installed by hand from a download: the download removed on a yes, kept on a no'
$Dl = Join-Path $T 'downloads'
$Tag = Split-Path -Leaf $R
New-Item -ItemType Directory -Force -Path $Dl | Out-Null
Copy-Item -LiteralPath $R -Destination $Dl -Recurse
Set-Content -LiteralPath (Join-Path $Dl "$Tag.zip") -Value 'the zip' -Encoding ascii
Set-Content -LiteralPath (Join-Path $Dl 'SHA256SUMS') -Value "abc  $Tag.zip" -Encoding ascii
$env:BC250_REMOVE_DOWNLOAD = 'n'
$rc = Run 'log6' @() (Join-Path $Dl "$Tag\install.ps1")
Check 'exit 0, the download kept on a no' { $rc -eq 0 -and (Test-Path (Join-Path $Dl "$Tag.zip")) -and (Test-Path (Join-Path $Dl $Tag)) }
$env:BC250_REMOVE_DOWNLOAD = 'y'
$rc = Run 'log6b' @() (Join-Path $Dl "$Tag\install.ps1")
$env:BC250_REMOVE_DOWNLOAD = ''
Check 'exit 0, installed' { $rc -eq 0 -and (Test-Path (Join-Path $A $Exe)) }
Check 'the zip, its SHA256SUMS and the unpacked folder removed' { -not (Test-Path (Join-Path $Dl "$Tag.zip")) -and -not (Test-Path (Join-Path $Dl 'SHA256SUMS')) -and -not (Test-Path (Join-Path $Dl $Tag)) }

if ($script:fail -eq 0) {
    Write-Host 'ALL OK'
} else {
    Get-ChildItem -LiteralPath $T -Filter 'log*' | ForEach-Object { Write-Host "--- $($_.Name)"; Get-Content -LiteralPath $_.FullName | Write-Host }
}
exit $script:fail
'''

CHAPTER_MD = '''<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![@APP_NAME@](../assets/@NAME@/@APP_ID@.webp){ .app-logo }

# @APP_NAME@

@SUMMARY@

## Install

Install it from the portal, on the **@CATEGORY_TITLE@** tab. The portal also updates and removes it.

To install it on its own, download `@TAG@-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash @TAG@-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive @TAG@-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File @TAG@-v<x.y.z>\\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\\@VENV_ID@\\@APP_ID@\\app\\` | The program, `@EXE@.exe` |
| `%LOCALAPPDATA%\\@VENV_ID@\\@APP_ID@\\@APP_ID@.log` | The log |
| `%APPDATA%\\@VENV_ID@\\@APP_ID@.ini` | The settings |

## The window

The symbol at the right end of the title's line shows the app's state. It is green when all is well, and orange
otherwise. Click it to read the state. The refresh symbol beside it reads again. A status box stands under the title.
'''

README_MD = '''<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# @APP_NAME@

@SUMMARY@

How to install and use it: [@APP_NAME@ in the wiki](@WIKI@apps/@NAME@/).

The suite's website: [BC250 Windows Suite](https://robertotorino.github.io/bc250-windows-suite/).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
'''

GITIGNORE = "# SPDX-License-Identifier: GPL-3.0-or-later\n/.idea/\n.DS_Store\n__pycache__/\n*.pyc\n\n.pytest_cache/\n"
REQUIREMENTS = "# SPDX-License-Identifier: GPL-3.0-or-later\nPyQt6@PYQT@\npygame-ce@PYGAME@\n"
REQUIREMENTS_DEV = "# SPDX-License-Identifier: GPL-3.0-or-later\n-r requirements.txt\npytest>=8\n"

MANIFEST_ENTRY = '''[apps.@NAME@]
name = "@APP_NAME@"
summary = "@SUMMARY_QUOTED@"
tag = "@TAG@-v0.1.0"
sha256 = ""
small_sha256 = ""
required = false
changes_board = false
category = "@CATEGORY@"
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["%LOCALAPPDATA%\\\\@VENV_ID@\\\\@APP_ID@\\\\app\\\\@EXE@.exe"]
launch = [["Open", "%LOCALAPPDATA%\\\\@VENV_ID@\\\\@APP_ID@\\\\app\\\\@EXE@.exe"]]
'''

CATEGORIES_ENTRY = '''
[@NAME@]
category = "@CATEGORY@"
icons = ["apps/@NAME@/images/@APP_ID@"]
tile = "portal/images/apps/@NAME@.webp"
'''

CATALOG_APP = '''[app.@NAME@]
name = "@APP_NAME@"
launchers = ["%LOCALAPPDATA%\\\\@VENV_ID@\\\\@APP_ID@\\\\app\\\\@EXE@.exe"]

'''
CATALOG_SOURCE = '''[[dependency.source]]
owner = "@NAME@"
specifier = "@SPECIFIER@"
'''

INDEX_ROW = "| ![](../assets/apps/@NAME@.webp){ .app-icon } [@APP_NAME@](@NAME@.md) | @SUMMARY@ |\n"
CATEGORIES_ROW = "| ![](../assets/apps/@NAME@.webp){ .app-icon } [@APP_NAME@](@NAME@.md) | @CATEGORY_TITLE@ |\n"
HOME_LINK = "\n\n[@APP_NAME@](apps/@NAME@.md): @SUMMARY@"
README_ROW = ('- <img src="portal/images/apps/@NAME@.webp" width="20" height="20" alt=""/> '
              '**[@APP_NAME@](apps/@NAME@)**: @SUMMARY@\n')


def fill(template: str, app: NewApp, suite: Suite) -> str:
    words = {"NAME": app.name, "APP_NAME": app.app_name, "APP_ID": app.app_id, "PACKAGE": app.package,
             "CATEGORY": app.category, "CATEGORY_TITLE": app.category_title, "SUMMARY": app.summary,
             # between double quotes (Python source, apps.toml): a backslash and a quote mark escaped
             "SUMMARY_QUOTED": app.summary.replace("\\", "\\\\").replace('"', '\\"'),
             "SUITE": suite.folder.name, "SUITE_NAME": suite.name, "VENV_ID": suite.app_id, "WIKI": suite.wiki,
             "CORE": suite.core,
             "TAG": f"{suite.tag_prefix}{app.name}", "EXE": app.exe, "PYQT": suite.pyqt, "PYGAME": suite.pygame}
    out = template
    for word, value in words.items():
        out = out.replace(f"@{word}@", value)
    leftover = re.search(r"@[A-Z_]+@", out)
    if leftover:
        raise SystemExit(f"the template has no value for {leftover.group(0)}")
    return out


# --- Writing -----------------------------------------------------------------------------------------------------

def insert_before(text: str, marker: str, addition: str, where: str) -> str:
    at = text.find(marker)
    if at < 0:
        raise SystemExit(f"{where}: no {marker.strip()!r} to put the app before")
    return text[:at] + addition + text[at:]


def insert_nav(text: str, category: str, title: str, name: str, where: str) -> str:
    """The app's line in the wiki's nav: under its category's header ("      - Gaming:"), by name among that
    category's apps, or, in a nav without such headers, as the last of the Apps (before Development)."""
    header = f"\n      - {category}:\n"
    at = text.find(header)
    if at < 0:
        return insert_before(text, "\n  - Development:\n", f"\n      - {title}: apps/{name}.md", where)
    at += len(header)
    soon = f'          - "{SOON}": apps/{category.lower()}.md\n'       # the category's first app takes its place
    if text.startswith(soon, at):
        return text[:at] + f"          - {title}: apps/{name}.md\n" + text[at + len(soon):]
    key = title.strip('"').casefold()
    while (end := text.find("\n", at)) >= 0 and text.startswith("          - ", at):
        if text[at + len("          - "):end].rsplit(": ", 1)[0].strip('"').casefold() > key:
            break
        at = end + 1
    return text[:at] + f"          - {title}: apps/{name}.md\n" + text[at:]


SOON = "Coming soon."                   # in the place of a category's apps while it has none
INDEX_HEAD = "| App | What it does |\n|---|---|\n"
CATEGORIES_HEAD = ("\n## Apps by category\n\nEvery app with its icon and its category.\n\n"
                   "| App | Category |\n|---|---|\n")


def first_of_category(text: str, heading: str, addition: str) -> str | None:
    """*addition* in the place of the "Coming soon." line under the paragraph that starts with *heading*: the
    category's first app. None when the category has apps already."""
    at = text.find(heading)
    end = text.find("\n\n", at) if at >= 0 else -1
    if end < 0 or not text.startswith(SOON + "\n", end + 2):
        return None
    return text[:end + 2] + addition + text[end + 2 + len(SOON) + 1:]


def insert_after_table(text: str, heading: str, row: str, where: str) -> str:
    """*row* at the end of the first Markdown table after the paragraph that starts with *heading*."""
    at = text.find(heading)
    if at < 0:
        raise SystemExit(f"{where}: no {heading!r} paragraph")
    table = text.find("\n|", at)
    if table < 0:
        raise SystemExit(f"{where}: no table after {heading!r}")
    return _insert_after_block(text, table + 1, "|", row)


def insert_after_list(text: str, heading: str, line: str, where: str) -> str:
    """*line* at the end of the first list after the paragraph that starts with *heading*."""
    at = text.find(heading)
    if at < 0:
        raise SystemExit(f"{where}: no {heading!r} paragraph")
    item = text.find("\n- ", at)
    if item < 0:
        raise SystemExit(f"{where}: no list after {heading!r}")
    return _insert_after_block(text, item + 1, "- ", line)


def _insert_after_block(text: str, start: int, prefix: str, addition: str) -> str:
    """*addition* after the lines from *start* that begin with *prefix* (a table's rows, a list's items)."""
    end = start
    while end < len(text) and text.startswith(prefix, end):
        newline = text.find("\n", end)
        if newline < 0:
            text += "\n"
            newline = len(text) - 1
        end = newline + 1
    return text[:end] + addition + text[end:]


def insert_after_rows(text: str, ending: str, row: str, where: str) -> str:
    """*row* after the last table row that ends with *ending* ("| System |"); after the last row of the table
    when the category has none yet."""
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.rstrip().endswith(ending)]
    if not rows:
        rows = [i for i, line in enumerate(lines) if line.startswith("|")]
    if not rows:
        raise SystemExit(f"{where}: no table")
    lines.insert(rows[-1] + 1, row)
    return "".join(lines)


def insert_option(text: str, dropdown: str, option: str, where: str) -> str:
    """*option* as the last of the options of the dropdown with id *dropdown* (an issue template)."""
    start = text.find(f"id: {dropdown}\n")
    options = text.find("options:\n", start) if start >= 0 else -1
    end = text.find("validations:", options) if options >= 0 else -1
    lines = text[options:end].splitlines(keepends=True) if end >= 0 else []
    items = [i for i, line in enumerate(lines) if line.lstrip().startswith("- ")]
    if not items:
        raise SystemExit(f"{where}: no {dropdown!r} dropdown with options")
    last = lines[items[-1]]
    lines.insert(items[-1] + 1, f"{last[:len(last) - len(last.lstrip())]}- {option}\n")
    return text[:options] + "".join(lines) + text[end:]


def insert_requirement(text: str, name: str, where: str) -> str:
    """The app's requirements-dev.txt among the apps' in the root's, in the order of the folders' names; the suite's
    first app after the tools'."""
    line = f"-r apps/{name}/requirements-dev.txt\n"
    lines = text.splitlines(keepends=True)
    apps = [i for i, existing in enumerate(lines) if existing.startswith("-r apps/")]
    if apps:
        at = next((i for i in apps if lines[i].split("/")[1] > name), apps[-1] + 1)
    else:                               # the suite's first app: after core's, the portal's and the tools'
        first = [i for i, existing in enumerate(lines) if existing.startswith(("-r core/", "-r portal/", "-r tools/"))]
        if not first:
            raise SystemExit(f"{where}: no -r core/, -r portal/ or -r tools/ line to put the app after")
        at = first[-1] + 1
    lines.insert(at, line)
    return "".join(lines)


def write_app(root: Path, suite: Suite, app: NewApp) -> list[Path]:
    """Writes the app and lists it, from the suite's template; returns the files written or changed, relative to
    *root*."""
    folder = suite.folder / "apps" / app.name
    if folder.exists():
        raise SystemExit(f"{folder.relative_to(root).as_posix()} exists already")
    written: list[Path] = []

    def put(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))           # LF, as every text file in the repository
        written.append(path)

    def change(path: Path, text: str) -> None:
        path.write_bytes(text.encode("utf-8"))
        written.append(path)

    package = folder / app.package
    put(package / "__init__.py", fill(INIT_PY, app, suite))
    put(package / "__main__.py", fill(MAIN_PY, app, suite))
    put(package / "main_window.py", fill(WINDOW_PY, app, suite))
    put(folder / "tests" / "conftest.py", fill(CONFTEST_PY, app, suite))
    put(folder / "tests" / "test_main_window.py", fill(TEST_WINDOW_PY, app, suite))
    put(folder / "install.ps1", fill(INSTALL_PS1, app, suite))
    put(folder / "run.ps1", fill(RUN_PS1, app, suite))
    put(folder / "requirements.txt", fill(REQUIREMENTS, app, suite))
    put(folder / "requirements-dev.txt", REQUIREMENTS_DEV)
    put(folder / "VERSION", "0.1.0\n")
    put(folder / "CHANGELOG", f"Changelog: {amsterdam_now()}\n\nAdded. {app.app_name}: the first version, written "
                              "by tools/new_app.py from the architecture chapter.\n")
    put(folder / "LICENSE", (suite.folder / "portal" / "LICENSE").read_text(encoding="utf-8"))
    put(folder / ".gitignore", GITIGNORE)
    put(folder / "README.md", fill(README_MD, app, suite))
    put(suite.folder / "tools" / "installer-tests" / f"{app.name}.ps1", fill(INSTALLER_TEST_PS1, app, suite))
    put(suite.folder / "docs" / "apps" / f"{app.name}.md", fill(CHAPTER_MD, app, suite))

    # The portal's manifest, at its end.
    manifest = suite.folder / "portal" / "apps.toml"
    old = manifest.read_text(encoding="utf-8")
    entry = fill(MANIFEST_ENTRY, app, suite)
    change(manifest, old.rstrip("\n") + "\n\n" + entry)
    categories = suite.folder / "icons" / "categories.toml"
    change(categories, categories.read_text(encoding="utf-8").rstrip("\n") + "\n" + fill(CATEGORIES_ENTRY, app, suite))
    sync = Path(__file__).resolve().parent / "sync_icons.py"          # on the suite's folder
    result = subprocess.run([sys.executable, str(sync), "--root", str(suite.folder)], cwd=root,
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"{sync.relative_to(ROOT).as_posix()} failed:\n{result.stdout}{result.stderr}")
    written += [folder / "images" / f"{app.app_id}.webp", folder / "images" / f"{app.app_id}-128.png",
                suite.folder / "portal" / "images" / "apps" / f"{app.name}.webp"]
    # The wiki: the nav, the apps overview (its category's table), the categories table.
    config = suite.folder / "mkdocs.yml"
    title = f'"{app.app_name}"' if ":" in app.app_name else app.app_name
    change(config, insert_nav(config.read_text(encoding="utf-8"), app.category_title, title, app.name, "mkdocs.yml"))
    # A category without apps says "Coming soon." there: its first app takes that line's place, and the category's
    # placeholder page goes with its line in the nav.
    placeholder = suite.folder / "docs" / "apps" / f"{app.category}.md"
    if placeholder.is_file() and f"apps/{app.category}.md" not in config.read_text(encoding="utf-8"):
        placeholder.unlink()
    heading = f"**{app.category_title}**"
    index = suite.folder / "docs" / "apps" / "index.md"
    old = index.read_text(encoding="utf-8")
    row = fill(INDEX_ROW, app, suite)
    change(index, first_of_category(old, heading, INDEX_HEAD + row)
           or insert_after_table(old, heading, row, "docs/apps/index.md"))
    table = suite.folder / "docs" / "apps" / "categories.md"
    old = table.read_text(encoding="utf-8")
    row = fill(CATEGORIES_ROW, app, suite)
    if "| App | Category |" in old:
        change(table, insert_after_rows(old, f"| {app.category_title} |", row, "docs/apps/categories.md"))
    else:                               # the suite's first app: the table comes with it
        change(table, old.rstrip("\n") + "\n" + CATEGORIES_HEAD + row)
    readme = suite.folder / "README.md"
    old = readme.read_text(encoding="utf-8")
    row = fill(README_ROW, app, suite)
    change(readme, first_of_category(old, heading, row) or insert_after_list(old, heading, row, "README.md"))
    # The home page: a line of its own at the end of the last card, to work into the cards' text.
    home = suite.folder / "docs" / "index.md"
    change(home, insert_before(home.read_text(encoding="utf-8"), "\n</div>\n</div>\n\n[All the apps]",
                               fill(HOME_LINK, app, suite), "docs/index.md"))
    # The bug report's App dropdown, in the manifest's order: the app is its last.
    template = root / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml"
    change(template, insert_option(template.read_text(encoding="utf-8"), "app", app.name,
                                   ".github/ISSUE_TEMPLATE/bug_report.yml"))
    # The development venv (./test.sh, the wiki) takes in every app's requirements-dev.txt.
    requirements = suite.folder / "requirements-dev.txt"
    change(requirements, insert_requirement(requirements.read_text(encoding="utf-8"), app.name, "requirements-dev.txt"))
    # Nexus Dependencies' catalog of the suite (dev/deps): the app with its launcher, and its packages.
    catalogs = sorted((root / "dev" / "deps" / "nexus_deps" / "catalogs").glob("*.toml"))
    catalog = catalogs[0] if len(catalogs) == 1 else None
    if catalog is not None:
        text = insert_before(catalog.read_text(encoding="utf-8"), "\n[[tool]]\n", "\n" + fill(CATALOG_APP, app, suite).rstrip("\n") + "\n",
                             "dependencies.toml")
        for package, specifier in (("PyQt6", suite.pyqt), ("pygame-ce", suite.pygame)):
            start = text.find(f'name = "{package}"')
            if start < 0:
                raise SystemExit(f"dependencies.toml: no {package} dependency")
            end = text.find("\n[[dependency]]", start)
            end = len(text) if end < 0 else end + 1
            source = fill(CATALOG_SOURCE.replace("@SPECIFIER@", specifier), app, suite)
            text = text[:end].rstrip("\n") + "\n\n" + source + "\n" + text[end:]
        change(catalog, text)
    # CI (ci.yml) needs no edit: the pytest matrix comes from the folders with tests/ (tools/ci_matrix.py).
    return [p.relative_to(root) for p in written]


# --- The checks --------------------------------------------------------------------------------------------------

PARSER = shutil.which("pwsh") or shutil.which("powershell")     # PowerShell 7, else Windows' own


def parse_command(scripts: list[Path]) -> list[str]:
    """PowerShell parsing *scripts* without running them: exit status 1 and the errors when one does not parse."""
    paths = ", ".join("'" + str(path).replace("'", "''") + "'" for path in scripts)
    script = (f"$bad = 0; foreach ($f in {paths}) {{ $errors = $null; "
              "[void][System.Management.Automation.Language.Parser]::ParseFile($f, [ref]$null, [ref]$errors); "
              "if ($errors) { $bad = 1; Write-Output \"$f\"; $errors | ForEach-Object { Write-Output $_.ToString() } } }; "
              "exit $bad")
    return [PARSER or "pwsh", "-NoProfile", "-NonInteractive", "-Command", script]

def checks(root: Path, suite: Suite, app: NewApp) -> list[tuple[str, bool, str]]:
    """The checks of the architecture chapter on the new app: (what, passed, output)."""
    folder = suite.folder / "apps" / app.name
    python = sys.executable
    pytest = [python, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    runs: list[tuple[str, list[str], Path]] = [
        ("the layout test", [*pytest, "tools/tests/test_layout.py"], root),
        ("the app's tests", [*pytest, "tests"], folder),
        ("the suite's installer, icon and manifest tests",
         [*pytest, "tests/test_installer_tests.py", "tests/test_icons.py", "tests/test_check_manifest.py"],
         suite.folder / "tools"),
        ("Nexus Dependencies' catalog tests", [*pytest, "tests/test_dependencies.py", "-k", "catalog"],
         root / "dev" / "deps"),
        ("the manifest check", [python, str(suite.folder / "tools" / "check_manifest.py")], root),
    ]
    if PARSER:                          # PowerShell reads the scripts without running them
        scripts = [folder / "install.ps1", folder / "run.ps1",
                   suite.folder / "tools" / "installer-tests" / f"{app.name}.ps1"]
        runs.append(("PowerShell reads the scripts", parse_command(scripts), root))
    results = []
    # Without PSModulePath: PowerShell makes its own (core's platform.powershell_env)
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    for what, command, cwd in runs:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, env=env)
        results.append((what, result.returncode == 0, (result.stdout + result.stderr).strip()))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("name", help="the app's key: its folder under apps/, its tag prefix (<name>-v), a short name")
    parser.add_argument("app_name", metavar="app-name", help='the name shown: "Win Fan Control"')
    parser.add_argument("--id", dest="app_id", help="the app id (the launcher, the settings, the desktop file; "
                                                   "default: <suite prefix>-<name>, win-<name>)")
    parser.add_argument("--package", help="the Python package (default: the name without its Win prefix, "
                                          "as an identifier)")
    parser.add_argument("--category", default="system", help="the portal's tab and the icon (default: system)")
    parser.add_argument("--summary", help="one line on what the app does (the portal's pill, the wiki's tables)")
    parser.add_argument("--no-check", action="store_true", help="write the app and stop; do not run the checks")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)      # the tests' repositories
    args = parser.parse_args(argv)
    root = args.root.resolve()
    suite = read_suite(root)
    if not _NAME.match(args.name):
        raise SystemExit(f"{args.name!r} is not a name: lowercase letters, digits and hyphens, starting with a letter")
    if args.category not in suite.categories:
        raise SystemExit(f"{args.category!r} is not a category of {suite.name}: one of {', '.join(suite.categories)}")
    package = args.package or default_package(args.app_name)
    if not package.isidentifier() or package != package.lower():
        raise SystemExit(f"{package!r} is not a package name: a lowercase Python identifier")
    app = NewApp(args.name, args.app_name.strip(), args.app_id or f"{suite.prefix}-{args.name}", package,
                 args.category, (args.summary or f"{args.app_name.strip()}: what it does, in one line.").strip())
    if not _NAME.match(app.app_id):
        raise SystemExit(f"{app.app_id!r} is not an app id: lowercase letters, digits and hyphens")
    written = write_app(root, suite, app)
    print(f"{app.app_name} ({(suite.folder / 'apps' / app.name).relative_to(root).as_posix()}, package {app.package}, "
          f"id {app.app_id}, "
          f"{app.category}):")
    for path in written:
        print(f"  {path.as_posix()}")
    if args.no_check:
        return 0
    print("The checks:")
    failed = False
    for what, passed, output in checks(root, suite, app):
        print(f"  {'ok  ' if passed else 'FAIL'} {what}")
        if not passed:
            failed = True
            print("       " + output.replace("\n", "\n       "))
    print("Next: the window and its tests, the chapter, the app's sentence on the home page (docs/index.md: its "
          "line at the end of the last card), the app's CHANGELOG entries, Nexus Dependencies' catalog "
          "for a package or tool beyond PyQt6, and the portal bump the new entry asks for (check_manifest.py --base; "
          "the release stays the owner's).")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
