# SPDX-License-Identifier: GPL-3.0-or-later
"""Every installable part of the suite has an installer test, and CI runs every installer test. The installer tests
are PowerShell scripts (tools/installer-tests/*.ps1); Nexus Installer Tests finds them by itself, so a new script
appears there without a change."""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

SUITE = Path(__file__).resolve().parents[2]
TESTS = SUITE / "tools" / "installer-tests"


def _scripts() -> set[str]:
    return {path.name for path in TESTS.glob("*.ps1")}


def test_every_app_has_an_installer_test():
    apps = {path.name for path in SUITE.glob("apps/*") if (path / "VERSION").is_file()}
    missing = sorted(app for app in apps | {"portal"} if not (TESTS / f"{app}.ps1").is_file())
    assert not missing, f"no tools/installer-tests/<name>.ps1 for: {', '.join(missing)}"


def _from_the_checkout() -> set[str]:
    """The tools that run from the checkout, outside the portal: the Nexus apps in dev/ with an install.ps1."""
    return {path.parent.name for path in (SUITE / "dev").glob("*/install.ps1")}


def test_every_portal_entry_and_checkout_tool_has_an_installer_test():
    manifest = tomllib.loads((SUITE / "portal" / "apps.toml").read_text(encoding="utf-8"))
    missing = sorted(name for name in manifest.get("apps", {}) if not (TESTS / f"{name}.ps1").is_file())
    assert not missing, f"no tools/installer-tests/<name>.ps1 for: {', '.join(missing)}"
    missing = sorted(name for name in _from_the_checkout() if not (TESTS / f"{name}.ps1").is_file())
    assert not missing, f"no tools/installer-tests/<name>.ps1 for: {', '.join(missing)}"
    assert "dash" in _from_the_checkout()


def test_the_development_apps_with_a_start_menu_entry_have_an_installer():
    """Every development app has its installer: a Start-menu entry and a Desktop shortcut that start its run.ps1 in
    the checkout."""
    expected = {"dash", "deps", "improvements", "itests", "nrt", "sounds", "studio", "text", "textcheck", "website"}
    assert expected <= _from_the_checkout()


def test_every_installer_is_checked_with_nothing_installed():
    """not-installed.ps1 runs every installer it finds: the apps', the development apps' and the portal's."""
    text = (TESTS / "not-installed.ps1").read_text(encoding="utf-8")
    assert r"'apps\*\install.ps1'" in text and r"'dev\*\install.ps1'" in text and r"'portal\install.ps1'" in text


ACROSS = {"not-installed",      # every installer at once: --uninstall with nothing installed
          "release"}            # an app from its release zip, through the portal's fetch, to its uninstall


def test_the_release_chain_is_tested():
    """release.ps1 builds an app's release, fetches it with the portal's Sources, refuses a tampered copy, and runs
    the install and uninstall commands of its apps.toml entry."""
    text = (TESTS / "release.ps1").read_text(encoding="utf-8")
    for part in ("tools\\build_release.py", "Sources(", "SourceError", "entry.install", "entry.uninstall"):
        assert part in text, part


def test_the_released_board_test_knows_its_engine():
    """release.ps1 builds Win Board Test's release, reads the engine's checksum out of the built program and checks
    the released engine and a changed copy with the app's own check_engine()."""
    text = (TESTS / "release.ps1").read_text(encoding="utf-8")
    for part in ('"win-check-v$(', "board_test._build_info", "check_engine(engine)", "check_engine(changed).blocked",
                 "$seen.release", "$seen.ok", "$seen.blocked"):
        assert part in text, part


@pytest.mark.skipif(shutil.which("powershell") is None, reason="needs Windows PowerShell")
def test_powershell_reads_every_script():
    """Windows PowerShell parses every script of the suite, without running it: what CI's bash -n does for the .sh
    files. A script with a mistake in it otherwise fails only when it runs."""
    scripts = sorted(path for pattern in ("portal/*.ps1", "apps/*/*.ps1", "apps/*/*/board/*.ps1", "dev/*/*.ps1",
                                          "tools/*.ps1", "tools/installer-tests/*.ps1") for path in SUITE.glob(pattern))
    names = "\n".join(str(path) for path in scripts)
    code = ("$bad = 0; foreach ($f in $input) { $errors = $null; "
            "[void][Management.Automation.Language.Parser]::ParseFile($f, [ref]$null, [ref]$errors); "
            "foreach ($e in $errors) { $bad = 1; Write-Output \"$f $e\" } }; exit $bad")
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", code], input=names, env=env,
                            capture_output=True, text=True, timeout=120)
    assert len(scripts) > 40 and result.returncode == 0, result.stdout + result.stderr


def test_every_installer_test_is_for_something_that_exists():
    known = {path.name for path in SUITE.glob("apps/*")} | {"portal"} | _from_the_checkout() | ACROSS
    stale = sorted(name for name in _scripts() if name.removesuffix(".ps1") not in known)
    assert not stale, f"installer tests for nothing in the suite: {', '.join(stale)}"


def test_ci_runs_every_installer_test():
    """CI's installers job runs the tools/installer-tests/*.ps1 its plan job names (tools/ci_matrix.py plan): every
    one it finds on a full run (stage 2, 04-11-2026: a new app's test runs without an edit to the workflow); no
    script is named in the workflow, except portal.ps1 on the portal's built zip."""
    spec = importlib.util.spec_from_file_location("ci_matrix", SUITE / "tools" / "ci_matrix.py")
    ci_matrix = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ci_matrix)
    listed = ci_matrix.plan(None, SUITE)["installers"].split()
    assert set(listed) == _scripts() and listed[-1] == "release.ps1"          # the release zips, the longest, last
    ci = (SUITE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "TESTS: ${{ needs.plan.outputs.installers }}" in ci
    assert 'powershell -NoProfile -ExecutionPolicy Bypass -File "tools/installer-tests/$1"' in ci
    assert set(re.findall(r"installer-tests/([\w.-]+\.ps1)", ci)) == {"portal.ps1"}
    assert "-Release (Get-Item portaldist/*.zip).FullName" in ci
