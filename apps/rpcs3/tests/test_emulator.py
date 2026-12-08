# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned RPCS3 build (emulator.py) from a file made here instead of the download: checked against
its SHA-256 first, unpacked into the build's folder, the file "current" switched, other versions kept beside it,
nothing changed when a step fails, and the newer landmark and the newest build GitHub may list. RPCS3's command line
names the build in use, and every RPCS3 the app starts gets the RPCS3 folder all builds share."""

from __future__ import annotations

import hashlib
import os
import re
import urllib.error
from pathlib import Path

import pytest

from rpcs3_manager import emulator

ARCHIVE = b"the archive: rpcs3.exe and what it comes with"


def unpack(archive: Path, folder: Path) -> None:
    """In place of Windows' tar: the program, holding the archive's bytes, and a Qt DLL beside it."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / emulator.MEMBER).write_bytes(archive.read_bytes())
    (folder / "Qt6Core.dll").write_bytes(b"")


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
    """The file the tests use, pinned as the build."""
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(ARCHIVE).hexdigest())
    return ARCHIVE


def test_the_pin_points_at_the_build():
    """The addresses follow the pinned build, whichever it is: moving the pin changes no test."""
    assert emulator.URL == ("https://github.com/RPCS3/rpcs3-binaries-win/releases/download/"
                            f"build-{emulator.COMMIT}/"
                            f"rpcs3-v{emulator.VERSION}-{emulator.COMMIT[:8]}_win64_msvc.7z")
    assert emulator.VERSION == f"{emulator.LANDMARK}-{emulator.BUILD}" and len(emulator.SHA256) == 64
    assert re.fullmatch(r"\d+\.\d+\.\d+-\d+", emulator.VERSION) and re.fullmatch(r"[0-9a-f]{40}", emulator.COMMIT)
    assert emulator.RELEASE_PAGE == f"https://github.com/RPCS3/rpcs3/releases/tag/v{emulator.LANDMARK}"
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20)) and emulator.tested().kind == "Release"


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == "" and emulator.program(home) is None
    calls = []
    assert install(home, _fetch(pinned, calls)) == f"RPCS3 {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    program = emulator.program(home)
    assert program == home / emulator.VERSION / "rpcs3.exe" and program.read_bytes() == ARCHIVE
    assert (program.parent / "Qt6Core.dll").is_file()                           # what it comes with, beside it
    assert (home / "current").read_text().strip() == emulator.VERSION           # a file that names the build
    assert emulator.installed_version(home) == emulator.VERSION
    assert sorted(p.name for p in home.iterdir()) == [emulator.VERSION, "current"]   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == ""


def test_an_older_version_stays_beside_it(tmp_path, pinned):
    home = tmp_path / "emulator"
    (home / "0.0.43-20133").mkdir(parents=True)
    (home / "0.0.43-20133" / emulator.MEMBER).write_text("old")
    (home / "current").write_text("0.0.43-20133\n")
    assert emulator.installed_version(home) == "0.0.43-20133"
    install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "0.0.43-20133" / emulator.MEMBER).read_text() == "old"           # one click away


def test_rpcs3_updated_itself(tmp_path, pinned):
    """RPCS3's own update writes another build over the program it runs from, in the same folder."""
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
    (home / "0.0.44-20696").mkdir()
    (home / "0.0.44-20696" / emulator.MEMBER).write_text("another build")
    (home / "current").write_text("0.0.44-20696\n")
    assert emulator.installed_version(home) == "0.0.44-20696"
    calls = []
    assert install(home, _fetch(pinned, calls)) == f"RPCS3 {emulator.VERSION} is in use."
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def test_rpcs3s_command_and_its_shared_folder(tmp_path, pinned):
    """RPCS3 on Windows keeps its data beside its program: RPCS3_CONFIG_DIR gives every build one folder, RPCS3 in
    the app's own. RPCS3 keeps only what comes before the value's last separator, so it ends with one."""
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not installed"):
        emulator.command(home)
    install(home, _fetch(pinned))
    assert emulator.command(home, "--no-gui", "C:\\Games\\EBOOT.BIN") == [
        str(home / emulator.VERSION / "rpcs3.exe"), "--no-gui", "C:\\Games\\EBOOT.BIN"]
    folder = emulator.emulator_home().parent / "RPCS3"
    assert emulator.data_folder() == folder
    assert emulator.environment() == {"RPCS3_CONFIG_DIR": str(folder) + "\\"}
    assert emulator.environment(Path("D:/RPCS3/")) == {"RPCS3_CONFIG_DIR": "D:\\RPCS3\\"}
    assert emulator.rpcs3_log() == folder / "log" / "RPCS3.log"                     # fs::get_log_dir on Windows
    assert emulator.emulator_log() == emulator.emulator_home().parent / "emulator.log"     # the play mode's


