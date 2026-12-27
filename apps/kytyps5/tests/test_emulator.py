# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned KytyPS5 build (emulator.py) from a zip made here instead of the download: checked against
its SHA-256 first, unpacked into the build's folder, the file "current" switched, other builds kept beside it,
nothing changed when a step fails, and a newer build found on GitHub by when it was published. KytyPS5's command
line names the build in use and its log file."""

from __future__ import annotations

import datetime
import hashlib
import io
import re
import urllib.error
import zipfile
from pathlib import Path

import pytest

from kytyps5_manager import emulator


def make_zip(files: dict[str, bytes]) -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as packed:
        for name, content in files.items():
            packed.writestr(name, content)
    return data.getvalue()


ARCHIVE = make_zip({"kyty_emulator.exe": b"the emulator", "kyty_launcher.exe": b"its window",
                    "assets/fonts/a.ttf": b"font"})


def _fetch(payload: bytes, calls: list | None = None):
    def fetch(url: str, dest: Path, progress=None) -> None:
        if calls is not None:
            calls.append(url)
        dest.write_bytes(payload)
    return fetch


@pytest.fixture
def pinned(monkeypatch):
    """The zip the tests use, pinned as the release."""
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(ARCHIVE).hexdigest())
    return ARCHIVE


def test_the_runtime_kytyps5_needs(tmp_path):
    assert emulator.runtime_missing(tmp_path) == list(emulator.RUNTIME_DLLS)
    for name in emulator.RUNTIME_DLLS[:-1]:
        (tmp_path / name).write_bytes(b"")
    assert emulator.runtime_missing(tmp_path) == [emulator.RUNTIME_DLLS[-1]]


def test_the_pin_points_at_the_release():
    """The addresses follow the pinned build, whichever it is: moving the pin changes no test."""
    version = emulator.VERSION
    assert re.fullmatch(r"\d{4}-\d\d-\d\d-[0-9a-f]{7}", version) and re.fullmatch(r"[0-9a-f]{40}", emulator.COMMIT)
    assert emulator.COMMIT.startswith(version[11:]) and len(emulator.SHA256) == 64
    assert emulator.TAG == f"KytyPS5-{version}" and emulator.ASSET == f"KytyPS5-{version}-Windows-x64.zip"
    assert emulator.URL == f"https://github.com/KytyPS5/KytyPS5/releases/download/{emulator.TAG}/{emulator.ASSET}"
    assert emulator.RELEASE_PAGE == f"https://github.com/KytyPS5/KytyPS5/releases/tag/{emulator.TAG}"
    assert emulator.PUBLISHED.startswith(version[:10]) or emulator.PUBLISHED[:10] > version[:10]
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20))


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == "" and emulator.program(home) is None
    calls = []
    assert emulator.install(home, _fetch(pinned, calls)) == f"KytyPS5 {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    program = emulator.program(home)
    assert program == home / emulator.VERSION / "kyty_emulator.exe" and program.read_bytes() == b"the emulator"
    assert (program.parent / "assets" / "fonts" / "a.ttf").is_file()            # everything the zip brought
    assert (home / "current").read_text().strip() == emulator.VERSION           # a file that names the build
    assert emulator.installed_version(home) == emulator.VERSION
    assert sorted(p.name for p in home.iterdir()) == sorted([emulator.VERSION, "current"])   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == ""


def test_an_older_version_stays_beside_it(tmp_path, pinned):
    home = tmp_path / "emulator"
    (home / "2026-11-01-abcdef0").mkdir(parents=True)
    (home / "2026-11-01-abcdef0" / emulator.MEMBER).write_text("old")
    (home / "current").write_text("2026-11-01-abcdef0\n")
    assert emulator.installed_version(home) == "2026-11-01-abcdef0"
    emulator.install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "2026-11-01-abcdef0" / emulator.MEMBER).read_text() == "old"     # one click away


def test_a_different_file_is_refused(tmp_path, pinned):
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not the file this app expects .its SHA-256 differs"):
        emulator.install(home, _fetch(b"something else"))
    assert emulator.installed_version(home) == "" and not list(home.iterdir())


def test_a_zip_without_the_emulator_or_with_a_file_outside_it_is_refused(tmp_path, monkeypatch):
    home = tmp_path / "emulator"
    for files, why in (({"readme.txt": b"x"}, "holds no kyty_emulator.exe"),
                       ({"kyty_emulator.exe": b"x", "../outside.txt": b"x"}, "holds a file outside its folder")):
        archive = make_zip(files)
        monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(archive).hexdigest())
        with pytest.raises(emulator.EmulatorError, match=why):
            emulator.install(home, _fetch(archive))
        assert emulator.installed_version(home) == "" and not (tmp_path / "outside.txt").exists()
    damaged = tmp_path / "damaged.zip"
    damaged.write_bytes(b"not a zip")
    with pytest.raises(OSError, match="damaged"):
        emulator.unpack(damaged, tmp_path / "out")


def test_a_failed_install_keeps_the_installed_one(tmp_path, pinned):
    home = tmp_path / "emulator"
    emulator.install(home, _fetch(pinned))
    emulator.program(home).write_bytes(b"changed")                              # so Install downloads it again
    assert not emulator.unchanged(home)
    with pytest.raises(emulator.EmulatorError):
        emulator.install(home, _fetch(b"broken"))
    assert emulator.installed_version(home) == emulator.VERSION and emulator.program(home).read_bytes() == b"changed"


def test_the_pinned_build_back_in_use_without_a_download(tmp_path, pinned):
    home = tmp_path / "emulator"
    emulator.install(home, _fetch(pinned))
    (home / "other").mkdir()
    (home / "other" / emulator.MEMBER).write_text("another build")
    (home / "current").write_text("other\n")
    assert emulator.installed_version(home) == "other"
    calls = []
    assert emulator.install(home, _fetch(pinned, calls)).endswith(" is in use.")
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def test_kytys_command_names_the_build_in_use_and_its_log(tmp_path, pinned):
    """KytyPS5 keeps its saves in the folder it is started from: the play mode starts every build in one folder,
    the app's own, and has it write its log beside the app's."""
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not installed"):
        emulator.command(home)
    emulator.install(home, _fetch(pinned))
    log = str(emulator.emulator_home().parent / "kyty.log")                       # beside the app's own log
    assert emulator.emulator_log() == emulator.emulator_home().parent / "emulator.log"    # the play mode's
    assert emulator.command(home, "--game", "C:\\Games\\PS5\\a", "--fullscreen") == [
        str(home / emulator.VERSION / "kyty_emulator.exe"), "--printf-direction", "File", "--printf-output-file", log,
        "--game", "C:\\Games\\PS5\\a", "--fullscreen"]
    assert emulator.kyty_home().name == "KytyPS5" and emulator.kyty_home().parent == emulator.emulator_home().parent
    assert not emulator.kyty_home().exists()
    assert emulator.start_folder() == emulator.kyty_home() and emulator.kyty_home().is_dir()    # made for the start


def test_download_errors_say_what_happened(tmp_path):
    def http(url, dest, progress=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    def offline(url, dest, progress=None):
        raise urllib.error.URLError("Name or service not known")
    with pytest.raises(emulator.EmulatorError, match="GitHub answered 404"):
        emulator.install(tmp_path, http)
    with pytest.raises(emulator.EmulatorError, match="download failed: Name or service not known"):
        emulator.install(tmp_path, offline)


def _later() -> str:
    """A day after the pinned build was published, as GitHub writes it."""
    pinned = datetime.datetime.fromisoformat(emulator.PUBLISHED)
    return (pinned + datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _releases(tag: str, published: str):
    """GitHub's answer for KytyPS5's /releases/latest."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/KytyPS5/KytyPS5/releases/latest"
        return {"tag_name": tag, "html_url": f"https://github.com/KytyPS5/KytyPS5/releases/tag/{tag}",
                "published_at": published, "assets": []}
    return fetch


