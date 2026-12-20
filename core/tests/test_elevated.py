# SPDX-License-Identifier: GPL-3.0-or-later
"""The second copy of an app that runs as administrator: its command, and how the window hears of its end. Nothing here
asks Windows for an administrator."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from PyQt6.QtTest import QSignalSpy

from bc250_core import elevated


class Process:
    def __init__(self, *codes):
        self.codes = list(codes)

    def poll(self):
        return self.codes.pop(0)


def test_the_command_finds_the_package_and_core(tmp_path, monkeypatch):
    package = tmp_path / "some_app"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "__main__.py").write_text("import sys, bc250_core\ndef main():\n    return int(sys.argv[2])\n")
    argv = elevated.command("some_app", tmp_path, "--do", "7")
    argv[0] = sys.executable
    assert subprocess.run(argv, cwd=tmp_path).returncode == 7
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert elevated.command("some_app", tmp_path, "--do", "7") == [sys.executable, "--do", "7"]


def test_it_tells_the_exit_code(qapp):
    seen = []
    runner = elevated.Runner(launch=lambda argv: seen.append(argv) or Process(None, 3))
    spy = QSignalSpy(runner.ended)
    runner.start(["program", "1"])
    assert runner.busy
    with pytest.raises(RuntimeError):
        runner.start(["program", "2"])
    assert spy.wait(5000) and list(spy[0]) == [3] and seen == [["program", "1"]] and not runner.busy


@pytest.mark.parametrize("error, signal", [(elevated.Declined(), "declined"), (OSError(5, "No"), "failed")])
def test_a_no_and_a_failure_are_told_apart(qapp, error, signal):
    def launch(_argv):
        raise error

    runner = elevated.Runner(launch=launch)
    spy = QSignalSpy(getattr(runner, signal))
    runner.start(["program"])
    assert spy.wait(5000) and list(spy[0]) == (["No"] if signal == "failed" else []) and not runner.busy
