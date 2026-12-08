# SPDX-License-Identifier: GPL-3.0-or-later
"""The shadPS4 this app installs: the newest nightly on GitHub (the pre-release, named after its date and commit; the
Windows build, shadPS4.exe in a zip), checked against the SHA-256 GitHub publishes for it (owner, 28-11-2026: the
nightly builds). shadPS4 keeps only one nightly on GitHub and deletes it when the next one comes, so no nightly can
be pinned: Install asks GitHub which one is the newest and puts that in. VERSION and the rest below are the nightly
this version of the app was made with, for the window's texts and Nexus Dependencies. The app says when a newer
nightly is out. Another build, a stable release or the nightly, is downloaded beside it in the version manager
(owner, 20-11-2026: as shadPS4's own launcher has one; core's builds).

Each build goes to %LOCALAPPDATA%\\bc250-windows-suite\\win-shadps4\\emulator\\<version>\\, and the file "current" there
names the one in use. The app's play mode starts that one, so the Steam shortcuts keep working when the version
changes.

shadPS4 keeps its files in a folder named user in the folder it starts in, when there is one (common/path_util.cpp
at the nightly's commit: its portable folder; without one, %APPDATA%\\shadPS4). So the app makes
%LOCALAPPDATA%\\bc250-windows-suite\\win-shadps4\\shadPS4\\user and starts every build in the folder above it
(start_folder): all builds share the settings, saves and system modules (userdata.shadps4_home).

shadPS4 for Windows needs Microsoft's Visual C++ runtime (after the Windows Portable Suite's shadPS4 Manager, which
lists shadPS4.exe's imports); runtime_missing() says when it is not there."""

from __future__ import annotations

import os
import re
import shutil
import sys
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from bc250_core import applog, builds
from bc250_core.builds import Build
from bc250_core.platform import app_data
from bc250_core.updates import Fetch, ReleaseInfo, github_fetch

from . import APP_ID, __version__

VERSION = "2026-12-02-e771049"          # the nightly this version of the app was made with (its folder name)
TAG = "Pre-release-shadPS4-2026-12-02-e771049b94e75517dbb8504ed159b0dce81f33b6"
ASSET = "shadps4-win64-sdl-2026-12-02-e771049.zip"
SHA256 = "27a1e212e0af62c8c9abaee7d9cb11f6e13950aaf48f965120fe2f0f750f0c7f"
SIZE = 33348212                         # bytes of the zip
SIZE_MB = round(SIZE / (1 << 20))       # for the question before downloading
NAME = "Pre-release-shadPS4-2026-12-02-e771049"                 # the release's name on GitHub
PUBLISHED = "2026-12-02"
MEMBER = "shadPS4.exe"                  # shadPS4's program, the same name in every build
REPO = "shadps4-emu/shadPS4"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{ASSET}"
RELEASE_PAGE = f"https://github.com/{REPO}/releases/tag/{TAG}"
CHUNK = 1 << 20
TIMEOUT = 30
RUNTIME_DLLS = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_atomic_wait.dll")
RUNTIME_PAGE = "https://aka.ms/vs/17/release/vc_redist.x64.exe"

Progress = Callable[[int, int], None]                   # bytes so far, total (0 when unknown)
Download = Callable[[str, Path, Progress | None], None]


class EmulatorError(Exception):
    pass


def emulator_home() -> Path:
    return app_data(APP_ID) / "emulator"


def emulator_log() -> Path:
    """The emulator log the View logs tab shows: the play mode writes it with shadPS4's own log copied in (core's
    gamelog)."""
    return app_data(APP_ID) / applog.EMULATOR_LOG


def start_folder() -> Path:
    """The folder every build starts in, made with its user folder: shadPS4 then keeps its files there, whichever
    build runs."""
    from .userdata import shadps4_home
    home = shadps4_home()
    home.mkdir(parents=True, exist_ok=True)
    return home.parent


def program(home: Path) -> Path | None:
    """shadPS4's program in the build in use, which the play mode starts; None when no build is in use."""
    return builds.program(home, MEMBER)


def command(home: Path, *args: str) -> list[str]:
    """shadPS4's command line: the program of the build in use, then *args*. EmulatorError when no build is in
    use. Started in start_folder()."""
    found = program(home)
    if found is None:
        raise EmulatorError("shadPS4 is not installed. Open the app and press Install.")
    return [str(found), *args]


def installed_version(home: Path) -> str:
    """The installed shadPS4 version ("2026-11-28-86aad15", "0.21.0"), "" when none is."""
    return builds.current(home, MEMBER)


