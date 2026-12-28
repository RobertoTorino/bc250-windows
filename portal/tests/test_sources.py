# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import json

import hashlib
import shutil
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from bc250_portal.manifest import RENAMED, AppEntry
from bc250_portal.sources import (
    Records, SourceError, Sources, expected_sha256, fetch_portal, is_installed, safe_extract,
    sha256_of,
)
from conftest import SUITE, install_program


ENTRY = AppEntry(key="compute", name="CU", summary="s", tag="compute-v1.0.0", install=("powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1",),
                 uninstall=("powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall",),
                 detect=("%LOCALAPPDATA%\\bc250-windows-suite\\win-compute\\app\\Win-CU-Unlock.exe",))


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
    sums = "aa" * 32 + "  compute-v1.0.0.zip\n" + "bb" * 32 + " *other.zip\n"
    assert expected_sha256(sums, "compute-v1.0.0.zip") == "aa" * 32
    assert expected_sha256(sums, "other.zip") == "bb" * 32
    assert expected_sha256(sums, "missing.zip") == ""


def test_release_download_verified_with_sha256sums(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    digest = make_zip(assets / ENTRY.asset, {"install.ps1": b"echo hi\n", "program/a.exe": b"MZ"}, top=ENTRY.tag)
    (assets / "SHA256SUMS").write_text(f"{digest}  {ENTRY.asset}\n")
    fake = FakeRelease(assets)
    sources = Sources(tmp_path / "work", repo_url="https://github.com/o/r", download=fake)
    folder = sources.prepare(ENTRY)
    assert (folder / "install.ps1").read_bytes() == b"echo hi\n"
    assert fake.urls == ["https://github.com/o/r/releases/download/compute-v1.0.0/compute-v1.0.0.zip",
                         "https://github.com/o/r/releases/download/compute-v1.0.0/SHA256SUMS"]
    fake.urls.clear()
    assert sources.prepare(ENTRY) == folder and fake.urls == []        # a tag never changes: reused
    shutil.rmtree(folder / "program")                                   # the installer moved it out
    assert sources.prepare(ENTRY, program=False) == folder and fake.urls == []      # an uninstall needs none
    assert (sources.prepare(ENTRY) / "program" / "a.exe").is_file() and fake.urls    # an install fetches it again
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


LIBRARY = b"Qt" * 5000


def small_release(tmp_path: Path, name: str = "_internal/Qt6Core.dll", data: bytes = LIBRARY) -> tuple[AppEntry, FakeRelease]:
    """ENTRY pinned with its whole and its small release, which leaves out *name*."""
    assets = tmp_path / "assets"
    assets.mkdir()
    own = {"install.ps1": b"x", "program/Win-CU-Unlock.exe": b"MZ"}
    whole = make_zip(assets / ENTRY.asset, {**own, "program/_internal/Qt6Core.dll": data}, top=ENTRY.tag)
    shared = json.dumps({"files": {name: [hashlib.sha256(data).hexdigest(), len(data)]}}).encode()
    small = make_zip(assets / ENTRY.small_asset, {**own, "shared.json": shared}, top=ENTRY.tag)
    return replace(ENTRY, sha256=whole, small_sha256=small), FakeRelease(assets)


def installed(suite: Path, app: str, data: bytes = LIBRARY) -> Path:
    path = suite / app / "app" / "_internal" / "Qt6Core.dll"
    path.parent.mkdir(parents=True)
    path.write_bytes(data)
    return path


def asked(fake: FakeRelease) -> list[str]:
    return [url.rsplit("/", 1)[1] for url in fake.urls]


@pytest.mark.parametrize("app", ["portal", "win-other"])
def test_a_small_release_takes_the_shared_files_from_an_installed_program(tmp_path, app):
    """Only the small zip is fetched. The shared file is the installed one, not a copy: one file on the disk."""
    entry, fake = small_release(tmp_path)
    here = installed(tmp_path / "suite", app)
    sources = Sources(tmp_path / "suite" / "portal" / "releases", download=fake, suite=tmp_path / "suite")
    folder = sources.prepare(entry)
    assert asked(fake) == [entry.small_asset]
    assert (folder / "program" / "Win-CU-Unlock.exe").is_file()
    assert (folder / "program" / "_internal" / "Qt6Core.dll").samefile(here)
    shutil.rmtree(folder)                                                 # one program's link goes, the file stays
    assert here.read_bytes() == LIBRARY


@pytest.mark.parametrize("data", [None, b"Xt" * 5000, b"older"])
def test_the_whole_release_when_a_shared_file_is_missing_or_another(tmp_path, data):
    entry, fake = small_release(tmp_path)
    if data is not None:
        installed(tmp_path / "suite", "portal", data)
    sources = Sources(tmp_path / "work", download=fake, suite=tmp_path / "suite")
    folder = sources.prepare(entry)
    assert asked(fake) == [entry.small_asset, entry.asset]
    assert (folder / "program" / "_internal" / "Qt6Core.dll").read_bytes() == LIBRARY


def test_the_whole_release_without_a_small_one_that_is_right(tmp_path):
    """No pin of the small zip, a pin that is not of this release, one that is gone, and a portal without the suite's
    folder: each time the whole release, checked against its own pin."""
    entry, fake = small_release(tmp_path)
    installed(tmp_path / "suite", "portal")
    for name, case, suite in (("a", replace(entry, small_sha256=""), tmp_path / "suite"),
                              ("b", replace(entry, small_sha256="0" * 64), tmp_path / "suite"),
                              ("c", replace(entry, sha256="", small_sha256="0" * 64), tmp_path / "suite"),
                              ("d", entry, None)):
        fake.urls.clear()
        if name == "c":
            (fake.folder / "SHA256SUMS").write_text(f"{entry.sha256}  {entry.asset}\n")
        folder = Sources(tmp_path / name, download=fake, suite=suite).prepare(case)
        assert entry.asset in asked(fake) and (folder / "program" / "_internal" / "Qt6Core.dll").is_file()
        assert (entry.small_asset in asked(fake)) is (name == "b")
    (fake.folder / entry.small_asset).unlink()
    assert Sources(tmp_path / "e", download=fake, suite=tmp_path / "suite").prepare(entry).is_dir()


def test_a_copy_where_the_disk_has_no_links(tmp_path, monkeypatch):
    entry, fake = small_release(tmp_path)
    here = installed(tmp_path / "suite", "portal")

    def refuse(*_args):
        raise OSError("no links here")
    monkeypatch.setattr("bc250_portal.sources.os.link", refuse)
    folder = Sources(tmp_path / "work", download=fake, suite=tmp_path / "suite").prepare(entry)
    copy = folder / "program" / "_internal" / "Qt6Core.dll"
    assert copy.read_bytes() == LIBRARY and not copy.samefile(here)


def test_a_shared_file_never_lands_outside_the_program(tmp_path):
    entry, fake = small_release(tmp_path, name="../../../evil.dll")
    installed(tmp_path / "suite", "portal")
    folder = Sources(tmp_path / "work", download=fake, suite=tmp_path / "suite").prepare(entry)
    assert asked(fake)[-1] == entry.asset and folder.is_dir()                 # refused: the whole release instead
    assert not list(tmp_path.rglob("evil.dll"))


def test_a_shared_file_is_read_once_for_all_apps(tmp_path, monkeypatch):
    entry, fake = small_release(tmp_path)
    installed(tmp_path / "suite", "portal")
    read = []
    real = sha256_of
    monkeypatch.setattr("bc250_portal.sources.sha256_of", lambda path: read.append(path.name) or real(path))
    sources = Sources(tmp_path / "work", download=fake, suite=tmp_path / "suite")
    for _ in range(3):
        sources.prepare(entry)
        sources.forget(entry)
    assert read.count("Qt6Core.dll") == 1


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


@pytest.mark.parametrize("name", ["../evil.ps1", "/tmp/evil.ps1", "..\\evil.ps1"])
def test_safe_extract_refuses_escapes_from_a_zip(tmp_path, name):
    archive = tmp_path / "a.zip"
    make_zip(archive, {name: b"x"}, top="")
    with pytest.raises(SourceError, match="outside"):
        safe_extract(archive, tmp_path / "out")
    assert not (tmp_path / "evil.ps1").exists()


def test_prune_keeps_only_the_installed_release(tmp_path):
    work = tmp_path / "work"
    for name in ("compute-v0.9.0", "compute-v1.0.0", "cores-bisect-v0.1.0", ".x.part"):
        (work / name).mkdir(parents=True)
    Sources(work).prune(ENTRY)                                              # installed compute-v1.0.0
    assert sorted(p.name for p in work.iterdir()) == [".x.part", "compute-v1.0.0", "cores-bisect-v0.1.0"]
    Sources(tmp_path / "none").prune(ENTRY)                                 # no folder yet: nothing to do


def test_is_installed(home):
    assert not is_installed(ENTRY)
    install_program("compute")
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
    for old, new in {"ace-queues": "ace", "dat-station": "datstation", "governor": "gpu", "demo-tool": "mtool",
                     "dtool": "mtool", "cu-bisect": "compute"}.items():
        monkeypatch.setitem(RENAMED, old, new)


def test_records_follow_an_app_renamed_in_the_suite(tmp_path, renamed):
    """A copy installed under an app's old key (ace-queues) is recorded under its new key (ace) with its tag's
    prefix renamed, so the portal neither asks for a reinstall nor offers the version it has as an update."""
    path = tmp_path / "installed.json"
    path.write_text('{"ace-queues": "ace-queues-v0.2.0", "dat-station": "local", "gpu": "gpu-v0.4.0"}')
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


