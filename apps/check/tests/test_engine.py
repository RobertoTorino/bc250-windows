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
