# SPDX-License-Identifier: GPL-3.0-or-later
"""The PCSX2 this version of the app installs: the Windows build of one nightly on GitHub (owner, 28-11-2026: the
nightly builds; PCSX2 keeps its nightlies as pre-releases), pinned, checked against the SHA-256 this version of the app
holds for it. A newer nightly comes with a new version of the app; the app says when there is one. Another build, a
stable release or another nightly, is downloaded beside it in the version manager (owner, 20-11-2026: as shadPS4's
own launcher has one; core's builds), checked against the SHA-256 GitHub publishes for it.

The Windows build is a .7z with pcsx2-qt.exe and the files it comes with, its catalog in resources\\ among them
(catalogue.py). Windows' own tar unpacks it (core's builds.tar_unpack; Windows 11's reads a .7z). Each build goes to
%LOCALAPPDATA%\\bc250-windows-suite\\win-pcsx2\\emulator\\<version>\\, and the file "current" there names the one in
use, with the program's size in the build's build.json, so replaced() knows the size it had. The app's play mode
starts that one, so the Steam shortcuts keep working when the version changes.

PCSX2 on Windows keeps its data in Documents\\PCSX2, or beside its program in portable mode, which would give every
build its own. So the app starts PCSX2 with -datapath <the app's folder>, PCSX2's own option for that folder
(QtHost.cpp and Pcsx2Config.cpp at the pinned version: the folder's PCSX2\\ subfolder is the data folder, and the
settings are in its inis\\). Every build then shares %LOCALAPPDATA%\\bc250-windows-suite\\win-pcsx2\\PCSX2\\
(userdata.pcsx2_home): the BIOS, the memory cards, the saves and the settings.

PCSX2's own window offers its updates when it opens, and its updater replaces the program with another build when
asked to; the app then says so (replaced()), and Install puts the pinned build back."""

from __future__ import annotations

import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from bc250_core import builds
from bc250_core.builds import Build
from bc250_core import applog
from bc250_core.platform import app_data
from bc250_core.updates import Fetch, ReleaseInfo, github_fetch, version_tuple

from . import APP_ID, __version__

VERSION = "2.9.217"                     # a nightly (owner, 28-11-2026: the nightly builds)
TAG = f"v{VERSION}"
PUBLISHED = "2026-12-05"                # when GitHub published it
ASSET = f"pcsx2-{TAG}-windows-x64-Qt.7z"
SHA256 = "dfef5f1a5bb8d36d2e10ae799d9df9d3c918ec65a580950cb756ddff5d817bfc"
SIZE = 31915346                         # bytes of the archive
SIZE_MB = round(SIZE / (1 << 20))       # for the question before downloading
MEMBER = "pcsx2-qt.exe"                 # PCSX2's program, the same name in every build
# A build of one's own is PCSX2's archive: its program needs the Qt DLLs and the resources folder beside it.
CUSTOM = "archive (.7z)"
CUSTOM_FILTER = "PCSX2 archive (*.7z)"
REPO = "PCSX2/pcsx2"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{ASSET}"
RELEASE_PAGE = f"https://github.com/{REPO}/releases/tag/{TAG}"
DATA_PATH = "-datapath"                 # PCSX2's option for the folder its PCSX2\ data folder is made in
GAME_ARGS = ("-nogui", "-fullscreen", "--")     # before a game: PCSX2 alone, full screen; -nogui ends it with the game
# The Visual C++ runtime's files PCSX2's Windows build needs (the DLLs its program and its own DLLs import, read in
# the pinned build), and where Microsoft offers them.
RUNTIME_DLLS = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll")
RUNTIME_PAGE = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
CHUNK = 1 << 20
TIMEOUT = 30

Progress = Callable[[int, int], None]                   # bytes so far, total (0 when unknown)
Download = Callable[[str, Path, Progress | None], None]


class EmulatorError(Exception):
    pass


def emulator_home() -> Path:
    return app_data(APP_ID) / "emulator"


def data_parent() -> Path:
    """The folder -datapath names: PCSX2 makes its data folder, PCSX2\\, in it (userdata.pcsx2_home)."""
    return app_data(APP_ID)


def emulator_log() -> Path:
    """The emulator log the View logs tab shows (core's gamelog writes it)."""
    return applog.log_file(APP_ID).with_name(applog.EMULATOR_LOG)


def data_args(parent: Path | None = None) -> list[str]:
    """What tells PCSX2 to keep its data in *parent*\\PCSX2 (the app's own folder), not in Documents."""
    return [DATA_PATH, str(parent or data_parent())]


