# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/build_release.py: layout, modes, checksums and reproducibility of the app tarballs, and the portal's zip
for Windows, with PyInstaller replaced by a stand-in (it builds only for the system it runs on)."""

from __future__ import annotations

import hashlib
import importlib.util
import shutil
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_release", TOOLS / "build_release.py")
br = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = br
spec.loader.exec_module(br)

BT_TAG = "win-check-v5.2.0"                 # an app with development/tools/build_info.py, required
PORTAL_TAG = "win-portal-v4.1.0"
QUICKFIX_TAG = "win-quickfix-v1.0.3"         # the second required app
DAT_TAG = "win-plain-v0.3.0"                # an app that is not required, with a .standalone marker
NATIVE_TAG = "win-native-v2.0.0"            # an app whose release ships a wheel

BUILD_INFO = '''import datetime, hashlib, os, pathlib
root = pathlib.Path(__file__).resolve().parents[2]
date = datetime.datetime.fromtimestamp(int(os.environ["SOURCE_DATE_EPOCH"]), datetime.timezone.utc)
engine = hashlib.sha256((root / "test-board.sh").read_bytes()).hexdigest()
(root / "board_test" / "_build_info.py").write_text(
    "ENGINE_SHA256 = " + repr(engine) + "\\nBUILD_DATE = \\"" + date.strftime("%Y-%m-%d %H:%M UTC") + "\\"\\n")
'''


def entry(key: str, name: str, tag: str, required: bool) -> str:
    return (f'[apps.{key}]\nname = "{name}"\nsummary = "s"\ntag = "{tag}"\nsha256 = ""\n'
            f'required = {str(required).lower()}\ncategory = "system"\ninstall = ["bash install.sh"]\n'
            f'uninstall = ["bash install.sh --uninstall"]\ndetect = ["~/.local/bin/win-{key}"]\n\n')


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture(scope="module", autouse=True)
def suite(tmp_path_factory):
    """A suite of the tests' own, laid out as the repository is: core, a portal that imports it, two required apps
    (one with a build_info.py), one that is not required and one with a native wheel. The tool builds from it."""
    root = tmp_path_factory.mktemp("suite")
    write(root / "TAG_PREFIX", "win-\n")
    write(root / "core" / "VERSION", "6.14.0\n")
    for name in ("__init__.py", "widgets.py", "platform.py"):
        write(root / "core" / "bc250_core" / name, "")
    write(root / "portal" / "VERSION", "4.1.0\n")
    write(root / "portal" / "install.ps1", "$ErrorActionPreference = 'Stop'\n")
    write(root / "portal" / "LICENSE", "GPL\n")
    write(root / "portal" / "CHANGELOG", "Changelog: 02-12-2026 13:57:57\n\nBreaking. The zip.\n")
    write(root / "portal" / "requirements.txt", "PyQt6\n")
    write(root / "portal" / "images" / "bc250-windows-suite.webp", "")
    write(root / "portal" / "bc250_portal" / "__init__.py",
          'import bc250_core\nAPP_NAME = "BC250 Windows Suite"\nAPP_ID = "bc250-windows-suite"\n'
          'EXE_NAME = "Windows-Suite"\nSTAGE = "Beta"\nSTAGE_NOTE = "In development."\n')
    write(root / "portal" / "bc250_portal" / "__main__.py", "")
    write(root / "portal" / "bc250_portal" / "sounds" / "blob.wav", "")
    write(root / "core" / "bc250_core" / "fonts" / "Inter-LICENSE.txt", "OFL\n")
    write(root / "portal" / "apps.toml",
          entry("check", "Win Board Test", BT_TAG, True) + entry("quickfix", "Win Quickfix", QUICKFIX_TAG, True)
          + entry("plain", "Win Plain", DAT_TAG, False) + entry("native", "Win Native", NATIVE_TAG, False))
    for key, package, version in (("check", "board_test", "5.2.0"), ("quickfix", "quickfix", "1.0.3"),
                                  ("plain", "plain", "0.3.0"), ("native", "native_app", "2.0.0")):
        app = root / "apps" / key
        write(app / "VERSION", version + "\n")
        write(app / "install.sh", "#!/usr/bin/env bash\n")
        write(app / package / "__init__.py", "import bc250_core\n")
        write(app / package / "__main__.py", "")
        write(app / "tests" / "test_it.py", "")
        write(app / "CHANGELOG", "Changelog: 08-10-2026 10:00:00\n\nAdded. The app.\n")
    write(root / "apps" / "check" / "test-board.sh", "#!/usr/bin/env bash\necho engine\n")
    write(root / "apps" / "check" / "development" / "tools" / "build_info.py", BUILD_INFO)
    write(root / "docs" / "apps" / "check.md", "# Win Board Test\n\nThe manual.\n")
    write(root / "apps" / "quickfix" / "quickfix" / "system.py", "")
    write(root / "apps" / "plain" / ".standalone", "")
    write(root / "apps" / "plain" / "images" / "win-plain.webp", "")
    patch = pytest.MonkeyPatch()
    for name, value in (("SUITE", root), ("ROOT", root), ("MANIFEST", root / "portal" / "apps.toml")):
        patch.setattr(br, name, value)
    yield root
    patch.undo()


@pytest.fixture(autouse=True)
def fixed_epoch(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1790000000")


@pytest.fixture(scope="module")
def bt_release(suite, tmp_path_factory):
    import os
    os.environ["SOURCE_DATE_EPOCH"] = "1790000000"
    out = tmp_path_factory.mktemp("bt")
    br.build(BT_TAG, out)
    return out


def members(archive: Path) -> dict[str, tarfile.TarInfo]:
    with tarfile.open(archive, "r:gz") as tar:
        return {m.name: m for m in tar.getmembers()}


def read(archive: Path, name: str) -> bytes:
    with tarfile.open(archive, "r:gz") as tar:
        return tar.extractfile(name).read()


def test_an_app_with_build_info_layout(bt_release):
    archive = bt_release / f"{BT_TAG}.tar.gz"
    names = members(archive)
    top = BT_TAG
    assert {f"{top}/install.sh", f"{top}/test-board.sh", f"{top}/board_test/__main__.py",
            f"{top}/bc250_core/widgets.py", f"{top}/board_test/_build_info.py"} <= set(names)
    assert all(n == top or n.startswith(top + "/") for n in names)
    assert not any("/tests/" in n or "__pycache__" in n or n.endswith(".pyc") for n in names)
    engine = read(archive, f"{top}/test-board.sh")
    info = read(archive, f"{top}/board_test/_build_info.py").decode()
    assert hashlib.sha256(engine).hexdigest() in info              # release build: engine hash recorded
    assert 'BUILD_DATE = "2026-09-21 14:13 UTC"' in info                 # the commit time, not the clock: reproducible
    manual = (br.SUITE / "docs" / "apps" / "check.md").read_bytes()
    assert read(archive, f"{top}/MANUAL.md") == manual                # its chapter of the manual


def test_modes_and_owner(bt_release):
    names = members(bt_release / f"{BT_TAG}.tar.gz")
    top = BT_TAG
    assert names[f"{top}/install.sh"].mode == 0o755
    assert names[f"{top}/test-board.sh"].mode == 0o755
    assert names[f"{top}/board_test/__init__.py"].mode == 0o644
    assert names[f"{top}/board_test"].mode == 0o755 and names[f"{top}/board_test"].isdir()
    assert {(m.uid, m.gid, m.uname) for m in names.values()} == {(0, 0, "root")}
    assert {m.mtime for m in names.values()} == {1790000000}


def test_sums_and_notes(bt_release):
    archive = bt_release / f"{BT_TAG}.tar.gz"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert (bt_release / "SHA256SUMS").read_text() == f"{digest}  {archive.name}\n"
    notes = (bt_release / "notes.md").read_text()
    assert f"cd {BT_TAG} && ./install.sh" in notes and digest in notes
    core = (br.ROOT / "core" / "VERSION").read_text().strip()
    assert f"Bundles the suite core `bc250_core` {core}." in notes
    assert notes.index("use the portal, not this file") < notes.index("### Install")   # an app: the portal first
    assert br.INDEX_URL in notes
    version = BT_TAG.split("-v")[1]
    assert (bt_release / "title.txt").read_text() == f"BC250 Windows Suite: Win Board Test {version}\n"


def test_reproducible(bt_release, tmp_path):
    br.build(BT_TAG, tmp_path)
    assert (tmp_path / f"{BT_TAG}.tar.gz").read_bytes() == (bt_release / f"{BT_TAG}.tar.gz").read_bytes()


def test_version_must_match(tmp_path):
    with pytest.raises(SystemExit, match="bump it before tagging"):
        br.build("win-check-v9.9.9", tmp_path)
    with pytest.raises(SystemExit, match="is not win-<app>-v"):
        br.build("check-9.9.9", tmp_path)
    with pytest.raises(SystemExit, match="is not win-<app>-v"):
        br.build(BT_TAG.removeprefix("win-"), tmp_path)        # the suite's prefix is part of every tag


def test_an_apps_release_has_the_standard_layout_and_omits_suite_marker(tmp_path):
    """An app that is not required: its .standalone marker and its tests stay out of the release."""
    br.build(DAT_TAG, tmp_path)
    names = members(tmp_path / f"{DAT_TAG}.tar.gz")

    assert f"{DAT_TAG}/install.sh" in names
    assert f"{DAT_TAG}/plain/__main__.py" in names
    assert f"{DAT_TAG}/images/win-plain.webp" in names
    assert f"{DAT_TAG}/install" not in names
    assert f"{DAT_TAG}/.standalone" not in names
    assert not any("/tests/" in name for name in names)


def test_native_wheel_is_required_and_named(tmp_path, monkeypatch):
    version = (br.SUITE / "apps/native/VERSION").read_text().strip()
    wheels = tmp_path / "wheel"
    monkeypatch.setattr(br, "NATIVE_WHEELS", {"native": wheels})
    with pytest.raises(SystemExit, match="exactly one .whl"):
        br.build(NATIVE_TAG, tmp_path / "out")
    wheels.mkdir()
    (wheels / "win_native_core-0.0.1-cp310-abi3-win_amd64.whl").touch()
    with pytest.raises(SystemExit, match="is not version"):
        br.build(NATIVE_TAG, tmp_path / "out")
    (wheels / "win_native_core-0.0.1-cp310-abi3-win_amd64.whl").unlink()
    name = f"win_native_core-{version}-cp310-abi3-win_amd64.whl"
    (wheels / name).touch()
    br.build(NATIVE_TAG, tmp_path / "out")
    assert f"Includes its native core as `{name}`" in (tmp_path / "out" / "notes.md").read_text()


def test_the_native_wheel_from_a_folder_outside_the_checkout(tmp_path, monkeypatch):
    """release.yml builds the wheel outside the checkout and names the folder in BC250_NATIVE_WHEEL_DIR: the wheel
    is taken from there and lands in the app's own wheel folder in the tarball."""
    version = (br.SUITE / "apps/native/VERSION").read_text().strip()
    outside = tmp_path / "wheel"
    outside.mkdir()
    name = f"win_native_core-{version}-cp310-abi3-win_amd64.whl"
    (outside / name).write_bytes(b"wheel")
    monkeypatch.setattr(br, "NATIVE_WHEELS", {"native": Path("native/nowhere")})
    monkeypatch.setenv(br.NATIVE_WHEEL_DIR, str(outside))
    tag = NATIVE_TAG
    br.build(tag, tmp_path / "out")
    assert read(tmp_path / "out" / f"{tag}.tar.gz", f"{tag}/native/nowhere/{name}") == b"wheel"


