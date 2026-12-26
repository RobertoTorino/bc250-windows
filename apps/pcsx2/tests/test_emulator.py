# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned PCSX2 release (emulator.py) from a file made here instead of the download: checked against
its SHA-256 first, unpacked into the build's folder, the file "current" switched, other versions kept beside it,
nothing changed when a step fails, and the newer build GitHub may list; the builds the version manager offers,
nightlies and the newest stable (core's builds; owner, 20-11-2026). PCSX2's command line names the build in use and
the data folder all builds share."""

from __future__ import annotations

import hashlib
import re
import urllib.error
from pathlib import Path

import pytest

from bc250_core import pcsx2_catalog as catalogue
from pcsx2_manager import emulator

ARCHIVE = b"the archive: pcsx2-qt.exe and what it comes with"


def unpack(archive: Path, folder: Path) -> None:
    """In place of Windows' tar: the program, holding the archive's bytes, and the catalog in resources."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / emulator.MEMBER).write_bytes(archive.read_bytes())
    (folder / "resources").mkdir()
    for name in catalogue.FILES:
        (folder / "resources" / name).write_bytes(b"")


def install(home: Path, fetch) -> str:
    return emulator.install(home, fetch, unpack=unpack)


def _fetch(payload: bytes, calls: list | None = None):
    def fetch(url: str, dest: Path, progress=None) -> None:
        if calls is not None:
            calls.append(url)
        dest.write_bytes(payload)
    return fetch


@pytest.fixture
def pinned(monkeypatch):
    """The file the tests use, pinned as the release."""
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(ARCHIVE).hexdigest())
    return ARCHIVE


def test_the_pin_points_at_the_release():
    """The addresses follow the pinned version, whichever it is: moving the pin changes no test."""
    version = emulator.VERSION
    assert emulator.URL == (f"https://github.com/PCSX2/pcsx2/releases/download/v{version}/"
                            f"pcsx2-v{version}-windows-x64-Qt.7z")
    assert re.fullmatch(r"\d+\.\d+\.\d+", version) and len(emulator.SHA256) == 64   # a nightly (owner, 28-11-2026)
    assert emulator.RELEASE_PAGE == f"https://github.com/PCSX2/pcsx2/releases/tag/v{version}"
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20)) and emulator.tested().kind == "Pre-release"


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == "" and emulator.program(home) is None
    calls = []
    assert install(home, _fetch(pinned, calls)) == f"PCSX2 {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    program = emulator.program(home)
    assert program == home / emulator.VERSION / "pcsx2-qt.exe" and program.read_bytes() == ARCHIVE
    assert not catalogue.missing(catalogue.resources(emulator.build_folder(home)))    # its catalog came with it
    assert (home / "current").read_text().strip() == emulator.VERSION           # a file that names the build
    assert emulator.installed_version(home) == emulator.VERSION
    assert sorted(p.name for p in home.iterdir()) == sorted([emulator.VERSION, "current"])   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == "" and emulator.build_folder(home) is None


def test_an_older_version_stays_beside_it(tmp_path, pinned):
    home = tmp_path / "emulator"
    (home / "2.7.0").mkdir(parents=True)
    (home / "2.7.0" / emulator.MEMBER).write_text("old")
    (home / "current").write_text("2.7.0\n")
    assert emulator.installed_version(home) == "2.7.0"
    install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "2.7.0" / emulator.MEMBER).read_text() == "old"               # one click away


def test_pcsx2_updated_itself(tmp_path, pinned):
    """PCSX2's updater writes another build over the program it runs from, in the same folder."""
    home = tmp_path / "emulator"
    assert not emulator.replaced(home)                                            # nothing installed
    install(home, _fetch(pinned))
    assert not emulator.replaced(home)
    emulator.program(home).write_bytes(ARCHIVE + b" a newer build")
    assert emulator.replaced(home) and emulator.installed_version(home) == emulator.VERSION
    assert not emulator.unchanged(home)
    install(home, _fetch(pinned))
    assert not emulator.replaced(home)


def test_a_different_file_is_refused(tmp_path, pinned):
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not the file this app expects .its SHA-256 differs"):
        install(home, _fetch(b"something else"))
    assert emulator.installed_version(home) == "" and not list(home.iterdir())


def test_a_failed_install_keeps_the_installed_one(tmp_path, pinned):
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    emulator.program(home).write_bytes(b"changed")                              # so Install downloads it again
    with pytest.raises(emulator.EmulatorError):
        install(home, _fetch(b"broken"))
    assert emulator.installed_version(home) == emulator.VERSION and emulator.program(home).read_bytes() == b"changed"


def test_the_pinned_build_back_in_use_without_a_download(tmp_path, pinned):
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    (home / "2.9.185").mkdir()
    (home / "2.9.185" / emulator.MEMBER).write_text("another build")
    (home / "current").write_text("2.9.185\n")
    assert emulator.installed_version(home) == "2.9.185"
    calls = []
    assert install(home, _fetch(pinned, calls)) == f"PCSX2 {emulator.VERSION} is in use."
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def test_pcsx2s_command_names_the_build_in_use_and_the_shared_data_folder(tmp_path, pinned):
    """PCSX2 on Windows keeps its data in Documents, or beside its program in portable mode: -datapath gives every
    build one folder, PCSX2 in the app's own."""
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not installed"):
        emulator.command(home)
    install(home, _fetch(pinned))
    parent = emulator.emulator_home().parent
    assert emulator.data_parent() == parent
    assert emulator.command(home) == [str(home / emulator.VERSION / "pcsx2-qt.exe"), "-datapath", str(parent)]
    assert emulator.command(home, "-nogui", "C:\\Games\\a.iso")[3:] == ["-nogui", "C:\\Games\\a.iso"]
    assert emulator.emulator_log() == parent / "emulator.log"                        # the play mode's


