# SPDX-License-Identifier: GPL-3.0-or-later
"""The KytyPS5 build this version of the app installs, pinned: the Windows build of one KytyPS5 release on GitHub,
checked against its SHA-256 before it is installed. KytyPS5 names a release after its date and the commit it was
built from (KytyPS5-2026-12-04-d3e3251), and its Windows build is a zip of the whole folder. The app pins one
release, so the launch line in the app is for the build it names. It looks up the newest release and says when
there is a newer one than it brings. A tag is a date and a commit, not a number, so "newer" is the latest release
published after the pinned one. Another build is downloaded beside it in the version manager (core's builds),
checked against the SHA-256 GitHub publishes for it.

The zip holds kyty_emulator.exe and the files it comes with. Each build goes to
%LOCALAPPDATA%\\bc250-windows-suite\\win-kytyps5\\emulator\\<build>\\, and the file "current" there names the one in
use. The app's play mode starts that one, so a game starts whichever build is in use.

KytyPS5 keeps its saves and caches in the folder it is started from (_SaveData and the others, libSaveData.cpp at
the pinned commit), which would give every build its own when started beside its program. So the app starts it
from kyty_home(), %LOCALAPPDATA%\\bc250-windows-suite\\win-kytyps5\\KytyPS5\\, which every build shares. KytyPS5
finds its own files (assets) beside its program whatever folder it is started from. It writes its log where
--printf-output-file says (log.cpp): kyty.log beside the app's own log. The play mode copies it into the emulator
log, emulator.log, between lines of its own (core's gamelog), and the View logs tab shows that."""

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

from bc250_core import applog, builds, processes
from bc250_core.builds import Build
from bc250_core.platform import app_data
from bc250_core.processes import Snapshot
from bc250_core.updates import Fetch, ReleaseInfo, github_fetch

from . import APP_ID, __version__

VERSION = "2026-12-04-d3e3251"          # KytyPS5 names a release after its date and commit; also its folder
COMMIT = "d3e325159e5ce6cdb580c6f6b360430489fd0cda"
TAG = f"KytyPS5-{VERSION}"
PUBLISHED = "2026-12-04T01:23:55Z"      # when GitHub published it: a later release is a newer build
ASSET = f"{TAG}-Windows-x64.zip"
SHA256 = "fe9d6a1541fb995b01a96b0323af47420ce7a3c6460fd2356c1133b601113ca0"
SIZE = 27665418                         # bytes of the archive
SIZE_MB = round(SIZE / (1 << 20))       # for the question before downloading
MEMBER = "kyty_emulator.exe"            # KytyPS5's program, the same name in every build
REPO = "KytyPS5/KytyPS5"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{ASSET}"
RELEASE_PAGE = f"https://github.com/{REPO}/releases/tag/{TAG}"
# The Windows build in a release's files: its version is the date and commit in the name.
_ASSET = re.compile(r"KytyPS5-(\d{4}-\d\d-\d\d-[0-9a-f]+)-Windows-x64\.zip")
LOG_ARGS = ("--printf-direction", "File", "--printf-output-file")      # then the file: KytyPS5's log goes there
SAVES = "_SaveData"                     # the saves, in kyty_home(): a folder for each game by its ID
OWN_LOG = "kyty.log"
CUSTOM = "archive (.zip)"               # what a custom build is, in the version manager's words
CUSTOM_FILTER = "KytyPS5 archive (*.zip)"
# The Visual C++ runtime's files KytyPS5's Windows build needs (the DLLs its program and its own DLLs import, read in
# the pinned build), and where Microsoft offers them.
RUNTIME_DLLS = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
                "msvcp140_atomic_wait.dll", "msvcp140_codecvt_ids.dll")
RUNTIME_PAGE = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
CHUNK = 1 << 20
TIMEOUT = 30

Progress = Callable[[int, int], None]                   # bytes so far, total (0 when unknown)
Download = Callable[[str, Path, Progress | None], None]


class EmulatorError(Exception):
    pass


def emulator_home() -> Path:
    return app_data(APP_ID) / "emulator"


def kyty_home() -> Path:
    """The folder KytyPS5 is started from, shared by every build: its saves and its caches."""
    return app_data(APP_ID) / "KytyPS5"


def start_folder(home: Path | None = None) -> Path:
    """kyty_home(), made when it is missing: the play mode starts KytyPS5 in it."""
    home = home or kyty_home()
    home.mkdir(parents=True, exist_ok=True)
    return home


def log_file() -> Path:
    """KytyPS5's own log, beside the app's: the play mode copies it into the emulator log."""
    return applog.log_file(APP_ID).with_name(OWN_LOG)


def emulator_log() -> Path:
    """The emulator log the View logs tab shows (core's gamelog writes it)."""
    return applog.log_file(APP_ID).with_name(applog.EMULATOR_LOG)