def test_checkout_only_app_has_no_release(tmp_path, monkeypatch):
    """An app with .checkout-only (Nexus Release Tool, Installer Tests) is never built: the marker is refused."""
    suite = tmp_path / "suite"
    (suite / "apps" / "x").mkdir(parents=True)
    (suite / "apps" / "x" / ".checkout-only").write_text("No releases.\n")
    (suite / "apps" / "x" / "VERSION").write_text("0.1.0\n")
    monkeypatch.setattr(br, "SUITE", suite)
    with pytest.raises(SystemExit, match="runs from the checkout"):
        br.build("x-v0.1.0", tmp_path)                          # a suite without a prefix


@pytest.fixture
def no_required(tmp_path, monkeypatch):
    """An apps.toml without apps, as the suite's is now: the Windows portal bundles no required app yet."""
    path = tmp_path / "apps.toml"
    path.write_text("# The apps of this portal release.\n", encoding="utf-8")
    monkeypatch.setattr(br, "MANIFEST", path)
    return path


@pytest.fixture
def windows(monkeypatch, tmp_path):
    """The portal's build as on Windows: PyInstaller's stand-in makes the one-folder program from its arguments, and
    records them."""
    calls = []

    def pyinstaller(args):
        calls.append(args)
        name = args[args.index("--name") + 1]
        program = Path(args[args.index("--distpath") + 1]) / name
        (program / "_internal").mkdir(parents=True)
        (program / f"{name}.exe").write_bytes(b"MZ")
        (program / "_internal" / "avcodec-61.dll").write_bytes(b"")     # Qt Multimedia's FFmpeg
    monkeypatch.setattr(br, "WINDOWS", True)
    monkeypatch.setattr(br, "run_pyinstaller", pyinstaller)
    monkeypatch.setattr(br, "bundled_distributions", lambda requirements: [])
    python = tmp_path / "PYTHON-LICENSE.txt"
    python.write_text("PSF\n")
    monkeypatch.setattr(br, "python_license", lambda: python)
    return calls