def test_the_runtime_pcsx2_needs(tmp_path):
    assert emulator.runtime_missing(tmp_path) == list(emulator.RUNTIME_DLLS)
    for name in emulator.RUNTIME_DLLS[:-1]:
        (tmp_path / name).write_bytes(b"")
    assert emulator.runtime_missing(tmp_path) == [emulator.RUNTIME_DLLS[-1]]


def test_download_errors_say_what_happened(tmp_path):
    def http(url, dest, progress=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    def offline(url, dest, progress=None):
        raise urllib.error.URLError("Name or service not known")
    with pytest.raises(emulator.EmulatorError, match="GitHub answered 404"):
        install(tmp_path, http)
    with pytest.raises(emulator.EmulatorError, match="download failed: Name or service not known"):
        install(tmp_path, offline)


def _releases(*tags: str):
    """GitHub's release list for PCSX2, newest first: nightlies (pre-releases) and a stable among them."""
    def fetch(url: str):
        if url.endswith("/releases/latest"):
            return {"tag_name": "v2.8.2", "name": "v2.8.2", "published_at": "2026-09-04T10:00:00Z",
                    "prerelease": False, "assets": [_asset("v2.8.2")]}
        assert url == "https://api.github.com/repos/PCSX2/pcsx2/releases?per_page=30"
        return [{"tag_name": tag, "name": tag, "html_url": f"https://github.com/PCSX2/pcsx2/releases/tag/{tag}",
                 "published_at": "2026-11-30T22:00:00Z", "prerelease": True, "assets": [_asset(tag)]}
                for tag in tags]
    return fetch


def _nightly(steps: int) -> str:
    """The nightly *steps* after the pinned one (before it when negative), as PCSX2 counts them."""
    *front, last = emulator.VERSION.split(".")
    return ".".join([*front, str(int(last) + steps)])


def test_a_newer_pcsx2_build():
    """Any build newer than the pinned nightly, a nightly or a stable (owner, 28-11-2026: the nightly builds)."""
    newest = _nightly(2)
    newer = emulator.newer_release(_releases(f"v{newest}", f"v{_nightly(1)}"))
    assert (newer.version, newer.published) == (newest, "2026-11-30") and newer.url.endswith(f"/v{newest}")
    assert emulator.newer_release(_releases(f"v{emulator.VERSION}")) is None      # the one the app brings
    assert emulator.newer_release(_releases(f"v{_nightly(-1)}")) is None          # older; the stable 2.8.2 too

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                                # nothing to say then


def _asset(tag: str) -> dict:
    name = f"pcsx2-{tag}-windows-x64-Qt.7z"
    return {"name": name, "digest": "sha256:" + "ab" * 32, "size": 31915346,
            "browser_download_url": f"https://github.com/PCSX2/pcsx2/releases/download/{tag}/{name}"}


def test_the_builds_on_github():
    """The version manager's list: the Windows archive of the nightlies on the first page and of the newest stable,
    which they push off it. The symbols' archive and the other systems' files are no build."""
    def fetch(url: str):
        if url.endswith("/releases/latest"):
            return {"tag_name": "v2.8.2", "name": "v2.8.2", "published_at": "2026-10-01T10:00:00Z",
                    "prerelease": False, "assets": [_asset("v2.8.2")]}
        assert url == "https://api.github.com/repos/PCSX2/pcsx2/releases?per_page=30"
        return [{"tag_name": tag, "name": tag, "published_at": f"2026-11-{day}T10:00:00Z", "prerelease": True,
                 "assets": [{"name": f"pcsx2-{tag}-linux-appimage-x64-Qt.AppImage", "digest": "sha256:" + "00" * 32},
                            {"name": f"pcsx2-{tag}-windows-x64-Qt-symbols.7z", "digest": "sha256:" + "01" * 32},
                            _asset(tag)]}
                for tag, day in (("v2.9.185", "20"), ("v2.9.184", "19"))]
    from bc250_core import builds
    found = emulator.available(fetch)
    assert [(b.version, b.kind) for b in found] == [("2.9.185", builds.PRERELEASE), ("2.9.184", builds.PRERELEASE),
                                                    ("2.8.2", builds.RELEASE)]
    assert all(b.asset.endswith("-windows-x64-Qt.7z") for b in found)


def test_a_nightly_beside_the_pinned_one(tmp_path, pinned):
    """A build from the version manager brings its own catalog, beside it; the one in use stays in use."""
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    nightly = b"pcsx2-qt.exe of a nightly"
    build = emulator.available(lambda url: {"tag_name": "v2.9.185", "assets": [_asset("v2.9.185")]}
                               if url.endswith("/latest") else [])[0]
    build.sha256 = hashlib.sha256(nightly).hexdigest()
    emulator.install_build(home, build, _fetch(nightly), unpack=unpack)
    assert (home / "2.9.185" / emulator.MEMBER).read_bytes() == nightly
    assert not catalogue.missing(catalogue.resources(home / "2.9.185"))
    assert emulator.installed_version(home) == emulator.VERSION
