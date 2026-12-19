# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/text_check.py: a hint in a window is one or two short lines (DESIGN.md; owner, 01-11-2026)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import text_check  # noqa: E402


def test_a_long_hint_is_listed_and_a_short_one_is_not():
    long = "word " * 40
    source = f'a = hint_label("Short and clear.")\nb = widgets.hint_label("{long}")\nc = QLabel("{long}")\n'
    assert [(p.line, p.kind) for p in text_check.check_hints("apps/x/window.py", source)] == [(2, "long hint")]


def test_only_python_files_have_hints():
    assert text_check.check_hints("docs/apps/fan.md", "hint_label") == []
