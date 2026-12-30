# SPDX-License-Identifier: GPL-3.0-or-later
"""board-test.ps1 is ASCII only: Windows PowerShell 5.1 reads a file without a byte order mark as ANSI."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from bc250_core.platform import powershell_env

ENGINE = Path(__file__).resolve().parents[1] / "board-test.ps1"


def test_engine_is_ascii():
    bad = [n for n, line in enumerate(ENGINE.read_bytes().split(b"\n"), 1) if any(b > 0x7F for b in line)]
    assert not bad, f"Lines with a character beyond ASCII: {bad}"


def parts_of_the_engine(tmp_path, script: str) -> str:
    """What *script* prints with the engine's functions, its $Noise and its $Advice loaded, and no test run."""
    file = tmp_path / "parts.ps1"
    file.write_text(f"""$tree = [Management.Automation.Language.Parser]::ParseFile('{ENGINE}', [ref]$null, [ref]$null)
foreach ($part in $tree.EndBlock.Statements) {{
  if ($part -is [Management.Automation.Language.FunctionDefinitionAst] -or $part.Extent.Text -match '^.(Noise|Advice) =') {{
    . ([scriptblock]::Create($part.Extent.Text)) }} }}
function Event([string]$From, [int]$Id, [string[]]$Values = @()) {{
  [pscustomobject]@{{ ProviderName = $From; Id = $Id; Message = 'A text'; TimeCreated = [datetime]'2026-12-29 21:00:00'
                     Properties = @($Values | ForEach-Object {{ [pscustomobject]@{{ Value = $_ }} }}) }} }}
{script}
""", encoding="utf-8")
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(file)], capture_output=True,
                          text=True, timeout=120, env=powershell_env(dict(os.environ))).stdout


@pytest.mark.skipif(shutil.which("powershell") is None, reason="Windows PowerShell runs the engine")
def test_each_kind_of_event_gets_its_advice(tmp_path):
    scm = "Service Control Manager"
    out = parts_of_the_engine(tmp_path, f"""Explain-Events @((Event 'disk' 7), (Event 'disk' 153), (Event 'HidBth' 2),
  (Event '{scm}' 7031 'Sound'), (Event '{scm}' 7011 '30000', 'Sound'), (Event 'Unheard-Of' 5))""")
    hints = [line.partition("HINT: ")[2] for line in out.splitlines() if "HINT: " in line]
    assert len(hints) == 4
    assert hints[0].startswith("[2 events] A drive or its connection")
    assert hints[1].startswith("[1 event] A Bluetooth controller")
    assert hints[2].startswith("[2 events] The service Sound did not start")
    assert hints[3].startswith("[1 event] from Unheard-Of 5, no known explanation")


@pytest.mark.skipif(shutil.which("powershell") is None, reason="Windows PowerShell runs the engine")
def test_the_last_events_before_a_start(tmp_path):
    """Oldest first, without the harmless ones and never one from after the start."""
    out = parts_of_the_engine(tmp_path, """function Get-WinEvent { param($FilterHashtable, $MaxEvents, $ErrorAction)
  foreach ($n in 1..9) { $e = Event $(if ($n -eq 2) { 'Microsoft-Windows-DistributedCOM' } else { "Source$n" }) 10016
    $e.TimeCreated = $FilterHashtable.EndTime.AddMinutes(-$n); $e } }
Report-Before ([datetime]'2026-12-29 21:00:01')""")
    lines = [line.partition("INFO: ")[2] for line in out.splitlines()]
    assert lines[0] == "The last events before the start of 2026-12-29 21:00:"
    assert [line.split()[2] for line in lines[1:]] == ["Source6", "Source5", "Source4", "Source3", "Source1"]
    assert "20:59:00" in lines[-1]


@pytest.mark.skipif(shutil.which("powershell") is None, reason="Windows PowerShell runs the engine")
def test_frametimes_of_a_presentmon_capture(tmp_path):
    """Test 48 on a capture of 990 frames at 16.7 ms and 10 at 50 ms; the -stats file is not a capture."""
    cap = tmp_path / "Intel" / "PresentMon" / "Capture"
    cap.mkdir(parents=True)
    rows = ["Application,ProcessID,FrameTime"] + ["game.exe,1,16.7"] * 990 + ["game.exe,1,50.0"] * 10
    (cap / "pmcap-game.exe-261209-150000.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (cap / "pmcap-game.exe-261209-150000-stats.csv").write_text("x\n", encoding="utf-8")
    env = powershell_env(dict(os.environ, LOCALAPPDATA=str(tmp_path)))
    out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ENGINE), "-Only", "48",
                          "-LogDir", str(tmp_path / "r")], capture_output=True, text=True, timeout=120, env=env).stdout
    assert "17s, 1000 frames" in out
    assert "avg 58.7 FPS | 1% low 20.0 FPS | 0.1% low 20.0 FPS | 1.00% frames over 2x median" in out
    assert "The 1% low is only 34% of the average" in out
    assert "Analyzed the 1 most recent session(s)" in out
