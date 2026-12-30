# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/check-release.ps1, the device test on Windows: a portal release installed from its zip, checked against
SHA256SUMS, marked as a test install and removed again, also when the portal closes; over the board's own
install, that one saved and put back, with the apps installed during the test removed and the portal's records given back;
status, restore and remove, with and without --purge. Remove leaves nothing of what the apps share: the cache of
upstream versions goes, the shared settings with --purge, also where no portal is installed. The cases of the
Bazzite suite's tools/installer-tests/release-check.sh, and of part 4 of its release.sh: a draft downloaded with a
stand-in gh, a draft and a release that are not there, the tag portal\\VERSION names and an unknown mode. Everything
goes in the test's temp folder: %LOCALAPPDATA%, %APPDATA%, %TEMP% and the Desktop. BC250_ELEVATED stands in for the
administrator check, since CI's runner is one."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the device test on Windows")

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "check-release.ps1"
SUITE = "bc250-windows-suite"


def release(server: Path, version: str, starts: bool = False, apps: str = "0.1.0") -> str:
    """win-portal-v<version>.zip and its SHA256SUMS in *server*/<tag>/, as GitHub serves a release: the portal's own
    install.ps1, stand-ins for Board Test and Quickfix *apps* (it installs nothing without them), and a program
    that is a stand-in: its version as text, or with *starts* a program that ends at once
    (Windows' hostname.exe), as a portal that is closed right after it starts."""
    tag = f"win-portal-v{version}"
    folder = server / tag
    folder.mkdir(parents=True)
    archive = folder / f"{tag}.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.write(ROOT / "portal" / "install.ps1", f"{tag}/install.ps1")
        if starts:
            zipped.write(Path(os.environ["WINDIR"]) / "System32" / "HOSTNAME.EXE", f"{tag}/program/Windows-Suite.exe")
        else:
            zipped.writestr(f"{tag}/program/Windows-Suite.exe", f"the portal {version}")
        for key in ("check", "quickfix"):
            zipped.writestr(f"{tag}/bundled/win-{key}-v{apps}/install.ps1", "exit 0\n")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (folder / "SHA256SUMS").write_text(f"{digest}  {tag}.zip\n", encoding="ascii")
    return tag


@pytest.fixture
def machine(tmp_path):
    """The environment of a Windows user whose folders are all in tmp_path. Without PSModulePath, so Windows
    PowerShell makes its own, as core's platform.powershell_env gives it. BC250_ELEVATED says "not an administrator"
    to check-release.ps1 and to the installers it starts, as the installer tests do."""
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    for name, folder in (("LOCALAPPDATA", "Local"), ("APPDATA", "Roaming"), ("TEMP", "Temp"), ("TMP", "Temp"),
                         ("BC250_DESKTOP_DIR", "Desktop")):
        (tmp_path / folder).mkdir(exist_ok=True)
        env[name] = str(tmp_path / folder)
    env["BC250_RELEASE_URL"] = (tmp_path / "server").as_uri()
    env["BC250_ELEVATED"] = "0"
    return env


def check(env: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), *args],
                          env=env, capture_output=True, text=True, timeout=300)


def program(tmp_path: Path) -> Path:
    return tmp_path / "Local" / SUITE / "portal" / "app" / "Windows-Suite.exe"


def ssd_release(tmp_path: Path) -> Path:
    """Win SSD Check's release folder with a stand-in program: its install.ps1 and program\\Win-SSD-Check.exe."""
    folder = tmp_path / "ssd-release"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "program").mkdir(parents=True)
    shutil.copy(ROOT / "apps" / "ssd" / "install.ps1", folder)
    (folder / "program" / "Win-SSD-Check.exe").write_text("stand-in", encoding="ascii")
    return folder


def ssd_program(tmp_path: Path) -> Path:
    return tmp_path / "Local" / SUITE / "win-ssd-check" / "app" / "Win-SSD-Check.exe"