def command(home: Path, *args: str) -> list[str]:
    """PCSX2's command line: the program of the build in use and its data folder, then *args*. EmulatorError when no
    build is in use."""
    found = program(home)
    if found is None:
        raise EmulatorError("PCSX2 is not installed. Open the app and press Install.")
    return [str(found), *data_args(), *args]


def program(home: Path) -> Path | None:
    """PCSX2's program in the build in use, which the play mode starts; None when no build is in use."""
    return builds.program(home, MEMBER)


def build_folder(home: Path) -> Path | None:
    """The folder of the build in use, with its catalog in resources\\; None when no build is in use."""
    found = program(home)
    return None if found is None else found.parent


def installed_version(home: Path) -> str:
    """The installed PCSX2 version ("2.9.217"), "" when none is."""
    return builds.current(home, MEMBER)


def replaced(home: Path) -> bool:
    """Whether the program in use is no longer the one installed: PCSX2 updated itself in its own window (its updater
    writes the new build over the one it runs from). The size it had is in the build's build.json (core's builds)."""
    return builds.replaced(home, MEMBER)


def runtime_missing(system32: Path | None = None) -> list[str]:
    """The Visual C++ runtime's files PCSX2 needs that are not in System32 (the names); [] when all are there."""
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


def tested() -> Build:
    """The build this version of the app installs."""
    return Build(VERSION, TAG, PUBLISHED, builds.PRERELEASE, URL, ASSET, SHA256, SIZE, RELEASE_PAGE)


def install(home: Path, fetch: Download = download, progress: Progress | None = None,
            unpack: builds.Unpack = builds.tar_unpack) -> str:
    """Puts the pinned build in use: from its folder when it is there as it was installed (the pinned archive, by
    what build.json says of it, and the program at the size it had), else downloaded and checked. Other builds stay.
    Returns what was done. Nothing changes when a step fails (EmulatorError)."""
    try:
        if unchanged(home):
            builds.use(home, VERSION, MEMBER)
            return f"PCSX2 {VERSION} is in use."
        builds.install(home, tested(), MEMBER, fetch, progress, unpack=unpack, refused="this app expects")
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    return f"PCSX2 {VERSION} is installed."


def unchanged(home: Path) -> bool:
    """Whether the pinned build is in its folder as this app installed it."""
    known = next((b for b in builds.installed(home, MEMBER) if b.folder == VERSION), None)
    try:
        size = (home / VERSION / MEMBER).stat().st_size
    except OSError:
        return False
    return known is not None and known.sha256.lower() == SHA256 and known.member_size == size


_ASSET = re.compile(r"pcsx2-v(.+)-windows-x64-Qt\.7z")


def _pick(release: dict, asset: dict) -> str | None:
    match = _ASSET.fullmatch(str(asset.get("name", "")))
    return match.group(1) if match else None


def available(fetch: Fetch | None = None) -> list[Build]:
    """The PCSX2 builds that can be downloaded, newest first: the nightlies on the first page of GitHub's list and
    the newest stable release, which the nightlies push off that page (builds.BuildError when GitHub cannot be
    asked)."""
    fetch = fetch or github_fetch(f"{APP_ID}/{__version__}")
    stable = builds.github_latest(REPO, _pick, fetch)
    return builds.merged([stable] if stable is not None else [], builds.github_builds(REPO, _pick, fetch))


def install_build(home: Path, build: Build, fetch: Download = download, progress: Progress | None = None,
                  unpack: builds.Unpack = builds.tar_unpack) -> None:
    """Downloads *build* beside the others, checked against its SHA-256; not in use yet."""
    builds.install(home, build, MEMBER, fetch, progress, unpack=unpack, use_it=False)


def remove(home: Path) -> None:
    """Every installed PCSX2 build goes; PCSX2's own folder (BIOS, memory cards, saves, settings) stays."""
    shutil.rmtree(home, ignore_errors=True)


def newer_release(fetch: Fetch | None = None) -> ReleaseInfo | None:
    """PCSX2's newest build, a nightly or a stable release, when it is newer than the one this app brings; None when
    it is not, or when GitHub cannot be asked (nothing to say then)."""
    try:
        found = available(fetch)
    except builds.BuildError:
        return None
    best = max(found, key=lambda build: version_tuple(build.version), default=None)
    if best is None or version_tuple(best.version) <= version_tuple(VERSION):
        return None
    return ReleaseInfo(best.version, f"v{best.version}", best.page, best.published, best.asset, best.url, best.size)
