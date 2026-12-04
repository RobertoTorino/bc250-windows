# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import json

import hashlib
import io
import shutil
import tarfile
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from bc250_portal.manifest import RENAMED, AppEntry
from bc250_portal.sources import (
    Records, SourceError, Sources, expected_sha256, fetch_portal, is_installed, safe_extract,
)
from conftest import SUITE


ENTRY = AppEntry(key="compute", name="CU", summary="s", tag="compute-v1.0.0", install=("powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1",),
                 uninstall=("powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall",), detect=("~/.local/bin/bc250-bisect-gui",))


def make_tarball(path: Path, files: dict[str, bytes], top: str = "compute-v1.0.0") -> str:
    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(f"{top}/{name}" if top else name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_zip(path: Path, files: dict[str, bytes], top: str) -> str:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in files.items():
            zf.writestr(f"{top}/{name}" if top else name, data)
    return hashlib.sha256(path.read_bytes()).hexdigest()


class FakeRelease:
    """Serves release assets from a folder, recording the URLs asked for."""

    def __init__(self, folder: Path):
        self.folder, self.urls = folder, []

    def __call__(self, url: str, dest: Path) -> None:
        self.urls.append(url)
        src = self.folder / url.rsplit("/", 1)[1]
        if not src.is_file():
            raise OSError(f"404 {url}")
        shutil.copy(src, dest)


def test_expected_sha256():
    sums = "aa" * 32 + "  compute-v1.0.0.tar.gz\n" + "bb" * 32 + " *other.tar.gz\n"
    assert expected_sha256(sums, "compute-v1.0.0.tar.gz") == "aa" * 32
    assert expected_sha256(sums, "other.tar.gz") == "bb" * 32
    assert expected_sha256(sums, "missing.tar.gz") == ""


def test_release_download_verified_with_sha256sums(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    digest = make_zip(assets / ENTRY.asset, {"install.ps1": b"echo hi\n"}, top=ENTRY.tag)
    (assets / "SHA256SUMS").write_text(f"{digest}  {ENTRY.asset}\n")
    fake = FakeRelease(assets)
    sources = Sources(tmp_path / "work", repo_url="https://github.com/o/r", download=fake)
    folder = sources.prepare(ENTRY)
    assert (folder / "install.ps1").read_bytes() == b"echo hi\n"
    assert fake.urls == ["https://github.com/o/r/releases/download/compute-v1.0.0/compute-v1.0.0.zip",
                         "https://github.com/o/r/releases/download/compute-v1.0.0/SHA256SUMS"]
    fake.urls.clear()
    assert sources.prepare(ENTRY) == folder and fake.urls == []        # a tag never changes: reused
    sources.forget(ENTRY)
    assert not folder.exists()


def test_pinned_sha256_wins_and_mismatch_refuses(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    digest = make_zip(assets / ENTRY.asset, {"install.ps1": b"x"}, top=ENTRY.tag)
    pinned = replace(ENTRY, sha256=digest)
    fake = FakeRelease(assets)
    Sources(tmp_path / "w1", download=fake).prepare(pinned)
    assert not any(u.endswith("SHA256SUMS") for u in fake.urls)
    wrong = replace(ENTRY, sha256="0" * 64)
    with pytest.raises(SourceError, match="does not match its checksum"):
        Sources(tmp_path / "w2", download=fake).prepare(wrong)
    assert not (tmp_path / "w2" / ENTRY.tag).exists()


def test_the_portal_update_keeps_its_zip_beside_the_folder(tmp_path):
    """The portal's own update (owner, 04-11-2026): checked against SHA256SUMS (or the sha256 given), unpacked into
    <work>/<tag> with <tag>.zip beside it, so install.ps1 records the build; the folder is emptied first."""
    tag = "portal-v9.0.0"
    assets = tmp_path / "assets"
    assets.mkdir()
    digest = make_zip(assets / f"{tag}.zip", {"install.ps1": b"echo hi\n"}, top=tag)
    (assets / "SHA256SUMS").write_text(f"{digest}  {tag}.zip\n")
    work = tmp_path / "portal-update"
    (work / "portal-v8.0.0").mkdir(parents=True)                      # an earlier attempt
    fake = FakeRelease(assets)
    folder = fetch_portal(fake, "https://github.com/o/r", tag, work)
    assert folder == work / tag and (folder / "install.ps1").read_bytes() == b"echo hi\n"
    assert sorted(p.name for p in work.iterdir()) == ["SHA256SUMS", tag, f"{tag}.zip"]
    assert fake.urls[-1] == f"https://github.com/o/r/releases/download/{tag}/SHA256SUMS"
    fake.urls.clear()
    assert fetch_portal(fake, "https://github.com/o/r", tag, work, digest) == folder
    assert len(fake.urls) == 1                                           # the sha256 was known
    with pytest.raises(SourceError, match="does not match its checksum"):
        fetch_portal(fake, "https://github.com/o/r", tag, work, "0" * 64)
    assert not (work / tag).exists()
    with pytest.raises(SourceError, match="could not download"):
        fetch_portal(FakeRelease(tmp_path), "https://github.com/o/r", tag, work)


def test_download_errors(tmp_path):
    with pytest.raises(SourceError, match="could not download"):
        Sources(tmp_path / "w", download=FakeRelease(tmp_path)).prepare(ENTRY)


def test_wrong_top_folder(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    digest = make_zip(assets / ENTRY.asset, {"install.ps1": b"x"}, top="something-else")
    pinned = replace(ENTRY, sha256=digest)
    with pytest.raises(SourceError, match="has no compute-v1.0.0/ folder"):
        Sources(tmp_path / "w", download=FakeRelease(assets)).prepare(pinned)


@pytest.mark.parametrize("name", ["../evil.sh", "/tmp/evil.sh"])
def test_safe_extract_refuses_escapes(tmp_path, name):
    archive = tmp_path / "a.tar.gz"
    make_tarball(archive, {name: b"x"}, top="")
    with pytest.raises(SourceError, match="outside"):
        safe_extract(archive, tmp_path / "out")
    assert not (tmp_path / "evil.sh").exists()


@pytest.mark.parametrize("name", ["../evil.ps1", "/tmp/evil.ps1", "..\\evil.ps1"])
def test_safe_extract_refuses_escapes_from_a_zip(tmp_path, name):
    archive = tmp_path / "a.zip"
    make_zip(archive, {name: b"x"}, top="")
    with pytest.raises(SourceError, match="outside"):
        safe_extract(archive, tmp_path / "out")
    assert not (tmp_path / "evil.ps1").exists()


def test_safe_extract_refuses_links_out(tmp_path):
    archive = tmp_path / "a.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        link = tarfile.TarInfo("top/passwd")
        link.type, link.linkname = tarfile.SYMTYPE, "../../../etc/passwd"
        tar.addfile(link)
    with pytest.raises(SourceError, match="link"):
        safe_extract(archive, tmp_path / "out")


def test_prune_keeps_only_the_installed_release(tmp_path):
    work = tmp_path / "work"
    for name in ("compute-v0.9.0", "compute-v1.0.0", "cores-bisect-v0.1.0", ".x.part"):
        (work / name).mkdir(parents=True)
    Sources(work).prune(ENTRY)                                              # installed compute-v1.0.0
    assert sorted(p.name for p in work.iterdir()) == [".x.part", "compute-v1.0.0", "cores-bisect-v0.1.0"]
    Sources(tmp_path / "none").prune(ENTRY)                                 # no folder yet: nothing to do


def test_is_installed(home):
    assert not is_installed(ENTRY)
    (home / ".local" / "bin" / "bc250-bisect-gui").write_text("#!/bin/sh\n")
    assert is_installed(ENTRY)


def test_records_round_trip(tmp_path):
    path = tmp_path / "state" / "installed.json"
    records = Records(path)
    assert records.get("compute") == ""
    records.set("compute", "compute-v1.0.0")
    records.set("gpu", "local")
    again = Records(path)
    assert (again.get("compute"), again.get("gpu")) == ("compute-v1.0.0", "local")
    again.remove("compute")
    assert Records(path).get("compute") == ""
    path.write_text("not json")
    assert Records(path).get("gpu") == ""


@pytest.fixture
def renamed(monkeypatch):
    """Apps renamed in the suite, as manifest.RENAMED lists them: this suite has renamed none yet."""
    for old, new in {"ace-queues": "ace", "bazzite-datstation": "datstation", "governor": "gpu", "demo-tool": "mtool",
                     "dtool": "mtool", "cu-bisect": "compute"}.items():
        monkeypatch.setitem(RENAMED, old, new)


def test_records_follow_an_app_renamed_in_the_suite(tmp_path, renamed):
    """A copy installed under an app's old key (ace-queues) is recorded under its new key (ace) with its tag's
    prefix renamed, so the portal neither asks for a reinstall nor offers the version it has as an update."""
    path = tmp_path / "installed.json"
    path.write_text('{"ace-queues": "ace-queues-v0.2.0", "bazzite-datstation": "local", "gpu": "gpu-v0.4.0"}')
    records = Records(path)
    assert (records.get("ace"), records.get("datstation"), records.get("ace-queues")) == ("ace-v0.2.0", "local", "")
    assert json.loads(path.read_text()) == {"ace": "ace-v0.2.0", "datstation": "local", "gpu": "gpu-v0.4.0"}
    path.write_text('{"ace-queues": "ace-queues-v0.1.9", "ace": "ace-v0.2.1"}')
    assert Records(path).get("ace") == "ace-v0.2.1"                  # a record under the new key stays
    path.write_text('{"governor": "win-governor-v0.4.0"}')
    assert Records(path).get("gpu") == "win-gpu-v0.4.0"            # a tag with the suite's prefix too


def test_records_follow_an_app_renamed_twice(tmp_path, renamed):
    """demo-tool became dtool, then mtool: a record under either earlier key moves to mtool."""
    path = tmp_path / "installed.json"
    path.write_text('{"dtool": "dtool-v0.1.13"}')
    assert Records(path).get("mtool") == "mtool-v0.1.13"
    path.write_text('{"demo-tool": "demo-tool-v0.1.9"}')
    assert Records(path).get("mtool") == "mtool-v0.1.9"


