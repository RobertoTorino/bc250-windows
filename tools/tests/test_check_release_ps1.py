# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/check-release.ps1, the device test on Windows: a portal release installed from its zip, checked against
SHA256SUMS, marked as a test install and removed again; over an install of your own, that one saved and put back.
Everything goes in the test's temp folder: %LOCALAPPDATA%, %APPDATA%, %TEMP% and the Desktop."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest



def administrator() -> bool:
    """True when this runs as administrator, as GitHub's Windows runner does: check-release.ps1 refuses that."""
    import ctypes
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


pytestmark = [pytest.mark.skipif(sys.platform != "win32", reason="the device test on Windows"),
              pytest.mark.skipif(sys.platform == "win32" and administrator(),
                                 reason="check-release.ps1 runs as your own user, not as administrator")]

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "check-release.ps1"
SUITE = "bc250-windows-suite"


def release(server: Path, version: str) -> str:
    """win-portal-v<version>.zip and its SHA256SUMS in *server*/<tag>/, as GitHub serves a release: the portal's own
    install.ps1, and a program that is a stand-in (the tests never start it)."""
    tag = f"win-portal-v{version}"
    folder = server / tag
    folder.mkdir(parents=True)
    archive = folder / f"{tag}.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.write(ROOT / "portal" / "install.ps1", f"{tag}/install.ps1")
        zipped.writestr(f"{tag}/program/Windows-Suite.exe", f"the portal {version}")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (folder / "SHA256SUMS").write_text(f"{digest}  {tag}.zip\n", encoding="ascii")
    return tag


@pytest.fixture
def machine(tmp_path):
    """The environment of a Windows user whose folders are all in tmp_path. Without PSModulePath, so Windows
    PowerShell makes its own, as core's platform.powershell_env gives it."""
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    for name, folder in (("LOCALAPPDATA", "Local"), ("APPDATA", "Roaming"), ("TEMP", "Temp"), ("TMP", "Temp"),
                         ("BC250_DESKTOP_DIR", "Desktop")):
        (tmp_path / folder).mkdir(exist_ok=True)
        env[name] = str(tmp_path / folder)
    env["BC250_RELEASE_URL"] = (tmp_path / "server").as_uri()
    return env


def check(env: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), *args],
                          env=env, capture_output=True, text=True, timeout=300)


def program(tmp_path: Path) -> Path:
    return tmp_path / "Local" / SUITE / "portal" / "app" / "Windows-Suite.exe"


def test_a_release_is_installed_marked_as_a_test_and_removed_again(tmp_path, machine):
    tag = release(tmp_path / "server", "9.9.9")
    run = check(machine, "release", tag, "--no-start")
    assert run.returncode == 0, run.stdout + run.stderr
    assert program(tmp_path).read_text() == "the portal 9.9.9"
    assert "A test install: check-release.ps1 remove takes it away again." in run.stdout
    status = check(machine, "status")
    assert "Portal 9.9.9: a test install (release win-portal-v9.9.9" in status.stdout
    removed = check(machine, "remove")
    assert removed.returncode == 0 and "The suite is removed." in removed.stdout, removed.stdout + removed.stderr
    assert not (tmp_path / "Local" / SUITE).exists()                              # a test's install leaves nothing
    assert "Nothing of the suite is installed." in check(machine, "status").stdout


def test_a_release_that_does_not_match_its_checksum_is_not_installed(tmp_path, machine):
    tag = release(tmp_path / "server", "9.9.9")
    (tmp_path / "server" / tag / "SHA256SUMS").write_text(f"{'0' * 64}  {tag}.zip\n", encoding="ascii")
    run = check(machine, "release", tag, "--no-start")
    assert run.returncode == 1 and "does not match its SHA256SUMS" in run.stdout
    assert not program(tmp_path).exists()


def test_your_own_install_is_saved_for_the_test_and_put_back(tmp_path, machine):
    own = release(tmp_path / "server", "9.9.9")
    assert check(machine, "release", own, "--no-start", "--keep").returncode == 0      # your own install
    assert "your own install" in check(machine, "status").stdout
    tested = release(tmp_path / "server", "9.9.10")
    run = check(machine, "release", tested, "--no-start")
    assert run.returncode == 0, run.stdout + run.stderr
    assert "saved your own install" in run.stdout and program(tmp_path).read_text() == "the portal 9.9.10"
    assert "a test's portal, over your own install" in check(machine, "status").stdout
    back = check(machine, "restore")
    assert back.returncode == 0 and "Your own install is back." in back.stdout, back.stdout + back.stderr
    assert program(tmp_path).read_text() == "the portal 9.9.9"
    assert not (tmp_path / "Local" / SUITE / "before-test").exists()
    menu = tmp_path / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "BC250 Windows Suite"
    assert (menu / "BC250 Windows Suite.lnk").is_file() and (tmp_path / "Desktop" / "BC250 Windows Suite.lnk").is_file()
    shutil.rmtree(tmp_path / "Local", ignore_errors=True)


def test_purge_only_goes_with_remove(machine):
    run = check(machine, "draft", "--purge")
    assert run.returncode == 1 and "--purge only goes with remove." in run.stdout
