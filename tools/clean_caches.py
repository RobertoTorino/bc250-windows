#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Removes what the development tools leave behind on this computer (owner, 20-11-2026: "make it a service or
feature or script or whatever that does this automatically").

    python tools/clean_caches.py             # remove, and say what went
    python tools/clean_caches.py --dry-run   # only say what would go
    python tools/clean_caches.py --quiet     # say nothing when nothing went

tools/ci-local.sh runs it before every run, so nobody has to remember it. What goes:

- a venv of tools/ci-local.sh (in %LOCALAPPDATA%\\bc250-windows-ci-local) that no run used for a week
  (tools/ci_local.py marks the ones it uses): a job whose requirements changed gets a new venv, and the old one
  stayed for good (61 venvs, 18 GB);
- the folders pytest keeps of its last runs in %TEMP%\\pytest-of-<user>, once they are a day old (./test.sh keeps
  none of a test that passed; a run by hand keeps its last three);
- the session folders an AI assistant left in %TEMP%\\claude\\s, once nothing in one changed for six hours (owner,
  20-11-2026: "make sure your cache is cleaned up frequently");
- container images without a name (podman image prune), in the podman of this machine or else WSL's, where the
  text check builds its image: what a rebuilt image leaves.

It only reports the crash dumps Windows keeps of your programs (%LOCALAPPDATA%\\CrashDumps) when they pass 1 GB, with
the command that removes them: they are yours, so nothing removes them on its own. Nothing outside these places is
touched, never through a link or a junction."""

from __future__ import annotations

import argparse
import getpass
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

CI_CACHE = "bc250-windows-ci-local"             # tools/ci_local.py's folder in %LOCALAPPDATA%
USED = ".last-used"                     # in a venv: tools/ci_local.py touches it when a job takes the venv
DAY = 24 * 3600
VENV_AGE = 7 * DAY                      # a venv no run used this long goes
TEMP_AGE = DAY                          # pytest's folders older than this go
SCRATCH_AGE = 6 * 3600                  # an assistant's scratch folder without a change this long goes
SMALL = 1 << 20                         # what is smaller is counted, not listed
DUMPS_LIMIT = 1 << 30                   # crash dumps are reported from this size on


@dataclass(frozen=True)
class Found:
    """Something to remove: where, how big, and why."""
    path: Path
    size: int
    why: str


def local_app_data() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")


def tree(path: Path) -> tuple[int, float]:
    """The size of everything under *path* in bytes and the time its newest file was written (the folder's own
    time when it holds no file); links are not followed."""
    size, newest = 0, 0.0
    for folder, _dirs, files in os.walk(path):
        for name in files:
            try:
                info = os.lstat(os.path.join(folder, name))
            except OSError:
                continue                    # gone meanwhile, or not ours to read
            size += info.st_size
            newest = max(newest, info.st_mtime)
    return size, newest or path.lstat().st_mtime


def mine(path: Path) -> bool:
    """A real folder: never a link or a junction. The places looked in are this user's own (%TEMP% and
    %LOCALAPPDATA% are per user on Windows)."""
    try:
        return path.is_dir() and not path.is_symlink() and not path.is_junction()
    except OSError:
        return False


def stale_venvs(venvs: Path, now: float, write: bool = True) -> list[Found]:
    """The venvs under *venvs* whose mark is older than VENV_AGE. A venv without a mark is from before the marks:
    it gets one now (unless *write* is off) and stays, so the first run removes nothing a job still uses."""
    found = []
    for venv in sorted(venvs.iterdir()) if venvs.is_dir() else []:
        if not mine(venv):
            continue
        mark = venv / USED
        if not mark.exists():
            if write:
                mark.touch()
            continue
        if now - mark.stat().st_mtime > VENV_AGE:
            found.append(Found(venv, tree(venv)[0], "a ci-local venv no run used for a week"))
    return found


def old_pytest_runs(temp: Path, user: str, now: float) -> list[Found]:
    """pytest's folders of earlier runs (<temp>/pytest-of-<user>/pytest-<n>) whose newest file is a day old."""
    found = []
    base = temp / f"pytest-of-{user}"
    for run in sorted(base.glob("pytest-[0-9]*")) if mine(base) else []:
        if mine(run):
            size, newest = tree(run)
            if now - newest > TEMP_AGE:
                found.append(Found(run, size, "pytest's files of a run a day ago or longer"))
    return found


