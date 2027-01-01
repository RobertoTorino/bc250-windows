#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the release assets of one tag:

    python tools/build_release.py win-<app>-v<x.y.z> <out-dir> [--bundle DIR ...]

The tag starts with the suite's TAG_PREFIX (tools/suites.py) and names an app or the portal of this repository.

A portal tag builds the portal's program for Windows, so it runs on Windows (PyInstaller builds for the system it
runs on), with the portal's requirements, pyinstaller and pillow installed. <out-dir> gets <tag>.zip, which unpacks
into <tag>/ with program/ (PyInstaller's one-folder build: Windows-Suite.exe beside _internal/, with Python, Qt,
apps.toml and the bc250_core it was tested with), install.ps1, LICENSE and THIRD-PARTY-NOTICES.txt. A portal tag
needs --bundle: the folders with the pinned releases of the required apps (<tag>.zip with its SHA256SUMS, in the
folder or in a <tag> folder in it; --bundle again for each folder). Each is checked against apps.toml, or its
SHA256SUMS when apps.toml pins no sha256, and unpacked into bundled/<tag>/, which install.ps1 installs.

An app is built the same way: <tag>.zip with program/ (its EXE_NAME.exe), install.ps1, LICENSE,
THIRD-PARTY-NOTICES.txt and MANUAL.md, its wiki chapter. An app without install.ps1 is refused. Every tag gets
SHA256SUMS, notes.md and title.txt (the release's title). The tag's version must equal the app's VERSION.

An app also gets <tag>-small.zip, with its checksum in small.sha256: the same release without the files that come from
Python, Qt and the other packages. Its shared.json names each of those with its SHA-256 and size. The portal takes
them from the programs that are installed already (bc250_portal/sources.py), so an update downloads what changed. A
small zip over SMALL_LIMIT stops the build: something of the packages is in it then.

An app with a native core (native/Cargo.toml, Win PS Remote Play's Rust module) is built with it. The module is
built and installed in this Python first (tools/build_native.sh), goes in as a hidden import at the app's version,
and FFmpeg's notice names the FFmpeg linked into it. An app's binaries.toml pins the third-party programs it carries
(Win PS Remote Play's SDL3.dll, Win Quickfix's ViGEmBus setup): each download is checked against its SHA-256, the file goes beside the program's
modules and its license into the notices. A program of the app's own in C++ (native/<name>/CMakeLists.txt, Win Game
Benchmark's bc250bench.exe) is built with CMake and Visual Studio's compiler, and goes there too. From a checkout,

    python tools/build_release.py --binaries <app>

fetches them to %LOCALAPPDATA%\\bc250-windows-suite\\build\\<app id>\\, where the app finds them.

The zip's entries are sorted, each with the commit time (or SOURCE_DATE_EPOCH), so a tag builds the same zip again."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
import tomllib
import urllib.request
import zipfile
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# GitHub's "Latest" release is the newest portal (publish_release.sh, and Nexus Release Tool's Publish for a draft).
INDEX_URL = "https://github.com/RobertoTorino/bc250-windows/releases/latest"
_TAG = re.compile(r"^(?P<app>[a-z0-9-]+)-v(?P<version>\d+\.\d+\.\d+)$")
WINDOWS = sys.platform == "win32"
NOTICES = "THIRD-PARTY-NOTICES.txt"
SHARED = "shared.json"                      # the files a small zip leaves out: bc250_portal/sources.py reads it
SMALL_SUMS = "small.sha256"
SMALL_LIMIT = 12_000_000                    # bytes; most apps' own files are 3 to 4 MB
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
    release names what it is among every suite's releases ("BC250 Windows Suite: Win Xenia Manager 0.11.0")."""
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


# --- The program of the portal or an app ---

def exe_name_of(package: Path) -> str:
    """The .exe's name, without .exe: the portal's EXE_NAME (Windows-Suite)."""
    match = re.search(r'^EXE_NAME\s*=\s*"([A-Za-z0-9-]+)"', (package / "__init__.py").read_text(encoding="utf-8"), re.M)
    if match is None:
        raise SystemExit(f"{package.name}/__init__.py has no EXE_NAME (letters, digits and dashes): the .exe's name")
    return match[1]


def launcher_source(package: str) -> str:
    """PyInstaller wants a script; the package's __main__ uses relative imports, so a script calls its main()."""
    return f"import sys\n\nfrom {package}.__main__ import main\n\nsys.exit(main())\n"


# The packages a program carries whole, when its requirements.txt names them: paramiko loads parts of itself by
# name, and SFTP Tools' tested exe was built so (its own build, "--collect-all paramiko").
WHOLE = ("paramiko",)


def required(requirements: Path) -> set[str]:
    """The names *requirements* asks for, as _key writes them; none without the file."""
    if not requirements.is_file():
        return set()
    lines = (line.split("#")[0].strip() for line in requirements.read_text(encoding="utf-8").splitlines())
    return {_key(re.split(r"[\s<>=!~;\[]", line, maxsplit=1)[0]) for line in lines if line and not line.startswith("-")}


def pyinstaller_args(stage: Path, launcher: Path, package: str, exe_name: str, icon: Path, work: Path, dist: Path,
                     sep: str = os.pathsep, native: str = "", binaries: list[Path] | None = None) -> list[str]:
    """PyInstaller collects modules only: the files the portal reads from beside its package are named here. Those
    are apps.toml, CHANGELOG (the changelog symbol) and images/ from portal/, a PowerShell engine the package starts
    (Board Test's board-test.ps1, every .ps1 but install.ps1 and run.ps1), the files inside the package (its
    sounds), the fonts core registers and the choice box's arrow of core's gaming.py. zoneinfo finds tzdata's files by name, so tzdata is collected whole,
    and so is each package of WHOLE the requirements name."""
    engines = [path.name for path in stage_app.engines(stage)]
    beside = [("--add-data", f"{stage / name}{sep}.")
              for name in ("apps.toml", "CHANGELOG", *engines) if (stage / name).is_file()]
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
        *(part for name in WHOLE if name in required(stage / "requirements.txt") for part in ("--collect-all", name)),
        "--add-data", f"{stage / 'images'}{sep}images",
        "--add-data", f"{stage / 'bc250_core' / 'fonts'}{sep}bc250_core/fonts",
        "--add-data", f"{stage / 'bc250_core' / 'arrow-down.svg'}{sep}bc250_core",
        *(part for pair in beside + data for part in pair),
        # The native core, imported only when a stream starts, and the pinned binaries beside the modules
        *(["--hidden-import", native] if native else []),
        *(part for path in binaries or [] for part in ("--add-binary", f"{path}{sep}.")),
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


BINARIES = "binaries.toml"


def binaries_of(src: Path) -> list[dict]:
    """The app's pinned binaries (binaries.toml), each with name, url, sha256, file and license; none without one."""
    path = src / BINARIES
    if not path.is_file():
        return []
    entries = tomllib.loads(path.read_text(encoding="utf-8")).get("binary", [])
    for entry in entries:
        missing = {"name", "url", "sha256", "file", "license"} - set(entry)
        if missing:
            raise SystemExit(f"{path}: an entry without {', '.join(sorted(missing))}")
    return entries


def binaries_folder(app_id: str) -> Path:
    """Where --binaries fetches an app's binaries to, for a checkout: the app looks there when it is not frozen."""
    local = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(local) / "bc250-windows-suite" / "build" / app_id


def _download(url: str, dest: Path) -> None:
    with urllib.request.urlopen(url, timeout=60) as response, open(dest, "wb") as out:
        shutil.copyfileobj(response, out)


def fetch_binaries(src: Path, dest: Path, download=_download) -> list[tuple[str, Path, Path]]:
    """The app's binaries in *dest*, each download checked against its pin (one there already is used again when it
    matches): (name, the file, its license) per entry."""
    found = []
    for entry in binaries_of(src):
        archive = dest / "downloads" / entry["url"].rsplit("/", 1)[1]
        want = entry["sha256"].lower()
        if not archive.is_file() or sha256_of(archive) != want:
            archive.parent.mkdir(parents=True, exist_ok=True)
            download(entry["url"], archive)
        got = sha256_of(archive)
        if got != want:
            archive.unlink()
            raise SystemExit(f"{entry['url']} does not match its pin in {BINARIES} (got {got[:16]}...)")
        file, license_file = dest / entry["file"], dest / f"{Path(entry['file']).stem}-{entry['license']}"
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as zf:
                file.write_bytes(zf.read(entry["file"]))
                license_file.write_bytes(zf.read(entry["license"]))
        else:                                   # the file itself: its license is in the app's folder
            file.write_bytes(archive.read_bytes())
            license_file.write_bytes((src / entry["license"]).read_bytes())
        found.append((entry["name"], file, license_file))
    return found


def _run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def build_programs(src: Path, dest: Path, run=_run) -> list[Path]:
    """The app's own C++ programs, each built in *dest* from native/<name>/CMakeLists.txt as <name>.exe."""
    found = []
    for lists in sorted(src.glob("native/*/CMakeLists.txt")):
        name = lists.parent.name
        cmake = shutil.which("cmake")
        if cmake is None:
            raise SystemExit(f"{name}.exe is built with CMake, which is not installed here (docs/development/index.md)")
        folder = dest / name
        try:
            run([cmake, "-S", str(lists.parent), "-B", str(folder), "-A", "x64"])
            run([cmake, "--build", str(folder), "--config", "Release"])
        except subprocess.CalledProcessError as error:
            raise SystemExit(f"{name}.exe was not built: cmake ended with {error.returncode}") from error
        program = folder / "Release" / f"{name}.exe"
        if not program.is_file():
            raise SystemExit(f"CMake made no {name}.exe")
        found.append(program)
    return found


def native_module(src: Path) -> str:
    """The module of the app's native core (native/Cargo.toml's [lib] name), "" for an app without one."""
    cargo = src / "native" / "Cargo.toml"
    if not cargo.is_file():
        return ""
    return str(tomllib.loads(cargo.read_text(encoding="utf-8")).get("lib", {}).get("name", ""))


def check_native(module: str, version: str):
    """The installed native module, at the app's *version* and with its decoders (FFmpeg linked in)."""
    try:
        native = importlib.import_module(module)
    except ImportError:
        raise SystemExit(f"the app's native core {module} is not installed in this Python: build it first "
                         "(tools/build_native.sh)") from None
    if getattr(native, "__version__", "") != version:
        raise SystemExit(f"{module} is {getattr(native, '__version__', '?')}, the app {version}: build it again")
    if not getattr(native, "DECODER", False):
        raise SystemExit(f"{module} is built without its decoders: build it with the decoder feature")
    return native


def notices(stage: Path, exe_name: str, program: Path, what: str = "portal",
            extra: list[tuple[str, Path]] | None = None) -> str:
    """THIRD-PARTY-NOTICES.txt: Python, the fonts core registers, FFmpeg when *program* carries its libraries (Qt
    Multimedia's: the portal's sounds and music), *extra* (an app's pinned binaries, the FFmpeg in its native core),
    then each package requirements.txt pulls in, with its license files."""
    others = [(f"Python {sys.version.split()[0]}", python_license())]
    others += [(f"Font: {font.name.split('-')[0]}", font)
               for font in sorted((stage / "bc250_core" / "fonts").glob("*LICENSE*"))]
    if sorted(program.rglob(FFMPEG_LIBRARY)):
        others.append(("FFmpeg (LGPL-2.1-or-later)", FFMPEG_LICENSE))
    others += list(extra or [])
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


def write_zip(root: Path, top: str, dest: Path, epoch: int, without: frozenset[Path] = frozenset()) -> None:
    """root/ packed as top/, but the files of *without*: sorted entries, each with the commit time (not before 1980,
    zip's first year)."""
    when = time.gmtime(max(epoch, 315532800))[:6]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
            if path.is_file() and path not in without:
                info = zipfile.ZipInfo(f"{top}/{path.relative_to(root).as_posix()}", date_time=when)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                zf.writestr(info, path.read_bytes())


def shared_of(program: Path, own: set[str]) -> list[Path]:
    """The files of a built *program* that are not the app's: everything in _internal/ but what is named in *own* (its
    package, images, core, its native module), base_library.zip, which PyInstaller writes anew for each program, and a
    package's RECORD. That one can differ in every build: it has the checksum of the start programs pip makes for a
    package, as invoke's inv.exe, and those are never the same twice. Win SFTP Manager took the whole release at every
    update for it (ticket 171)."""
    internal = program / "_internal"
    return [path for path in sorted(internal.rglob("*")) if path.is_file()
            and not (path.name == "RECORD" and path.parent.name.endswith(".dist-info"))
            and path.relative_to(internal).parts[0].split(".")[0] not in own
            and path.relative_to(internal).parts[0] not in own | {"base_library.zip"}]


def write_small_zip(release: Path, tag: str, out: Path, epoch: int, own: set[str]) -> Path:
    """out/<tag>-small.zip: *release* without the files of shared_of(), and shared.json with their checksums."""
    program = release / "program"
    shared = shared_of(program, own)
    listed = {path.relative_to(program).as_posix(): [sha256_of(path), path.stat().st_size] for path in shared}
    (release / SHARED).write_text(json.dumps({"files": listed}, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                  newline="\n")
    archive = out / f"{tag}-small.zip"
    write_zip(release, tag, archive, epoch, frozenset(shared))
    (release / SHARED).unlink()
    size = archive.stat().st_size
    if size > SMALL_LIMIT:
        raise SystemExit(f"{archive.name} is {size / 1e6:.0f} MB, over the {SMALL_LIMIT / 1e6:.0f} MB an app's own files "
                         "may take: an update would be slow. See what is in it, or raise SMALL_LIMIT.")
    return archive


def app_package(src: Path) -> Path:
    """An app's Python package: the one folder at its root with __main__.py."""
    packages = sorted(main.parent for main in src.glob("*/__main__.py"))
    if len(packages) != 1:
        raise SystemExit(f"{src.relative_to(SUITE).as_posix()} must have one Python package with __main__.py")
    return packages[0]


def unpack_zip(archive: Path, dest: Path) -> None:
    """Unpack a release zip into *dest*, refusing a name that points outside it (as the portal's safe_extract)."""
    dest = dest.resolve()
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            target = (dest / info.filename.replace("\\", "/")).resolve()
            if dest != target and dest not in target.parents:
                raise SystemExit(f"{archive.name}: unexpected entry {info.filename}")
        zf.extractall(dest)


def bundle_required_apps(work: Path, bundles: list[Path]) -> list[str]:
    """Check the release of every required app in *bundles* and unpack it into work/bundled/<tag>/, with the
    .complete file the portal's own downloads get (bc250_portal/sources.py). Returns their tags."""
    target = work / "bundled"
    target.mkdir()
    tags = []
    for entry in (e for e in manifest.load(MANIFEST) if e.required):
        folders = [f for bundle in bundles for f in (bundle / entry.tag, bundle)]
        archive = next((f / entry.asset for f in folders if (f / entry.asset).is_file()), None)
        if archive is None:
            raise SystemExit(f"--bundle {' '.join(map(str, bundles))} has no {entry.asset} (the tag apps.toml pins)")
        want = entry.sha256
        if not want:
            sums_file = archive.parent / "SHA256SUMS"
            sums = sums_file.read_text(encoding="utf-8") if sums_file.is_file() else ""
            want = next((p[0].lower() for p in (line.split() for line in sums.splitlines())
                         if len(p) == 2 and p[1].lstrip("*") == entry.asset), "")
        got = sha256_of(archive)
        if not want or got != want:
            raise SystemExit(f"{entry.asset} does not match the checksum pinned in apps.toml or its SHA256SUMS")
        unpack_zip(archive, target)
        if not (target / entry.tag / "install.ps1").is_file():
            raise SystemExit(f"{entry.asset} has no {entry.tag}/install.ps1")
        (target / entry.tag / ".complete").write_text(got + "\n", encoding="utf-8", newline="\n")
        tags.append(entry.tag)
    return tags


def build_portal_zip(tag: str, out: Path, epoch: int, bundles: list[Path] | None = None) -> Path:
    """out/<tag>.zip of the portal: see build_zip()."""
    return build_zip("portal", tag, out, epoch, bundles)


def build_zip(app: str, tag: str, out: Path, epoch: int, bundles: list[Path] | None = None) -> Path:
    """out/<tag>.zip of the portal or an app: <tag>/program/ (PyInstaller's one-folder build), install.ps1, LICENSE,
    THIRD-PARTY-NOTICES.txt and, for an app with a wiki chapter, MANUAL.md. The portal's has bundled/ too, with the
    releases of the required apps from *bundles*."""
    portal = app == "portal"
    what = "The portal's program" if portal else f"{app}'s program"
    if not WINDOWS:
        raise SystemExit(f"{what} is built on Windows: PyInstaller builds for the system it runs on.")
    if portal and not bundles and any(e.required for e in manifest.load(MANIFEST)):
        raise SystemExit("a portal release needs --bundle with the releases of its required apps")
    src = stage_app.source_dir(app, SUITE)
    if not (src / "install.ps1").is_file():
        raise SystemExit(f"{src.relative_to(SUITE).as_posix()}/ has no install.ps1")
    package = portal_package() if portal else app_package(src)
    exe_name = exe_name_of(package)
    native = native_module(src)
    others: list[tuple[str, Path]] = []                 # notices beyond the usual ones
    if native:
        linked = getattr(check_native(native, (src / "VERSION").read_text(encoding="utf-8").strip()),
                         "FFMPEG_VERSION", "")
        name = " ".join(part for part in ("FFmpeg", linked) if part)
        # The license beside the core's FFmpeg build (native/ffmpeg/), not the one about Qt Multimedia's libraries
        others.append((f"{name} (LGPL-2.1-or-later), linked into {native}",
                       src / "native" / "ffmpeg" / "COPYING.LGPLv2.1"))
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if portal and bundles:                          # before PyInstaller: a wrong bundle stops the build at once
            bundle_required_apps(work, bundles)
        fetched = fetch_binaries(src, work / "binaries")
        others += [(name, license_file) for name, _file, license_file in fetched]
        programs = build_programs(src, work / "programs")
        stage = stage_app.stage(app, work / "stage", SUITE)
        launcher = work / f"{exe_name}.py"
        launcher.write_text(launcher_source(package.name), encoding="utf-8")
        app_id = re.search(r'^APP_ID = "(.*)"$', (package / "__init__.py").read_text(encoding="utf-8"), re.M)
        icon = stage / "images" / f"{app_id[1] if app_id else SUITE.name}.webp"
        run_pyinstaller(pyinstaller_args(stage, launcher, package.name, exe_name, icon, work / "build",
                                         work / "dist", native=native,
                                         binaries=[*(file for _name, file, _license in fetched), *programs]))
        program = work / "dist" / exe_name
        if not (program / f"{exe_name}.exe").is_file():
            raise SystemExit(f"PyInstaller made no {exe_name}.exe")
        release = work / tag
        release.mkdir()
        shutil.move(str(program), release / "program")
        for extra in ("install.ps1", "LICENSE", "MANUAL.md"):
            if (stage / extra).is_file():
                shutil.copyfile(stage / extra, release / extra)
        (release / NOTICES).write_text(notices(stage, exe_name, release / "program", "portal" if portal else "app",
                                               others), encoding="utf-8", newline="\n")
        if portal and bundles:
            shutil.move(str(work / "bundled"), release / "bundled")
        out.mkdir(parents=True, exist_ok=True)
        archive = out / f"{tag}.zip"
        write_zip(release, tag, archive, epoch)
        if not portal:
            own = {path.name for path in stage.iterdir()} | {path.stem for path in stage.iterdir()}
            own |= {path.name for path in programs}
            write_small_zip(release, tag, out, epoch, own | ({native} if native else set()))
    return archive


def build_portal(tag: str, version: str, src: Path, out: Path, bundles: list[Path] | None = None) -> Path:
    """The portal's release: <tag>.zip, its SHA256SUMS, notes.md and title.txt."""
    archive = build_portal_zip(tag, out, source_epoch(), bundles)
    bundled = [e.tag for e in manifest.load(MANIFEST) if e.required] if bundles else []
    digest = sha256_of(archive)
    # LF, as sha256sum -c reads it: Windows' text mode writes CRLF
    (out / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8", newline="\n")
    core = (ROOT / "core" / "VERSION").read_text(encoding="utf-8").strip()
    notes = [f"## {tag}", ""]
    stage, stage_note = portal_stage()
    if stage:
        notes += [f"> **{stage}:** {stage_note}", ""]
    pins = "\n".join(f"- `{e.tag}`" for e in manifest.load(MANIFEST))
    if pins:
        notes += ["This portal release installs and pins these app releases:", "", pins, ""]
    if bundled:
        names = " and ".join(f"`{t}`" for t in bundled)
        notes += [f"{names} {'is' if len(bundled) == 1 else 'are'} included and installed with the portal.", ""]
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
    # LF, as sha256sum -c reads it: Windows' text mode writes CRLF
    (out / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8", newline="\n")
    small = out / f"{tag}-small.zip"
    (out / SMALL_SUMS).write_text(f"{sha256_of(small)}  {small.name}\n", encoding="utf-8", newline="\n")
    core = (ROOT / "core" / "VERSION").read_text(encoding="utf-8").strip()
    notes = [f"## {tag}", "",
             f"> **To install the suite, use the portal, not this file:** the newest portal, the "
             f"[latest release]({INDEX_URL}), installs, updates and removes {app} for you and checks every download. "
             "Install this zip by hand only without the portal. The small zip is for the portal alone.", "",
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


def build(tag: str, out: Path, bundle: Path | list[Path] | None = None) -> Path:
    prefix = suites.tag_prefix(SUITE)
    match = _TAG.match(tag.removeprefix(prefix)) if tag.startswith(prefix) else None
    if not match:
        raise SystemExit(f"{tag} is not {prefix}<app>-v<x.y.z>")
    app, version = match["app"], match["version"]
    src = stage_app.source_dir(app, SUITE)
    if (src / ".checkout-only").is_file():
        raise SystemExit(f"{tag}: {src.relative_to(SUITE).as_posix()} runs from the checkout and has no releases")
    current = (src / "VERSION").read_text(encoding="utf-8").strip()
    if current != version:
        raise SystemExit(f"{tag}: {src.relative_to(SUITE).as_posix()}/VERSION is {current}; bump it before tagging")
    if app == "portal":
        return build_portal(tag, version, src, out, [bundle] if isinstance(bundle, Path) else list(bundle or []))
    return build_app(tag, version, app, src, out)


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--binaries":
        src = stage_app.source_dir(argv[1], SUITE)
        app_id = re.search(r'^APP_ID = "(.*)"$', (app_package(src) / "__init__.py").read_text(encoding="utf-8"), re.M)
        if app_id is None:
            raise SystemExit(f"{src.relative_to(SUITE).as_posix()} has no APP_ID: the name of its binaries' folder")
        for name, file, _license in fetch_binaries(src, binaries_folder(app_id[1])):
            print(f"{name}: {file}")
        return 0
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tag")
    parser.add_argument("out", type=Path)
    parser.add_argument("--bundle", type=Path, action="append",
                        help="a folder with pinned releases of the required apps (portal tags); again for each folder")
    args = parser.parse_args(argv)
    archive = build(args.tag, args.out, args.bundle)
    print(f"{archive} {sha256_of(archive)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