def checkout_portal(tmp_path: Path, env: dict) -> dict:
    """*env* with the checkout's portal (portal\\run.ps1, through PYTHON) as a stand-in that does what a portal does
    and closes at once: it installs Win SSD Check, writes its record and fills the cache of upstream versions."""
    release = ssd_release(tmp_path)
    stub = tmp_path / "portal_stand_in.py"
    stub.write_text(f"""import json, os, subprocess
from pathlib import Path
home = Path(os.environ["LOCALAPPDATA"]) / {SUITE!r}
subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", {str(release / "install.ps1")!r},
                "--no-desktop-shortcut"], check=True, capture_output=True)
records = home / "portal" / "installed.json"
records.parent.mkdir(parents=True, exist_ok=True)
data = json.loads(records.read_text(encoding="utf-8")) if records.is_file() else {{}}
data["ssd"] = "win-ssd-v0.1.0"
records.write_text(json.dumps(data), encoding="utf-8")
(home / "upstream").mkdir(exist_ok=True)
(home / "upstream" / "pcsx2.json").write_text("{{}}", encoding="ascii")
""", encoding="utf-8")
    command = tmp_path / "python.cmd"
    command.write_text(f'@echo off\r\n"{sys.executable}" "{stub}"\r\nexit /b %ERRORLEVEL%\r\n', encoding="ascii")
    return dict(env, PYTHON=str(command))


def install_ssd(tmp_path: Path, env: dict) -> Path:
    """Win SSD Check installed with its own installer, from a release folder with a stand-in program: an app
    installed beside the portal. Its program, which apps.toml's detect names."""
    folder = tmp_path / "ssd-release"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "program").mkdir(parents=True)
    shutil.copy(ROOT / "apps" / "ssd" / "install.ps1", folder)
    (folder / "program" / "Win-SSD-Check.exe").write_text("stand-in", encoding="ascii")
    run = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                          str(folder / "install.ps1"), "--no-desktop-shortcut"],
                         env=env, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr
    return tmp_path / "Local" / SUITE / "win-ssd-check" / "app" / "Win-SSD-Check.exe"


def gh(tmp_path: Path, env: dict) -> dict:
    """*env* with a stand-in gh first on the PATH, as the Bazzite suite's release.sh has. Its release download copies
    the draft's files from *tmp_path*\\drafts\\<tag> and ends with 1 when there is none. Its release view says the
    release is no draft."""
    stub = tmp_path / "gh_stand_in.py"
    stub.write_text(f"""import shutil, sys
from pathlib import Path
args = sys.argv[1:]
if args[:2] == ["release", "view"]:
    print("false")
    sys.exit(0)
if args[:2] != ["release", "download"]:
    print("unexpected gh", *args)
    sys.exit(2)
drafts = Path({str(tmp_path / "drafts")!r}) / args[2]
if not drafts.is_dir():
    print("release not found")
    sys.exit(1)
for file in drafts.iterdir():
    shutil.copy(file, args[args.index("--dir") + 1])
""", encoding="utf-8")
    folder = tmp_path / "gh"
    folder.mkdir(exist_ok=True)
    (folder / "gh.cmd").write_text(f'@echo off\r\n"{sys.executable}" "{stub}" %*\r\nexit /b %ERRORLEVEL%\r\n',
                                   encoding="ascii")
    return dict(env, PATH=f"{folder}{os.pathsep}{env['PATH']}")


def shared(tmp_path: Path) -> tuple[Path, Path]:
    """What the apps share: the cache of upstream versions and the shared settings (the theme), both written."""
    cache = tmp_path / "Local" / SUITE / "upstream"
    settings = tmp_path / "Roaming" / SUITE
    cache.mkdir(parents=True, exist_ok=True)
    settings.mkdir(parents=True, exist_ok=True)
    (cache / "pcsx2.json").write_text("{}", encoding="ascii")
    (settings / "theme").write_text("portable", encoding="ascii")
    return cache, settings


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


