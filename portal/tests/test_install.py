# SPDX-License-Identifier: GPL-3.0-or-later
"""install.ps1 stops before it installs anything when the release lacks one of the apps that always go with the portal
(as bc250-bazzite's install.sh). tools/installer-tests/portal.ps1 tests the rest of it."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from bc250_core.platform import NO_WINDOW, WINDOWS, powershell_env

PORTAL = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not WINDOWS, reason="install.ps1 is Windows' own")
def test_a_release_without_board_test_or_quickfix_is_refused(tmp_path):
    release = tmp_path / "win-portal-v0.0.0"
    (release / "program").mkdir(parents=True)
    (release / "program" / "Windows-Suite.exe").write_text("stand-in", encoding="ascii")
    shutil.copy(PORTAL / "install.ps1", release)
    ran = tmp_path / "ran.txt"
    local = tmp_path / "local"
    env = {**powershell_env(), "LOCALAPPDATA": str(local), "APPDATA": str(tmp_path / "roaming"),
           "BC250_DESKTOP_DIR": str(tmp_path / "desktop"), "BC250_STARTUP_DIR": str(tmp_path / "startup"),
           "BC250_ELEVATED": "0"}

    def refused(name: str) -> None:
        done = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                               str(release / "install.ps1")], capture_output=True, text=True, timeout=60, env=env,
                              check=False, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        assert done.returncode == 1
        assert f"{name} is missing: run install.ps1 from the extracted release folder." in done.stdout
        assert not ran.exists() and not local.exists()              # nothing was installed

    def bundle(folder: str) -> Path:
        installer = release / "bundled" / folder / "install.ps1"
        installer.parent.mkdir(parents=True)
        installer.write_text(f"Set-Content -LiteralPath '{ran}' -Value ran", encoding="ascii")
        return installer
    refused("Win Board Test")                                       # no bundled folder at all
    quickfix = bundle("win-quickfix-v0.1.0")
    refused("Win Board Test")
    bundle("win-check-v0.1.0")
    quickfix.unlink()                                               # its folder without its installer
    refused("Win Quickfix")
