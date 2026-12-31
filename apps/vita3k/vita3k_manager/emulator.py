# SPDX-License-Identifier: GPL-3.0-or-later
"""The Vita3K builds of the app: the build this version of the app installs, pinned (the Windows build of one build
on GitHub, checked against its SHA-256), and any other build Vita3K publishes, beside it (owner, 20-11-2026: the
version manager of shadPS4's own launcher, core's builds). Vita3K has no stable releases: it publishes a build for
every change, each one kept in Vita3K/Vita3K-builds (a release per build, tagged with its number, 4527). Install
puts the pinned build in use; another build is downloaded in the version manager, checked against the SHA-256 GitHub
publishes for it.

The Windows build is a .7z with Vita3K.exe and the files it comes with (its Qt and FFmpeg DLLs, data, shaders).
Windows' own tar unpacks it (core's builds.tar_unpack; Windows 11's reads a .7z). Each build goes to
%LOCALAPPDATA%\\bc250-windows-suite\\win-vita3k\\emulator\\<build>\\, and the file "current" there names the one in
use, with the program's size in the build's build.json, so replaced() knows the size it had. The app's play mode
starts that one, so a game starts whichever build is in use.

Vita3K on Windows keeps its settings and its log beside its program, which would give every build its own. With a
folder named portable beside the program, it keeps everything in that folder instead (app::init_paths at the pinned
build): config.yml, vita3k.log, the games' own settings and the PS Vita's storage in fs. So before Vita3K starts, the
app makes portable in the build in use a junction to the app's Vita3K folder (point; command()). Every build then
shares %LOCALAPPDATA%\\bc250-windows-suite\\win-vita3k\\Vita3K\\ (userdata.config_dir): the firmware, the installed
games, the saves and the settings. A junction is a link: deleting a build deletes the link, never the folder it
points to. A junction needs no administrator."""

from __future__ import annotations

import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from bc250_core import applog, builds, processes
from bc250_core.builds import Build
from bc250_core.platform import app_data
from bc250_core.processes import Snapshot
from bc250_core.updates import Fetch, ReleaseInfo, github_fetch

from . import APP_ID, __version__

BUILD = 4831                            # Vita3K's build number, counted over its whole history
VERSION = str(BUILD)                    # how the app names it; also the folder it is installed in
SEMVER = "0.2.1"                        # what it calls itself (Vita3K --version: v0.2.1 4464-586891c5)
COMMIT = "c804ebf31ddb088818507312dcbf2ff7b6e1727a"
PUBLISHED = "2026-12-30"                # when GitHub published it
ASSET = "vita3k-4831-c804ebf31-windows-x86_64.7z"  # the file name: its short commit grows with the history
SHA256 = "be9cb5270b56445c707959c3e35b055b648d44d25e5ed0ae4d111a3b1d69cb9b"
SIZE = 24897603                         # bytes of the archive
SIZE_MB = round(SIZE / (1 << 20))       # for the question before downloading
MEMBER = "Vita3K.exe"                   # Vita3K's program, the same name in every build
# A build of one's own is Vita3K's archive: its program needs the Qt files and the folders beside it.
CUSTOM = "archive (.7z)"
CUSTOM_FILTER = "Vita3K archive (*.7z)"
REPO = "Vita3K/Vita3K"
BUILDS = "Vita3K/Vita3K-builds"
URL = f"https://github.com/{BUILDS}/releases/download/{VERSION}/{ASSET}"
RELEASE_PAGE = f"https://github.com/{BUILDS}/releases/tag/{VERSION}"
PORTABLE = "portable"                   # beside the program: the folder Vita3K keeps everything in
LOG = "vita3k.log"                      # Vita3K's own log in that folder, new on every start
# The Visual C++ runtime's files Vita3K's Windows build needs (the DLLs Vita3K.exe and its Qt DLLs import, read in
# the pinned build), and where Microsoft offers them.
RUNTIME_DLLS = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
                "msvcp140_atomic_wait.dll")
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
    """The app's Vita3K folder, which every build's portable junction points to (userdata.config_dir)."""
    return app_data(APP_ID) / "Vita3K"


def vita3k_log() -> Path:
    """Vita3K's own log: vita3k.log in its folder, new on every start."""
    return data_folder() / LOG


def emulator_log() -> Path:
    """The emulator log the View logs tab shows (core's gamelog writes it)."""
    return applog.log_file(APP_ID).with_name(applog.EMULATOR_LOG)


def _same(link: Path, folder: Path) -> bool:
    try:
        return os.path.samefile(link, folder)
    except OSError:
        return False


def _junction(target: Path, link: Path) -> None:
    """*link* made a junction to *target*, as mklink /J makes one (CPython's own call for it)."""
    import _winapi
    _winapi.CreateJunction(str(target), str(link))


def point(folder: Path, data: Path, make: Callable[[Path, Path], None] | None = None) -> None:
    """Has the build in *folder* keep everything in *data*: a junction named portable beside its program. A junction
    that points elsewhere, such as to a folder that was moved, is made again. A real folder named portable is the
    build's own and stays: that build then keeps its own data."""
    link = folder / PORTABLE
    if link.is_junction():
        if _same(link, data):
            return
        os.rmdir(link)                  # the link alone; what it points to stays
    elif os.path.lexists(link):
        return
    data.mkdir(parents=True, exist_ok=True)
    (make or _junction)(data, link)


