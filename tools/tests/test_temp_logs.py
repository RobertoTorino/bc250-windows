# SPDX-License-Identifier: GPL-3.0-or-later
"""A tool that opens a window in a temporary home closes the app's log before the home goes: Windows does not delete an
open file. The website's stills failed on it (owner, 28-12-2026)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
OPENS = [path for path in sorted(TOOLS.glob("*.py")) if "TemporaryDirectory(" in (text := path.read_text(encoding="utf-8"))
         and ("prepare_home(" in text or "create_app(" in text)]


def test_every_tool_with_a_temporary_home_is_looked_at():
    assert {"app_tour.py", "portal_screenshot.py", "portal_shots.py", "portal_tour.py"} <= {path.name for path in OPENS}


@pytest.mark.parametrize("path", OPENS, ids=lambda p: p.name)
def test_it_closes_the_log(path):
    text = path.read_text(encoding="utf-8")
    assert "applog.close(" in text or "close_log()" in text, f"{path.name} leaves the log open in its temporary home"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not on the PATH: the tour's recorder starts it")
def test_the_websites_stills_are_made_and_nothing_is_left(tmp_path):
    temp, out = tmp_path / "temp", tmp_path / "out"
    temp.mkdir()
    done = subprocess.run([sys.executable, str(TOOLS / "portal_shots.py"), str(out)], capture_output=True, text=True,
                          errors="replace", timeout=100, env=os.environ | {"TEMP": str(temp), "TMP": str(temp)})
    assert done.returncode == 0, done.stderr[-3000:]
    assert (out / "portal.stamp").is_file() and (out / "settings.webp").is_file()
    assert not list(temp.glob("portal-shots-*"))
