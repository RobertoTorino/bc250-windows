#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the install tree of one app (or the portal) from the checkout:

    python3 tools/stage_app.py <app|portal> <dest-dir>

<dest-dir> gets the app's own files without development leftovers (tests, venvs, caches) and, when the app imports
bc250_core, a copy of core/bc250_core beside its package: each app ships the core it was tested with, and
PyInstaller builds the program from that folder so this copy is the one it carries. An app also gets its chapter of
the manual (docs/apps/<app>.md) as MANUAL.md, so it can be read without a network.

An app whose package imports ._build_info (Win Board Test) gets <package>/_build_info.py with the SHA-256 of each
PowerShell engine beside the package (every .ps1 but install.ps1 and run.ps1), as staged here. The app checks its
engine against it before it runs the engine as administrator.

The app comes from apps/<app> (or portal/), core from core/bc250_core.
tools/build_release.py builds the release's program and zip from this tree."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SUITE = ROOT                                # the repository is the suite; the functions take another for the tests
SKIP_DIRS = {"tests", "python", "_python", "__pycache__", ".pytest_cache", ".idea", ".venv",
             "target"}                          # cargo's build output (consoles/native)
SKIP_FILES = {"requirements-dev.txt", ".gitignore", ".gitattributes", ".standalone"}
_USES_CORE = re.compile(r"^\s*(from|import)\s+bc250_core\b", re.M)
NOT_ENGINES = ("install.ps1", "run.ps1")       # the .ps1 files that are no engine of the app
BUILD_INFO = "_build_info.py"
_RECORDS = re.compile(r"^\s*from\s+\._build_info\s+import\b", re.M)


def _ignore(folder: str, names: list[str]) -> set[str]:
    return {n for n in names
            if n in SKIP_DIRS or n in SKIP_FILES or n.endswith(".pyc") or n.startswith(".venv")}


def uses_core(src: Path) -> bool:
    """Whether a Python file of *src* imports bc250_core. The skipped folders are not entered: cargo's target holds
    thousands of folders that come and go while it builds, and a walk through them failed on one that was gone
    again (ps5-bazzite, 17-11-2026: FileNotFoundError in tools/nrt.sh --list while CI's native job built
    beside it)."""
    for folder, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".venv")]
        for name in files:
            if name.endswith(".py") and _USES_CORE.search(
                    Path(folder, name).read_text(encoding="utf-8", errors="replace")):
                return True
    return False


def source_dir(name: str, suite: Path = SUITE) -> Path:
    src = suite / "portal" if name == "portal" else suite / "apps" / name
    if not src.is_dir():
        raise SystemExit(f"no such app: {name} (looked in {src})")
    return src


def manual_chapter(name: str, suite: Path = SUITE) -> Path | None:
    chapter = suite / "docs" / "apps" / f"{name}.md"
    return chapter if name != "portal" and chapter.is_file() else None


def engines(folder: Path) -> list[Path]:
    """The PowerShell engines at the root of an app's folder: every .ps1 but install.ps1 and run.ps1."""
    return sorted(path for path in folder.glob("*.ps1") if path.name not in NOT_ENGINES)


def build_info(dest: Path) -> Path | None:
    """<package>/_build_info.py with ENGINE_SHA256, each engine's file name and SHA-256, when the package of the
    staged app *dest* imports it; None for an app that does not."""
    packages = [main.parent for main in dest.glob("*/__main__.py")]
    if len(packages) != 1 or not any(_RECORDS.search(path.read_text(encoding="utf-8", errors="replace"))
                                     for path in packages[0].rglob("*.py")):
        return None
    digests = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in engines(dest)}
    target = packages[0] / BUILD_INFO
    target.write_text("# SPDX-License-Identifier: GPL-3.0-or-later\n"
                      '"""Written by tools/stage_app.py when the release was built. Do not edit."""\n\n'
                      f"ENGINE_SHA256 = {digests!r}\n", encoding="utf-8", newline="\n")
    return target


def core_dir(suite: Path = SUITE) -> Path:
    """core/bc250_core of the suite."""
    return suite / "core" / "bc250_core"


def stage(name: str, dest: Path, suite: Path = SUITE) -> Path:
    """Copy app *name* of *suite* into *dest* (created; must not exist yet), bundle bc250_core when the app uses
    it, add the app's chapter of the manual as MANUAL.md and record its engines' checksums (build_info())."""
    src = source_dir(name, suite)
    shutil.copytree(src, dest, ignore=_ignore)
    if uses_core(src):
        shutil.copytree(core_dir(suite), dest / "bc250_core", ignore=_ignore)
    chapter = manual_chapter(name, suite)
    if chapter is not None:
        shutil.copyfile(chapter, dest / "MANUAL.md")
    build_info(dest)
    return dest


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("app", help="the app's key, or portal")
    parser.add_argument("dest", type=Path, help="the folder to create")
    args = parser.parse_args(argv)
    if args.dest.exists():
        print(f"{args.dest} exists already", file=sys.stderr)
        return 1
    stage(args.app, args.dest)
    print(f"staged {args.app} in {args.dest}" + (" (with bc250_core)" if (args.dest / "bc250_core").is_dir() else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
