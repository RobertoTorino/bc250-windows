# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/start.pyw, what a shortcut to the checkout starts: the app in its folder, with core on its path and its
options, without a terminal (owner, 31-12-2026)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = """import json, sys
from pathlib import Path
import bc250_core
Path("ran.json").write_text(json.dumps([sys.argv[1:], str(Path(bc250_core.__file__).parents[1])]))
sys.exit(7)
"""


def test_it_starts_the_app_with_core_and_its_options(tmp_path):
    package = tmp_path / "it's an app" / "some_app"
    package.mkdir(parents=True)
    (package / "__main__.py").write_text(APP, encoding="utf-8")
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "start.pyw"), "--wait", str(package.parent), "--play", "a b"],
                          timeout=60)
    options, core = json.loads((package.parent / "ran.json").read_text(encoding="utf-8"))
    assert done.returncode == 7 and options == ["--play", "a b"] and Path(core) == ROOT / "core"


def test_no_shortcut_starts_powershell():
    """A hidden PowerShell window shows its terminal for a moment."""
    for script in sorted((ROOT / "dev").glob("*/install.ps1")):
        text = script.read_text(encoding="utf-8")
        assert "tools\\start.pyw" in text and "pythonw.exe" in text and "-WindowStyle" not in text, script
