# SPDX-License-Identifier: GPL-3.0-or-later
"""Where an app's installer comes from, and what the portal remembers about it.

A release: <tag>.zip from the suite's GitHub release, checked against the sha256 pinned in apps.toml (or, when none
is pinned yet, the release's SHA256SUMS) and unpacked without ever writing outside the target folder. The portal
installs from releases only (owner, 03-12-2026): a Windows app's installer needs the built program, which a checkout
does not have. portal\\run.ps1 starts the portal from the checkout, and an app's own run.ps1 starts the app.

Every program of the suite carries the same Python and Qt, so most of a release is on the computer already. A release
also has <tag>-small.zip, without those files: its shared.json names each one with its SHA-256. The portal looks for
them in the programs that are installed, its own first, and puts them in the release folder as hard links: one file on
the disk, seen in each program's folder. When one of them is missing, it fetches the whole release.

The extracted folder is kept under the portal's state dir, so the matching uninstaller is at hand later; the installer
moves the program out of it. After an install the app's other folders there (older releases) are removed.
Nothing here is Qt: the GUI runs prepare() in a worker thread."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import urllib.request
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core import applog
from bc250_core.appinfo import SUITE_REPO_URL
from bc250_core.platform import expand

from .manifest import RENAMED, TAG_PREFIX, AppEntry

Download = Callable[[str, Path], None]          # url, destination file
# A release folder is named by its tag; one without the prefix an earlier portal kept, before the tags had win-
_RELEASE_FOLDER = re.compile(r"^(?:win-)?(?P<key>[a-z0-9-]+)-v\d+\.\d+\.\d+$")
TIMEOUT = 30
SHARED = "shared.json"                          # in a small release: the files it leaves out, tools/build_release.py
PROGRAM = "program"


class SourceError(RuntimeError):
    pass


def http_download(user_agent: str) -> Download:
    def download(url: str, dest: Path) -> None:
        request = urllib.request.Request(url, headers={"User-Agent": user_agent})
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response, dest.open("wb") as out:
            shutil.copyfileobj(response, out)
    return download


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 18), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_sha256(sums_text: str, asset: str) -> str:
    """The checksum of *asset* in a `sha256sum` style SHA256SUMS file; "" when it is not listed."""
    for line in sums_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == asset:
            return parts[0].lower()
    return ""


def safe_extract(archive: Path, dest: Path) -> None:
    """Unpack a release zip into *dest*. A name that points outside it is refused (an absolute path, '..' or a drive
    letter): the archive comes from the network and is unpacked as the user."""
    dest = dest.resolve()
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            name = info.filename.replace("\\", "/")
            target = (dest / name).resolve()
            if dest != target and dest not in target.parents:
                raise SourceError(f"{archive.name}: {info.filename} points outside the folder")
        zf.extractall(dest)


def shared_files(folder: Path) -> dict[str, tuple[str, int]]:
    """What a small release leaves out: each file's path in program/, with its SHA-256 and size. SourceError for a
    list that cannot be read, or that names a path outside program/."""
    try:
        data = json.loads((folder / SHARED).read_text(encoding="utf-8"))
        files = {str(name): (str(sha).lower(), int(size)) for name, (sha, size) in data["files"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise SourceError(f"{SHARED} could not be read: {exc}") from exc
    root = (folder / PROGRAM).resolve()
    for name in files:
        if root not in (root / name).resolve().parents:
            raise SourceError(f"{SHARED}: {name} points outside the folder")
    return files


@dataclass
class Sources:
    """Prepares the folder an app's install/uninstall commands run in."""

    work: Path                                  # <state dir>/releases
    repo_url: str = SUITE_REPO_URL
    download: Download | None = None
    suite: Path | None = None                   # the folder with every app's own; None: whole releases only
    _sums: dict[tuple[int, int, int, int], str] = field(default_factory=dict, repr=False)

    def folder(self, entry: AppEntry) -> Path:
        return self.work / entry.tag

    def prepare(self, entry: AppEntry, program: bool = True) -> Path:
        """The folder with the app's installer, fetched when needed. A release folder is reused, since a tag never
        changes. An install (*program*) needs the program in it too, which the install before it moved out."""
        folder = self.folder(entry)
        if (folder / ".complete").is_file() and (not program or (folder / PROGRAM).is_dir()):
            return folder
        if self.download is None:
            raise SourceError("no download function configured")
        if self.suite is not None and entry.sha256 and entry.small_sha256:
            try:
                return self._fetch_small(entry, folder)
            except (SourceError, OSError) as exc:
                applog.result(f"{entry.name}: the small release is not enough, so the portal downloads the whole one: {exc}")
        return self._fetch(entry, folder)

    def downloaded(self, entry: AppEntry) -> int:
        """The bytes of the release that have come in."""
        part = self.work / f".{entry.tag}.part"
        sizes = []
        for asset in (entry.asset, entry.small_asset):
            try:
                sizes.append((part / asset).stat().st_size)
            except OSError:
                continue
        return max(sizes, default=0)

    def _programs(self) -> Iterator[Path]:
        """The installed programs' folders: the portal's first, since most files are in it."""
        portal = self.suite / "portal" / "app"
        yield portal
        yield from (path for path in sorted(self.suite.glob("*/app")) if path != portal)

    def _has(self, path: Path, sha: str, size: int) -> bool:
        """Whether *path* is the file asked for. A file is read once, however many programs share it."""
        try:
            stat = path.stat()
            if stat.st_size != size:
                return False
            key = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
            if key not in self._sums:
                self._sums[key] = sha256_of(path)
        except OSError:
            return False
        return self._sums[key] == sha

    def _fetch_small(self, entry: AppEntry, folder: Path) -> Path:
        """The release from its small zip and the files that are here already. SourceError when one is missing."""
        tmp = self.work / f".{entry.tag}.part"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        try:
            archive = tmp / entry.small_asset
            self.download(f"{self.repo_url}/releases/download/{entry.tag}/{entry.small_asset}", archive)
            if sha256_of(archive) != entry.small_sha256:
                raise SourceError(f"{entry.small_asset} does not match its checksum")
            unpacked = tmp / "x"
            safe_extract(archive, unpacked)
            inner = unpacked / entry.tag
            programs = [path for path in self._programs() if path.is_dir()]
            found: dict[str, Path] = {}
            files = shared_files(inner)
            for name, (sha, size) in files.items():
                here = next((path / name for path in programs if self._has(path / name, sha, size)), None)
                if here is not None:
                    found[name] = here
            if len(found) != len(files):
                missing = next(name for name in files if name not in found)
                raise SourceError(f"{len(files) - len(found)} of its files are not on this computer, such as "
                                  f"{Path(missing).name}")
            for name, here in found.items():
                target = inner / PROGRAM / name
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    os.link(here, target)
                except OSError:                 # another drive, or a file system without hard links
                    shutil.copy2(here, target)
            if folder.exists():
                shutil.rmtree(folder)
            inner.rename(folder)
            (folder / ".complete").write_text(entry.sha256 + "\n", encoding="utf-8")
            return folder
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _fetch(self, entry: AppEntry, folder: Path) -> Path:
        base = f"{self.repo_url}/releases/download/{entry.tag}"
        tmp = self.work / f".{entry.tag}.part"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        try:
            archive = tmp / entry.asset
            try:
                self.download(f"{base}/{entry.asset}", archive)
            except OSError as exc:
                raise SourceError(f"could not download {entry.asset}: {exc}") from exc
            want = entry.sha256
            if not want:
                sums = tmp / "SHA256SUMS"
                try:
                    self.download(f"{base}/SHA256SUMS", sums)
                except OSError as exc:
                    raise SourceError(f"could not download SHA256SUMS of {entry.tag}: {exc}") from exc
                want = expected_sha256(sums.read_text(encoding="utf-8", errors="replace"), entry.asset)
                if not want:
                    raise SourceError(f"SHA256SUMS of {entry.tag} does not list {entry.asset}")
            got = sha256_of(archive)
            if got != want:
                raise SourceError(f"{entry.asset} does not match its checksum (got {got[:16]}…, expected "
                                  f"{want[:16]}…). It is not installed")
            unpacked = tmp / "x"
            safe_extract(archive, unpacked)
            inner = unpacked / entry.tag
            if not inner.is_dir():
                raise SourceError(f"{entry.asset} has no {entry.tag}/ folder")
            if folder.exists():
                shutil.rmtree(folder)
            inner.rename(folder)
            (folder / ".complete").write_text(got + "\n", encoding="utf-8")
            return folder
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def prune(self, entry: AppEntry) -> None:
        """After an install: the app's other folders here (older releases) go; only the one it was installed from
        stays, for its uninstaller."""
        if not self.work.is_dir():
            return
        keep = self.folder(entry)
        for path in self.work.iterdir():
            match = _RELEASE_FOLDER.match(path.name)
            mine = match is not None and match["key"] == entry.key
            if mine and path != keep and path.is_dir():
                shutil.rmtree(path, ignore_errors=True)

    def forget(self, entry: AppEntry) -> None:
        shutil.rmtree(self.folder(entry), ignore_errors=True)


