# SPDX-License-Identifier: GPL-3.0-or-later
"""The results file, and what the driver says about the board (owner, 31-12-2026)."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from conftest import STOCK, UNLOCKED, answer
from cu_unlock import board, results

PACKAGE = Path(results.__file__).parent


def test_what_the_file_says(results_file):
    found = results.load(results_file())
    assert (found.board, found.stock, found.unlocked) == ("board-9", (7, 7, 7, 11), (31, 31, 15, 31))
    assert found.verdicts == {(2, 4): ("bad", 0, 2), (0, 3): ("good", 1, 1), (1, 3): ("random", 1, 2)}


def test_masks_that_did_not_pass_together_are_no_unlock(results_file):
    assert results.load(results_file(together="ERRORS")).unlocked is None


@pytest.mark.parametrize("change", [{"board": "other"}, {"files": {}}, {"files": 3}, {"sha256": ""}])
def test_a_changed_file_is_not_used(results_file, change):
    with pytest.raises(ValueError):
        results.load(results_file(**change))


def test_other_files_are_not_used(results_file, tmp_path):
    with pytest.raises(ValueError, match="no finished test"):
        results.load(results_file(runs=()))
    for text in ("", "[]", "{}", "no json", "[" * 100_000):
        path = tmp_path / "other.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="not a results file"):
            results.load(path)


def test_what_the_driver_says():
    assert board.read(lambda: answer(UNLOCKED)) == board.Board(True, (31, 31, 15, 31))
    assert board.read(lambda: answer(STOCK)) == board.Board(False)          # 24 now, whatever CuDisableWgp still has
    for bad in ("", "{}", '{"items": 3}', json.dumps({"items": []}), answer(None)):
        with pytest.raises(OSError):
            board.read(lambda bad=bad: bad)


def test_the_app_changes_nothing_on_the_board(monkeypatch, tmp_path):
    """One program, with two words that only read, and one file in the app's own folder."""
    from types import SimpleNamespace
    ran = []
    monkeypatch.setattr(board, "tool", lambda: Path("bc250kmd_cli.exe"))
    monkeypatch.setattr(board.subprocess, "run", lambda argv, **_: ran.append(argv) or SimpleNamespace(returncode=0, stdout="x"))
    assert board.ask() == "x" and ran == [["bc250kmd_cli.exe", "state", "snapshot"]]
    writes = {"write_text", "write_bytes", "unlink", "rmtree", "Popen", "startfile", "SetValueEx", "CreateKeyEx", "DeleteValue"}
    found = {(path.name, node.attr) for path in PACKAGE.glob("*.py") for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
             if isinstance(node, ast.Attribute) and (node.attr in writes or ast.unparse(node) == "subprocess.run")}
    assert found == {("results.py", "write_bytes"), ("board.py", "run")}
    monkeypatch.undo()
    monkeypatch.setattr(results, "app_data", lambda app: tmp_path / app)
    chosen = tmp_path / "chosen.json"
    for text in ("one", "two"):
        chosen.write_text(text, encoding="utf-8")
        results.keep(chosen)
        assert results.kept_file().read_text(encoding="utf-8") == chosen.read_text(encoding="utf-8") == text
    assert {p for p in tmp_path.rglob("*") if p.is_file()} == {chosen, tmp_path / "win-cu-unlock" / "results.json"}
