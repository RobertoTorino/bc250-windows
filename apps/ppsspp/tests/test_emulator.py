# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned PPSSPP release (emulator.py) from a zip made here instead of the download: checked against
its SHA-256 first, unpacked into the build's folder, the file "current" switched, other versions kept beside it,
nothing changed when a step fails, and PPSSPP's two- or three-number release tags read right. PPSSPP's command line
names the build in use, which is pointed at the memory stick all builds share (installed.txt)."""

from __future__ import annotations

import hashlib
import io
import re
import urllib.error
import zipfile
from pathlib import Path

import pytest
from bc250_core import processes

from ppsspp_manager import emulator

PROGRAM = b"PPSSPPWindows64.exe of the release"


def zip_bytes(files: dict[str, bytes]) -> bytes:
    """A zip holding *files*, as PPSSPP's Windows release is packed."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as packed:
        for name, data in files.items():
            packed.writestr(name, data)
    return out.getvalue()


ARCHIVE = zip_bytes({emulator.MEMBER: PROGRAM, "assets/flash0/font/ltn0.pgf": b"font", "InfoLog.bat": b"@echo"})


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


def test_the_pin_points_at_the_release():
    """The addresses follow the pinned version, whichever it is: moving the pin changes no test."""
    version = emulator.VERSION
    assert emulator.URL == (f"https://github.com/hrydgard/ppsspp/releases/download/v{version}/"
                            f"PPSSPP-v{version}-Windows-x64.zip")
    assert re.fullmatch(r"\d+\.\d+(\.\d+)?", version) and len(emulator.SHA256) == 64
    assert emulator.RELEASE_PAGE == f"https://github.com/hrydgard/ppsspp/releases/tag/v{version}"
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20)) and emulator.tested().kind == "Release"


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == "" and emulator.program(home) is None
    calls = []
    assert emulator.install(home, _fetch(pinned, calls)) == f"PPSSPP {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    program = emulator.program(home)
    assert program == home / emulator.VERSION / "PPSSPPWindows64.exe" and program.read_bytes() == PROGRAM
    assert (home / emulator.VERSION / "assets" / "flash0" / "font" / "ltn0.pgf").read_bytes() == b"font"
    assert (home / "current").read_text().strip() == emulator.VERSION           # a file that names the build
    assert emulator.installed_version(home) == emulator.VERSION and emulator.unchanged(home)
    assert sorted(p.name for p in home.iterdir()) == [emulator.VERSION, "current"]   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == ""


def test_an_older_version_stays_beside_it(tmp_path, pinned):
    home = tmp_path / "emulator"
    (home / "1.19.3").mkdir(parents=True)
    (home / "1.19.3" / emulator.MEMBER).write_text("old")
    (home / "current").write_text("1.19.3\n")
    assert emulator.installed_version(home) == "1.19.3"
    emulator.install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "1.19.3" / emulator.MEMBER).read_text() == "old"               # one click away


def test_a_different_file_is_refused(tmp_path, pinned):
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="SHA-256 differs"):
        emulator.install(home, _fetch(b"something else"))
    assert emulator.installed_version(home) == "" and not list(home.iterdir())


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
    assert emulator.install(home, _fetch(pinned, calls)) == f"PPSSPP {emulator.VERSION} is in use."
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def test_a_zip_with_a_file_outside_its_folder_is_refused(tmp_path):
    """A name that would land outside the build's folder stops the unpack before anything is written."""
    for name in ("../evil.exe", "/evil.exe", "C:/evil.exe", "a\\..\\..\\evil.exe"):
        archive = tmp_path / "bad.zip"
        archive.write_bytes(zip_bytes({emulator.MEMBER: b"x", name: b"evil"}))
        with pytest.raises(OSError, match="outside its folder"):
            emulator.unpack(archive, tmp_path / "build")
        assert not (tmp_path / "build").exists()
    archive.write_bytes(b"not a zip")
    with pytest.raises(OSError, match="is damaged"):
        emulator.unpack(archive, tmp_path / "build")


def test_ppsspps_command_names_the_build_in_use_and_the_shared_memory_stick(tmp_path, pinned):
    """PPSSPP on Windows keeps its memory stick beside its program, unless installed.txt there names another folder
    (its main.cpp): the command points each build at the app's own, written as PPSSPP writes it."""
    home, stick = tmp_path / "emulator", tmp_path / "PPSSPP"
    with pytest.raises(emulator.EmulatorError, match="not installed"):
        emulator.command(home, memstick=stick)
    emulator.install(home, _fetch(pinned))
    exe = home / emulator.VERSION / emulator.MEMBER
    assert emulator.command(home, memstick=stick) == [str(exe)]
    assert emulator.command(home, "--fullscreen", "C:\\Games\\a.iso", memstick=stick)[1:] == [
        "--fullscreen", "C:\\Games\\a.iso"]
    pointer = exe.parent / emulator.POINTER
    assert pointer.read_bytes() == b"\xef\xbb\xbf" + str(stick).encode("utf-8") and stick.is_dir()
    pointer.write_text("D:\\elsewhere")                                         # changed by hand: set back
    emulator.command(home, memstick=stick)
    assert pointer.read_bytes() == b"\xef\xbb\xbf" + str(stick).encode("utf-8")