def fetch_portal(download: Download, repo_url: str, tag: str, work: Path, want: str = "") -> Path:
    """The portal's own update (owner, 04-11-2026, as the Windows Portable Suite's portal): <tag>.zip downloaded
    into *work* (emptied first), checked against *want* (its sha256) or the release's SHA256SUMS, and unpacked into
    <work>/<tag>, with the zip kept beside it as the install steps leave it, so install.ps1 records the build
    (build.sha256). Returns the folder; raises SourceError."""
    asset = f"{tag}.zip"
    base = f"{repo_url}/releases/download/{tag}"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    part = work / f"{asset}.part"
    try:
        download(f"{base}/{asset}", part)
    except OSError as exc:
        raise SourceError(f"could not download {asset}: {exc}") from exc
    if not want:
        sums = work / "SHA256SUMS"
        try:
            download(f"{base}/SHA256SUMS", sums)
        except OSError as exc:
            raise SourceError(f"could not download SHA256SUMS of {tag}: {exc}") from exc
        want = expected_sha256(sums.read_text(encoding="utf-8", errors="replace"), asset)
        if not want:
            raise SourceError(f"SHA256SUMS of {tag} does not list {asset}")
    got = sha256_of(part)
    if got != want:
        raise SourceError(f"{asset} does not match its checksum (got {got[:16]}…, expected {want[:16]}…). "
                          "It is not installed")
    archive = part.rename(work / asset)
    unpacked = work / ".x"
    safe_extract(archive, unpacked)
    inner = unpacked / tag
    if not inner.is_dir():
        raise SourceError(f"{asset} has no {tag}/ folder")
    folder = inner.rename(work / tag)
    shutil.rmtree(unpacked, ignore_errors=True)
    return folder


