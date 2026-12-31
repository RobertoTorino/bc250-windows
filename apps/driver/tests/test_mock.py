# SPDX-License-Identifier: GPL-3.0-or-later
"""The mock's steps and their order, and that nothing in the app but the three driver settings can write to Windows."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from gpu_driver import mock, recovery

PACKAGE = Path(mock.__file__).resolve().parent
# What could start a program, ask for an administrator or write. The switch for the driver's logs is core's driver_logs.py,
# and what it may touch is in core/tests/test_driver_logs.py. The three settings of the page Settings are
# driver_settings.py (owner, 31-12-2026): what that may touch is in the test after this one.
FORBIDDEN = {"subprocess", "ctypes", "shutil", "multiprocessing", "socket", "urllib", "QProcess", "launch_in_terminal",
             "start_program", "system", "startfile", "popen", "write_text", "write_bytes", "unlink", "rmtree", "open",
             "SetValue", "SetValueEx", "CreateKey", "CreateKeyEx", "DeleteKey", "DeleteValue", "ShellExecuteExW"}


def test_nothing_in_the_app_can_change_the_board():
    """The owner, 15 December 2026: the app never does a real install by accident."""
    assert [p for p in PACKAGE.rglob("*") if p.is_file() and p.suffix not in (".py", ".pyc")] == []     # no script
    for path in PACKAGE.glob("*.py"):
        if path.name == "driver_settings.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = ([alias.name.split(".")[0] for alias in node.names] if isinstance(node, ast.Import) else
                     [(node.module or "").split(".")[0], *(alias.name for alias in node.names)]
                     if isinstance(node, ast.ImportFrom) else
                     [node.attr] if isinstance(node, ast.Attribute) and ast.unparse(node) != "window.open" else
                     [node.id] if isinstance(node, ast.Name) else [])
            assert not FORBIDDEN & set(names), f"{path.name}, line {node.lineno}: {names}"


def test_the_settings_touch_three_settings_and_the_apps_own_key(monkeypatch):
    """One program, the driver's tool, with "state" before every word. Only five names of the driver, and one key."""
    from types import SimpleNamespace

    from gpu_driver import driver_settings as ds
    ran = []
    monkeypatch.setattr(ds, "tool", lambda: Path("bc250kmd_cli.exe"))
    monkeypatch.setattr(ds.subprocess, "run", lambda argv, **_: ran.append(argv) or SimpleNamespace(returncode=0, stdout=""))
    ds.write({**dict.fromkeys(ds.NAMES, 1), "Other": 1})
    assert ran == [["bc250kmd_cli.exe", "state", "set", name, "1"] for name in ds.NAMES]
    assert set(ds.NAMES) == {"DpmMaxMHz", "CuDisableWgp", "CuMode", "FanProfile", "FanMode"}
    assert ds.KEY.endswith("win-gpu-driver") and ds.RUNNING.startswith(ds.KEY)
    source = (PACKAGE / "driver_settings.py").read_text(encoding="utf-8")
    assert source.count("subprocess.run(") == 1 and "Popen" not in source and "shell=" not in source


def test_the_mock_imports_nothing_of_windows():
    for name, modules in (("mock.py", {"__future__", "driver"}), ("recovery.py", {"__future__"})):
        tree = ast.parse((PACKAGE / name).read_text(encoding="utf-8"))
        found = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
        assert {node.module for node in found} == modules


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


# --- The way back --------------------------------------------------------------------------------------------

def test_every_step_of_the_way_back_says_it_is_a_mock():
    way = recovery.MockRecovery()
    for action in (recovery.POINT, recovery.BACKUP, *recovery.ACTIONS):
        text = way.do(action, way.points[0] if action == recovery.GO_BACK else "")
        assert text.startswith("Mock. Nothing on the board changes.\n")


def test_going_back_needs_a_restore_point_and_restoring_a_backup():
    way = recovery.MockRecovery()
    assert set(recovery.ACTIONS) - way.possible() == {recovery.GO_BACK, recovery.RESTORE}
    for action in (recovery.GO_BACK, recovery.RESTORE, "format"):
        with pytest.raises(ValueError):
            way.do(action)
    way.do(recovery.POINT)
    way.do(recovery.BACKUP)
    assert way.possible() == set(recovery.ACTIONS)
    with pytest.raises(ValueError):
        way.do(recovery.GO_BACK, "Restore point 9")
    assert "Restore-Computer -RestorePoint 1" in way.do(recovery.GO_BACK, "Restore point 1")


def test_the_limit_holds_the_second_restore_point_until_it_is_off():
    way = recovery.MockRecovery()
    way.do(recovery.POINT)
    assert "not made" in way.do(recovery.POINT) and len(way.points) == 1
    assert "Set-ItemProperty" in way.do(recovery.LIMIT) and not way.limit
    assert "made: Restore point 2" in way.do(recovery.POINT)
    assert "Remove-ItemProperty" in way.do(recovery.LIMIT) and way.limit
