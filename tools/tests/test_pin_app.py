# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("pin_app", TOOLS / "pin_app.py")
pin_app = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = pin_app
spec.loader.exec_module(pin_app)

SHA = "ab" * 32


# A manifest as the suite's is written: comments, an app before and one after, a text of several lines.
MANIFEST = '''# The apps of this portal release.

[apps.check]
name = "Win Board Test"
tag = "win-check-v5.2.0"
sha256 = "966fb6e03369fde73f4ae32b6ce44b885c8ea36ed7c492297e0833a1f6a8d430"
required = true

[apps.fan]
name = "Win Fan Control"
summary = "Temperatures and fan speeds."     # shown on the pill
tag = "win-fan-v1.4.2"
sha256 = "77935d7af0c20ab5acd54d254ee2ddfd2ff284dd917cdc7ea46ff0b576c41aa8"
changes_board = true
board_change = """
The app starts a service.
Undo: Remove.
"""

[apps.sftp]
name = "Win SFTP Manager"
tag = "win-sftp-v3.1.0"
sha256 = ""
'''


def test_pin_changes_only_that_app():
    text = MANIFEST
    block = text[text.index("[apps.fan]"):]
    old_tag, old_sha = (re.search(rf'^{f} = "(.*)"$', block, re.M)[1] for f in ("tag", "sha256"))
    new = pin_app.pin(text, "fan", "win-fan-v9.9.9", SHA)
    changed = [(a, b) for a, b in zip(text.splitlines(), new.splitlines()) if a != b]
    assert changed == [(f'tag = "{old_tag}"', 'tag = "win-fan-v9.9.9"'),
                       (f'sha256 = "{old_sha}"', f'sha256 = "{SHA}"')]
    assert len(new.splitlines()) == len(text.splitlines())


def test_pin_last_table_and_missing_app():
    text = '[apps.a]\ntag = "win-a-v1.0.0"\nsha256 = ""\n'
    assert 'tag = "win-a-v1.0.1"' in pin_app.pin(text, "a", "win-a-v1.0.1", SHA)
    with pytest.raises(SystemExit, match="no \\[apps.b\\]"):
        pin_app.pin(text, "b", "win-b-v1.0.0", SHA)


def test_pin_adds_the_sha256_line_a_new_app_lacks():
    """A new app is listed with its first tag and no sha256 line until that release exists (apps.toml allows it):
    the pin adds the line after the tag, in its place, and leaves the rest alone."""
    text = '[apps.a]\nname = "a"\ntag = "win-a-v0.1.0"\nrequired = false\n\n[apps.b]\ntag = "win-b-v1.0.0"\nsha256 = ""\n'
    new = pin_app.pin(text, "a", "win-a-v0.1.0", SHA)
    assert new == f'[apps.a]\nname = "a"\ntag = "win-a-v0.1.0"\nsha256 = "{SHA}"\nrequired = false\n\n[apps.b]\n' \
                  'tag = "win-b-v1.0.0"\nsha256 = ""\n'
    assert pin_app.pin(new, "a", "win-a-v0.1.1", "ef" * 32).count("sha256 =") == 2       # replaced, not added again
    with pytest.raises(SystemExit, match="no tag line"):
        pin_app.pin('[apps.a]\nname = "a"\n', "a", "win-a-v0.1.0", SHA)


def test_main_writes_the_manifest(tmp_path, monkeypatch, capsys):
    """A pin from the command line writes the tag and sha256 lines of portal/apps.toml."""
    text = '[apps.a]\ntag = "win-a-v1.0.0"\nsha256 = ""\n'
    suite = tmp_path / "suite/portal/apps.toml"
    suite.parent.mkdir(parents=True)
    suite.write_text(text)
    monkeypatch.setattr(pin_app, "SUITE", tmp_path / "suite")
    monkeypatch.setattr(pin_app, "MANIFEST", suite)
    assert pin_app.main(["win-a-v1.0.1", "--sha256", SHA]) == 0
    assert suite.read_bytes() == f'[apps.a]\ntag = "win-a-v1.0.1"\nsha256 = "{SHA}"\n'.encode()
    assert capsys.readouterr().out.splitlines() == [f"pinned win-a-v1.0.1 ({SHA[:16]}…) in portal/apps.toml"]