def command(home: Path, *args: str) -> list[str]:
    """KytyPS5's command line: the program of the build in use and its log file, then *args*. EmulatorError when no
    build is in use."""
    found = program(home)
    if found is None:
        raise EmulatorError("KytyPS5 is not installed. Open the app and press Install.")
    return [str(found), *LOG_ARGS, str(log_file()), *args]


def is_kyty(name: str, _pid: int) -> bool:
    """Whether a process is KytyPS5: its program's name, as Windows lists it (in any case)."""
    return name.lower() == MEMBER


def running(take: Snapshot | None = None) -> bool:
    """Whether KytyPS5 runs."""
    return bool(processes.find(is_kyty, take))


def end(take: Snapshot | None = None) -> list[int]:
    """Ends KytyPS5 at once, with everything it started (Exit KytyPS5); the processes that were ended."""
    return processes.end(processes.find(is_kyty, take), take)


def program(home: Path) -> Path | None:
    """KytyPS5's program in the build in use, which the play mode starts; None when no build is in use."""
    return builds.program(home, MEMBER)


def installed_version(home: Path) -> str:
    """The installed KytyPS5 build ("2026-12-04-d3e3251"), "" when none is."""
    return builds.current(home, MEMBER)


def runtime_missing(system32: Path | None = None) -> list[str]:
    """The Visual C++ runtime's files KytyPS5 needs that are not in System32 (the names); [] when all are there."""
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
    """The build this version of the app installs."""
    return Build(VERSION, TAG, PUBLISHED[:10], builds.RELEASE, URL, ASSET, SHA256, SIZE, RELEASE_PAGE)


def install(home: Path, fetch: Download = download, progress: Progress | None = None,
            unpack: builds.Unpack = unpack) -> str:
    """Puts the pinned build in use: from its folder when it is there as it was installed (the pinned archive, by
    what build.json says of it, and the program at the size it had), else downloaded and checked. Other builds stay.
    Returns what was done. Nothing changes when a step fails (EmulatorError)."""
    try:
        if unchanged(home):
            builds.use(home, VERSION, MEMBER)
            return f"KytyPS5 {VERSION} is in use."
        builds.install(home, tested(), MEMBER, fetch, progress, unpack=unpack, refused="this app expects")
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    return f"KytyPS5 {VERSION} is installed."


def unchanged(home: Path) -> bool:
    """Whether the pinned build is in its folder as this app installed it."""
    known = next((b for b in builds.installed(home, MEMBER) if b.folder == VERSION), None)
    try:
        size = (home / VERSION / MEMBER).stat().st_size
    except OSError:
        return False
    return known is not None and known.sha256.lower() == SHA256 and known.member_size == size


def _pick(_release: dict, asset: dict) -> str | None:
    """A build's version from its file: the release's date and commit."""
    match = _ASSET.fullmatch(str(asset.get("name", "")))
    return match[1] if match else None


def available(fetch: Fetch | None = None) -> list[Build]:
    """The KytyPS5 builds that can be downloaded, newest first, each the Windows zip with the SHA-256 GitHub
    publishes (builds.BuildError when GitHub cannot be asked)."""
    return builds.github_builds(REPO, _pick, fetch or github_fetch(f"{APP_ID}/{__version__}"))


def install_build(home: Path, build: Build, fetch: Download = download, progress: Progress | None = None,
                  unpack: builds.Unpack = unpack) -> None:
    """Downloads *build* beside the others, checked against its SHA-256; not in use yet."""
    builds.install(home, build, MEMBER, fetch, progress, unpack=unpack, use_it=False)


def remove(home: Path) -> None:
    """Every installed KytyPS5 build goes; the folder it is started from (saves, caches) stays."""
    shutil.rmtree(home, ignore_errors=True)


def newer_release(fetch: Fetch | None = None) -> ReleaseInfo | None:
    """KytyPS5's newest release when it was published after the one this app brings; None when it was not, or when
    GitHub cannot be asked (nothing to say then). The releases are tagged with a date and a commit, which core's
    latest_release does not read as a version, so the app reads the release itself."""
    fetch = fetch or github_fetch(f"{APP_ID}/{__version__}")
    try:
        data = fetch(f"https://api.github.com/repos/{REPO}/releases/latest")
    except (urllib.error.URLError, OSError, ValueError) as error:
        applog.once(f"GitHub could not be asked for a newer build: {error}")
        return None
    if not isinstance(data, dict):
        return None
    tag = str(data.get("tag_name", "")).strip()
    published = str(data.get("published_at", ""))
    if not tag or tag == TAG or published <= PUBLISHED:            # ISO 8601 in UTC: compared as text
        return None
    return ReleaseInfo(tag, tag, str(data.get("html_url") or f"https://github.com/{REPO}/releases/tag/{tag}"),
                       published[:10])
