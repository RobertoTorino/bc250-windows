# SPDX-License-Identifier: GPL-3.0-or-later
"""The RPCS3 build this version of the app installs, pinned: the Windows build of one build on GitHub, checked
against its SHA-256 before it is installed. RPCS3 has no stable releases: it publishes a build for every change
(RPCS3/rpcs3-binaries-win, one release "build-<commit>" each) and now and then tags a version as a landmark
(v0.0.44). The app pins the build of a landmark, so the launch line and the advice in the app are tried with the
build they are for. It looks up RPCS3's newest landmark and says when there is a newer one than it brings. RPCS3's
newest build is downloaded beside it in the version manager (owner, 20-11-2026: as shadPS4's own launcher has one;
core's builds), checked against the SHA-256 GitHub publishes for it.

The Windows build is a .7z with rpcs3.exe and the files it comes with (its Qt DLLs, GuiConfigs, Icons, fonts).
Windows' own tar unpacks it (core's builds.tar_unpack; Windows 11's reads a .7z). Each build goes to
%LOCALAPPDATA%\\bc250-windows-suite\\win-rpcs3\\emulator\\<version>\\, and the file "current" there names the one in
use, with the program's size in the build's build.json, so replaced() knows the size it had. The app's play mode
starts that one, so the Steam shortcuts keep working when the version changes.

RPCS3 on Windows keeps its data beside its program, which would give every build its own. So the app starts RPCS3
with RPCS3_CONFIG_DIR set to the app's RPCS3 folder, RPCS3's own variable for that folder (fs::get_config_dir in
Utilities/File.cpp at the pinned build). RPCS3 keeps only what comes before the value's last separator, so the value
ends with one. Every build then shares %LOCALAPPDATA%\\bc250-windows-suite\\win-rpcs3\\RPCS3\\ (userdata.rpcs3_home):
the firmware, the installed games, the saves and the settings. A "portable" folder beside rpcs3.exe would win over
the variable; the builds have none.

RPCS3's own window offers its newest build when it opens, and replaces the program with it when asked to; the app
then says so (replaced()), and Install puts the pinned build back."""

from __future__ import annotations

import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from bc250_core import applog, builds
from bc250_core.builds import Build
from bc250_core.platform import app_data
from bc250_core.updates import Fetch, ReleaseInfo, github_fetch, latest_release, version_tuple

from . import APP_ID, __version__

LANDMARK = "0.0.44"                     # the tagged version the build is of
BUILD = 20684                           # RPCS3's build number, counted over its whole history (28-11-2026; every
#                                         pin since 24-10-2026 is after 19-10-2026, when RPCS3 began to re-attach
#                                         a controller that reconnects with a new device path; owner)
VERSION = f"{LANDMARK}-{BUILD}"         # as RPCS3 names its builds; also the folder it is installed in
COMMIT = "67d376314e61f6505b59cbe63734dacbac8528b4"
PUBLISHED = "2026-12-03"                # when GitHub published it
ASSET = f"rpcs3-v{VERSION}-{COMMIT[:8]}_win64_msvc.7z"
SHA256 = "b7b82dc14fc0071494e531299451a8b0d1dac5351ca22358890f59de199eb3d9"
SIZE = 37601087                         # bytes of the archive
SIZE_MB = round(SIZE / (1 << 20))       # for the question before downloading
MEMBER = "rpcs3.exe"                    # RPCS3's program, the same name in every build
# A build of one's own is RPCS3's archive: its program needs the Qt DLLs and the folders beside it.
CUSTOM = "archive (.7z)"
CUSTOM_FILTER = "RPCS3 archive (*.7z)"
REPO = "RPCS3/rpcs3"
BUILDS = "RPCS3/rpcs3-binaries-win"
TAG = f"build-{COMMIT}"                 # the build's release in BUILDS (Nexus Dependencies reads it)
URL = f"https://github.com/{BUILDS}/releases/download/{TAG}/{ASSET}"
RELEASE_PAGE = f"https://github.com/{REPO}/releases/tag/v{LANDMARK}"
CONFIG_DIR = "RPCS3_CONFIG_DIR"         # RPCS3's variable for the folder it keeps its data in
GAME_ARGS = ("--no-gui", "--fullscreen")        # before a game: RPCS3 alone, full screen; it ends with the game
# The Visual C++ runtime's files RPCS3's Windows build needs (the DLLs its Qt DLLs import, read in the pinned build),
# and where Microsoft offers them.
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


def data_folder() -> Path:
    """RPCS3's own folder, which RPCS3_CONFIG_DIR names (userdata.rpcs3_home)."""
    return app_data(APP_ID) / "RPCS3"


def rpcs3_log() -> Path:
    """RPCS3's own log on Windows: log\\RPCS3.log in its folder (fs::get_log_dir), new on every start."""
    return data_folder() / "log" / "RPCS3.log"


