# SPDX-License-Identifier: GPL-3.0-or-later
"""Several builds of an emulator side by side (builds.py; owner, 20-11-2026): installed beside each other and checked
against their SHA-256, one in use through "current", switched and deleted, a custom file added, a replaced member
seen by its size; the list from GitHub with its digests. The version manager's window (builds_dialog.py) over it."""

from __future__ import annotations

import hashlib
import io
import sys
import urllib.error
import zipfile
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QMenu, QMessageBox

from bc250_core import builds
from bc250_core.builds import Build
from bc250_core.builds_dialog import BuildsDialog, fill_menu

MEMBER = "emu.exe"


def _build(version: str, payload: bytes, **extra) -> Build:
    return Build(version, f"Build {version}", extra.pop("published", "2026-11-19"), url=f"https://example/{version}",
                 asset=f"emu-{version}.exe", sha256=hashlib.sha256(payload).hexdigest(), size=len(payload),
                 **extra)


def _fetch(payload: bytes, calls: list | None = None):
    def fetch(url: str, dest: Path, progress=None) -> None:
        if calls is not None:
            calls.append(url)
        dest.write_bytes(payload)
    return fetch


def test_builds_side_by_side(tmp_path):
    home = tmp_path / "emulator"
    assert builds.installed(home, MEMBER) == [] and builds.current(home, MEMBER) == ""
    calls = []
    builds.install(home, _build("1.0", b"one", published="2026-10-01"), MEMBER, _fetch(b"one", calls))
    assert calls == ["https://example/1.0"] and builds.current(home, MEMBER) == "1.0"
    builds.install(home, _build("2.0", b"two"), MEMBER, _fetch(b"two"), use_it=False)
    assert builds.current(home, MEMBER) == "1.0"                                 # not in use until Use
    assert [b.version for b in builds.installed(home, MEMBER)] == ["2.0", "1.0"]  # newest first
    image = home / "2.0" / MEMBER
    assert image.read_bytes() == b"two" and builds.program(home, MEMBER) == home / "1.0" / MEMBER
    assert (home / "current").read_text(encoding="utf-8") == "1.0\n"             # a file that names the folder
    assert sorted(p.name for p in home.iterdir()) == ["1.0", "2.0", "current"]   # no download left behind
    builds.use(home, "2.0", MEMBER)
    assert builds.current(home, MEMBER) == "2.0" and builds.info(home, MEMBER).name == "Build 2.0"
    with pytest.raises(builds.BuildError, match="in use"):
        builds.delete(home, "2.0", MEMBER)
    builds.delete(home, "1.0", MEMBER)
    assert [b.version for b in builds.installed(home, MEMBER)] == ["2.0"]
    with pytest.raises(builds.BuildError, match="not installed"):
        builds.use(home, "1.0", MEMBER)
    for bad in ("", ".", "..", "current", "../x"):
        with pytest.raises(builds.BuildError):
            builds.delete(home, bad, MEMBER)


def test_a_build_older_than_build_json(tmp_path):
    """A folder an earlier version of a manager installed, without build.json: a build all the same."""
    home = tmp_path / "emulator"
    (home / "4377").mkdir(parents=True)
    (home / "4377" / MEMBER).write_text("old")
    (home / "current").write_text("4377\n", encoding="utf-8")
    assert [(b.version, b.name) for b in builds.installed(home, MEMBER)] == [("4377", "")]
    assert not builds.replaced(home, MEMBER) and builds.replaced(home, MEMBER, fallback=10)
    assert not builds.replaced(home, MEMBER, fallback=3)
    builds.remember(home, "4377", Build("4377", "Build: 4377"), MEMBER)
    assert builds.info(home, MEMBER).member_size == 3 and not builds.replaced(home, MEMBER, fallback=10)


