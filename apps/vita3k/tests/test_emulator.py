# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned Vita3K build (emulator.py) from a file made here instead of the download: checked against
its SHA-256 first, unpacked into the build's folder, the file "current" switched, other builds kept beside it, and
nothing changed when a step fails; the newest build on GitHub read from its tag, a number; the builds the version
manager offers (core's builds). Vita3K's command line names the build in use, whose portable junction points at the
Vita3K folder every build shares; deleting a build leaves that folder."""

from __future__ import annotations

import hashlib
import re
import urllib.error
from pathlib import Path

import pytest

from vita3k_manager import emulator

ARCHIVE = b"the archive: Vita3K.exe and what it comes with"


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
    build = emulator.VERSION
    assert emulator.URL == f"https://github.com/Vita3K/Vita3K-builds/releases/download/{build}/{emulator.ASSET}"
    short = re.fullmatch(rf"vita3k-{build}-([0-9a-f]{{7,40}})-windows-x86_64\.7z", emulator.ASSET)
    assert short and emulator.COMMIT.startswith(short[1])                       # the file names the pinned commit
    assert build == str(emulator.BUILD) and len(emulator.SHA256) == 64 and re.fullmatch(r"[0-9a-f]{40}", emulator.COMMIT)
    assert emulator.RELEASE_PAGE == f"https://github.com/Vita3K/Vita3K-builds/releases/tag/{build}"
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20)) and emulator.tested().kind == "Release"
    assert emulator._pick({"tag_name": build}, {"name": emulator.ASSET}) == build    # the pin reads the same way


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == "" and emulator.program(home) is None
    calls = []
    assert install(home, _fetch(pinned, calls)) == f"Vita3K build {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    program = emulator.program(home)
    assert program == home / emulator.VERSION / "Vita3K.exe" and program.read_bytes() == ARCHIVE
    assert (program.parent / "Qt6Core.dll").is_file()                           # what it comes with, beside it
    assert (home / "current").read_text().strip() == emulator.VERSION           # a file that names the build
    assert emulator.installed_version(home) == emulator.VERSION
    assert sorted(p.name for p in home.iterdir()) == [emulator.VERSION, "current"]   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == ""


def test_an_older_build_stays_beside_it(tmp_path, pinned):
    """Install puts the pinned build in use; another build stays, one click away in the version manager."""
    home = tmp_path / "emulator"
    (home / "4100").mkdir(parents=True)
    (home / "4100" / emulator.MEMBER).write_text("old")
    (home / "current").write_text("4100\n")
    assert emulator.installed_version(home) == "4100"
    install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "4100" / emulator.MEMBER).read_text() == "old"


def test_the_pinned_build_back_in_use_without_a_download(tmp_path, pinned):
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    (home / "4500").mkdir()
    (home / "4500" / emulator.MEMBER).write_text("newer")
    (home / "current").write_text("4500\n")
    calls = []
    assert install(home, _fetch(pinned, calls)) == f"Vita3K build {emulator.VERSION} is in use."
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def _release(tag: str, digest: str = "sha256:" + "ab" * 32, commit: str = "586891c5") -> dict:
    name = f"vita3k-{tag}-{commit}-windows-x86_64.7z"
    return {"tag_name": tag, "name": f"Build: {tag}", "published_at": "2026-11-17T23:11:22Z", "prerelease": False,
            "html_url": f"https://github.com/Vita3K/Vita3K-builds/releases/tag/{tag}",
            "assets": [{"name": f"vita3k-{tag}-{commit}-windows-arm64.7z", "digest": "sha256:" + "cd" * 32,
                        "size": 1},
                       {"name": "Vita3K-x86_64.AppImage", "digest": "sha256:" + "ef" * 32, "size": 2},
                       {"name": name, "digest": digest, "size": 24871950,
                        "browser_download_url": f"https://github.com/Vita3K/Vita3K-builds/releases/download/{tag}/"
                                                f"{name}"}]}


def test_the_builds_on_github():
    """The version manager's list: the Windows x86_64 archive of each build, with GitHub's SHA-256; a build without
    one is left out, and so is a tag that is no build number."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/Vita3K/Vita3K-builds/releases?per_page=30"
        return [_release("4500"), _release("4499", digest=""), _release("continuous"), _release("4464")]
    found = emulator.available(fetch)
    assert [b.version for b in found] == ["4500", "4464"]
    assert found[0].sha256 == "ab" * 32
    assert found[0].url.endswith("/download/4500/vita3k-4500-586891c5-windows-x86_64.7z")
    assert (found[0].name, found[0].published, found[0].size) == ("Build: 4500", "2026-11-17", 24871950)


def test_another_build_beside_the_pinned_one(tmp_path, pinned):
    """A build from the version manager: checked against GitHub's SHA-256, not in use until Use; replaced() goes
    by its own size once it is in use."""
    from bc250_core import builds
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    newer = b"Vita3K.exe of build 4500, a longer file"
    build = emulator.available(lambda url: [_release("4500", "sha256:" + hashlib.sha256(newer).hexdigest())])[0]
    emulator.install_build(home, build, _fetch(newer), unpack=unpack)
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "4500" / emulator.MEMBER).read_bytes() == newer
    builds.use(home, "4500", emulator.MEMBER)
    assert emulator.installed_version(home) == "4500" and not emulator.replaced(home)
    with pytest.raises(builds.BuildError, match="GitHub published"):
        emulator.install_build(home, emulator.available(lambda url: [_release("4401")])[0], _fetch(newer),
                               unpack=unpack)
    assert not (home / "4401").exists()


