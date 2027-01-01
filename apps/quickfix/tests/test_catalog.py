# SPDX-License-Identifier: GPL-3.0-or-later
"""The quickfixes as the portal lists them (portal/apps.toml) and as the app has them, and Quickfix's groups as
install-tools.ps1 has them, stay the same."""

from __future__ import annotations

import re
import tomllib

from quickfix import ROOT, state
from quickfix.catalog import QUICKFIXES
from quickfix.pages import PAGES

SUITE = ROOT.parents[1]
EXE = r"%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\app\Win-Quickfix.exe"


def test_the_portal_lists_every_quickfix():
    app = tomllib.loads((SUITE / "portal" / "apps.toml").read_text(encoding="utf-8"))["apps"]["quickfix"]
    listed = [(h["key"], h["name"], h["summary"], h.get("changes_board", False), h["launch"]) for h in app["quickfixes"]]
    assert listed == [(h.key, h.name, h.summary, h.changes_board, f"{EXE} {h.key}") for h in QUICKFIXES]
    assert app["required"] is True and not app.get("changes_board", False)
    assert list(PAGES) == [h.key for h in QUICKFIXES]


def test_the_groups_are_the_installers():
    script = (ROOT / state.SCRIPT).read_text(encoding="utf-8")
    switches = re.search(r"^param\(([^)]*)\)", script, re.M)[1]
    assert [g.option for g in state.GROUPS] == [f"-{s}" for s in re.findall(r"\[switch\]\$(\w+)", switches)][:-1]
    assert "[switch]$All" in switches
    assert "if ($Bins) { Install-Memtest; Install-Vkpeak; Install-PresentMon }" in script and "if ($SpeedTest) { Install-Speedtest }" in script
    assert "if ($StressNg) { Install-StressNg }" in script and "if ($Prime95) { Install-Prime95 }" in script
    assert "if ($Vulkaninfo) { Install-Vulkaninfo }" in script
    assert "if ($All) { $Bins = $true; $SpeedTest = $true; $StressNg = $true; $Prime95 = $true; $Vulkaninfo = $true }" in script


def test_vulkaninfo_comes_from_lunarg_and_is_checked():
    """LunarG's own SHA-256 is compared before the download is unpacked. The program goes with its loader into a
    folder of its own under the suite's tools, where the engine looks, and nowhere in Windows' folders."""
    script = (ROOT / state.SCRIPT).read_text(encoding="utf-8")
    body = script[script.index("function Install-Vulkaninfo"):script.index("if ($All)")]
    assert body.index("Get-Checked $a $z 'LunarG'") < body.index("Expand-Archive")
    assert "Tool-Dir 'vulkaninfo'" in body and "'vulkaninfo.exe', 'vulkan-1.dll'" in body and "System32" not in body
    assert "https://vulkan.lunarg.com/sdk/latest/windows.txt" in script and "https://sdk.lunarg.com/sdk" in script
    assert '"$LunarGFiles/sha/$v/windows/$n.json"' in script and '"$LunarGFiles/download/$v/windows/$n"' in script
    engine = (SUITE / "apps" / "check" / "board-test.ps1").read_text(encoding="utf-8")
    assert engine.count("$vi = Find-Tool vulkaninfo\n") == 2 and "amdgpu-wddm" not in engine


def test_the_installer_checks_the_downloads_and_stays_in_its_folder():
    """GitHub's SHA-256 is compared before a download is unpacked or copied, a download without one is refused, and
    the tools go where the engine's Find-Tool looks."""
    script = (ROOT / state.SCRIPT).read_text(encoding="utf-8")
    body = script[script.index("function Install-Vkpeak"):]
    assert body.index("Get-Checked") < body.index("Expand-Archive")
    assert "[string]$Source = 'GitHub', [string]$Algorithm = 'SHA256'" in script
    assert '"$Source lists no $shown for' in script and '"$($Asset.Name) does not match the $shown $Source lists' in script
    assert r"Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\tools'" in script
    engine = (SUITE / "apps" / "check" / "board-test.ps1").read_text(encoding="utf-8")
    assert r"$Tools = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\tools'" in engine
    assert script.isascii()                     # Windows PowerShell 5.1 reads a file without a BOM as ANSI


def test_stress_ng_and_prime95_are_checked_where_core_unlock_looks():
    """Cygwin's SHA-512 and mersenne.org's SHA-256 are compared before a download is unpacked, stress-ng takes only
    its 12 files and must start from them, and Win Core Unlock looks in the tools folder they go to."""
    script = (ROOT / state.SCRIPT).read_text(encoding="utf-8")
    body = script[script.index("function Install-StressNg"):script.index("function Prime95-Latest")]
    assert body.index("Get-Checked $p $f 'Cygwin' 'SHA512'") < body.index("& $Tar -xf")
    assert body.index("--version") < body.index("Set-Release")
    files = re.findall(r"'([\w+.-]+\.(?:exe|dll))'", script[script.index("$StressNgFiles"):script.index("$P95Page")])
    assert len(files) == 12 and "stress-ng.exe" in files and "cygwin1.dll" in files
    body = script[script.index("function Install-Prime95"):]
    assert body.index("Get-Checked $a $z 'mersenne.org'") < body.index("Expand-Archive")
    assert re.search(r"Sha = '[0-9a-f]{64}'", script) and "p95v3019b20.win64.zip" in script
    cores = (SUITE / "apps" / "cores" / "core_unlock" / "bisect.py").read_text(encoding="utf-8")
    assert 'TOOLS_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "bc250-windows-suite" / "tools"' in cores
    assert 'self.find("stress-ng.exe")' in cores and 'self.find("prime95.exe")' in cores