def runtime_missing(system32: Path | None = None) -> list[str]:
    """The Visual C++ runtime's files shadPS4 needs that are not in System32 (the names); [] when all are there,
    and off Windows."""
    if system32 is None:
        if sys.platform != "win32":
            return []
        system32 = Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32"
    return [name for name in RUNTIME_DLLS if not (system32 / name).is_file()]


def download(url: str, dest: Path, progress: Progress | None = None) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": f"{APP_ID}/{__version__}"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response, dest.open("wb") as out:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        while chunk := response.read(CHUNK):
            out.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)


def unpack(archive: Path, folder: Path) -> None:
    """A release's zip unpacked into *folder* (core's builds.install calls it on the checked download). A name that
    would land outside the folder stops it before anything is written."""
    try:
        with zipfile.ZipFile(archive) as packed:
            for name in packed.namelist():
                parts = PurePosixPath(name.replace("\\", "/")).parts
                if not parts or parts[0] in ("/", "") or ".." in parts or ":" in parts[0]:
                    raise OSError(f"{archive.name} holds a file outside its folder: {name}")
            folder.mkdir(parents=True, exist_ok=True)
            packed.extractall(folder)
    except zipfile.BadZipFile as error:
        raise OSError(f"{archive.name} is damaged.") from error


def tested() -> Build:
    """The nightly this version of the app was made with. GitHub deletes it once the next nightly is out."""
    return Build(VERSION, NAME, PUBLISHED, builds.PRERELEASE, URL, ASSET, SHA256, SIZE, RELEASE_PAGE)


def newest(fetch: Fetch | None = None) -> Build:
    """The newest nightly on GitHub, with the SHA-256 GitHub publishes for it (EmulatorError when GitHub cannot be
    asked or has none)."""
    try:
        found = available(fetch)
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    nightly = next((build for build in found if build.kind == builds.PRERELEASE), None)
    if nightly is None:
        raise EmulatorError("GitHub has no shadPS4 nightly for Windows.")
    return nightly


def install(home: Path, fetch: Download = download, progress: Progress | None = None,
            find: Callable[[], Build] | None = None, unpack: builds.Unpack = unpack) -> str:
    """Puts the newest nightly in use (*find*: newest): from its folder when it is there, else downloaded, checked
    against GitHub's SHA-256 and unpacked. Other builds stay. Returns what was done. Nothing changes when a step
    fails (EmulatorError)."""
    build = (find or newest)()
    try:
        if (home / build.folder / MEMBER).is_file() and (home / build.folder / builds.INFO).is_file():
            builds.use(home, build.folder, MEMBER)
            return f"shadPS4 {build.version}, the newest nightly, is in use."
        builds.install(home, build, MEMBER, fetch, progress, unpack)
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    return f"shadPS4 {build.version}, the newest nightly, is installed."


_ASSET = re.compile(r"shadps4-win64-sdl-(.+)\.zip")


def _pick(release: dict, asset: dict) -> str | None:
    match = _ASSET.fullmatch(str(asset.get("name", "")))
    return match.group(1) if match else None


def available(fetch: Fetch | None = None) -> list[Build]:
    """The shadPS4 builds that can be downloaded, newest first: the stable releases and the pre-release (a nightly,
    named after its date and commit), each the Windows SDL zip (builds.BuildError when GitHub cannot be asked)."""
    return builds.github_builds(REPO, _pick, fetch or github_fetch(f"{APP_ID}/{__version__}"))


def install_build(home: Path, build: Build, fetch: Download = download, progress: Progress | None = None,
                  unpack: builds.Unpack = unpack) -> None:
    """Downloads *build* beside the others, checked against its SHA-256 and unpacked; not in use yet."""
    builds.install(home, build, MEMBER, fetch, progress, unpack, use_it=False)


def remove(home: Path) -> None:
    """Every installed shadPS4 build goes; shadPS4's own folder (saves, system modules, settings) stays."""
    shutil.rmtree(home, ignore_errors=True)


def newer_release(fetch: Fetch | None = None) -> ReleaseInfo | None:
    """shadPS4's newest nightly, which the window compares with the build in use; None when GitHub cannot be asked
    (nothing to say then)."""
    try:
        build = newest(fetch or github_fetch(f"{APP_ID}/{__version__}"))
    except EmulatorError:
        return None
    return ReleaseInfo(build.version, build.name, build.page, build.published, build.asset, build.url, build.size)
