# SPDX-License-Identifier: GPL-3.0-or-later
"""The PPSSPP release this version of the app installs, pinned: the Windows build of a tagged release on GitHub,
checked against the SHA-256 this version of the app holds for it. A newer PPSSPP comes with a new version of the app;
the app looks up PPSSPP's newest release and says when there is a newer one than it brings. Another release is
downloaded beside it in the version manager (owner, 20-11-2026: as shadPS4's own launcher has one; core's builds),
checked against the SHA-256 GitHub publishes for it.

The Windows build is a zip with PPSSPPWindows64.exe and its assets\\ folder beside it; the program imports only
Windows' own DLLs (read in the pinned build), so it needs no Visual C++ runtime. Each build goes to
%LOCALAPPDATA%\\bc250-windows-suite\\win-ppsspp\\emulator\\<version>\\, and the file "current" there names the one in
use, with the program's size in the build's build.json. The app's play mode starts that one, so a game
starts whichever build is in use.

PPSSPP on Windows keeps its memory stick in memstick\\ beside its program, which would give every build its own. With
an installed.txt beside the program, it takes the folder on that file's first line instead (Windows/main.cpp,
InitMemstickDirectory, at the pinned version), the way PPSSPP's own "Memory Stick in installed.txt" setting writes it:
a UTF-8 byte order mark, then the folder. The app writes it into the build in use before PPSSPP starts (command()),
so every build shares %LOCALAPPDATA%\\bc250-windows-suite\\win-ppsspp\\PPSSPP\\ (ppsspp_home): the settings,
the saves and the memory stick games. PPSSPP's own window only says when a newer release is out."""

from __future__ import annotations

import re
import shutil
import urllib.error
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from bc250_core import applog, builds, processes
from bc250_core.builds import Build
from bc250_core.platform import app_data
from bc250_core.processes import Snapshot
from bc250_core.updates import Fetch, ReleaseInfo, github_fetch

from . import APP_ID, __version__

VERSION = "2.0.2"
TAG = f"v{VERSION}"
PUBLISHED = "2026-12-22"                # when GitHub published it
ASSET = f"PPSSPP-{TAG}-Windows-x64.zip"
SHA256 = "2daea2ef643667d199978168d4a45d15dea50a37d0136a6f5283a68855250b0c"
SIZE = 20742586                         # bytes of the zip
SIZE_MB = round(SIZE / (1 << 20))       # for the question before downloading
MEMBER = "PPSSPPWindows64.exe"          # PPSSPP's program, the same name in every build
# A build of one's own is PPSSPP's zip: its program needs the assets folder beside it.
CUSTOM = "archive (.zip)"
CUSTOM_FILTER = "PPSSPP archive (*.zip)"
REPO = "hrydgard/ppsspp"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{ASSET}"
RELEASE_PAGE = f"https://github.com/{REPO}/releases/tag/{TAG}"
POINTER = "installed.txt"               # beside the program: the folder of PPSSPP's memory stick
LOG_OPTION = "--log="                   # PPSSPP's option for the file it writes its log to, from its start
CHUNK = 1 << 20
TIMEOUT = 30

Progress = Callable[[int, int], None]                   # bytes so far, total (0 when unknown)
Download = Callable[[str, Path, Progress | None], None]


class EmulatorError(Exception):
    pass


def emulator_home() -> Path:
    return app_data(APP_ID) / "emulator"


def ppsspp_home() -> Path:
    """PPSSPP's own folder, its memory stick: settings, saves and memory stick games, in the app's folder."""
    return app_data(APP_ID) / "PPSSPP"


def emulator_log() -> Path:
    """The emulator log the View logs tab shows (core's gamelog writes it)."""
    return applog.log_file(APP_ID).with_name(applog.EMULATOR_LOG)


def ppsspp_log() -> Path:
    """PPSSPP's own log of the last game, which the play mode asks it for (log_args) and copies into the emulator
    log, beside the app's log."""
    return applog.log_file(APP_ID).with_name("ppsspp.log")


def log_args() -> list[str]:
    """What has PPSSPP write its log to ppsspp_log() from its start (NativeApp.cpp at the pinned version). PPSSPP adds
    to the file, so the play mode removes the last game's first (record.for_game)."""
    return [f"{LOG_OPTION}{ppsspp_log()}"]


def program(home: Path) -> Path | None:
    """PPSSPP's program in the build in use, which the play mode starts; None when no build is in use."""
    return builds.program(home, MEMBER)


def point(folder: Path, memstick: Path) -> None:
    """Has the build in *folder* keep its memory stick in *memstick*: its installed.txt, as PPSSPP writes it. A file
    that names it already is left as it is."""
    text = "﻿" + str(memstick)
    pointer = folder / POINTER
    try:
        if pointer.read_text(encoding="utf-8") == text:
            return
    except (OSError, UnicodeDecodeError):
        pass
    pointer.write_bytes(text.encode("utf-8"))


