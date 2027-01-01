# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/build_release.py: the zips of the portal and the apps, their checksums and notes, with PyInstaller
replaced by a stand-in (it builds only for the system it runs on)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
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
    """An apps.toml without apps: a portal with no required app to bundle."""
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


def app_release(folder: Path, tag: str) -> Path:
    """*folder* with <tag>.zip and its SHA256SUMS, as an app's release on GitHub: <tag>/install.ps1 and the
    program."""
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / f"{tag}.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(f"{tag}/install.ps1", "$ErrorActionPreference = 'Stop'\n")
        zf.writestr(f"{tag}/program/{tag}.exe", "MZ")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (folder / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return folder


def test_a_portal_with_required_apps_needs_their_releases(windows, tmp_path):
    with pytest.raises(SystemExit, match="needs --bundle"):
        br.build(PORTAL_TAG, tmp_path / "out")
    with pytest.raises(SystemExit, match=f"has no {QUICKFIX_TAG}.zip"):
        br.build(PORTAL_TAG, tmp_path / "out", bundle=app_release(tmp_path / "bt", BT_TAG))   # every required app
    assert not windows                                  # refused before PyInstaller ran


def test_the_portal_bundles_its_required_apps(windows, tmp_path):
    """The releases of check and quickfix go in bundled/<tag>/, each with the .complete file the portal's own
    downloads get, and the notes say they are installed with the portal."""
    bundles = [app_release(tmp_path / "bt", BT_TAG), app_release(tmp_path / "qf", QUICKFIX_TAG)]
    out = tmp_path / "out"
    archive = br.build(PORTAL_TAG, out, bundle=bundles)
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        complete = zf.read(f"{PORTAL_TAG}/bundled/{BT_TAG}/.complete").decode()
    for tag in (BT_TAG, QUICKFIX_TAG):
        assert {f"{PORTAL_TAG}/bundled/{tag}/install.ps1", f"{PORTAL_TAG}/bundled/{tag}/program/{tag}.exe"} <= names
    assert f"{PORTAL_TAG}/program/Windows-Suite.exe" in names
    assert complete == hashlib.sha256((tmp_path / "bt" / f"{BT_TAG}.zip").read_bytes()).hexdigest() + "\n"
    notes = (out / "notes.md").read_text()
    assert f"`{BT_TAG}` and `{QUICKFIX_TAG}` are included and installed with the portal." in notes


def test_the_bundle_as_release_yml_downloads_it(windows, tmp_path):
    """One folder with a folder per tag, as release.yml's gh release download leaves it."""
    bundle = tmp_path / "bundle"
    app_release(bundle / BT_TAG, BT_TAG)
    app_release(bundle / QUICKFIX_TAG, QUICKFIX_TAG)
    with zipfile.ZipFile(br.build(PORTAL_TAG, tmp_path / "out", bundle=bundle)) as zf:
        assert f"{PORTAL_TAG}/bundled/{QUICKFIX_TAG}/install.ps1" in zf.namelist()


def test_a_tampered_or_unsafe_bundle_is_refused(windows, tmp_path):
    quickfix = app_release(tmp_path / "qf", QUICKFIX_TAG)
    bt = app_release(tmp_path / "bt", BT_TAG)
    data = bytearray((bt / f"{BT_TAG}.zip").read_bytes())
    data[-30] ^= 0xFF
    (bt / f"{BT_TAG}.zip").write_bytes(bytes(data))
    with pytest.raises(SystemExit, match="does not match the checksum"):
        br.build(PORTAL_TAG, tmp_path / "a", bundle=[bt, quickfix])
    evil = tmp_path / "evil"
    evil.mkdir()
    with zipfile.ZipFile(evil / f"{BT_TAG}.zip", "w") as zf:
        zf.writestr("../outside.txt", "x")
    digest = hashlib.sha256((evil / f"{BT_TAG}.zip").read_bytes()).hexdigest()
    (evil / "SHA256SUMS").write_text(f"{digest}  {BT_TAG}.zip\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="unexpected entry"):
        br.build(PORTAL_TAG, tmp_path / "b", bundle=[evil, quickfix])
    assert not windows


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
    small = out / f"{DAT_TAG}-small.zip"
    digest = hashlib.sha256(small.read_bytes()).hexdigest()
    assert (out / "small.sha256").read_bytes() == f"{digest}  {small.name}\n".encode()
    with zipfile.ZipFile(small) as zf:
        left = json.loads(zf.read(f"{DAT_TAG}/shared.json"))["files"]
        kept = set(zf.namelist())
    library = "program/_internal/avcodec-61.dll"
    assert left == {"_internal/avcodec-61.dll": [hashlib.sha256(b"").hexdigest(), 0]}
    assert kept == names - {f"{DAT_TAG}/{library}"} | {f"{DAT_TAG}/shared.json"}       # together the whole release
    assert f"{DAT_TAG}/shared.json" not in names
    notes = (out / "notes.md").read_text()
    assert f"powershell -ExecutionPolicy Bypass -File {DAT_TAG}\\install.ps1" in notes
    assert "use the portal, not this file" in notes and "Added. The app." in notes
    stage, _note = br.portal_stage()
    assert stage == "" or f"**{stage}:**" not in notes                  # only a portal release says the stage
    assert br.build(DAT_TAG, tmp_path / "again").read_bytes() == archive.read_bytes()       # reproducible


def test_a_small_zip_holds_only_the_apps_own_files(tmp_path, monkeypatch):
    """What is the app's stays in: its program, package, images, core, native module and base_library.zip. A package's
    RECORD stays in too, because it can differ in every build. The rest is named in shared.json. Too much of its own stops the build: then every update would download it."""
    release = tmp_path / "release"
    own = ("App.exe", "_internal/base_library.zip", "_internal/images/a.webp", "_internal/plain/sounds/a.ogg",
           "_internal/bc250_core/fonts/a.ttf", "_internal/link_core/link_core.pyd", "_internal/engine.ps1",
           "_internal/invoke-3.0.4.dist-info/RECORD")
    shared = ("_internal/python312.dll", "_internal/PyQt6/Qt6/bin/Qt6Core.dll", "_internal/av.libs/x.dll",
              "_internal/invoke-3.0.4.dist-info/METADATA", "_internal/docs/RECORD")
    for name in own + shared:
        write(release / "program" / name, name)
    names = {"plain", "images", "bc250_core", "engine.ps1", "link_core"}
    archive = br.write_small_zip(release, "win-plain-v1.0.0", tmp_path, 0, names)
    with zipfile.ZipFile(archive) as zf:
        assert {n.removeprefix("win-plain-v1.0.0/program/") for n in zf.namelist() if "/program/" in n} == set(own)
        assert set(json.loads(zf.read("win-plain-v1.0.0/shared.json"))["files"]) == set(shared)
    assert not (release / "shared.json").exists()
    monkeypatch.setattr(br, "SMALL_LIMIT", 100)
    with pytest.raises(SystemExit, match="an update would be slow"):
        br.write_small_zip(release, "win-plain-v1.0.0", tmp_path, 0, names)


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


def test_an_apps_pinned_binaries_are_checked_and_taken_from_their_zip(tmp_path):
    """binaries.toml (Win PS Remote Play's SDL3.dll): the download is checked against its pin and kept, the file and
    its license come out of the zip, and an entry names all five fields."""
    app = tmp_path / "app"
    app.mkdir()
    payload = tmp_path / "SDL3-win32-x64.zip"
    with zipfile.ZipFile(payload, "w") as zf:
        zf.writestr("SDL3.dll", b"MZ the library")
        zf.writestr("LICENSE.txt", "zlib license")
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    (app / "binaries.toml").write_text(
        '[[binary]]\nname = "SDL 3 (Zlib)"\nurl = "https://example.com/x/SDL3-win32-x64.zip"\n'
        f'sha256 = "{digest}"\nfile = "SDL3.dll"\nlicense = "LICENSE.txt"\n', encoding="utf-8")
    downloads = []

    def download(url, dest):
        downloads.append(url)
        dest.write_bytes(payload.read_bytes())
    [(name, file, license_file)] = br.fetch_binaries(app, tmp_path / "out", download)
    assert name == "SDL 3 (Zlib)" and file.read_bytes() == b"MZ the library"
    assert license_file.name == "SDL3-LICENSE.txt" and license_file.read_text() == "zlib license"
    br.fetch_binaries(app, tmp_path / "out", download)
    assert downloads == ["https://example.com/x/SDL3-win32-x64.zip"]          # the kept download used again
    (app / "binaries.toml").write_text((app / "binaries.toml").read_text().replace(digest, "0" * 64))
    with pytest.raises(SystemExit, match="does not match its pin"):
        br.fetch_binaries(app, tmp_path / "other", download)
    (app / "binaries.toml").write_text('[[binary]]\nname = "x"\n')
    with pytest.raises(SystemExit, match="without file, license, sha256, url"):
        br.binaries_of(app)
    assert br.binaries_of(tmp_path) == []                                    # an app without any


def test_a_pinned_binary_that_is_no_zip_is_taken_as_it_is(tmp_path):
    """Win Quickfix's ViGEmBus setup: the download is the file, and its license is in the app's folder."""
    app = tmp_path / "app"
    app.mkdir()
    (app / "Setup-LICENSE.txt").write_text("BSD license", encoding="utf-8")
    (app / "binaries.toml").write_text(
        '[[binary]]\nname = "Setup"\nurl = "https://example.com/x/setup.exe"\n'
        f'sha256 = "{hashlib.sha256(b"MZ setup").hexdigest()}"\nfile = "setup.exe"\nlicense = "Setup-LICENSE.txt"\n',
        encoding="utf-8")
    [(name, file, license_file)] = br.fetch_binaries(app, tmp_path / "out", lambda _url, dest: dest.write_bytes(b"MZ setup"))
    assert (name, file.name, file.read_bytes()) == ("Setup", "setup.exe", b"MZ setup")
    assert license_file.read_text(encoding="utf-8") == "BSD license"


def test_binaries_from_a_checkout_go_where_the_app_looks(windows_app, tmp_path, monkeypatch, capsys):
    """--binaries <app> fetches to %LOCALAPPDATA%\\bc250-windows-suite\\build\\<app id>; an app without a
    binaries.toml gets nothing."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert br.binaries_folder("win-plain") == tmp_path / "bc250-windows-suite" / "build" / "win-plain"
    seen = []
    monkeypatch.setattr(br, "fetch_binaries", lambda src, dest: seen.append((src, dest)) or [("SDL", dest / "S.dll",
                                                                                              dest / "L.txt")])
    assert br.main(["--binaries", "plain"]) == 0
    assert seen == [(windows_app, tmp_path / "bc250-windows-suite" / "build" / "win-plain")]
    assert capsys.readouterr().out.strip() == f"SDL: {seen[0][1] / 'S.dll'}"


def test_the_native_core_goes_in_as_a_hidden_import_at_the_apps_version(tmp_path, monkeypatch):
    """An app with native/Cargo.toml (Win PS Remote Play): the module's name comes from its [lib] section, it is a
    hidden import, the pinned binaries go beside the modules, and the installed module must match the app."""
    write(tmp_path / "app" / "native" / "Cargo.toml", '[package]\nname = "x-core"\n\n[lib]\nname = "x_core"\n')
    assert br.native_module(tmp_path / "app") == "x_core"
    assert br.native_module(tmp_path) == ""
    args = br.pyinstaller_args(tmp_path, tmp_path / "l.py", "plain", "Win-Plain", tmp_path / "i.webp",
                               tmp_path / "w", tmp_path / "d", sep=";", native="x_core",
                               binaries=[tmp_path / "SDL3.dll"])
    assert args[args.index("--hidden-import") + 1] == "x_core"
    assert args[args.index("--add-binary") + 1] == f"{tmp_path / 'SDL3.dll'};."
    plain = br.pyinstaller_args(tmp_path, tmp_path / "l.py", "plain", "Win-Plain", tmp_path / "i.webp",
                                tmp_path / "w", tmp_path / "d", sep=";")
    assert "--hidden-import" not in plain and "--add-binary" not in plain      # an app without either: as before
    fake = type(sys)("fake_native_core")
    fake.__version__, fake.DECODER = "0.1.0", True
    monkeypatch.setitem(sys.modules, "fake_native_core", fake)
    assert br.check_native("fake_native_core", "0.1.0") is fake
    with pytest.raises(SystemExit, match="is 0.1.0, the app 0.2.0"):
        br.check_native("fake_native_core", "0.2.0")
    fake.DECODER = False
    with pytest.raises(SystemExit, match="without its decoders"):
        br.check_native("fake_native_core", "0.1.0")
    with pytest.raises(SystemExit, match="not installed in this Python"):
        br.check_native("no_such_native_core", "0.1.0")


def test_a_program_of_the_apps_own_is_built_with_cmake(tmp_path, monkeypatch):
    """Win Game Benchmark's bc250bench.exe: configured and built out of the checkout. A build that fails stops the release."""
    write(tmp_path / "app" / "native" / "x" / "CMakeLists.txt", "project(x)\n")
    monkeypatch.setattr(br.shutil, "which", lambda _name: "cmake")
    ran = []

    def run(command):
        ran.append(command[1])
        if command[1] == "--build":
            write(tmp_path / "out" / "x" / "Release" / "x.exe", "MZ")
    assert br.build_programs(tmp_path / "app", tmp_path / "out", run) == [tmp_path / "out" / "x" / "Release" / "x.exe"]
    assert ran == ["-S", "--build"] and br.build_programs(tmp_path, tmp_path / "out", run) == []

    def fails(command):
        raise br.subprocess.CalledProcessError(1, command)
    with pytest.raises(SystemExit, match="x.exe was not built"):
        br.build_programs(tmp_path / "app", tmp_path / "out2", fails)
    with pytest.raises(SystemExit, match="made no x.exe"):
        br.build_programs(tmp_path / "app", tmp_path / "out2", lambda _command: None)
    monkeypatch.setattr(br.shutil, "which", lambda _name: None)
    with pytest.raises(SystemExit, match="not installed here"):
        br.build_programs(tmp_path / "app", tmp_path / "out", run)


def test_a_native_apps_zip_names_its_ffmpeg_and_its_binaries(windows_app, windows, tmp_path, monkeypatch):
    """The zip of an app with a native core and a binaries.toml: the notices name the FFmpeg linked into the core and
    each pinned binary, and PyInstaller gets the module and the file."""
    write(windows_app / "VERSION", "0.3.0\n")
    write(windows_app / "native" / "Cargo.toml", '[lib]\nname = "plain_core"\n')
    write(windows_app / "native" / "ffmpeg" / "COPYING.LGPLv2.1", "LGPL text\n")
    fake = type(sys)("plain_core")
    fake.__version__, fake.DECODER, fake.FFMPEG_VERSION = "0.3.0", True, "7.1.2"
    monkeypatch.setitem(sys.modules, "plain_core", fake)

    def fetch(src, dest):
        write(dest / "SDL3.dll", "MZ")
        write(dest / "SDL3-LICENSE.txt", "zlib license\n")
        return [("SDL 3 (Zlib)", dest / "SDL3.dll", dest / "SDL3-LICENSE.txt")]
    monkeypatch.setattr(br, "fetch_binaries", fetch)
    try:
        archive = br.build(DAT_TAG, tmp_path / "out")
    finally:
        br.shutil.rmtree(windows_app / "native")
    with zipfile.ZipFile(archive) as zf:
        notices = zf.read(f"{DAT_TAG}/THIRD-PARTY-NOTICES.txt").decode()
    assert "FFmpeg 7.1.2 (LGPL-2.1-or-later), linked into plain_core" in notices and "LGPL text" in notices
    assert "SDL 3 (Zlib)" in notices and "zlib license" in notices
    args = windows[0]
    assert args[args.index("--hidden-import") + 1] == "plain_core"
    assert Path(args[args.index("--add-binary") + 1].split(br.os.pathsep)[0]).name == "SDL3.dll"