def test_another_build_written_over_the_one_installed(tmp_path, pinned):
    """A program of another size in the build's folder is no longer the build installed."""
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
    with pytest.raises(emulator.EmulatorError, match="SHA-256 differs"):
        install(home, _fetch(b"something else"))
    assert emulator.installed_version(home) == "" and not list(home.iterdir())


def test_a_failed_install_keeps_the_installed_one(tmp_path, pinned):
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))
    emulator.program(home).write_bytes(b"changed")                              # so Install downloads it again
    with pytest.raises(emulator.EmulatorError):
        install(home, _fetch(b"broken"))
    assert emulator.installed_version(home) == emulator.VERSION and emulator.program(home).read_bytes() == b"changed"


def test_download_errors_say_what_happened(tmp_path):
    def http(url, dest, progress=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    def offline(url, dest, progress=None):
        raise urllib.error.URLError("Name or service not known")
    with pytest.raises(emulator.EmulatorError, match="GitHub answered 404"):
        install(tmp_path, http)
    with pytest.raises(emulator.EmulatorError, match="download failed: Name or service not known"):
        install(tmp_path, offline)


def test_vita3ks_command_and_its_shared_folder(tmp_path, pinned):
    """Vita3K on Windows keeps its data beside its program: a portable junction in the build in use gives every
    build the app's one Vita3K folder."""
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="not installed"):
        emulator.command(home)
    install(home, _fetch(pinned))
    folder = emulator.emulator_home().parent / "Vita3K"
    assert emulator.data_folder() == folder
    assert emulator.command(home, "--frontend", "sdl", "-r", "PCSB00001") == [
        str(home / emulator.VERSION / "Vita3K.exe"), "--frontend", "sdl", "-r", "PCSB00001"]
    portable = home / emulator.VERSION / "portable"
    assert portable.is_junction() and folder.is_dir()
    (portable / "config.yml").write_text("---\n...\n")                          # Vita3K writes into the folder
    assert (folder / "config.yml").read_text() == "---\n...\n"
    assert emulator.vita3k_log() == folder / "vita3k.log"
    assert emulator.emulator_log() == emulator.emulator_home().parent / "emulator.log"     # the play mode's
    emulator.remove(home)                                                       # every build goes
    assert not home.exists() and (folder / "config.yml").is_file()              # its data stays


def test_the_junction_is_made_once_and_mended(tmp_path):
    """A junction to the folder stays as it is; one to another folder is made again; a real portable folder is
    the build's own and stays."""
    build, data, other = tmp_path / "build", tmp_path / "Vita3K", tmp_path / "moved"
    build.mkdir()
    emulator.point(build, data)
    assert (build / "portable").is_junction() and data.is_dir()
    made = []
    emulator.point(build, data, make=lambda target, link: made.append(link))
    assert made == []                                                           # already there
    emulator.point(build, other)
    assert (build / "portable").is_junction() and (build / "portable").resolve() == other.resolve()
    assert data.is_dir()                                                        # the link went, not its folder
    own = tmp_path / "own"
    (own / "portable").mkdir(parents=True)
    emulator.point(own, data, make=lambda target, link: made.append(link))
    assert made == [] and not (own / "portable").is_junction()


def test_a_junction_that_cannot_be_made_is_an_error(tmp_path, pinned, monkeypatch):
    home = tmp_path / "emulator"
    install(home, _fetch(pinned))

    def refused(target, link):
        raise OSError("access denied")
    monkeypatch.setattr(emulator, "_junction", refused)
    with pytest.raises(emulator.EmulatorError, match="Vita3K's folder could not be set: access denied"):
        emulator.command(home)


def test_the_runtime_vita3k_needs(tmp_path):
    assert emulator.runtime_missing(tmp_path) == list(emulator.RUNTIME_DLLS)
    for name in emulator.RUNTIME_DLLS[:-1]:
        (tmp_path / name).write_bytes(b"")
    assert emulator.runtime_missing(tmp_path) == [emulator.RUNTIME_DLLS[-1]]


def test_vita3k_is_found_by_its_program():
    """Vita3K.exe in Windows' list of processes, in any case; another program is not Vita3K."""
    listed = [(10, 1, "explorer.exe"), (20, 10, "VITA3K.EXE"), (30, 20, "conhost.exe")]
    assert emulator.running(lambda: listed)
    assert not emulator.running(lambda: listed[:1])
    assert emulator.is_vita3k("Vita3K.exe", 1) and not emulator.is_vita3k("Vita3K.AppImage", 1)


def _builds(tag: str):
    """GitHub's answer for Vita3K-builds' /releases/latest: its tag is the build's number."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/Vita3K/Vita3K-builds/releases/latest"
        return {"tag_name": tag, "html_url": f"https://github.com/Vita3K/Vita3K-builds/releases/tag/{tag}",
                "published_at": "2026-11-30T22:00:00Z", "prerelease": False, "assets": []}
    return fetch


def test_a_newer_vita3k_build():
    after = str(emulator.BUILD + 1)
    newer = emulator.newer_release(_builds(after))
    assert (newer.version, newer.published) == (after, "2026-11-30") and newer.url.endswith(f"/tag/{after}")
    assert emulator.newer_release(_builds(emulator.VERSION)) is None               # the one the app brings
    assert emulator.newer_release(_builds(str(emulator.BUILD - 1))) is None
    assert emulator.newer_release(_builds("continuous")) is None                   # not a build number

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                                 # nothing to say then
    assert emulator.newer_release(lambda url: ["not", "a", "release"]) is None
