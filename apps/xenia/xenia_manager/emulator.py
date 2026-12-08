# SPDX-License-Identifier: GPL-3.0-or-later
"""The Xenia build this version of the app installs, pinned: the Windows build of one Xenia Canary build on GitHub,
checked against its SHA-256 before it is installed. Xenia has no stable releases: Xenia Canary publishes a build for
almost every change, a release of xenia-canary/xenia-canary tagged with the commit it was built from (60622f4), all
of them marked experimental. The app pins one build there, so the launch line and the advice in the app are for
the build they name. It looks up the newest build and says when there is a newer one than it brings. A tag is a
commit, not a number, so "newer" is the latest release published after the pinned one. Another build is downloaded
beside it in the version manager (owner, 20-11-2026: as shadPS4's own launcher has one; core's builds), checked
against the SHA-256 GitHub publishes for it.

The Windows build is a .7z with xenia_canary.exe and the files it comes with. Windows' own tar unpacks it (core's
builds.tar_unpack; Windows 11's reads a .7z). Each build goes to
%LOCALAPPDATA%\\bc250-windows-suite\\win-xenia\\emulator\\<build>\\, and the file "current" there names the one in use.
The app's play mode starts that one, so the Steam shortcuts keep working when the build changes.

Xenia on Windows keeps its settings, saves and installed content beside its program, which would give every build
its own. So the app starts Xenia with --storage_root=<xenia_home()>, Xenia's own option for that folder (xenia_main.cc
at the pinned commit: a storage_root given this way is used as it is, and the settings file is read from it). Every
build then shares %LOCALAPPDATA%\\bc250-windows-suite\\win-xenia\\Xenia\\: its settings (CONFIG,
xenia-canary.config.toml), saves and installed content. Xenia writes its log where --log_file says: xenia.log
beside the app's own log. The play mode copies it into the emulator log, emulator.log, between lines of its own
(core's gamelog), and the View logs tab shows that. running() says whether the installed Xenia runs (the app's
More settings window leaves its settings alone then)."""

from __future__ import annotations

import os
import shutil
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from bc250_core import builds, processes
from bc250_core.builds import Build
from bc250_core import applog
from bc250_core.platform import app_data
from bc250_core.processes import Snapshot
from bc250_core.updates import Fetch, ReleaseInfo, github_fetch

from . import APP_ID, __version__

BUILD = "60622f4"                       # the build's tag: the commit it was built from
COMMIT = "60622f44f12250c49d55bb719a1321cb48d8438e"
PUBLISHED = "2026-12-02T19:28:35Z"      # when GitHub published it: a later release is a newer build
VERSION = BUILD                         # how the app names it; also the folder it is installed in
ASSET = "xenia_canary_windows.7z"       # the same name in every build's release
SHA256 = "545847cd235deeb317e945fd323fd377c6b7d0cc9d247474fbfd076f322dfbb9"
SIZE = 4042226                          # bytes of the archive
SIZE_MB = round(SIZE / (1 << 20))       # for the question before downloading
MEMBER = "xenia_canary.exe"             # Xenia's program, the same name in every build
CONFIG = "xenia-canary.config.toml"     # Xenia's settings file, in xenia_home()
REPO = "xenia-canary/xenia-canary"
URL = f"https://github.com/{REPO}/releases/download/{BUILD}/{ASSET}"
RELEASE_PAGE = f"https://github.com/{REPO}/releases/tag/{BUILD}"
STORAGE = "--storage_root"              # Xenia's option for the folder of its settings, saves and content
LOG_FILE = "--log_file"                 # and for its log, which it writes anew each time it starts (logging.cc)
GAME_ARGS = ("--fullscreen=true",)      # before a game's file: Xenia's options take --name=value
# The Visual C++ runtime's files Xenia's Windows build needs, and where Microsoft offers them (after the Windows
# Portable Suite's Xenia Manager).
RUNTIME_DLLS = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_atomic_wait.dll")
RUNTIME_PAGE = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
CHUNK = 1 << 20
TIMEOUT = 30

Progress = Callable[[int, int], None]                   # bytes so far, total (0 when unknown)
Download = Callable[[str, Path, Progress | None], None]


class EmulatorError(Exception):
    pass


def emulator_home() -> Path:
    return app_data(APP_ID) / "emulator"


def xenia_home() -> Path:
    """Xenia's own folder, shared by every build: its settings, saves and installed content."""
    return app_data(APP_ID) / "Xenia"


OWN_LOG = "xenia.log"


def log_file() -> Path:
    """Xenia's own log, beside the app's: the play mode copies it into the emulator log."""
    return applog.log_file(APP_ID).with_name(OWN_LOG)


def emulator_log() -> Path:
    """The emulator log the View logs tab shows (core's gamelog writes it)."""
    return applog.log_file(APP_ID).with_name(applog.EMULATOR_LOG)