def test_the_portal_is_built_on_windows_only(no_required, tmp_path, monkeypatch):
    monkeypatch.setattr(br, "WINDOWS", False)
    with pytest.raises(SystemExit, match="built on Windows"):
        br.build(PORTAL_TAG, tmp_path / "out")


def test_a_portal_with_required_apps_is_refused(windows, tmp_path):
    with pytest.raises(SystemExit, match="required apps .check, quickfix."):
        br.build(PORTAL_TAG, tmp_path / "out")


def test_the_portal_zip(no_required, windows, tmp_path):
    """<tag>.zip unpacks into <tag>/ with program/ (Windows-Suite.exe beside _internal/), install.ps1, LICENSE and
    THIRD-PARTY-NOTICES.txt; the notes say how to install it in PowerShell."""
    out = tmp_path / "out"
    archive = br.build(PORTAL_TAG, out)
    assert archive == out / f"{PORTAL_TAG}.zip"
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        notices = zf.read(f"{PORTAL_TAG}/THIRD-PARTY-NOTICES.txt").decode()
    assert {f"{PORTAL_TAG}/program/Windows-Suite.exe", f"{PORTAL_TAG}/install.ps1", f"{PORTAL_TAG}/LICENSE",
            f"{PORTAL_TAG}/THIRD-PARTY-NOTICES.txt"} <= names
    assert "Python" in notices and "Font: Inter" in notices and "FFmpeg (LGPL-2.1-or-later)" in notices
    args = windows[0]
    assert args[args.index("--name") + 1] == "Windows-Suite" and "--onedir" in args
    data = [args[i + 1] for i, a in enumerate(args) if a == "--add-data"]
    stage = Path(args[args.index("--paths") + 1])
    for wanted in ("apps.toml", "CHANGELOG", "images", "bc250_core/fonts", "bc250_portal/sounds/blob.wav"):
        assert any(d.split(br.os.pathsep)[0] == str(stage / wanted) for d in data), wanted
    assert args[args.index("--collect-all") + 1] == "tzdata"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert (out / "SHA256SUMS").read_bytes() == f"{digest}  {archive.name}\n".encode()
    notes = (out / "notes.md").read_text()
    assert f"powershell -ExecutionPolicy Bypass -File {PORTAL_TAG}\\install.ps1" in notes
    assert "Breaking. The zip." in notes and "**Beta:**" in notes
    assert (out / "title.txt").read_text() == f"BC250 Windows Suite: Portal {PORTAL_TAG.split('-v')[1]}\n"