def test_the_log_ppsspp_is_asked_for():
    assert emulator.log_args() == [f"--log={emulator.ppsspp_log()}"]
    assert emulator.ppsspp_log().parent == emulator.emulator_log().parent       # beside the app's log


def test_download_errors_say_what_happened(tmp_path):
    def http(url, dest, progress=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    def offline(url, dest, progress=None):
        raise urllib.error.URLError("Name or service not known")
    with pytest.raises(emulator.EmulatorError, match="GitHub answered 404"):
        emulator.install(tmp_path, http)
    with pytest.raises(emulator.EmulatorError, match="download failed: Name or service not known"):
        emulator.install(tmp_path, offline)


def _releases(tag: str):
    """GitHub's answer for PPSSPP's /releases/latest."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/hrydgard/ppsspp/releases/latest"
        return {"tag_name": tag, "html_url": f"https://github.com/hrydgard/ppsspp/releases/tag/{tag}",
                "published_at": "2026-11-30T22:00:00Z", "assets": []}
    return fetch


def test_ppsspp_tags_with_two_or_three_numbers():
    assert emulator.version_tuple("v1.20.4") == (1, 20, 4)
    assert emulator.version_tuple("v1.21") == (1, 21, 0)                        # the first release of a series
    assert emulator.version_tuple("nothing") == ()


def test_a_newer_ppsspp_release():
    major, minor, patch = (*emulator.version_tuple(emulator.VERSION), 0, 0)[:3]   # the pinned one, whichever it is
    series = f"v{major}.{minor + 1}"                                            # the first release of the next series
    newer = emulator.newer_release(_releases(series))
    assert (newer.version, newer.tag, newer.published) == (f"{major}.{minor + 1}.0", series, "2026-11-30")
    assert newer.url.endswith(f"/{series}")
    after = f"{major}.{minor}.{patch + 1}"
    assert emulator.newer_release(_releases(f"v{after}")).version == after
    assert emulator.newer_release(_releases(f"v{emulator.VERSION}")) is None    # the one the app brings
    assert emulator.newer_release(_releases(f"v{major}.{minor - 1}.3")) is None
    assert emulator.newer_release(_releases("not a version")) is None

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                              # nothing to say then


def test_the_releases_on_github():
    """The version manager's list: the Windows x64 zip of each release, with GitHub's SHA-256; a release without
    one (the other systems' files only) is left out."""
    def release(tag: str, assets: list[str]) -> dict:
        return {"tag_name": tag, "name": tag, "published_at": "2026-03-15T10:00:00Z",
                "assets": [{"name": name, "digest": "sha256:" + "ab" * 32, "size": 20000000,
                            "browser_download_url": f"https://github.com/hrydgard/ppsspp/releases/download/{tag}/{name}"}
                           for name in assets]}

    def fetch(url: str):
        assert url == "https://api.github.com/repos/hrydgard/ppsspp/releases?per_page=30"
        return [release("v1.20.3", ["PPSSPP-v1.20.3-anylinux-x86_64.AppImage",
                                    "PPSSPP-v1.20.3-Windows-ARM64.zip",
                                    "PPSSPP-v1.20.3-Windows-x64.zip"]),
                release("v1.20", ["PPSSPP-v1.20-Windows-x64.zip"]),
                release("v1.17", ["PPSSPP-v1.17-anylinux-x86_64.AppImage"])]
    found = emulator.available(fetch)
    assert [b.version for b in found] == ["1.20.3", "1.20"]
    assert found[0].asset == "PPSSPP-v1.20.3-Windows-x64.zip" and found[0].sha256 == "ab" * 32


def test_ppsspp_is_found_by_its_programs_name_and_ended_with_what_it_started():
    """Windows' list of processes: PPSSPP by its program's name in any case; end() ends what it started first."""
    listed = [(10, 1, "steam.exe"), (20, 1, "ppssppwindows64.exe"), (21, 20, "conhost.exe")]
    assert emulator.running(lambda: listed) and not emulator.running(lambda: listed[:1])
    sent: list[int] = []
    assert processes.end(processes.find(emulator.is_ppsspp, lambda: listed), lambda: listed, kill=sent.append)
    assert sent == [21, 20]
