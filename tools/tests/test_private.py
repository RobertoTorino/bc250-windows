# SPDX-License-Identifier: GPL-3.0-or-later
"""No user name on the screen or in a log (owner, 29-10-2026): a window shows a path through core's platform.private(),
and an app's log is set up with private=True. The check goes by names: a value called path, folder, dir, file or exe
(or ending in _path and so on) that a label, a tooltip, a message or a status line shows."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = ("core", "apps", "portal", "dev")
SKIPPED = {"tests", "build", "dist", "site", "node_modules", "__pycache__"}
A_PATH = re.compile(r"(^|_)(path|folder|dir|file|exe)s?$")
SHOWS = {"QLabel", "hint_label", "setText", "setToolTip", "setPlainText", "appendPlainText", "showMessage",
         "QTableWidgetItem"}
BOXES = {"information", "warning", "critical", "question"}
PASSES_ON = {"str", "escape", "_e", "plain_tooltip", "fspath"}       # they give the path on as it is
FIELD = "an input field: the app reads the path back from it"
LEFT_OUT = {                                    # the file and the function of the call: the reason
    ("apps/sftp/sftp_tools/settings_dialog.py", "_browse"): FIELD,
    ("apps/shadps4/shadps4_manager/extract_dialog.py", "open_pkg"): FIELD,
    ("apps/shadps4/shadps4_manager/extract_dialog.py", "on_browse_output"): FIELD,
    ("apps/shadps4/shadps4_manager/extract_dialog.py", "on_rename_pkg_to_content_id"): FIELD,
    ("apps/upscaler/upscaler/main_window.py", "_browse_dlss"): FIELD,
    ("apps/upscaler/upscaler/pages.py", "set_game_path"): FIELD,
    ("apps/sftp/sftp_tools/client_tab.py", "_show_remote_entries"): "a folder on the other machine",
    ("apps/sftp/sftp_tools/client_tab.py", "open_remote_directory"): "a folder on the other machine",
    ("dev/nrt/nexus_release_tool/main_window.py", "remove"): "a path inside the checkout",
    ("dev/textcheck/nexus_text_check/main_window.py", "_fill"): "a path inside the checkout",
    ("dev/garbage/nexus_garbage_remover/main_window.py", "_show"): "a number of files",
    ("dev/nrt/nexus_release_tool/release_page.py", "show_state"): "a number of files",
}


def _name(node: ast.AST) -> str:
    return node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")


def _paths(node: ast.AST | None, known: frozenset[str] = frozenset()) -> bool:
    """Whether the text *node* gives has a path in it that private() did not mask."""
    if isinstance(node, (ast.Name, ast.Attribute)):
        return bool(A_PATH.search(_name(node))) or (isinstance(node, ast.Name) and node.id in known)
    if isinstance(node, ast.JoinedStr):
        return any(_paths(value.value, known) for value in node.values if isinstance(value, ast.FormattedValue))
    if isinstance(node, ast.BinOp):
        return _paths(node.left, known) or _paths(node.right, known)
    if isinstance(node, ast.IfExp):
        return _paths(node.body, known) or _paths(node.orelse, known)
    if isinstance(node, (ast.GeneratorExp, ast.ListComp)):
        more = {loop.target.id for loop in node.generators
                if isinstance(loop.target, ast.Name) and _paths(loop.iter, known)}
        return _paths(node.elt, known | more)
    if isinstance(node, ast.Call):
        called = _name(node.func)
        if called in PASSES_ON or called in ("join", "format"):
            return any(_paths(value, known) for value in [*node.args, *(word.value for word in node.keywords)])
    return False


def _shows(node: ast.Call) -> bool:
    called = _name(node.func)
    return called in SHOWS or (called in BOXES and isinstance(node.func, ast.Attribute)
                               and _name(node.func.value) == "QMessageBox")


def unmasked(source: str) -> list[tuple[str, int]]:
    """The calls that show a path as it is or log without private=True: the function each is in, and its line."""
    found: list[tuple[str, int]] = []

    def visit(node: ast.AST, function: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = node.name
        elif isinstance(node, ast.Call):
            log = ast.unparse(node.func) == "applog.setup" and not any(
                word.arg == "private" and ast.unparse(word.value) == "True" for word in node.keywords)
            if log or (_shows(node) and any(_paths(value) for value in node.args)):
                found.append((function, node.lineno))
        for child in ast.iter_child_nodes(node):
            visit(child, function)

    visit(ast.parse(source), "")
    return found


def app_of(path: Path) -> str:
    """The app a file belongs to ("apps/benchmark", "dev/nrt"), else "core" or "portal"."""
    parts = path.relative_to(ROOT).parts
    return "/".join(parts[:2]) if parts[0] in ("apps", "dev") else parts[0]


APPS: dict[str, list[Path]] = {}
for _folder in FOLDERS:
    for _path in sorted((ROOT / _folder).rglob("*.py")):
        if not any(part in SKIPPED or part.startswith(".") for part in _path.relative_to(ROOT).parts):
            APPS.setdefault(app_of(_path), []).append(_path)


@pytest.mark.parametrize("app", APPS)
def test_no_user_name_on_the_screen_or_in_a_log(app):
    shown = []
    for path in APPS[app]:
        name = path.relative_to(ROOT).as_posix()
        shown += [f"{name}:{line} {function}()" for function, line in unmasked(path.read_text(encoding="utf-8"))
                  if (name, function) not in LEFT_OUT]
    assert not shown, f"{app} can show the user's name. Use platform.private(), or private=True for the log: {shown}"


def test_what_is_left_out_is_still_there():
    for name, function in LEFT_OUT:
        assert function in {found for found, _line in unmasked((ROOT / name).read_text(encoding="utf-8"))}, (name, function)


def test_the_check_sees_a_path_and_a_log():
    assert unmasked('label.setText(f"No cards in {self.folder}")') == [("", 1)]
    assert unmasked('QMessageBox.warning(self, "Save", "{0} is gone".format(dlss_file))') == [("", 1)]
    assert unmasked('label.setToolTip(", ".join(str(f) for f in self.game_folders))') == [("", 1)]
    assert unmasked("applog.setup(APP_ID)") == [("", 1)]
    assert not unmasked('label.setText(f"No cards in {private(self.folder)}")')
    assert not unmasked("label.setText(profile.name)")
    assert not unmasked("applog.setup(APP_ID, private=True)")
