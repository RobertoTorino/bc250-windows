# SPDX-License-Identifier: GPL-3.0-or-later
"""A command an app runs in the background never shows a console window (owner, 19-12-2026: one opened over a game and
minimized it). Each call of subprocess says so with creationflags, CREATE_NO_WINDOW in them. A program the user opens
has its window: those calls are left out below, with the reason. The tools run in a terminal and are not checked."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = ("core", "apps", "portal", "dev")
SKIPPED = {"tests", "build", "dist", "site", "node_modules", "__pycache__"}
CALLS = {f"subprocess.{name}" for name in ("run", "Popen", "call", "check_call", "check_output")}
SHELLS = {"os.system", "os.popen"}              # names to find, never called here: they cannot hide their window
LEFT_OUT = {                                    # the file and the function of the call
    ("core/bc250_core/platform.py", "show_in_folder"): "Explorer, for the user",
    ("core/bc250_core/platform.py", "start_program"): "the emulator or program the user opens",
    ("core/bc250_core/play.py", "_start"): "the game the user plays",
    ("apps/cores/core_unlock/share.py", "show_in_explorer"): "Explorer, for the user",
    ("apps/cores/core_unlock/share.py", "_bluetooth"): "Windows' Bluetooth file transfer, for the user",
    ("apps/check/board_test/gamemon.py", "main"): "the game the user plays",
    ("portal/bc250_portal/main_window.py", "open_app"): "the app the user opens",
}


def _runners(function: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """The function's parameters that are subprocess's own unless a test gives another."""
    args = function.args
    pairs = [*zip(reversed(args.posonlyargs + args.args), reversed(args.defaults)), *zip(args.kwonlyargs, args.kw_defaults)]
    return {arg.arg for arg, default in pairs if default is not None and ast.unparse(default) in CALLS}


def shown(source: str) -> list[tuple[str, int]]:
    """The calls that can show a window: the function each is in, and its line."""
    found: list[tuple[str, int]] = []

    def visit(node: ast.AST, function: str, names: set[str]) -> None:
        if isinstance(node, ast.ClassDef):      # a class keeps the one it was given as self.<name>
            names = names | {f"self.{name}" for item in node.body if isinstance(item, ast.FunctionDef)
                             for name in _runners(item)}
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function, names = node.name, names | _runners(node)
        elif isinstance(node, ast.Call):
            called = ast.unparse(node.func)
            hidden = any(keyword.arg in ("creationflags", None) for keyword in node.keywords)
            if called in SHELLS or (called in CALLS | names and not hidden):
                found.append((function, node.lineno))
        for child in ast.iter_child_nodes(node):
            visit(child, function, names)

    visit(ast.parse(source), "", set())
    return found


def sources() -> list[Path]:
    return [path for folder in FOLDERS for path in sorted((ROOT / folder).rglob("*.py"))
            if not any(part in SKIPPED or part.startswith(".") for part in path.relative_to(ROOT).parts)]


def app_of(path: Path) -> str:
    """The app a file belongs to ("apps/benchmark", "dev/nrt"), else "core" or "portal"."""
    parts = path.relative_to(ROOT).parts
    return "/".join(parts[:2]) if parts[0] in ("apps", "dev") else parts[0]


APPS: dict[str, list[Path]] = {}
for _path in sources():
    APPS.setdefault(app_of(_path), []).append(_path)


@pytest.mark.parametrize("app", APPS)
def test_a_background_command_shows_no_window(app):
    open_windows = []
    for path in APPS[app]:
        name = path.relative_to(ROOT).as_posix()
        for function, line in shown(path.read_text(encoding="utf-8")):
            if (name, function) not in LEFT_OUT:
                open_windows.append(f"{name}:{line} {function}()")
    assert not open_windows, f"{app} can show a terminal window. Give creationflags with CREATE_NO_WINDOW: {open_windows}"


def test_what_is_left_out_is_still_there():
    for name, function in LEFT_OUT:
        assert function in {found for found, _line in shown((ROOT / name).read_text(encoding="utf-8"))}, (name, function)


def test_the_check_sees_each_kind_of_call():
    assert shown("def a():\n    subprocess.run(x)\n") == [("a", 2)]
    assert shown("def a(run=subprocess.run):\n    run(x)\n") == [("a", 2)]
    assert shown("class A:\n def __init__(self, run=subprocess.run): self.run = run\n def b(self): self.run(x)") == [("b", 3)]
    assert shown("os.system(x)") == [("", 1)]
    assert not shown("def a(run=subprocess.run):\n    run(x, creationflags=NO_WINDOW)\n    subprocess.run(x, **how)\n")