def old_scratch(temp: Path, now: float) -> list[Found]:
    """The session folders in an AI assistant's scratch folder (<temp>/claude/s/<session>) in which nothing changed
    for six hours: a session that still runs writes to its folder, so it stays."""
    found = []
    base = temp / "claude" / "s"
    for session in sorted(base.iterdir()) if mine(base) else []:
        if mine(session):
            size, newest = tree(session)
            if now - newest > SCRATCH_AGE:
                found.append(Found(session, size, "an assistant's scratch folder, six hours without a change"))
    return found


def dumps_folder() -> Path:
    """Where Windows keeps the crash dumps of your programs."""
    return local_app_data() / "CrashDumps"


def crash_dumps(folder: Path | None = None) -> int:
    """The size of the crash dumps in bytes, 0 when they cannot be read."""
    try:
        return sum(entry.stat().st_size for entry in os.scandir(folder or dumps_folder())
                   if entry.is_file(follow_symlinks=False))
    except OSError:
        return 0


def podman() -> list[str]:
    """How podman runs: the one on PATH, else the one in WSL, as tools/text_check.py finds it; [] without either."""
    if shutil.which("podman"):
        return ["podman"]
    if shutil.which("wsl"):
        try:
            found = subprocess.run(["wsl", "-e", "podman", "--version"], capture_output=True, timeout=60, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return []
        if found.returncode == 0:
            return ["wsl", "-e", "podman"]
    return []


def prune_images(dry_run: bool) -> int:
    """Removes the container images without a name; how many went (0 without podman, and on a dry run how many
    would go)."""
    command = podman()
    if not command:
        return 0
    command += ["images", "--filter", "dangling=true", "-q"] if dry_run else ["image", "prune", "-f"]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return 0
    return len(done.stdout.split()) if done.returncode == 0 else 0


def size_text(size: int) -> str:
    for unit, step in (("GB", 1 << 30), ("MB", 1 << 20)):
        if size >= step:
            return f"{size / step:.1f} {unit}"
    return f"{size // 1024} kB"


def find(now: float, write: bool = True) -> list[Found]:
    temp = Path(tempfile.gettempdir())
    return (stale_venvs(local_app_data() / CI_CACHE / "venvs", now, write)
            + old_pytest_runs(temp, getpass.getuser(), now) + old_scratch(temp, now))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="only say what would go")
    parser.add_argument("--quiet", action="store_true", help="say nothing when nothing went")
    args = parser.parse_args(argv)
    found = find(time.time(), write=not args.dry_run)
    verb = "would go" if args.dry_run else "removed"
    small = 0
    for item in found:
        if not args.dry_run:
            shutil.rmtree(item.path, ignore_errors=True)
        if item.size < SMALL:
            small += 1                      # dozens of empty scratch folders: one line for them all
        else:
            print(f"{verb}: {item.path} ({size_text(item.size)}): {item.why}")
    if small:
        print(f"{verb}: {small} folder{'s' if small != 1 else ''} under 1 MB")
    if found:
        print(f"{verb}: {size_text(sum(item.size for item in found))} in all")
    images = prune_images(args.dry_run)
    if images:
        print(f"{verb}: {images} container image{'s' if images != 1 else ''} without a name")
    if not found and not images and not args.quiet:
        print("Nothing to remove.")
    dumps = crash_dumps()
    if dumps > DUMPS_LIMIT:
        print(f"Windows keeps {size_text(dumps)} of crash dumps of your programs. To remove them, run in "
              f"PowerShell: Remove-Item '{dumps_folder()}\\*.dmp'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