def test_the_boards_own_install_is_saved_for_the_test_and_put_back(tmp_path, machine):
    own = release(tmp_path / "server", "9.9.9")
    assert check(machine, "release", own, "--no-start", "--keep").returncode == 0      # the board's own install
    assert "the board's own install" in check(machine, "status").stdout
    tested = release(tmp_path / "server", "9.9.10")
    run = check(machine, "release", tested, "--no-start")
    assert run.returncode == 0, run.stdout + run.stderr
    assert "saved the board's own install" in run.stdout and program(tmp_path).read_text() == "the portal 9.9.10"
    assert "a test's portal, over the board's own install (9.9.9)" in check(machine, "status").stdout
    back = check(machine, "restore")
    assert back.returncode == 0 and "The board's own install is back." in back.stdout, back.stdout + back.stderr
    assert program(tmp_path).read_text() == "the portal 9.9.9"
    assert not (tmp_path / "Local" / SUITE / "before-test").exists()
    menu = tmp_path / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "BC250 Windows Suite"
    assert (menu / "BC250 Windows Suite.lnk").is_file() and (tmp_path / "Desktop" / "BC250 Windows Suite.lnk").is_file()
    shutil.rmtree(tmp_path / "Local", ignore_errors=True)


def test_purge_only_goes_with_remove(machine):
    run = check(machine, "draft", "--purge")
    assert run.returncode == 1 and "--purge only goes with remove." in run.stdout


def test_a_test_on_a_board_without_the_suite_and_remove(tmp_path, machine):
    assert "Nothing of the suite is installed." in check(machine, "status").stdout
    tag = release(tmp_path / "server", "9.9.9")
    assert check(machine, "release", tag, "--no-start").returncode == 0
    ssd = install_ssd(tmp_path, machine)
    status = check(machine, "status").stdout
    assert "a test install (release win-portal-v9.9.9" in status and "Win SSD Check (ssd)" in status
    removed = check(machine, "remove")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    assert not program(tmp_path).exists() and not ssd.exists()
    assert not (tmp_path / "Local" / SUITE).exists()                    # with what the test's portal remembered
    assert "Uninstall" not in removed.stdout                            # the portal's uninstall asked nothing


def test_the_test_removes_itself_when_the_portal_closes(tmp_path, machine):
    tag = release(tmp_path / "server", "9.9.9", starts=True)
    run = check(machine, "release", tag)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "The portal is closed: removing the test install" in run.stdout
    assert not (tmp_path / "Local" / SUITE).exists()


def test_a_test_over_the_boards_own_install_puts_it_back_with_its_records(tmp_path, machine):
    own = release(tmp_path / "server", "9.9.9")
    assert check(machine, "release", own, "--no-start", "--keep").returncode == 0
    mark = tmp_path / "Local" / SUITE / "TEST-INSTALL"
    assert not mark.exists()                                             # --keep leaves no mark
    records = tmp_path / "Local" / SUITE / "portal" / "installed.json"
    records.write_text('{"check": "win-check-v0.1.0"}', encoding="utf-8")
    releases = tmp_path / "Local" / SUITE / "portal" / "releases"       # with the board's Board Test, kept by the portal
    (releases / "win-check-v0.1.0" / "install.ps1").write_text(
        "Set-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'check-again.txt') -Value ($args -join ' ')",
        encoding="ascii")
    tested = release(tmp_path / "server", "9.9.10", apps="0.2.0")
    run = check(machine, "release", tested, "--no-start")
    assert "restore puts it back" in run.stdout and not mark.exists()
    assert not (releases / "win-check-v0.1.0").exists()                  # the tested portal's Board Test took its place
    assert (releases / "win-check-v0.2.0").is_dir()
    records.write_text('{"check": "win-check-v0.2.0", "ssd": "win-ssd-v0.1.0"}', encoding="utf-8")
    ssd = install_ssd(tmp_path, machine)                                 # an app installed during the test
    back = check(machine, "restore")
    assert back.returncode == 0, back.stdout + back.stderr
    assert program(tmp_path).read_text() == "the portal 9.9.9" and not ssd.exists()
    assert (tmp_path / "Local" / "check-again.txt").read_text().strip() == "--no-desktop-shortcut"   # the board's again
    assert (releases / "win-check-v0.1.0" / "install.ps1").is_file() and not (releases / "win-check-v0.2.0").exists()
    assert '"check": "win-check-v0.1.0"' in records.read_text(encoding="utf-8")     # what the portal remembered
    assert "the board's own install" in check(machine, "status").stdout
    again = check(machine, "restore")
    assert again.returncode != 0 and "Nothing to put back" in again.stdout


