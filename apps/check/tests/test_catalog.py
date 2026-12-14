# SPDX-License-Identifier: GPL-3.0-or-later
"""The window's catalog holds the tests board-test.ps1 has: the same numbers, each once. The wiki chapter lists them
per category as the window does."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from bc250_core.platform import powershell_env

from board_test.catalog import CATEGORIES, TESTS

ENGINE = Path(__file__).resolve().parents[1] / "board-test.ps1"
CHAPTER = Path(__file__).resolve().parents[3] / "docs" / "apps" / "check.md"


def _engine_ids() -> list[str]:
    out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ENGINE), "-List"],
                         capture_output=True, text=True, timeout=120, check=True, env=powershell_env()).stdout
    return [line.split()[0] for line in out.splitlines() if line.strip()]


@pytest.mark.skipif(shutil.which("powershell") is None, reason="Windows PowerShell runs the engine")
def test_catalog_has_the_engines_tests():
    assert sorted(TESTS) == sorted(_engine_ids())


def test_each_test_is_in_one_category():
    ids = [t for c in CATEGORIES for t in c.test_ids]
    assert len(ids) == len(set(ids))


def test_the_wiki_lists_each_category_with_its_tests():
    chapter = CHAPTER.read_text(encoding="utf-8")
    for category in CATEGORIES:
        section = chapter.split(f"\n### {category.title}\n", 1)[1].split("\n### ", 1)[0]
        rows = [line for line in section.splitlines() if line.startswith("| ") and line[2:4].isdigit()]
        assert rows == [f"| {t.id} {t.name} | {t.checks} |" for t in category.tests], category.title