def storage_args(home: Path | None = None) -> list[str]:
    """What tells Xenia to keep its settings, saves and content in *home* (xenia_home()), not beside its program."""
    return [f"{STORAGE}={home or xenia_home()}"]


def command(home: Path, *args: str) -> list[str]:
    """Xenia's command line: the program of the build in use, its storage folder and its log file, then *args*.
    EmulatorError when no build is in use."""
    found = program(home)
    if found is None:
        raise EmulatorError("Xenia is not installed. Open the app and press Install.")
    return [str(found), *storage_args(), f"{LOG_FILE}={log_file()}", *args]


def is_xenia(name: str, _pid: int) -> bool:
    """Whether a process is Xenia: its program's name, as Windows lists it (in any case)."""
    return name.lower() == MEMBER


def running(take: Snapshot | None = None) -> bool:
    """Whether Xenia runs. Xenia writes its settings when it starts and keeps them while it runs, so nothing in them
    is written then."""
    return bool(processes.find(is_xenia, take))


def end(take: Snapshot | None = None) -> list[int]:
    """Ends Xenia at once, with everything it started (Exit Xenia); the processes that were ended."""
    return processes.end(processes.find(is_xenia, take), take)


def program(home: Path) -> Path | None:
    """Xenia's program in the build in use, which the play mode starts; None when no build is in use."""
    return builds.program(home, MEMBER)


def installed_version(home: Path) -> str:
    """The installed Xenia build ("60622f4"), "" when none is."""
    return builds.current(home, MEMBER)


def runtime_missing(system32: Path | None = None) -> list[str]:
    """The Visual C++ runtime's files Xenia needs that are not in System32 (the names); [] when all are there, and
    off Windows."""
    if system32 is None:
        if sys.platform != "win32":
            return []
        system32 = Path(os.environ.get("SystemRoot") or r"C:\\Windows") / "System32"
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
    """The build this version of the app was tried with."""
    return Build(VERSION, f"{BUILD}_canary_experimental", PUBLISHED[:10], builds.RELEASE, URL, ASSET, SHA256, SIZE,
                 RELEASE_PAGE)


def install(home: Path, fetch: Download = download, progress: Progress | None = None,
            unpack: builds.Unpack = builds.tar_unpack) -> str:
    """Puts the pinned build in use: from its folder when it is there as it was installed (the pinned archive, by
    what build.json says of it, and the program at the size it had), else downloaded and checked. Other builds stay.
    Returns what was done. Nothing changes when a step fails (EmulatorError)."""
    try:
        if unchanged(home):
            builds.use(home, VERSION, MEMBER)
            return f"Xenia {BUILD} is in use."
        builds.install(home, tested(), MEMBER, fetch, progress, unpack=unpack, refused="this app expects")
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    return f"Xenia {BUILD} is installed."


def unchanged(home: Path) -> bool:
    """Whether the pinned build is in its folder as this app installed it."""
    known = next((b for b in builds.installed(home, MEMBER) if b.folder == VERSION), None)
    try:
        size = (home / VERSION / MEMBER).stat().st_size
    except OSError:
        return False
    return known is not None and known.sha256.lower() == SHA256 and known.member_size == size


def _pick(release: dict, asset: dict) -> str | None:
    tag = str(release.get("tag_name", "")).strip()
    return tag if tag and asset.get("name") == ASSET else None


def available(fetch: Fetch | None = None) -> list[Build]:
    """The Xenia Canary builds that can be downloaded, newest first (builds.BuildError when GitHub cannot be
    asked)."""
    return builds.github_builds(REPO, _pick, fetch or github_fetch(f"{APP_ID}/{__version__}"))


def install_build(home: Path, build: Build, fetch: Download = download, progress: Progress | None = None,
                  unpack: builds.Unpack = builds.tar_unpack) -> None:
    """Downloads *build* beside the others, checked against its SHA-256; not in use yet."""
    builds.install(home, build, MEMBER, fetch, progress, unpack=unpack, use_it=False)


def remove(home: Path) -> None:
    """Every installed Xenia build goes; Xenia's own folder (settings, saves, installed content) stays."""
    shutil.rmtree(home, ignore_errors=True)


def newer_release(fetch: Fetch | None = None) -> ReleaseInfo | None:
    """Xenia's newest build when it was published after the one this app brings; None when it was not, or when
    GitHub cannot be asked (nothing to say then). The builds are tagged with a commit, which core's latest_release
    does not read as a version, so the app reads the release itself."""
    fetch = fetch or github_fetch(f"{APP_ID}/{__version__}")
    try:
        data = fetch(f"https://api.github.com/repos/{REPO}/releases/latest")
    except (urllib.error.URLError, OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    tag = str(data.get("tag_name", "")).strip()
    published = str(data.get("published_at", ""))
    if not tag or tag == BUILD or published <= PUBLISHED:          # ISO 8601 in UTC: compared as text
        return None
    return ReleaseInfo(tag, tag, str(data.get("html_url") or f"https://github.com/{REPO}/releases/tag/{tag}"),
                       published[:10])