def test_a_different_file_changes_nothing(tmp_path):
    home = tmp_path / "emulator"
    builds.install(home, _build("1.0", b"one"), MEMBER, _fetch(b"one"))
    with pytest.raises(builds.BuildError, match="not the file GitHub published .its SHA-256 differs"):
        builds.install(home, _build("2.0", b"two"), MEMBER, _fetch(b"tampered"))
    with pytest.raises(builds.BuildError, match="the file this app was tested with"):
        builds.install(home, _build("2.0", b"two"), MEMBER, _fetch(b"x"), refused="this app was tested with")
    with pytest.raises(builds.BuildError, match="no SHA-256"):
        builds.install(home, Build("3.0", url="https://example/3.0"), MEMBER, _fetch(b"three"))
    assert [b.version for b in builds.installed(home, MEMBER)] == ["1.0"] and builds.current(home, MEMBER) == "1.0"
    assert sorted(p.name for p in home.iterdir()) == ["1.0", "current"]


def test_download_errors(tmp_path):
    def http(url, dest, progress=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    def offline(url, dest, progress=None):
        raise urllib.error.URLError("Name or service not known")
    with pytest.raises(builds.BuildError, match="GitHub answered 404 for emu-1.0.exe"):
        builds.install(tmp_path, _build("1.0", b"one"), MEMBER, http)
    with pytest.raises(builds.BuildError, match="download failed: Name or service not known"):
        builds.install(tmp_path, _build("1.0", b"one"), MEMBER, offline)


def test_a_zip_unpacked(tmp_path):
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr(MEMBER, b"inside")
        archive.writestr("emu.dll", b"library")
    payload = packed.getvalue()

    def unpack(archive: Path, folder: Path) -> None:
        with zipfile.ZipFile(archive) as opened:
            opened.extractall(folder)
    home = tmp_path / "emulator"
    builds.install(home, _build("1.0", payload), MEMBER, _fetch(payload), unpack=unpack)
    assert (home / "1.0" / MEMBER).read_bytes() == b"inside" and builds.info(home, MEMBER).member_size == 6
    assert (home / "1.0" / "emu.dll").read_bytes() == b"library"     # the files the program came with, beside it
    assert sorted(p.name for p in home.iterdir()) == ["1.0", "current"]


def test_an_archive_without_the_program_changes_nothing(tmp_path):
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr("readme.txt", b"no program")
    payload = packed.getvalue()

    def unpack(archive: Path, folder: Path) -> None:
        with zipfile.ZipFile(archive) as opened:
            opened.extractall(folder)
    home = tmp_path / "emulator"
    with pytest.raises(builds.BuildError, match=f"holds no {MEMBER}"):
        builds.install(home, _build("1.0", payload), MEMBER, _fetch(payload), unpack=unpack)
    assert builds.installed(home, MEMBER) == [] and list(home.iterdir()) == []


def test_current_names_only_a_build_that_is_there(tmp_path):
    """A "current" that names a folder that is gone, or anything but a folder's name, is no build in use."""
    home = tmp_path / "emulator"
    builds.install(home, _build("1.0", b"one"), MEMBER, _fetch(b"one"))
    for text in ("2.0\n", "../1.0\n", "current\n", ""):
        (home / "current").write_text(text, encoding="utf-8")
        assert builds.current(home, MEMBER) == "" and builds.program(home, MEMBER) is None
        assert not builds.replaced(home, MEMBER, fallback=1)
    (home / "current").unlink()
    assert builds.current(home, MEMBER) == ""


def test_replaced_by_its_own_size(tmp_path):
    home = tmp_path / "emulator"
    builds.install(home, _build("1.0", b"one"), MEMBER, _fetch(b"one"))
    assert not builds.replaced(home, MEMBER, fallback=999)                      # build.json knows better
    (home / "1.0" / MEMBER).write_bytes(b"another build written over it")
    assert builds.replaced(home, MEMBER)
    assert not builds.replaced(tmp_path / "nothing", MEMBER, fallback=1)


def test_a_custom_build(tmp_path):
    home = tmp_path / "emulator"
    own = tmp_path / "My Emu (fixed).exe"
    own.write_bytes(b"mine")
    first = builds.add_custom(home, own, MEMBER)
    second = builds.add_custom(home, own, MEMBER)
    assert (first.version, second.version) == ("custom-My-Emu-fixed", "custom-My-Emu-fixed-2")
    assert first.kind == builds.CUSTOM and first.name == own.name and builds.current(home, MEMBER) == ""
    assert (home / first.folder / MEMBER).read_bytes() == b"mine" and own.is_file()       # a copy
    with pytest.raises(builds.BuildError, match="not a file"):
        builds.add_custom(home, tmp_path / "missing", MEMBER)


def _release(tag: str, asset: str, digest: str = "sha256:" + "ab" * 32, **extra) -> dict:
    return {"tag_name": tag, "name": f"emu {tag}", "published_at": "2026-11-19T20:05:38Z",
            "html_url": f"https://github.com/o/emu/releases/tag/{tag}", "prerelease": extra.get("prerelease", False),
            "draft": extra.get("draft", False),
            "assets": [{"name": "emu-windows.zip", "digest": "sha256:" + "00" * 32},
                       {"name": asset, "digest": digest, "size": 1234,
                        "browser_download_url": f"https://github.com/o/emu/releases/download/{tag}/{asset}"}]}


def _pick(release: dict, asset: dict) -> str | None:
    return str(release["tag_name"]).lstrip("v") if str(asset.get("name", "")).endswith("-windows.exe") else None


def test_the_list_from_github():
    def fetch(url: str):
        assert url == "https://api.github.com/repos/o/emu/releases?per_page=30"
        return [_release("v3.0", "emu-3.0-windows.exe", prerelease=True),
                _release("v2.9", "emu-2.9-windows.exe", draft=True),
                _release("v2.8", "emu-2.8-windows.exe", digest=""),          # no SHA-256 from GitHub
                _release("v2.7", "emu-2.7-mac.dmg"),
                _release("v2.6", "emu-2.6-windows.exe")]
    found = builds.github_builds("o/emu", _pick, fetch)
    assert [(b.version, b.kind) for b in found] == [("3.0", builds.PRERELEASE), ("2.6", builds.RELEASE)]
    six = found[1]
    assert (six.name, six.published, six.size, six.sha256) == ("emu v2.6", "2026-11-19", 1234, "ab" * 32)
    assert six.url.endswith("/download/v2.6/emu-2.6-windows.exe") and six.page.endswith("/tag/v2.6")

    def offline(url: str):
        raise urllib.error.URLError("no network")
    with pytest.raises(builds.BuildError, match="could not be asked: no network"):
        builds.github_builds("o/emu", _pick, offline)
    with pytest.raises(builds.BuildError, match="not a release list"):
        builds.github_builds("o/emu", _pick, lambda url: {"message": "rate limited"})


def test_the_latest_release_and_merging():
    def fetch(url: str):
        assert url == "https://api.github.com/repos/o/emu/releases/latest"
        return _release("v2.6", "emu-2.6-windows.exe")
    latest = builds.github_latest("o/emu", _pick, fetch)
    assert latest.version == "2.6"
    assert builds.github_latest("o/emu", _pick, lambda url: _release("v2.6", "emu.dmg")) is None
    tested = Build("2.5", "tested", "2026-09-01")
    merged = builds.merged([tested], [latest, Build("2.5", "from GitHub", "2026-09-01")])
    assert [(b.version, b.name) for b in merged] == [("2.6", "emu v2.6"), ("2.5", "tested")]


def test_the_version_pill_menu(qapp, tmp_path):
    home = tmp_path / "emulator"
    builds.install(home, _build("1.0", b"one"), MEMBER, _fetch(b"one"))
    builds.install(home, _build("2.0", b"two", published="2026-11-20"), MEMBER, _fetch(b"two"), use_it=False)
    used, managed = [], []
    menu = QMenu()
    fill_menu(menu, home, MEMBER, "1.0", used.append, lambda: managed.append(True))
    actions = [a for a in menu.actions() if not a.isSeparator()]
    assert [(a.text(), a.isChecked()) for a in actions] == [("2.0", False), ("1.0 (tested)", True),
                                                            ("Manage versions…", False)]
    actions[0].trigger()
    actions[2].trigger()
    assert used == ["2.0"] and managed == [True]


def _dialog(home: Path, tested: Build, available, install, **extra) -> BuildsDialog:
    return BuildsDialog("Emu", home, MEMBER, tested, available, install, **extra)


def _wait(dialog, qapp) -> None:
    while dialog.worker.running:
        qapp.processEvents()


def test_the_version_manager(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    home = tmp_path / "emulator"
    tested = _build("1.0", b"one", published="2026-10-01")
    builds.install(home, tested, MEMBER, _fetch(b"one"))
    newer = _build("2.0", b"two", published="2026-11-20", kind=builds.PRERELEASE)
    dialog = _dialog(home, tested, lambda: [newer, _build("1.0", b"one", published="2026-10-01")],
                     lambda build: builds.install(home, build, MEMBER, _fetch(b"two"), use_it=False))
    changed = []
    dialog.changed.connect(lambda: changed.append(True))
    table = dialog.installed_table
    assert table.rowCount() == 1 and table.item(0, 0).text() == "✓" and table.item(0, 4).text() == "Tested"
    assert dialog.remote_table.rowCount() == 1                                  # the tested build, before Refresh
    assert dialog.remote_table.item(0, 3).text() == "Tested, installed"
    dialog.on_refresh()
    _wait(dialog, qapp)
    assert [dialog.remote_table.item(r, 0).text() for r in range(2)] == ["2.0", "1.0"]
    assert dialog.remote_table.item(0, 3).text() == "Pre-release" and dialog.status.text().startswith("2 Emu")
    dialog.remote_table.selectRow(1)
    assert not dialog.download_pill.isEnabled()                                 # installed already
    dialog.remote_table.selectRow(0)
    assert dialog.download_pill.isEnabled()
    dialog.on_download()
    _wait(dialog, qapp)
    assert dialog.status.text() == "Emu 2.0 is installed. Use puts it in use." and changed == [True]
    assert dialog.chosen().version == "2.0" and builds.current(home, MEMBER) == "1.0"
    assert dialog.use_pill.isEnabled() and dialog.delete_pill.isEnabled()
    dialog.on_use()
    assert builds.current(home, MEMBER) == "2.0" and "not tried on the board" in dialog.status.text()
    dialog.installed_table.selectRow([b.version for b in dialog.builds].index("2.0"))
    assert not dialog.use_pill.isEnabled() and not dialog.delete_pill.isEnabled()   # the one in use
    dialog.installed_table.selectRow([b.version for b in dialog.builds].index("1.0"))
    dialog.on_delete()
    assert [b.version for b in dialog.builds] == ["2.0"] and len(changed) == 3


def test_the_version_manager_asks_in_the_windows_look(qapp, tmp_path):
    """*confirm* asks before a delete and a download, in place of the message box."""
    home = tmp_path / "emulator"
    tested = _build("1.0", b"one")
    builds.install(home, tested, MEMBER, _fetch(b"one"))
    builds.install(home, _build("2.0", b"two"), MEMBER, _fetch(b"two"))
    asked = []
    dialog = _dialog(home, tested, list, lambda build: "", confirm=lambda window, *words: asked.append(words) or False)
    dialog.installed_table.selectRow([b.version for b in dialog.builds].index("1.0"))
    dialog.on_delete()
    assert asked == [("Delete Emu 1.0?", "Emu's own folders (saves, settings) stay.", "Delete")]
    assert len(dialog.builds) == 2                                              # no: nothing deleted


def test_the_version_manager_says_what_went_wrong(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    home = tmp_path / "emulator"
    tested = _build("1.0", b"one")

    def offline():
        raise builds.BuildError("GitHub could not be asked: no network.")

    def broken(build):
        raise builds.BuildError(f"{build.asset} is not the file GitHub published (its SHA-256 differs)")
    dialog = _dialog(home, tested, offline, broken)
    dialog.on_refresh()
    _wait(dialog, qapp)
    assert dialog.status.text() == "The list could not be read: GitHub could not be asked: no network."
    dialog.remote_table.selectRow(0)
    dialog.on_download()
    _wait(dialog, qapp)
    assert "was not installed: emu-1.0.exe is not the file" in dialog.status.text()
    assert dialog.builds == []


def test_the_version_manager_after_an_unexpected_error(qapp, tmp_path, monkeypatch):
    def broken():
        raise RuntimeError("no list")
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    dialog = _dialog(tmp_path / "emulator", _build("1.0", b"one"), broken, lambda build: None)
    dialog.on_refresh()
    assert not dialog.refresh_pill.isEnabled()
    _wait(dialog, qapp)
    assert dialog.status.text() == ("The list could not be read: It stopped on an error: no list. The View logs tab "
                                    "has the details.")
    assert dialog.refresh_pill.isEnabled() and dialog.custom_pill.isEnabled() and dialog._after is None

def test_a_custom_build_in_the_version_manager(qapp, tmp_path):
    home = tmp_path / "emulator"
    own = tmp_path / "emu-dev.exe"
    own.write_bytes(b"mine")
    dialog = _dialog(home, _build("1.0", b"one"), list, lambda build: None, pick_file=lambda: str(own))
    dialog.on_custom()
    assert [b.version for b in dialog.builds] == ["custom-emu-dev"]
    assert "the app did not check it" in dialog.status.text()
    assert dialog.installed_table.item(0, 4).text() == builds.CUSTOM and dialog.use_pill.isEnabled()
    dialog.on_use()
    assert builds.current(home, MEMBER) == "custom-emu-dev"


def _tar_result(returncode: int = 0, stdout: str = "", stderr: str = ""):
    import subprocess
    return subprocess.CompletedProcess(["tar"], returncode, stdout, stderr)


def test_tar_unpacks_into_the_folder(tmp_path):
    calls = []

    def run(*args):
        calls.append(args)
        return _tar_result(stdout="emu.exe\nlib/emu.dll\nlib/\n") if args[0] == "-tf" else _tar_result()
    builds.tar_unpack(tmp_path / "emu.7z", tmp_path / "out", run=run)
    assert calls == [("-tf", str(tmp_path / "emu.7z")), ("-xf", str(tmp_path / "emu.7z"), "-C", str(tmp_path / "out"))]
    assert (tmp_path / "out").is_dir()


@pytest.mark.parametrize("name", ["../evil.exe", "/abs/evil.exe", "C:/evil.exe", "a/../../evil.exe", "C:\\evil.exe"])
def test_tar_refuses_a_file_outside_the_folder(tmp_path, name):
    calls = []

    def run(*args):
        calls.append(args[0])
        return _tar_result(stdout=f"emu.exe\n{name}\n")
    with pytest.raises(OSError, match="outside its folder"):
        builds.tar_unpack(tmp_path / "emu.zip", tmp_path / "out", run=run)
    assert calls == ["-tf"] and not (tmp_path / "out").exists()         # nothing was written


def test_tar_says_what_went_wrong(tmp_path):
    with pytest.raises(OSError, match="not an archive"):
        builds.tar_unpack(tmp_path / "x", tmp_path / "out", run=lambda *a: _tar_result(1, stderr="not an archive\n"))

    def missing(*args):
        raise FileNotFoundError("tar.exe")
    with pytest.raises(OSError, match="did not run"):
        builds.tar_unpack(tmp_path / "x", tmp_path / "out", run=missing)


def test_tar_is_asked_whether_it_reads_7z(tmp_path, monkeypatch):
    monkeypatch.setattr(builds, "TAR", tmp_path / "tar.exe")
    assert "is missing" in builds.tar_ready()
    (tmp_path / "tar.exe").write_bytes(b"")
    assert builds.tar_ready() == ""
    monkeypatch.setattr(builds, "_tar", lambda *a: _tar_result(stdout="bsdtar 3.5.2 - libarchive 3.5.2 zlib/1.2.5"))
    assert "without liblzma" in builds.tar_ready(seven_zip=True)
    monkeypatch.setattr(builds, "_tar", lambda *a: _tar_result(stdout="bsdtar 3.7.7 - libarchive liblzma/5.4.3"))
    assert builds.tar_ready(seven_zip=True) == ""