def test_a_mark_or_a_save_that_no_longer_names_the_entry_is_no_test(tmp_path, machine):
    tag = release(tmp_path / "server", "9.9.9")
    assert check(machine, "release", tag, "--no-start").returncode == 0
    mark = tmp_path / "Local" / SUITE / "TEST-INSTALL"
    lines = mark.read_text(encoding="ascii").splitlines()
    mark.write_text(f"{lines[0]}\n0\n", encoding="ascii")                # an install by hand wrote the entry since
    assert "the board's own install (by hand" in check(machine, "status").stdout
    closes = release(tmp_path / "server", "9.9.10", starts=True)
    run = check(machine, "release", closes)                              # over the board's own: put back when it closes
    assert run.returncode == 0, run.stdout + run.stderr
    assert "putting the board's own install back" in run.stdout and program(tmp_path).read_text() == "the portal 9.9.9"
    tested = release(tmp_path / "server", "9.9.11")
    assert check(machine, "release", tested, "--no-start").returncode == 0
    (tmp_path / "Local" / SUITE / "before-test" / "entry-time").write_text("0", encoding="ascii")    # by hand since
    assert "the board's own install (by hand" in check(machine, "status").stdout
    kept = release(tmp_path / "server", "9.9.12")
    assert check(machine, "release", kept, "--no-start", "--keep").returncode == 0
    assert program(tmp_path).read_text() == "the portal 9.9.12"         # --keep: the tested portal is the board's own
    assert not (tmp_path / "Local" / SUITE / "before-test").exists()


def test_remove_keeps_the_settings_and_purge_removes_them(tmp_path, machine):
    own = release(tmp_path / "server", "9.9.9")
    assert check(machine, "release", own, "--no-start", "--keep").returncode == 0
    ssd = install_ssd(tmp_path, machine)
    settings = tmp_path / "Roaming" / SUITE
    settings.mkdir(parents=True, exist_ok=True)
    (settings / "win-ssd-check.ini").write_text("[General]", encoding="ascii")
    (settings / f"{SUITE}-portal.ini").write_text("[General]", encoding="ascii")
    removed = check(machine, "remove")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    assert not program(tmp_path).exists() and not ssd.exists()
    assert (settings / "win-ssd-check.ini").is_file() and (settings / f"{SUITE}-portal.ini").is_file()
    assert check(machine, "release", own, "--no-start", "--keep").returncode == 0
    install_ssd(tmp_path, machine)
    purged = check(machine, "remove", "--purge")
    assert purged.returncode == 0, purged.stdout + purged.stderr
    assert not settings.exists() and not (tmp_path / "Local" / SUITE).exists()


def test_no_portal_only_an_app_remove_still_takes_what_the_apps_share(tmp_path, machine):
    ssd = install_ssd(tmp_path, machine)
    cache, settings = shared(tmp_path)
    removed = check(machine, "remove")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    assert not ssd.exists() and not cache.exists() and (settings / "theme").is_file()
    assert not (tmp_path / "Local" / SUITE).exists()
    install_ssd(tmp_path, machine)
    purged = check(machine, "remove", "--purge")
    assert purged.returncode == 0 and not settings.exists(), purged.stdout + purged.stderr