def program(home: Path) -> Path | None:
    """Vita3K's program in the build in use, which the play mode starts; None when no build is in use."""
    return builds.program(home, MEMBER)


def command(home: Path, *args: str, data: Path | None = None) -> list[str]:
    """Vita3K's command line: the program of the build in use, then *args*. The build is pointed at the app's Vita3K
    folder first (point). EmulatorError when no build is in use, or when the junction cannot be made."""
    found = program(home)
    if found is None:
        raise EmulatorError("Vita3K is not installed. Open the app and press Install.")
    try:
        point(found.parent, data or data_folder())
    except OSError as error:
        raise EmulatorError(f"Vita3K's folder could not be set: {error}") from error
    return [str(found), *args]


def installed_version(home: Path) -> str:
    """The installed Vita3K build ("4527"), "" when none is."""
    return builds.current(home, MEMBER)


def replaced(home: Path) -> bool:
    """Whether the program in use is no longer the one installed: another build was written over it. The size it had
    is in the build's build.json (core's builds)."""
    return builds.replaced(home, MEMBER)


def runtime_missing(system32: Path | None = None) -> list[str]:
    """The Visual C++ runtime's files Vita3K needs that are not in System32 (the names); [] when all are there."""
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
    return Build(VERSION, f"Build: {VERSION}", PUBLISHED, builds.RELEASE, URL, ASSET, SHA256, SIZE, RELEASE_PAGE)


def install(home: Path, fetch: Download = download, progress: Progress | None = None,
            unpack: builds.Unpack = builds.tar_unpack) -> str:
    """Puts the pinned build in use: from its folder when it is there as it was installed (the pinned archive, by
    what build.json says of it, and the program at the size it had), else downloaded and checked. Other builds stay.
    Returns what was done. Nothing changes when a step fails (EmulatorError)."""
    try:
        if unchanged(home):
            builds.use(home, VERSION, MEMBER)
            return f"Vita3K build {VERSION} is in use."
        builds.install(home, tested(), MEMBER, fetch, progress, unpack=unpack, refused="this app expects")
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    return f"Vita3K build {VERSION} is installed."


def unchanged(home: Path) -> bool:
    """Whether the pinned build is in its folder as this app installed it."""
    known = next((b for b in builds.installed(home, MEMBER) if b.folder == VERSION), None)
    try:
        size = (home / VERSION / MEMBER).stat().st_size
    except OSError:
        return False
    return known is not None and known.sha256.lower() == SHA256 and known.member_size == size


_ASSET = re.compile(r"vita3k-(\d+)-[0-9a-f]{7,40}-windows-x86_64\.7z")


def _pick(release: dict, asset: dict) -> str | None:
    tag = str(release.get("tag_name", "")).strip()
    match = _ASSET.fullmatch(str(asset.get("name", "")))
    return tag if match and match.group(1) == tag else None


def available(fetch: Fetch | None = None) -> list[Build]:
    """The builds on Vita3K/Vita3K-builds that can be downloaded, newest first (builds.BuildError when GitHub cannot
    be asked)."""
    return builds.github_builds(BUILDS, _pick, fetch or github_fetch(f"{APP_ID}/{__version__}"))


def install_build(home: Path, build: Build, fetch: Download = download, progress: Progress | None = None,
                  unpack: builds.Unpack = builds.tar_unpack) -> None:
    """Downloads *build* beside the others, checked against its SHA-256; not in use yet."""
    builds.install(home, build, MEMBER, fetch, progress, unpack=unpack, use_it=False)


def remove(home: Path) -> None:
    """Every installed Vita3K build goes; the app's Vita3K folder (firmware, games, saves, settings) stays: each
    build's portable is a junction, and deleting one deletes the link alone."""
    shutil.rmtree(home, ignore_errors=True)


def newer_release(fetch: Fetch | None = None) -> ReleaseInfo | None:
    """Vita3K's newest build when it is newer than the one this app brings; None when it is not, or when GitHub
    cannot be asked (nothing to say then). The builds are tagged with their number alone, which core's
    latest_release does not read as a version, so the app reads the tag itself."""
    fetch = fetch or github_fetch(f"{APP_ID}/{__version__}")
    try:
        data = fetch(f"https://api.github.com/repos/{BUILDS}/releases/latest")
    except (urllib.error.URLError, OSError, ValueError) as error:
        applog.once(f"GitHub could not be asked for a newer build: {error}")
        return None
    if not isinstance(data, dict):
        return None
    tag = str(data.get("tag_name", "")).strip()
    if not tag.isdigit() or int(tag) <= BUILD:
        return None
    return ReleaseInfo(tag, tag, str(data.get("html_url") or f"https://github.com/{BUILDS}/releases/tag/{tag}"),
                       str(data.get("published_at", ""))[:10])


def is_vita3k(name: str, _pid: int) -> bool:
    """Whether a process is Vita3K: its program's name, as Windows lists it (Vita3K.exe, in any case)."""
    return name.lower() == MEMBER.lower()


def running(take: Snapshot | None = None) -> bool:
    """Whether Vita3K runs. Vita3K writes its settings back when it closes, so nothing in them is written while it
    runs."""
    return bool(processes.find(is_vita3k, take))


def end(take: Snapshot | None = None) -> list[int]:
    """Ends Vita3K at once, with everything it started (Exit Vita3K); the processes that were ended."""
    return processes.end(processes.find(is_vita3k, take), take)