def test_the_variable_is_set_only_while_rpcs3_is_started(monkeypatch):
    """A program the app starts afterward, such as Steam, does not inherit it; one set before stays as it was."""
    monkeypatch.delenv("RPCS3_CONFIG_DIR", raising=False)
    with emulator.with_environment():
        assert os.environ["RPCS3_CONFIG_DIR"] == emulator.environment()["RPCS3_CONFIG_DIR"]
    assert "RPCS3_CONFIG_DIR" not in os.environ
    monkeypatch.setenv("RPCS3_CONFIG_DIR", "C:\\Mine\\")
    with emulator.with_environment():
        assert os.environ["RPCS3_CONFIG_DIR"] != "C:\\Mine\\"
    assert os.environ["RPCS3_CONFIG_DIR"] == "C:\\Mine\\"


def test_the_runtime_rpcs3_needs(tmp_path):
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


def _releases(tag: str):
    """GitHub's answer for RPCS3's /releases/latest (its landmarks)."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/RPCS3/rpcs3/releases/latest"
        return {"tag_name": tag, "html_url": f"https://github.com/RPCS3/rpcs3/releases/tag/{tag}",
                "published_at": "2026-11-30T22:00:00Z", "assets": []}
    return fetch


def _landmark(steps: int) -> str:
    """The landmark *steps* after the pinned one (before it when negative)."""
    *front, last = emulator.LANDMARK.split(".")
    return ".".join([*front, str(int(last) + steps)])


def test_a_newer_rpcs3_landmark():
    after = _landmark(1)
    newer = emulator.newer_release(_releases(f"v{after}"))
    assert (newer.version, newer.published) == (after, "2026-11-30") and newer.url.endswith(f"/v{after}")
    assert emulator.newer_release(_releases(f"v{emulator.LANDMARK}")) is None      # the one the app brings
    assert emulator.newer_release(_releases(f"v{_landmark(-1)}")) is None

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                                 # nothing to say then


def test_the_newest_build_on_github():
    """The version manager offers RPCS3's newest build beside the pinned one: GitHub lists the thousands of builds by
    their tag, not by date, so only /releases/latest says which is newest. Its .sha256 file is no build."""
    from bc250_core import builds
    name = "rpcs3-v0.0.44-20696-22cd02d6_win64_msvc.7z"
    tag = "build-22cd02d67cdbf9ad204a6b89f90e83d2dd4d0594"

    def fetch(url: str):
        assert url == "https://api.github.com/repos/RPCS3/rpcs3-binaries-win/releases/latest"
        return {"tag_name": tag, "name": "0.0.44-20696", "published_at": "2026-12-07T08:18:17Z",
                "assets": [{"name": name + ".sha256", "digest": "sha256:" + "01" * 32, "size": 65},
                           {"name": name, "digest": "sha256:" + "ab" * 32, "size": 37612345,
                            "browser_download_url": f"https://github.com/RPCS3/rpcs3-binaries-win/releases/download/"
                                                    f"{tag}/{name}"}]}
    found = emulator.available(fetch)
    assert [(b.version, b.published, b.size) for b in found] == [("0.0.44-20696", "2026-12-07", 37612345)]
    assert emulator.available(lambda url: {"tag_name": "build-x", "assets": []}) == []

    def offline(url: str):
        raise urllib.error.URLError("no network")
    with pytest.raises(builds.BuildError):
        emulator.available(offline)
    assert emulator._pick({}, {"name": emulator.ASSET}) == emulator.VERSION       # the pin reads the same way


def test_the_newest_build_beside_the_pinned_one(tmp_path, pinned):
    """A build from the version manager goes beside the pinned one; the one in use stays in use."""
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    newest = b"rpcs3.exe of a newer build"
    name = "rpcs3-v0.0.44-20696-22cd02d6_win64_msvc.7z"
    build = emulator.available(lambda url: {"tag_name": "build-22cd02d6", "assets": [
        {"name": name, "digest": "sha256:" + hashlib.sha256(newest).hexdigest(), "size": len(newest),
         "browser_download_url": f"https://example.invalid/{name}"}]})[0]
    emulator.install_build(home, build, _fetch(newest), unpack=unpack)
    assert (home / "0.0.44-20696" / emulator.MEMBER).read_bytes() == newest
    assert emulator.installed_version(home) == emulator.VERSION