def is_installed(entry: AppEntry) -> bool:
    return any(expand(path).exists() for path in entry.detect)


def installed_from(record: str) -> str:
    """The record in a sentence: "from <tag>"."""
    return f"from {record}"


class Records:
    """installed.json: which tag of each app the portal installed. Apps installed some other way are still detected
    through apps.toml's detect paths; they just have no known tag."""

    def __init__(self, path: Path):
        self.path = path
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self._data = {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except (OSError, ValueError) as exc:
            if not isinstance(exc, FileNotFoundError):      # the first start has none
                applog.once(f"The record of the installed apps could not be read: {exc}")
            self._data = {}
        # An app renamed in the suite: its record moves to the new key, the tag's prefix with it (ace-queues-v0.2.0
        # under "ace-queues" is ace-v0.2.0 under "ace", and so with the suite's TAG_PREFIX before it), so the copy
        # needs no reinstall and gets no update it has.
        moved = False
        for old, new in RENAMED.items():
            tag = self._data.pop(old, None)
            if tag is None:
                continue
            moved = True
            if new not in self._data:
                prefix = next((p for p in (TAG_PREFIX, "") if tag.startswith(f"{p}{old}-v")), None)
                self._data[new] = tag if prefix is None else f"{prefix}{new}-v{tag[len(prefix + old) + 2:]}"
        if moved:
            self._save()

    def get(self, key: str) -> str:
        return self._data.get(key, "")

    def tags(self) -> dict[str, str]:
        """Every app's record, by its key."""
        return dict(self._data)

    def set(self, key: str, tag: str) -> None:
        self._data[key] = tag
        self._save()

    def remove(self, key: str) -> None:
        if self._data.pop(key, None) is not None:
            self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp.replace(self.path)
