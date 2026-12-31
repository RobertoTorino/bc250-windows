# SPDX-License-Identifier: GPL-3.0-or-later
"""Every app, the portal and the dev apps write a log (owner, 27-12-2026: "a new test if logs are enabled in the app").
core's create_app() switches it on, so an app only has to start through it and to leave the error hooks alone. The first
test reads the code of each app; the second starts the log of each one and looks for its first line, an error in a slot,
a pressed button, an error in a thread and its last line. Another reads every except for all errors: it writes what it
caught, or its comment says why not with "silent:"."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = [ROOT / "portal", *sorted((ROOT / "apps").iterdir()), *sorted((ROOT / "dev").iterdir())]
HOOKS = {"excepthook", "unraisablehook"}

STARTS = """
import importlib, json, os, sys, threading
sys.path[:0] = json.loads(sys.argv[1])
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QPushButton
from bc250_core import applog
from bc250_core.app import create_app, exec_app

def broken():
    raise AttributeError("in a slot")

def broken_thread():
    raise TypeError("in a thread")

logs = {}
quiet = sys.excepthook, threading.excepthook
for package in json.loads(sys.argv[2]):
    sys.excepthook, threading.excepthook = (lambda *a: None), (lambda *a: None)
    info = importlib.import_module(package).INFO
    app = create_app(info)
    QTimer.singleShot(0, broken)
    button = QPushButton("Refresh")
    button.show()
    button.click()
    button.close()
    thread = threading.Thread(target=broken_thread, name="reader")
    thread.start(); thread.join()
    QTimer.singleShot(30, app.quit)
    exec_app(app)
    path = applog.log_file(info.app_id)
    logs[package] = [f"{info.name} {info.version}", path.read_text(encoding="utf-8") if path.is_file() else ""]
print(json.dumps(logs))
sys.stdout.flush()
os._exit(0)
"""


def package_of(folder: Path) -> Path | None:
    """The app's package: the folder with a __main__.py that has an INFO in its __init__.py."""
    for init in sorted(folder.glob("*/__init__.py")):
        if (init.parent / "__main__.py").is_file() and "\nINFO = " in init.read_text(encoding="utf-8"):
            return init.parent
    return None


PACKAGES = [found for folder in FOLDERS if folder.is_dir() and (found := package_of(folder))]


def test_every_app_is_looked_at():
    missing = [f.name for f in FOLDERS if (f / "VERSION").is_file() and package_of(f) is None]
    assert not missing and len(PACKAGES) > 30


@pytest.mark.parametrize("package", PACKAGES, ids=lambda p: p.parent.name)
def test_it_starts_through_core(package):
    main = (package / "__main__.py").read_text(encoding="utf-8")
    assert "create_app(" in main and "exec_app(" in main or "run_app(" in main, \
        f"{package.name} does not start with core's create_app() and exec_app(), so it has no log"
    for path in package.rglob("*.py"):
        code = path.read_text(encoding="utf-8")
        around = {"qInstallMessageHandler"} if "applog.setup(" in code else {"qInstallMessageHandler", "QApplication"}
        for node in ast.walk(ast.parse(code)):
            targets = node.targets if isinstance(node, ast.Assign) else []
            names = {n.attr for target in targets for n in ast.walk(target) if isinstance(n, ast.Attribute)}
            assert not names & HOOKS, \
                f"{path.relative_to(ROOT)}:{node.lineno} replaces an error hook: use core's applog.on_error()"
            called = node.func if isinstance(node, ast.Call) else None
            assert getattr(called, "id", getattr(called, "attr", "")) not in around, \
                f"{path.relative_to(ROOT)}:{node.lineno} goes around core's create_app()"


@pytest.mark.parametrize("key", ["clb", "consoles", "sftp"])
def test_an_app_with_accounts_or_hosts_keeps_its_messages_out(key):
    """Their messages can hold an account, a code, a host or a user: core does not write those by itself."""
    init = (package_of(ROOT / "apps" / key) / "__init__.py").read_text(encoding="utf-8")
    assert "private_messages=True" in init, f"{key} writes its window's messages in the log"


def drops(handler: ast.ExceptHandler) -> bool:
    """Whether an except catches every error and does nothing with what it caught."""
    caught = {n.id for n in ast.walk(handler.type) if isinstance(n, ast.Name)} if handler.type else {"Exception"}
    if not caught & {"Exception", "BaseException"}:
        return False
    body = [node for line in handler.body for node in ast.walk(line)]
    used = {node.id for node in body if isinstance(node, ast.Name)} | \
        {node.attr for node in body if isinstance(node, ast.Attribute)}
    return not any(isinstance(node, ast.Raise) for node in body) and \
        not used & {handler.name, "log", "exception", "print_exc", "format_exc"}


def test_no_error_is_dropped_without_a_word():
    """Owner, 31-12-2026: a real fault hid behind an except for everything."""
    silent = []
    for folder in (ROOT / "core" / "bc250_core", *(p for p in PACKAGES if p.parents[1].name != "dev")):
        for path in folder.rglob("*.py"):
            code = path.read_text(encoding="utf-8")
            lines = code.splitlines()
            silent += [f"{path.relative_to(ROOT)}:{node.lineno}" for node in ast.walk(ast.parse(code))
                       if isinstance(node, ast.ExceptHandler) and drops(node)
                       and "silent:" not in lines[node.lineno - 1]]
    assert not silent, f"write the error with applog, or say why not with silent: in the comment: {silent}"


@pytest.fixture(scope="module")
def logs(tmp_path_factory) -> dict[str, list[str]]:
    home = tmp_path_factory.mktemp("logs")
    env = os.environ | {"LOCALAPPDATA": str(home / "Local"), "APPDATA": str(home / "Roaming"),
                        "QT_QPA_PLATFORM": "offscreen"}
    paths = [str(ROOT / "core"), *(str(p.parent) for p in PACKAGES)]
    done = subprocess.run([sys.executable, "-c", STARTS, json.dumps(paths), json.dumps([p.name for p in PACKAGES])],
                          env=env, cwd=home, capture_output=True, text=True, encoding="utf-8", timeout=100)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout.splitlines()[-1])


@pytest.mark.parametrize("package", PACKAGES, ids=lambda p: p.parent.name)
def test_it_writes_its_log(package, logs):
    name, text = logs[package.name]
    lines = text.splitlines()
    assert lines and f" | START | {name} started. Core " in lines[0], f"{package.name} writes no first line"
    assert text.count(" | ACTION | Pressed: Refresh\n") == 1, "a button that is pressed is not in the log"
    assert " | RESULT | Uncaught error\n" in text and "AttributeError: in a slot" in text, "an error in a slot is lost"
    assert " | RESULT | Uncaught error in reader\n" in text and "TypeError: in a thread" in text, "a thread's error is lost"
    assert all(" Logwatch | " in line for line in lines if line[2:3] == "-" and line[5:6] == "-"), "a line without its tags"
    assert lines[-1].endswith(" | END | Closed."), f"{package.name} writes no last line"