def test_the_portal_zip_is_reproducible(no_required, windows, tmp_path):
    first = br.build(PORTAL_TAG, tmp_path / "a").read_bytes()
    assert br.build(PORTAL_TAG, tmp_path / "b").read_bytes() == first


def test_only_a_portal_release_says_the_stage(bt_release):
    stage, _note = br.portal_stage()
    assert stage == "" or f"**{stage}:**" not in (bt_release / "notes.md").read_text()


def test_latest_changes(tmp_path):
    log = tmp_path / "CHANGELOG"
    log.write_text("Changelog: 08-10-2026\n\nNew thing.\n\nChangelog: 07-10-2026\n\nOld thing.\n")
    assert br.latest_changes(log) == "Changelog: 08-10-2026\n\nNew thing."
    log.write_text("# Changelog\n\n## 0.2.0\n\nA\n\n## 0.1.0\n\nB\n")
    assert br.latest_changes(log) == "## 0.2.0\n\nA"


@pytest.fixture
def windows_app(suite):
    """Win Plain as a Windows app: install.ps1 at its root and EXE_NAME in its package."""
    app = suite / "apps" / "plain"
    write(app / "install.ps1", "$ErrorActionPreference = 'Stop'\n")
    write(app / "LICENSE", "GPL\n")
    write(app / "requirements.txt", "PyQt6\n")
    write(app / "plain" / "__init__.py", 'import bc250_core\nAPP_ID = "win-plain"\nEXE_NAME = "Win-Plain"\n')
    write(suite / "docs" / "apps" / "plain.md", "# Win Plain\n\nThe manual.\n")
    yield app
    (app / "install.ps1").unlink()
    (suite / "docs" / "apps" / "plain.md").unlink()
    write(app / "plain" / "__init__.py", "import bc250_core\n")