def emulator_log() -> Path:
    """The emulator log the View logs tab shows (core's gamelog writes it)."""
    return applog.log_file(APP_ID).with_name(applog.EMULATOR_LOG)


def environment(folder: Path | None = None) -> dict[str, str]:
    """What tells RPCS3 to keep its data in *folder* (the app's RPCS3 folder), not beside its program. The value ends
    with a separator: RPCS3 drops what comes after the last one."""
    return {CONFIG_DIR: str(folder or data_folder()).rstrip("\\/") + "\\"}


@contextmanager
def with_environment(folder: Path | None = None) -> Iterator[None]:
    """A program started within it gets environment(): RPCS3 started from the window. Put back after, so a program
    the app starts later, such as Steam, does not inherit it."""
    added = environment(folder)
    saved = {name: os.environ.get(name) for name in added}
    os.environ.update(added)
    try:
        yield
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def command(home: Path, *args: str) -> list[str]:
    """RPCS3's command line: the program of the build in use, then *args*. EmulatorError when no build is in use."""
    found = program(home)
    if found is None:
        raise EmulatorError("RPCS3 is not installed. Open the app and press Install.")
    return [str(found), *args]


def program(home: Path) -> Path | None:
    """RPCS3's program in the build in use, which the play mode starts; None when no build is in use."""
    return builds.program(home, MEMBER)


def installed_version(home: Path) -> str:
    """The installed RPCS3 build ("0.0.44-20684"), "" when none is."""
    return builds.current(home, MEMBER)


def replaced(home: Path) -> bool:
    """Whether the program in use is no longer the one installed: RPCS3 updated itself in its own window (it writes
    the new build over the one it runs from). The size it had is in the build's build.json (core's builds)."""
    return builds.replaced(home, MEMBER)


def runtime_missing(system32: Path | None = None) -> list[str]:
    """The Visual C++ runtime's files RPCS3 needs that are not in System32 (the names); [] when all are there."""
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
    return Build(VERSION, VERSION, PUBLISHED, builds.RELEASE, URL, ASSET, SHA256, SIZE, RELEASE_PAGE)


def install(home: Path, fetch: Download = download, progress: Progress | None = None,
            unpack: builds.Unpack = builds.tar_unpack) -> str:
    """Puts the pinned build in use: from its folder when it is there as it was installed (the pinned archive, by
    what build.json says of it, and the program at the size it had), else downloaded and checked. Other builds stay.
    Returns what was done. Nothing changes when a step fails (EmulatorError)."""
    try:
        if unchanged(home):
            builds.use(home, VERSION, MEMBER)
            return f"RPCS3 {VERSION} is in use."
        builds.install(home, tested(), MEMBER, fetch, progress, unpack=unpack, refused="this app expects")
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    return f"RPCS3 {VERSION} is installed."


def unchanged(home: Path) -> bool:
    """Whether the pinned build is in its folder as this app installed it."""
    known = next((b for b in builds.installed(home, MEMBER) if b.folder == VERSION), None)
    try:
        size = (home / VERSION / MEMBER).stat().st_size
    except OSError:
        return False
    return known is not None and known.sha256.lower() == SHA256 and known.member_size == size


_ASSET = re.compile(r"rpcs3-v(.+)-[0-9a-f]{8}_win64_msvc\.7z")


def _pick(release: dict, asset: dict) -> str | None:
    match = _ASSET.fullmatch(str(asset.get("name", "")))
    return match.group(1) if match else None


def available(fetch: Fetch | None = None) -> list[Build]:
    """RPCS3's newest build, the one that can be downloaded beside the pinned one (builds.BuildError when GitHub
    cannot be asked). Only the newest: RPCS3/rpcs3-binaries-win holds a release for each of its thousands of builds,
    and GitHub lists them by their tag, not by date."""
    latest = builds.github_latest(BUILDS, _pick, fetch or github_fetch(f"{APP_ID}/{__version__}"))
    return [latest] if latest is not None else []


def install_build(home: Path, build: Build, fetch: Download = download, progress: Progress | None = None,
                  unpack: builds.Unpack = builds.tar_unpack) -> None:
    """Downloads *build* beside the others, checked against its SHA-256; not in use yet."""
    builds.install(home, build, MEMBER, fetch, progress, unpack=unpack, use_it=False)


def remove(home: Path) -> None:
    """Every installed RPCS3 build goes; RPCS3's own folder (firmware, saves, settings, installed games) stays."""
    shutil.rmtree(home, ignore_errors=True)


def newer_release(fetch: Fetch | None = None) -> ReleaseInfo | None:
    """RPCS3's newest landmark when it is newer than the one this app brings; None when it is not, or when GitHub
    cannot be asked (nothing to say then)."""
    latest = latest_release(REPO, fetch=fetch, user_agent=f"{APP_ID}/{__version__}")
    if latest.error or version_tuple(latest.version) <= version_tuple(LANDMARK):
        return None
    return latest
