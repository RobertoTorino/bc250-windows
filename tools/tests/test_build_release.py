# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/build_release.py: the zips of the portal and the apps, their checksums and notes, with PyInstaller
replaced by a stand-in (it builds only for the system it runs on)."""

from __future__ import annotations

import hashlib
import importlib.util
import sys
import zipfile
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_release", TOOLS / "build_release.py")
br = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = br
spec.loader.exec_module(br)

BT_TAG = "win-check-v5.2.0"                 # a required app
PORTAL_TAG = "win-portal-v4.1.0"
QUICKFIX_TAG = "win-quickfix-v1.0.3"         # the second required app
DAT_TAG = "win-plain-v0.3.0"                # an app that is not required, with a .standalone marker
def entry(key: str, name: str, tag: str, required: bool) -> str:
    return (f'[apps.{key}]\nname = "{name}"\nsummary = "s"\ntag = "{tag}"\nsha256 = ""\n'
            f'required = {str(required).lower()}\ncategory = "system"\n'
            f'install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]\n'
            f'uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]\n'
            f'detect = ["%LOCALAPPDATA%/bc250-windows-suite/win-{key}/app/win-{key}.exe"]\n\n')


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture(scope="module", autouse=True)
def suite(tmp_path_factory):
    """A suite of the tests' own, laid out as the repository is: core, a portal that imports it, two required apps
    and one that is not required. The tool builds from it."""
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
          + entry("plain", "Win Plain", DAT_TAG, False))
    for key, package, version in (("check", "board_test", "5.2.0"), ("quickfix", "quickfix", "1.0.3"),
                                  ("plain", "plain", "0.3.0")):
        app = root / "apps" / key
        write(app / "VERSION", version + "\n")
        write(app / package / "__init__.py", "import bc250_core\n")
        write(app / package / "__main__.py", "")
        write(app / "tests" / "test_it.py", "")
        write(app / "CHANGELOG", "Changelog: 08-10-2026 10:00:00\n\nAdded. The app.\n")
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


def test_version_must_match(tmp_path):
    with pytest.raises(SystemExit, match="bump it before tagging"):
        br.build("win-check-v9.9.9", tmp_path)
    with pytest.raises(SystemExit, match="is not win-<app>-v"):
        br.build("check-9.9.9", tmp_path)
    with pytest.raises(SystemExit, match="is not win-<app>-v"):
        br.build(BT_TAG.removeprefix("win-"), tmp_path)        # the suite's prefix is part of every tag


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
    for wanted in ("apps.toml", "CHANGELOG", "images", "bc250_core/fonts", "bc250_core/arrow-down.svg",
                   "bc250_portal/sounds/blob.wav"):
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




def test_latest_changes(tmp_path):
    log = tmp_path / "CHANGELOG"
    log.write_text("Changelog: 08-10-2026\n\nNew thing.\n\nChangelog: 07-10-2026\n\nOld thing.\n")
    assert br.latest_changes(log) == "Changelog: 08-10-2026\n\nNew thing."
    log.write_text("# Changelog\n\n## 0.2.0\n\nA\n\n## 0.1.0\n\nB\n")
    assert br.latest_changes(log) == "## 0.2.0\n\nA"


@pytest.fixture
def windows_app(suite):
    """Win Plain as a Windows app: install.ps1 at its root, an engine its package starts beside it and EXE_NAME in
    its package."""
    app = suite / "apps" / "plain"
    for name in ("install.ps1", "run.ps1", "engine.ps1"):
        write(app / name, "$ErrorActionPreference = 'Stop'\n")
    write(app / "LICENSE", "GPL\n")
    write(app / "requirements.txt", "PyQt6\n")
    write(app / "plain" / "__init__.py", 'import bc250_core\nAPP_ID = "win-plain"\nEXE_NAME = "Win-Plain"\n')
    write(suite / "docs" / "apps" / "plain.md", "# Win Plain\n\nThe manual.\n")
    yield app
    for name in ("install.ps1", "run.ps1", "engine.ps1"):
        (app / name).unlink()
    (suite / "docs" / "apps" / "plain.md").unlink()
    write(app / "plain" / "__init__.py", "import bc250_core\n")


def test_a_windows_apps_zip(windows_app, windows, tmp_path):
    """An app with install.ps1 is built as the portal is: <tag>.zip with program/ (its EXE_NAME.exe), install.ps1,
    LICENSE, the notices and its wiki chapter as MANUAL.md. The notes send people to the portal first."""
    out = tmp_path / "out"
    archive = br.build(DAT_TAG, out)
    assert archive == out / f"{DAT_TAG}.zip"
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        notices = zf.read(f"{DAT_TAG}/THIRD-PARTY-NOTICES.txt").decode()
        manual = zf.read(f"{DAT_TAG}/MANUAL.md").decode()
    assert {f"{DAT_TAG}/program/Win-Plain.exe", f"{DAT_TAG}/install.ps1", f"{DAT_TAG}/LICENSE"} <= names
    assert "The app's own license is in LICENSE." in notices and manual.startswith("# Win Plain")
    assert not [name for name in names if name.endswith(".standalone") or "/tests/" in name]
    args = windows[0]
    assert args[args.index("--name") + 1] == "Win-Plain"
    assert args[args.index("--icon") + 1].endswith("win-plain.webp")
    assert args[args.index("--collect-submodules") + 1] == "plain"
    data = [args[i + 1].split(br.os.pathsep) for i, a in enumerate(args) if a == "--add-data"]
    beside = [Path(source).name for source, target in data if target == "."]
    assert "engine.ps1" in beside and "install.ps1" not in beside and "run.ps1" not in beside
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert (out / "SHA256SUMS").read_bytes() == f"{digest}  {archive.name}\n".encode()
    notes = (out / "notes.md").read_text()
    assert f"powershell -ExecutionPolicy Bypass -File {DAT_TAG}\\install.ps1" in notes
    assert "use the portal, not this file" in notes and "Added. The app." in notes
    stage, _note = br.portal_stage()
    assert stage == "" or f"**{stage}:**" not in notes                  # only a portal release says the stage
    assert br.build(DAT_TAG, tmp_path / "again").read_bytes() == archive.read_bytes()       # reproducible


def test_an_app_without_install_ps1_is_refused(windows, tmp_path):
    with pytest.raises(SystemExit, match="apps/plain/ has no install.ps1"):
        br.build(DAT_TAG, tmp_path / "out")


def test_a_windows_app_is_built_on_windows_only(windows_app, tmp_path, monkeypatch):
    monkeypatch.setattr(br, "WINDOWS", False)
    with pytest.raises(SystemExit, match="plain's program is built on Windows"):
        br.build(DAT_TAG, tmp_path / "out")


def test_a_windows_app_needs_its_programs_name(windows_app, windows, tmp_path):
    write(windows_app / "plain" / "__init__.py", "import bc250_core\n")
    with pytest.raises(SystemExit, match="has no EXE_NAME"):
        br.build(DAT_TAG, tmp_path / "out")


def test_a_package_that_loads_parts_of_itself_by_name_is_collected_whole(tmp_path):
    """paramiko goes in whole when the app's requirements name it (Win SFTP Manager), as SFTP Tools' own exe was
    built; an app without it gets tzdata only."""
    stage = tmp_path / "stage"
    stage.mkdir()

    def whole() -> list[str]:
        args = br.pyinstaller_args(stage, tmp_path / "launcher.py", "plain", "Win-Plain", tmp_path / "i.webp",
                                   tmp_path / "work", tmp_path / "dist")
        return [args[i + 1] for i, a in enumerate(args) if a == "--collect-all"]
    assert whole() == ["tzdata"]
    (stage / "requirements.txt").write_text("# SPDX-License-Identifier: GPL-3.0-or-later\nPyQt6>=6.11,<7\n"
                                            "Paramiko>=5.0,<6\n", encoding="utf-8")
    assert whole() == ["tzdata", "paramiko"]
    assert br.required(stage / "requirements.txt") == {"pyqt6", "paramiko"}
