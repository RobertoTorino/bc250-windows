#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the release assets of one tag:

    python tools/build_release.py win-<app>-v<x.y.z> <out-dir>

The tag starts with the suite's TAG_PREFIX (tools/suites.py) and names an app or the portal of this repository.

A portal tag builds the portal's program for Windows, so it runs on Windows (PyInstaller builds for the system it
runs on), with the portal's requirements, pyinstaller and pillow installed. <out-dir> gets <tag>.zip, which unpacks
into <tag>/ with program/ (PyInstaller's one-folder build: Windows-Suite.exe beside _internal/, with Python, Qt,
apps.toml and the bc250_core it was tested with), install.ps1, LICENSE and THIRD-PARTY-NOTICES.txt. This is Windows
Portable's build_release.py, for this suite. The portal bundles no required apps yet: apps.toml with one is refused.

An app with install.ps1 is built the same way: <tag>.zip with program/ (its EXE_NAME.exe), install.ps1, LICENSE,
THIRD-PARTY-NOTICES.txt and MANUAL.md, its wiki chapter. An app without one gets <tag>.tar.gz (unpacks into <tag>/),
as the Bazzite suite's apps. Every tag gets SHA256SUMS, notes.md and title.txt (the
release's title). The tag's version must equal the app's VERSION. An app in NATIVE_WHEELS needs the wheel of its
native core, built by release.yml: in the folder BC250_NATIVE_WHEEL_DIR names (release.yml's, outside the checkout),
else in the app's folder NATIVE_WHEELS gives; it goes into the tarball, so the portal's checksum covers it. An app
with development/tools/build_info.py gets that script run on its staged files, with the commit time as its build
date (a script that records the checksum of the app's engine makes it a release build that refuses a changed
engine).

The zip's entries are sorted, each with the commit time. The tar inside is reproducible and the same on Linux and
Windows: sorted entries, root:root, the commit time (or SOURCE_DATE_EPOCH) as mtime, and modes set here (755 for
folders and scripts, 644 for the rest), not taken from the file system, which on Windows has no exec bit. The
.tar.gz is only byte for byte the same with the same zlib: its compressed bytes differ between zlib builds (Fedora's
zlib-ng, Ubuntu's zlib)."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import time
import zipfile
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# GitHub's "Latest" release is the newest portal (publish_release.sh, and Nexus Release Tool's Publish for a draft).
INDEX_URL = "https://github.com/RobertoTorino/bc250-windows/releases/latest"
_TAG = re.compile(r"^(?P<app>[a-z0-9-]+)-v(?P<version>\d+\.\d+\.\d+)$")
# By app: its folder for the wheel of its native core, which release.yml builds before this runs: users install it
# with pip and need no compiler. Its version is the app's. NATIVE_WHEEL_DIR, when set, is the folder the wheel is
# taken from instead; it is copied into this folder of the staged app. No app has a native core yet.
NATIVE_WHEELS: dict[str, Path] = {}
NATIVE_WHEEL_DIR = "BC250_NATIVE_WHEEL_DIR"
WINDOWS = sys.platform == "win32"
NOTICES = "THIRD-PARTY-NOTICES.txt"
FFMPEG_LICENSE = ROOT / "tools" / "licenses" / "ffmpeg.txt"
FFMPEG_LIBRARY = "avcodec-*.dll"            # one of the five FFmpeg libraries Qt Multimedia ships


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


suites = _load("nexus_suites", ROOT / "tools" / "suites.py")
stage_app = _load("bc250_stage_app", ROOT / "tools" / "stage_app.py")
SUITE = stage_app.SUITE                     # the repository; the tests set another
MANIFEST = SUITE / "portal" / "apps.toml"


def portal_package(suite: Path | None = None) -> Path:
    suite = suite or SUITE                  # SUITE as it is now, not as it was when this was defined
    packages = [path for path in (suite / "portal").iterdir()
                if path.is_dir() and (path / "__init__.py").is_file()]
    if len(packages) != 1:
        raise SystemExit(f"{suite}/portal must have one Python package")
    return packages[0]


def load_manifest(suite: Path):
    return _load("suite_manifest", portal_package(suite) / "manifest.py")


manifest = load_manifest(SUITE)


def portal_stage() -> tuple[str, str]:
    """The portal's STAGE and STAGE_NOTE, read without importing the portal."""
    text = (portal_package() / "__init__.py").read_text(encoding="utf-8")
    found = [re.search(rf'^{name} = "(.*)"$', text, re.M) for name in ("STAGE", "STAGE_NOTE")]
    return found[0][1] if found[0] else "", found[1][1] if found[1] else ""


def release_title(app: str, version: str) -> str:
    """The GitHub release's title: the suite's name (the portal's APP_NAME), then the app's name in apps.toml, so a
    release names what it is among every suite's releases ("BC250 Windows Suite: BC-250 Xenia Manager 0.11.0")."""
    text = (portal_package() / "__init__.py").read_text(encoding="utf-8")
    found = re.search(r'^APP_NAME = "(.*)"$', text, re.M)
    suite_name = found[1] if found else SUITE.name
    name = "Portal" if app == "portal" else next((e.name for e in manifest.load(MANIFEST) if e.key == app), app)
    return f"{suite_name}: {name} {version}"


def source_epoch() -> int:
    if os.environ.get("SOURCE_DATE_EPOCH"):
        return int(os.environ["SOURCE_DATE_EPOCH"])
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%ct"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.strip()
        return int(out)
    except (OSError, subprocess.CalledProcessError, ValueError):
        return 0


def _executable(path: Path) -> bool:
    if path.suffix == ".sh":
        return True
    with path.open("rb") as fh:
        return fh.read(2) == b"#!"


def write_tarball(root: Path, top: str, dest: Path, mtime: int) -> None:
    """root/ packed as top/, deterministically."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        paths = [root, *sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix())]
        for path in paths:
            rel = path.relative_to(root).as_posix()
            info = tarfile.TarInfo(top if rel == "." else f"{top}/{rel}")
            info.mtime, info.uid, info.gid, info.uname, info.gname = mtime, 0, 0, "root", "root"
            if path.is_symlink():
                raise SystemExit(f"{path}: symlinks are not shipped")
            if path.is_dir():
                info.type, info.mode = tarfile.DIRTYPE, 0o755
                tar.addfile(info)
            else:
                data = path.read_bytes()
                info.size, info.mode = len(data), 0o755 if _executable(path) else 0o644
                tar.addfile(info, io.BytesIO(data))
    with dest.open("wb") as out, gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=mtime) as gz:
        gz.write(raw.getvalue())


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def latest_changes(changelog: Path) -> str:
    """The newest entry of a CHANGELOG: up to the second "Changelog:" line or "## " heading."""
    if not changelog.is_file():
        return ""
    lines = changelog.read_text(encoding="utf-8").splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith(("Changelog:", "## "))]
    if not starts:
        return "\n".join(lines).strip()
    end = starts[1] if len(starts) > 1 else len(lines)
    return "\n".join(lines[starts[0]:end]).strip()


def native_wheel(app: str, src: Path, version: str) -> str | None:
    """The name of the app's native wheel, None for an app without one; refuses a missing or stale wheel."""
    if app not in NATIVE_WHEELS:
        return None
    folder = Path(os.environ.get(NATIVE_WHEEL_DIR) or src / NATIVE_WHEELS[app])
    wheels = sorted(folder.glob("*.whl"))
    if len(wheels) != 1:
        raise SystemExit(f"{app} ships the wheel of its native core: {folder} must hold exactly one .whl, built by "
                         "release.yml")
    if wheels[0].name.split("-")[1] != version:
        raise SystemExit(f"{wheels[0].name} is not version {version}; build the wheel again")
    return wheels[0].name


# --- The portal's program for Windows (from Windows Portable's build_release.py and Nexus's build_windows_exe.py) ---

def exe_name_of(package: Path) -> str:
    """The .exe's name, without .exe: the portal's EXE_NAME (Windows-Suite)."""
    match = re.search(r'^EXE_NAME\s*=\s*"([A-Za-z0-9-]+)"', (package / "__init__.py").read_text(encoding="utf-8"), re.M)
    if match is None:
        raise SystemExit(f"{package.name}/__init__.py has no EXE_NAME (letters, digits and dashes): the .exe's name")
    return match[1]


def launcher_source(package: str) -> str:
    """PyInstaller wants a script; the package's __main__ uses relative imports, so a script calls its main()."""
    return f"import sys\n\nfrom {package}.__main__ import main\n\nsys.exit(main())\n"


def pyinstaller_args(stage: Path, launcher: Path, package: str, exe_name: str, icon: Path, work: Path, dist: Path,
                     sep: str = os.pathsep) -> list[str]:
    """PyInstaller collects modules only: the files the portal reads from beside its package are named here. Those
    are apps.toml, CHANGELOG (the changelog symbol) and images/ from portal/, the files inside the package (its
    sounds) and the fonts core registers. zoneinfo finds tzdata's files by name, so tzdata is collected whole."""
    beside = [("--add-data", f"{stage / name}{sep}.")
              for name in ("apps.toml", "CHANGELOG") if (stage / name).is_file()]
    data = [("--add-data", f"{path}{sep}{path.parent.relative_to(stage).as_posix()}")
            for path in sorted((stage / package).rglob("*"))
            if path.is_file() and path.suffix not in (".py", ".pyc") and "__pycache__" not in path.parts]
    return [
        str(launcher),
        "--onedir", "--windowed", "--noconfirm", "--clean", "--noupx",
        "--name", exe_name,
        "--distpath", str(dist), "--workpath", str(work), "--specpath", str(work),
        "--paths", str(stage),
        "--icon", str(icon),
        "--collect-submodules", package,
        "--collect-submodules", "bc250_core",
        "--collect-all", "tzdata",
        "--add-data", f"{stage / 'images'}{sep}images",
        "--add-data", f"{stage / 'bc250_core' / 'fonts'}{sep}bc250_core/fonts",
        *(part for pair in beside + data for part in pair),
    ]


def run_pyinstaller(args: list[str]) -> None:
    import PyInstaller.__main__ as pyinstaller          # only the build needs it
    pyinstaller.run(args)


def _key(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def bundled_distributions(requirements: Path) -> list[metadata.Distribution]:
    """The packages the program carries: the requirements and what they require in turn, as installed where the build
    runs. A requirement that is not installed there (another platform's, an extra's) is not bundled either."""
    from packaging.requirements import Requirement     # PyInstaller depends on it
    lines = (line.split("#")[0].strip() for line in requirements.read_text(encoding="utf-8").splitlines())
    todo = [Requirement(line) for line in lines if line]
    found: dict[str, metadata.Distribution] = {}
    while todo:
        req = todo.pop()
        if req.marker is not None and not req.marker.evaluate({"extra": ""}):
            continue
        if _key(req.name) in found:
            continue
        try:
            dist = metadata.distribution(req.name)
        except metadata.PackageNotFoundError:
            continue
        found[_key(req.name)] = dist
        todo += [Requirement(r) for r in dist.requires or []]
    return sorted(found.values(), key=lambda d: _key(d.metadata["Name"]))


def license_label(dist: metadata.Distribution) -> str:
    meta = dist.metadata
    label = meta.get("License-Expression") or meta.get("License") or ""
    if not label or "\n" in label or len(label) > 80:      # some packages put the whole text in License
        classifiers = [c.rsplit("::", 1)[-1].strip() for c in meta.get_all("Classifier") or []
                       if c.startswith("License ::")]
        label = ", ".join(classifiers) or "see below"
    return label


def license_texts(dist: metadata.Distribution) -> list[tuple[str, str]]:
    """(file name, text) of each license file in the package's metadata."""
    texts = []
    for file in dist.files or []:
        if ".dist-info" in str(file) and re.search(r"^(LICEN[CS]E|COPYING|NOTICE|AUTHORS)", file.name, re.I):
            text = Path(file.locate()).read_text(encoding="utf-8", errors="replace")
            if text:
                texts.append((file.name, text.strip()))
    return texts


def python_license() -> Path:
    for folder in (Path(sys.base_prefix), Path(sysconfig.get_path("stdlib"))):
        if (folder / "LICENSE.txt").is_file():
            return folder / "LICENSE.txt"
    raise SystemExit("Python's LICENSE.txt was not found: the program carries Python, so its notice must go with it")


def notices(stage: Path, exe_name: str, program: Path, what: str = "portal") -> str:
    """THIRD-PARTY-NOTICES.txt: Python, the fonts core registers, FFmpeg when *program* carries its libraries (Qt
    Multimedia's: the portal's sounds and music), then each package requirements.txt pulls in, with its license
    files."""
    others = [(f"Python {sys.version.split()[0]}", python_license())]
    others += [(f"Font: {font.name.split('-')[0]}", font)
               for font in sorted((stage / "bc250_core" / "fonts").glob("*LICENSE*"))]
    if sorted(program.rglob(FFMPEG_LIBRARY)):
        others.append(("FFmpeg (LGPL-2.1-or-later)", FFMPEG_LICENSE))
    rule = "=" * 78
    parts = [f"{exe_name} carries the third-party software below. Each part keeps its own license; their texts "
             f"follow.\nThe {what}'s own license is in LICENSE.\n"]
    parts += [f"{rule}\n{name}\n{rule}\n\n{path.read_text(encoding='utf-8', errors='replace').strip()}\n"
              for name, path in others]
    for dist in bundled_distributions(stage / "requirements.txt"):
        head = f"{dist.metadata['Name']} {dist.version} ({license_label(dist)})"
        texts = license_texts(dist) or [("", "No license file in the package; see its project page.")]
        parts.append(f"{rule}\n{head}\n{rule}\n\n" + "\n\n".join(
            (f"--- {name} ---\n\n" if name and len(texts) > 1 else "") + text for name, text in texts) + "\n")
    return "\n".join(parts)


def write_zip(root: Path, top: str, dest: Path, epoch: int) -> None:
    """root/ packed as top/: sorted entries, each with the commit time (not before 1980, zip's first year)."""
    when = time.gmtime(max(epoch, 315532800))[:6]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
            if path.is_file():
                info = zipfile.ZipInfo(f"{top}/{path.relative_to(root).as_posix()}", date_time=when)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                zf.writestr(info, path.read_bytes())


def app_package(src: Path) -> Path:
    """An app's Python package: the one folder at its root with __main__.py."""
    packages = sorted(main.parent for main in src.glob("*/__main__.py"))
    if len(packages) != 1:
        raise SystemExit(f"{src.relative_to(SUITE)} must have one Python package with __main__.py")
    return packages[0]


def build_portal_zip(tag: str, out: Path, epoch: int) -> Path:
    """out/<tag>.zip of the portal: see build_zip()."""
    return build_zip("portal", tag, out, epoch)


def build_zip(app: str, tag: str, out: Path, epoch: int) -> Path:
    """out/<tag>.zip of the portal or an app: <tag>/program/ (PyInstaller's one-folder build), install.ps1, LICENSE,
    THIRD-PARTY-NOTICES.txt and, for an app with a wiki chapter, MANUAL.md."""
    portal = app == "portal"
    what = "The portal's program" if portal else f"{app}'s program"
    if not WINDOWS:
        raise SystemExit(f"{what} is built on Windows: PyInstaller builds for the system it runs on.")
    if portal:
        required = [e.key for e in manifest.load(MANIFEST) if e.required]
        if required:
            raise SystemExit(f"apps.toml has required apps ({', '.join(required)}): the Windows portal bundles none "
                             "yet")
    src = stage_app.source_dir(app, SUITE)
    if not (src / "install.ps1").is_file():
        raise SystemExit(f"{src.relative_to(SUITE).as_posix()}/ has no install.ps1")
    package = portal_package() if portal else app_package(src)
    exe_name = exe_name_of(package)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        stage = stage_app.stage(app, work / "stage", SUITE)
        launcher = work / f"{exe_name}.py"
        launcher.write_text(launcher_source(package.name), encoding="utf-8")
        app_id = re.search(r'^APP_ID = "(.*)"$', (package / "__init__.py").read_text(encoding="utf-8"), re.M)
        icon = stage / "images" / f"{app_id[1] if app_id else SUITE.name}.webp"
        run_pyinstaller(pyinstaller_args(stage, launcher, package.name, exe_name, icon, work / "build",
                                         work / "dist"))
        program = work / "dist" / exe_name
        if not (program / f"{exe_name}.exe").is_file():
            raise SystemExit(f"PyInstaller made no {exe_name}.exe")
        release = work / tag
        release.mkdir()
        shutil.move(str(program), release / "program")
        for extra in ("install.ps1", "LICENSE", "MANUAL.md"):
            if (stage / extra).is_file():
                shutil.copyfile(stage / extra, release / extra)
        (release / NOTICES).write_text(notices(stage, exe_name, release / "program", "portal" if portal else "app"),
                                       encoding="utf-8", newline="\n")
        out.mkdir(parents=True, exist_ok=True)
        archive = out / f"{tag}.zip"
        write_zip(release, tag, archive, epoch)
    return archive


def build_portal(tag: str, version: str, src: Path, out: Path) -> Path:
    """The portal's release: <tag>.zip, its SHA256SUMS, notes.md and title.txt."""
    archive = build_portal_zip(tag, out, source_epoch())
    digest = sha256_of(archive)
    # LF, as sha256sum -c on Linux reads it: Windows' text mode writes CRLF
    (out / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8", newline="\n")
    core = (ROOT / "core" / "VERSION").read_text(encoding="utf-8").strip()
    notes = [f"## {tag}", ""]
    stage, stage_note = portal_stage()
    if stage:
        notes += [f"> **{stage}:** {stage_note}", ""]
    pins = "\n".join(f"- `{e.tag}`" for e in manifest.load(MANIFEST))
    if pins:
        notes += ["This portal release installs and pins these app releases:", "", pins, ""]
    notes += [f"Built for Windows (x64) with Python, Qt and the suite core `bc250_core` {core} inside. There is "
              "nothing else to install.", "",
              "### Install", "", "In PowerShell, in the folder you downloaded it to:", "", "```powershell",
              f"(Get-FileHash {archive.name}).Hash -eq (-split (Get-Content SHA256SUMS))[0]",
              f"Expand-Archive {archive.name} . -Force",
              f"powershell -ExecutionPolicy Bypass -File {tag}\\install.ps1", "```", "",
              f"SHA-256 of `{archive.name}`: `{digest}`", ""]
    changes = latest_changes(src / "CHANGELOG")
    if changes:
        notes += ["### Changes", "", changes, ""]
    (out / "notes.md").write_text("\n".join(notes), encoding="utf-8", newline="\n")
    (out / "title.txt").write_text(release_title("portal", version) + "\n", encoding="utf-8", newline="\n")
    return archive


def build_app(tag: str, version: str, app: str, src: Path, out: Path) -> Path:
    """An app's release for Windows: <tag>.zip, its SHA256SUMS, notes.md and title.txt."""
    archive = build_zip(app, tag, out, source_epoch())
    digest = sha256_of(archive)
    # LF, as sha256sum -c on Linux reads it: Windows' text mode writes CRLF
    (out / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8", newline="\n")
    core = (ROOT / "core" / "VERSION").read_text(encoding="utf-8").strip()
    notes = [f"## {tag}", "",
             f"> **To install the suite, use the portal, not this file:** the newest portal, the "
             f"[latest release]({INDEX_URL}), installs, updates and removes {app} for you and checks every download. "
             "This zip is what the portal downloads. Install it by hand only without the portal.", "",
             f"Built for Windows (x64) with Python, Qt and the suite core `bc250_core` {core} inside. There is "
             "nothing else to install.", "",
             "### Install", "", "In PowerShell, in the folder you downloaded it to:", "", "```powershell",
             f"(Get-FileHash {archive.name}).Hash -eq (-split (Get-Content SHA256SUMS))[0]",
             f"Expand-Archive {archive.name} . -Force",
             f"powershell -ExecutionPolicy Bypass -File {tag}\\install.ps1", "```", "",
             f"SHA-256 of `{archive.name}`: `{digest}`", ""]
    changes = latest_changes(src / "CHANGELOG")
    if changes:
        notes += ["### Changes", "", changes, ""]
    (out / "notes.md").write_text("\n".join(notes), encoding="utf-8", newline="\n")
    (out / "title.txt").write_text(release_title(app, version) + "\n", encoding="utf-8", newline="\n")
    return archive


def build(tag: str, out: Path) -> Path:
    prefix = suites.tag_prefix(SUITE)
    match = _TAG.match(tag.removeprefix(prefix)) if tag.startswith(prefix) else None
    if not match:
        raise SystemExit(f"{tag} is not {prefix}<app>-v<x.y.z>")
    app, version = match["app"], match["version"]
    src = stage_app.source_dir(app, SUITE)
    if (src / ".checkout-only").is_file():
        raise SystemExit(f"{tag}: {src.relative_to(SUITE)} runs from the checkout and has no releases")
    current = (src / "VERSION").read_text(encoding="utf-8").strip()
    if current != version:
        raise SystemExit(f"{tag}: {src.relative_to(SUITE)}/VERSION is {current}; bump it before tagging")
    if app == "portal":
        return build_portal(tag, version, src, out)
    if (src / "install.ps1").is_file():     # a Windows app: its program in a zip, as the portal's
        return build_app(tag, version, app, src, out)
    wheel = native_wheel(app, src, version)
    out.mkdir(parents=True, exist_ok=True)
    notes = [f"## {tag}", ""]
    notes += [f"> **To install the suite, use the portal, not this file:** the newest portal, the "
              f"[latest release]({INDEX_URL}), installs, updates and removes {app} for you and checks every download. "
              "This tarball is what the portal downloads; install it by hand only without the portal.", ""]
    with tempfile.TemporaryDirectory() as tmp:
        stage_dir = stage_app.stage(app, Path(tmp) / tag, SUITE)
        if wheel is not None and os.environ.get(NATIVE_WHEEL_DIR):
            wheel_dest = stage_dir / NATIVE_WHEELS[app]
            shutil.rmtree(wheel_dest, ignore_errors=True)
            wheel_dest.mkdir(parents=True)
            shutil.copy2(Path(os.environ[NATIVE_WHEEL_DIR]) / wheel, wheel_dest / wheel)
        epoch = source_epoch()
        build_info = stage_dir / "development" / "tools" / "build_info.py"
        if build_info.is_file():             # its build date is the commit time too: the same tag, the same bytes
            subprocess.run([sys.executable, str(build_info)], check=True, stdout=subprocess.DEVNULL,
                           env=dict(os.environ, SOURCE_DATE_EPOCH=str(epoch)))
        if wheel is not None:
            notes += [f"Includes its native core as `{wheel}`.", ""]
        if (stage_dir / "bc250_core").is_dir():
            core = (ROOT / "core" / "VERSION").read_text(encoding="utf-8").strip()
            notes += [f"Bundles the suite core `bc250_core` {core}.", ""]
        archive = out / f"{tag}.tar.gz"
        write_tarball(stage_dir, tag, archive, epoch)
    digest = sha256_of(archive)
    (out / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    changes = latest_changes(src / "CHANGELOG")
    notes += ["### Install", "", "```bash", "sha256sum --check SHA256SUMS", f"tar xzf {archive.name}",
              f"cd {tag} && ./install.sh", "```", "", f"SHA-256 of `{archive.name}`: `{digest}`", ""]
    if changes:
        notes += ["### Changes", "", changes, ""]
    (out / "notes.md").write_text("\n".join(notes), encoding="utf-8")
    (out / "title.txt").write_text(release_title(app, version) + "\n", encoding="utf-8")
    return archive


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tag")
    parser.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    archive = build(args.tag, args.out)
    print(f"{archive} {sha256_of(archive)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
