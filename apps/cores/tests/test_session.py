# SPDX-License-Identifier: GPL-3.0-or-later
"""The window runs the test as a child process: lines for people and "@@" events arrive apart, the answers reach the
test's questions, Stop puts the stop file in the test's folder, and the exit code comes back. A small Python program
stands in for the test here."""

from __future__ import annotations

import sys

from PyQt6.QtCore import QEventLoop, QTimer

from core_unlock import session as session_module
from core_unlock.session import ScriptSession

FAKE = r"""
import os, sys, time
from pathlib import Path
print("plain line")
print("@@ phase load")
print("gui=" + os.environ.get("BC250_GUI", ""))
print("@@ ask crash")
answer = sys.stdin.readline().strip()
print("answer=" + answer)
print("ünïcode")
sys.stdout.write("no newline at the end")
sys.exit(3)
"""

SLOW = r"""
import sys, time
from pathlib import Path
stop = Path(sys.argv[1]) / "stop"
print("started")
for _ in range(300):
    if stop.is_file():
        print("stopped")
        sys.exit(130)
    time.sleep(0.1)
"""


def fake(monkeypatch, code: str, *extra: str) -> None:
    monkeypatch.setattr(session_module, "command", lambda args: [sys.executable, "-u", "-c", code, *extra, *args])


def run(session: ScriptSession, args: list[str], timeout_ms: int = 15000) -> list[int]:
    codes = []
    loop = QEventLoop()
    session.finished.connect(lambda code: (codes.append(code), loop.quit()))
    session.start(args)
    QTimer.singleShot(timeout_ms, loop.quit)
    loop.exec()
    return codes


def test_a_session(qapp, tmp_path, monkeypatch):
    fake(monkeypatch, FAKE)
    session = ScriptSession(folder=tmp_path)
    lines, events = [], []
    session.line.connect(lines.append)
    session.notice.connect(events.append)
    session.notice.connect(lambda e: e[0] == "ask" and session.send("n"))
    codes = run(session, [])
    assert codes == [3] and not session.busy
    assert lines == ["plain line", "gui=1", "answer=n", "ünïcode", "no newline at the end"]
    assert events == [["phase", "load"], ["ask", "crash"]]


def test_stop_ends_the_test_through_its_stop_file(qapp, tmp_path, monkeypatch):
    fake(monkeypatch, SLOW, str(tmp_path))
    session = ScriptSession(folder=tmp_path)
    lines = []
    session.line.connect(lines.append)
    session.line.connect(lambda line: line == "started" and session.stop())
    codes = run(session, [])
    assert codes == [130] and lines == ["started", "stopped"]
    assert not (tmp_path / "stop").exists()                 # gone once the test ended


def test_the_command_runs_this_app_with_bisect():
    argv = session_module.command(["-t", "60"])
    assert argv[-3:] == ["--bisect", "-t", "60"] and "core_unlock.__main__" in argv[-4]


def test_the_real_test_answers_through_the_pipes(qapp, tmp_path):
    """pythonw has no console of its own: its output still reaches the window through the pipes."""
    session = ScriptSession(folder=tmp_path)
    lines = []
    session.line.connect(lines.append)
    assert run(session, ["--version"]) == [0]
    assert len(lines) == 1 and lines[0].startswith("Win Core Unlock test ")