def test_local_on_a_board_without_the_suite_leaves_nothing(tmp_path, machine):
    run = check(checkout_portal(tmp_path, machine), "local")
    assert run.returncode == 0, run.stdout + run.stderr
    assert "The portal is closed: removing what the test installed" in run.stdout
    assert "Removing Win SSD Check, installed during the test" in run.stdout
    assert not ssd_program(tmp_path).exists() and not (tmp_path / "Local" / SUITE).exists()


def test_local_over_the_boards_own_install_puts_it_back(tmp_path, machine):
    own = release(tmp_path / "server", "9.9.9")
    assert check(machine, "release", own, "--no-start", "--keep").returncode == 0
    records = tmp_path / "Local" / SUITE / "portal" / "installed.json"
    records.write_text('{"check": "win-check-v0.1.0"}', encoding="utf-8")
    run = check(checkout_portal(tmp_path, machine), "local")
    assert run.returncode == 0, run.stdout + run.stderr
    assert "saved the board's own install" in run.stdout and "The board's own install is back." in run.stdout
    assert not ssd_program(tmp_path).exists() and program(tmp_path).read_text() == "the portal 9.9.9"
    assert '"ssd"' not in records.read_text(encoding="utf-8") and '"check": "win-check-v0.1.0"' in records.read_text()
    assert not (tmp_path / "Local" / SUITE / "before-test").exists()
    assert "the board's own install" in check(machine, "status").stdout


def test_local_keep_keeps_what_the_portal_installed(tmp_path, machine):
    run = check(checkout_portal(tmp_path, machine), "local", "--keep")
    assert run.returncode == 0 and "Kept (--keep)" in run.stdout, run.stdout + run.stderr
    assert ssd_program(tmp_path).exists()
    assert check(machine, "remove").returncode == 0 and not ssd_program(tmp_path).exists()
    assert "Nothing of the suite is installed." in check(machine, "status").stdout


def test_a_draft_is_downloaded_with_gh_verified_and_installed(tmp_path, machine):
    """The device test of a release: without a tag, the draft of the portal\\VERSION names."""
    version = (ROOT / "portal" / "VERSION").read_text(encoding="utf-8").strip()
    tag = release(tmp_path / "drafts", version)
    run = check(gh(tmp_path, machine), "draft", "--no-start")
    assert run.returncode == 0, run.stdout + run.stderr
    assert f"Downloading the draft of {tag}" in run.stdout and "Verifying the checksum" in run.stdout
    assert program(tmp_path).read_text() == f"the portal {version}"
    assert f"a test install (draft {tag}" in check(machine, "status").stdout


def test_a_draft_that_is_not_there_is_reported(tmp_path, machine):
    run = check(gh(tmp_path, machine), "draft", "win-portal-v9.9.9", "--no-start")
    assert run.returncode == 1 and "No draft of win-portal-v9.9.9" in run.stdout, run.stdout + run.stderr
    assert not program(tmp_path).exists()


def test_a_release_github_has_not_built_yet_is_reported(tmp_path, machine):
    """No zip at the address and no draft either: the tag is not pushed, or the release workflow still runs."""
    run = check(gh(tmp_path, machine), "release", "win-portal-v9.9.9", "--no-start")
    assert run.returncode == 1 and "finished the release workflow" in run.stdout, run.stdout + run.stderr
    assert not program(tmp_path).exists()


def test_the_tag_defaults_to_the_version_of_the_portal(tmp_path, machine):
    version = (ROOT / "portal" / "VERSION").read_text(encoding="utf-8").strip()
    tag = release(tmp_path / "server", version)
    run = check(machine, "release", "--no-start")
    assert run.returncode == 0, run.stdout + run.stderr
    assert f"Downloading {tag}" in run.stdout and program(tmp_path).read_text() == f"the portal {version}"


def test_an_unknown_mode_prints_the_usage(machine):
    run = check(machine, "nonsense")
    assert run.returncode == 1 and "Usage: check-release.ps1" in run.stdout
