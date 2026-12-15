# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned Xenia build (emulator.py) from a file made here instead of the download: checked against
its SHA-256 first, unpacked into the build's folder, the file "current" switched, other builds kept beside it,
nothing changed when a step fails, and a newer build found on GitHub by when it was published. Xenia's command line
names the build in use and the storage folder all builds share."""

from __future__ import annotations

import datetime
import hashlib
import re
import urllib.error
from pathlib import Path

import pytest

from xenia_manager import emulator

ARCHIVE = b"the archive: xenia_canary.exe and what it comes with"


def unpack(archive: Path, folder: Path) -> None:
    """In place of Windows' tar: the program, holding the archive's bytes, and a file it comes with."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / emulator.MEMBER).write_bytes(archive.read_bytes())
    (folder / "LICENSE").write_text("BSD")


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
    """The addresses follow the pinned build, whichever it is: moving the pin changes no test."""
    build = emulator.VERSION
    assert emulator.URL == (f"https://github.com/xenia-canary/xenia-canary/releases/download/{build}/"
                            "xenia_canary_windows.7z")
    assert re.fullmatch(r"[0-9a-f]{7}", build) and re.fullmatch(r"[0-9a-f]{40}", emulator.COMMIT)
    assert emulator.COMMIT.startswith(build) and len(emulator.SHA256) == 64
    assert emulator.RELEASE_PAGE == f"https://github.com/xenia-canary/xenia-canary/releases/tag/{build}"
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20))


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == "" and emulator.program(home) is None
    calls = []
    assert install(home, _fetch(pinned, calls)) == f"Xenia {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    program = emulator.program(home)
    assert program == home / emulator.VERSION / "xenia_canary.exe" and program.read_bytes() == ARCHIVE
    assert (program.parent / "LICENSE").is_file()                               # everything the archive brought
    assert (home / "current").read_text().strip() == emulator.VERSION           # a file that names the build
    assert emulator.installed_version(home) == emulator.VERSION
    assert sorted(p.name for p in home.iterdir()) == sorted([emulator.VERSION, "current"])   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == ""


def test_an_older_version_stays_beside_it(tmp_path, pinned):
    home = tmp_path / "emulator"
    (home / "f42147a").mkdir(parents=True)
    (home / "f42147a" / emulator.MEMBER).write_text("old")
    (home / "current").write_text("f42147a\n")
    assert emulator.installed_version(home) == "f42147a"
    install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "f42147a" / emulator.MEMBER).read_text() == "old"           # one click away


def test_a_different_file_is_refused(tmp_path, pinned):
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not the file this app expects .its SHA-256 differs"):
        install(home, _fetch(b"something else"))
    assert emulator.installed_version(home) == "" and not list(home.iterdir())


def test_a_failed_install_keeps_the_installed_one(tmp_path, pinned):
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    emulator.program(home).write_bytes(b"changed")                              # so Install downloads it again
    assert not emulator.unchanged(home)
    with pytest.raises(emulator.EmulatorError):
        install(home, _fetch(b"broken"))
    assert emulator.installed_version(home) == emulator.VERSION and emulator.program(home).read_bytes() == b"changed"


def test_the_pinned_build_back_in_use_without_a_download(tmp_path, pinned):
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    (home / "other").mkdir()
    (home / "other" / emulator.MEMBER).write_text("another build")
    (home / "current").write_text("other\n")
    assert emulator.installed_version(home) == "other"
    calls = []
    assert install(home, _fetch(pinned, calls)).endswith(" is in use.")
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def test_xenias_command_names_the_build_in_use_and_the_shared_storage(tmp_path, pinned):
    """Xenia on Windows keeps its settings and saves beside its program: --storage_root gives every build one
    folder, the app's own."""
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not installed"):
        emulator.command(home)
    install(home, _fetch(pinned))
    storage = f"--storage_root={emulator.xenia_home()}"
    log = f"--log_file={emulator.emulator_home().parent / 'xenia.log'}"           # beside the app's own log
    assert emulator.emulator_log() == emulator.emulator_home().parent / "emulator.log"    # the play mode's
    assert emulator.command(home) == [str(home / emulator.VERSION / "xenia_canary.exe"), storage, log]
    assert emulator.command(home, "--fullscreen=true", "C:\\Games\\a.iso")[3:] == ["--fullscreen=true",
                                                                                 "C:\\Games\\a.iso"]
    assert emulator.xenia_home().name == "Xenia" and emulator.xenia_home().parent == emulator.emulator_home().parent


def test_the_runtime_xenia_needs(tmp_path):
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


def _later() -> str:
    """A day after the pinned build was published, as GitHub writes it."""
    pinned = datetime.datetime.fromisoformat(emulator.PUBLISHED)
    return (pinned + datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _releases(tag: str, published: str):
    """GitHub's answer for Xenia Canary's /releases/latest."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/xenia-canary/xenia-canary/releases/latest"
        return {"tag_name": tag, "html_url": f"https://github.com/xenia-canary/xenia-canary/releases/tag/{tag}",
                "published_at": published, "assets": []}
    return fetch


def test_a_newer_xenia():
    newer = emulator.newer_release(_releases("0a1b2c3", _later()))
    assert (newer.version, newer.published) == ("0a1b2c3", _later()[:10]) and newer.url.endswith("/0a1b2c3")
    assert emulator.newer_release(_releases(emulator.VERSION, emulator.PUBLISHED)) is None   # the one the app brings
    assert emulator.newer_release(_releases(emulator.VERSION, _later())) is None   # the same build, published again
    assert emulator.newer_release(_releases("f42147a", "2026-10-20T09:40:37Z")) is None   # an older build
    assert emulator.newer_release(lambda url: ["not a release"]) is None

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                                 # nothing to say then


def test_xenia_running_and_its_end():
    listed = [(4, 0, "System"), (10, 4, "steam.exe")]
    assert not emulator.running(lambda: listed)
    listed += [(11, 10, "Xenia_Canary.exe"), (12, 11, "conhost.exe")]             # in any case, with what it started
    assert emulator.running(lambda: listed)
    assert emulator.is_xenia("xenia_canary.exe", 1) and not emulator.is_xenia("xenia.exe", 1)


def test_the_builds_on_github():
    """The version manager's list: the Windows archive of each Canary build, with GitHub's SHA-256."""
    def release(tag: str, digest: str = "sha256:" + "ab" * 32) -> dict:
        return {"tag_name": tag, "name": f"{tag}_canary_experimental", "published_at": "2026-11-18T10:00:00Z",
                "assets": [{"name": "xenia_canary_linux.AppImage", "digest": "sha256:" + "cd" * 32},
                           {"name": "xenia_canary_windows.7z", "digest": digest, "size": 4042226,
                            "browser_download_url": f"https://github.com/xenia-canary/xenia-canary/releases/download/"
                                                    f"{tag}/xenia_canary_windows.7z"}]}

    def fetch(url: str):
        assert url == "https://api.github.com/repos/xenia-canary/xenia-canary/releases?per_page=30"
        return [release("79aee12"), release("f9431eb", digest="")]
    found = emulator.available(fetch)
    assert [(b.version, b.name, b.published) for b in found] == [("79aee12", "79aee12_canary_experimental",
                                                                    "2026-11-18")]
    assert found[0].url.endswith("/download/79aee12/xenia_canary_windows.7z") and found[0].sha256 == "ab" * 32
    assert emulator.tested().version == emulator.BUILD and emulator.tested().sha256 == emulator.SHA256