def test_a_newer_kytyps5():
    tag = "KytyPS5-2099-01-01-0a1b2c3"
    newer = emulator.newer_release(_releases(tag, _later()))
    assert (newer.version, newer.published) == (tag, _later()[:10]) and newer.url.endswith(f"/{tag}")
    assert emulator.newer_release(_releases(emulator.TAG, emulator.PUBLISHED)) is None   # the one the app brings
    assert emulator.newer_release(_releases(emulator.TAG, _later())) is None   # the same build, published again
    assert emulator.newer_release(_releases("KytyPS5-2026-10-20-f42147a", "2026-10-20T09:40:37Z")) is None  # older
    assert emulator.newer_release(lambda url: ["not a release"]) is None

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                                 # nothing to say then


def test_kytyps5_running_and_its_end():
    listed = [(4, 0, "System"), (10, 4, "steam.exe")]
    assert not emulator.running(lambda: listed)
    listed += [(11, 10, "Kyty_Emulator.exe"), (12, 11, "conhost.exe")]            # in any case, with what it started
    assert emulator.running(lambda: listed)
    assert emulator.is_kyty("kyty_emulator.exe", 1) and not emulator.is_kyty("kyty_launcher.exe", 1)


def test_the_builds_on_github():
    """The version manager's list: the Windows zip of each release, with GitHub's SHA-256."""
    def release(version: str, digest: str = "sha256:" + "ab" * 32) -> dict:
        tag = f"KytyPS5-{version}"
        base = f"https://github.com/KytyPS5/KytyPS5/releases/download/{tag}/"
        return {"tag_name": tag, "name": tag, "published_at": "2026-11-18T10:00:00Z",
                "assets": [{"name": f"{tag}-Linux-x86_64.tar.gz", "digest": "sha256:" + "cd" * 32},
                           {"name": f"{tag}-Windows-x64.zip", "digest": digest, "size": 27665418,
                            "browser_download_url": f"{base}{tag}-Windows-x64.zip"}]}

    def fetch(url: str):
        assert url == "https://api.github.com/repos/KytyPS5/KytyPS5/releases?per_page=30"
        return [release("2026-11-18-79aee12"), release("2026-11-17-f9431eb", digest="")]
    found = emulator.available(fetch)
    assert [(b.version, b.name, b.published) for b in found] == [("2026-11-18-79aee12", "KytyPS5-2026-11-18-79aee12",
                                                                    "2026-11-18")]
    assert found[0].url.endswith("/KytyPS5-2026-11-18-79aee12-Windows-x64.zip") and found[0].sha256 == "ab" * 32
    assert emulator.tested().version == emulator.VERSION and emulator.tested().sha256 == emulator.SHA256