def command(home: Path, *args: str, memstick: Path | None = None) -> list[str]:
    """PPSSPP's command line: the program of the build in use, then *args*. The build is pointed at the shared
    memory stick first (point). EmulatorError when no build is in use, or when that cannot be written."""
    found = program(home)
    if found is None:
        raise EmulatorError("PPSSPP is not installed. Open the app and press Install.")
    if memstick is None:
        memstick = ppsspp_home()
    try:
        memstick.mkdir(parents=True, exist_ok=True)
        point(found.parent, memstick)
    except OSError as error:
        raise EmulatorError(f"PPSSPP's memory stick could not be set: {error}") from error
    return [str(found), *args]


def installed_version(home: Path) -> str:
    """The installed PPSSPP version ("1.20.4"), "" when none is."""
    return builds.current(home, MEMBER)


def download(url: str, dest: Path, progress: Progress | None = None) -> None:
    import urllib.request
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
    return Build(VERSION, TAG, PUBLISHED, builds.RELEASE, URL, ASSET, SHA256, SIZE, RELEASE_PAGE)


def install(home: Path, fetch: Download = download, progress: Progress | None = None,
            unpack: builds.Unpack = unpack) -> str:
    """Puts the pinned build in use: from its folder when it is there as it was installed (the pinned zip, by what
    build.json says of it, and the program at the size it had), else downloaded and checked. Other builds stay.
    Returns what was done. Nothing changes when a step fails (EmulatorError)."""
    try:
        if unchanged(home):
            builds.use(home, VERSION, MEMBER)
            return f"PPSSPP {VERSION} is in use."
        builds.install(home, tested(), MEMBER, fetch, progress, unpack=unpack, refused="this app expects")
    except builds.BuildError as error:
        raise EmulatorError(str(error)) from error
    return f"PPSSPP {VERSION} is installed."


def unchanged(home: Path) -> bool:
    """Whether the pinned build is in its folder as this app installed it."""
    known = next((b for b in builds.installed(home, MEMBER) if b.folder == VERSION), None)
    try:
        size = (home / VERSION / MEMBER).stat().st_size
    except OSError:
        return False
    return known is not None and known.sha256.lower() == SHA256 and known.member_size == size


_ASSET = re.compile(r"PPSSPP-v(.+)-Windows-x64\.zip")


def _pick(release: dict, asset: dict) -> str | None:
    match = _ASSET.fullmatch(str(asset.get("name", "")))
    return match.group(1) if match else None


def available(fetch: Fetch | None = None) -> list[Build]:
    """The PPSSPP releases that can be downloaded, newest first: those with a Windows x64 zip (builds.BuildError
    when GitHub cannot be asked)."""
    return builds.github_builds(REPO, _pick, fetch or github_fetch(f"{APP_ID}/{__version__}"))


def install_build(home: Path, build: Build, fetch: Download = download, progress: Progress | None = None,
                  unpack: builds.Unpack = unpack) -> None:
    """Downloads *build* beside the others, checked against its SHA-256; not in use yet."""
    builds.install(home, build, MEMBER, fetch, progress, unpack=unpack, use_it=False)


def remove(home: Path) -> None:
    """Every installed PPSSPP build goes; PPSSPP's memory stick (saves, settings, memory stick games) stays."""
    shutil.rmtree(home, ignore_errors=True)


# PPSSPP numbers the first release of a series 1.20 and its fixes 1.20.4: two or three numbers (core's
# version_tuple wants three, so the app reads the tag itself).
_VERSION = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")


def version_tuple(version: str) -> tuple[int, ...]:
    match = _VERSION.search(version or "")
    return tuple(int(part or 0) for part in match.groups()) if match else ()


def newer_release(fetch: Fetch | None = None) -> ReleaseInfo | None:
    """PPSSPP's newest release when it is newer than the one this app brings; None when it is not, or when GitHub
    cannot be asked (nothing to say then)."""
    fetch = fetch or github_fetch(f"{APP_ID}/{__version__}")
    try:
        data = fetch(f"https://api.github.com/repos/{REPO}/releases/latest")
        tag = str(data.get("tag_name", ""))
        url = str(data.get("html_url", "")) or f"https://github.com/{REPO}/releases"
        published = str(data.get("published_at", ""))[:10]
    except (urllib.error.URLError, OSError, ValueError, AttributeError) as error:
        applog.once(f"GitHub could not be asked for a newer build: {error}")
        return None
    found = version_tuple(tag)
    if not found or found <= version_tuple(VERSION):
        return None
    return ReleaseInfo(".".join(map(str, found)), tag, url, published)


def is_ppsspp(name: str, _pid: int) -> bool:
    """Whether a process is PPSSPP: its program's name, as Windows lists it (PPSSPPWindows64.exe, in any case)."""
    return name.lower() == MEMBER.lower()


def running(take: Snapshot | None = None) -> bool:
    """Whether PPSSPP runs. PPSSPP writes its settings back when it closes, so nothing in them is written while it
    runs."""
    return bool(processes.find(is_ppsspp, take))


def end(take: Snapshot | None = None) -> list[int]:
    """Ends PPSSPP at once, with everything it started (Exit PPSSPP); the processes that were ended."""
    return processes.end(processes.find(is_ppsspp, take), take)