def test_a_windows_apps_zip(windows_app, windows, tmp_path):
    """An app with install.ps1 is built as the portal is: <tag>.zip with program/ (its EXE_NAME.exe), install.ps1,
    LICENSE, the notices and its wiki chapter as MANUAL.md. The notes send people to the portal first."""
    out = tmp_path / "out"
    archive = br.build(DAT_TAG, out)
    assert archive == out / f"{DAT_TAG}.zip" and not (out / f"{DAT_TAG}.tar.gz").exists()
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        notices = zf.read(f"{DAT_TAG}/THIRD-PARTY-NOTICES.txt").decode()
        manual = zf.read(f"{DAT_TAG}/MANUAL.md").decode()
    assert {f"{DAT_TAG}/program/Win-Plain.exe", f"{DAT_TAG}/install.ps1", f"{DAT_TAG}/LICENSE"} <= names
    assert "The app's own license is in LICENSE." in notices and manual.startswith("# Win Plain")
    assert not [name for name in names if name.endswith((".standalone", "install.sh")) or "/tests/" in name]
    args = windows[0]
    assert args[args.index("--name") + 1] == "Win-Plain"
    assert args[args.index("--icon") + 1].endswith("win-plain.webp")
    assert args[args.index("--collect-submodules") + 1] == "plain"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert (out / "SHA256SUMS").read_bytes() == f"{digest}  {archive.name}\n".encode()
    notes = (out / "notes.md").read_text()
    assert f"powershell -ExecutionPolicy Bypass -File {DAT_TAG}\\install.ps1" in notes
    assert "use the portal, not this file" in notes and "Added. The app." in notes
    assert br.build(DAT_TAG, tmp_path / "again").read_bytes() == archive.read_bytes()       # reproducible


def test_a_windows_app_is_built_on_windows_only(windows_app, tmp_path, monkeypatch):
    monkeypatch.setattr(br, "WINDOWS", False)
    with pytest.raises(SystemExit, match="plain's program is built on Windows"):
        br.build(DAT_TAG, tmp_path / "out")


def test_a_windows_app_needs_its_programs_name(windows_app, windows, tmp_path):
    write(windows_app / "plain" / "__init__.py", "import bc250_core\n")
    with pytest.raises(SystemExit, match="has no EXE_NAME"):
        br.build(DAT_TAG, tmp_path / "out")
