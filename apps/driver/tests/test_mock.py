# SPDX-License-Identifier: GPL-3.0-or-later
"""The mock's steps and their order, and that nothing in the app can change the board."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from gpu_driver import mock

PACKAGE = Path(mock.__file__).resolve().parent
# What could start a program, ask for an administrator or write. The app has none of it.
FORBIDDEN = {"subprocess", "ctypes", "shutil", "multiprocessing", "socket", "urllib", "QProcess", "launch_in_terminal",
             "start_program", "system", "startfile", "popen", "write_text", "write_bytes", "unlink", "rmtree", "open",
             "SetValue", "SetValueEx", "CreateKey", "CreateKeyEx", "DeleteKey", "DeleteValue", "ShellExecuteExW"}


def test_nothing_in_the_app_can_change_the_board():
    """The owner, 15 December 2026: the app only mocks the install and never does a real one by accident."""
    assert [p for p in PACKAGE.rglob("*") if p.is_file() and p.suffix not in (".py", ".pyc")] == []     # no script
    for path in PACKAGE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = ([alias.name.split(".")[0] for alias in node.names] if isinstance(node, ast.Import) else
                     [(node.module or "").split(".")[0], *(alias.name for alias in node.names)]
                     if isinstance(node, ast.ImportFrom) else
                     [node.attr] if isinstance(node, ast.Attribute) else
                     [node.id] if isinstance(node, ast.Name) else [])
            assert not FORBIDDEN & set(names), f"{path.name}, line {node.lineno}: {names}"


def test_the_mock_imports_nothing_of_windows():
    tree = ast.parse((PACKAGE / "mock.py").read_text(encoding="utf-8"))
    found = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
    assert {node.module for node in found} == {"__future__", "driver"}


def test_an_install_and_a_removal():
    board = mock.MockBoard()
    for action, phase in ((mock.INSTALL, mock.STAGED), (mock.RESTART, mock.STARTED), (mock.FINISH, mock.INSTALLED),
                          (mock.REMOVE, mock.REMOVED), (mock.RESTART, mock.ABSENT)):
        assert action in board.possible()
        assert board.do(action).startswith("Mock. Nothing on the board changes.")
        assert board.phase == phase and not board.repairing
    assert board.possible() == {mock.INSTALL}


def test_a_repair_has_three_parts_with_a_restart_between_them():
    board = mock.MockBoard()
    board.phase = mock.INSTALLED
    for part in (1, 2):
        assert f"part {part} of 3" in board.do(mock.REPAIR)
        assert board.possible() == {mock.RESTART}
        board.do(mock.RESTART)
        assert board.possible() == {mock.REPAIR}
    assert "part 3 of 3" in board.do(mock.REPAIR)
    assert board.phase == mock.INSTALLED and not board.repairing


def test_a_step_out_of_order_is_refused():
    board = mock.MockBoard()
    for action in (mock.RESTART, mock.FINISH, mock.REPAIR, mock.REMOVE, "format"):
        with pytest.raises(ValueError):
            board.do(action)
    assert board.phase == mock.ABSENT
