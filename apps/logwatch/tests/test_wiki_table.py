# SPDX-License-Identifier: GPL-3.0-or-later
"""The wiki page says what Logwatch sees and what it leaves out (owner, 29-12-2026). A finding stands on it only once it was
recorded at least twice on a real board. Until then it stands in NOT_PROVEN, and in issue 325."""

from __future__ import annotations

import ast
from pathlib import Path

from logwatch_manager import ROOT, sources
from logwatch_manager.known_logs import FILES, KNOWN, WINDOWS

PAGE = (Path(ROOT).parents[1] / "docs" / "apps" / "logwatch.md").read_text(encoding="utf-8")
FINDING = {"Finding": 2, "Record": 5, "own": 4, "write": 3}             # which argument of a call is the finding's text


NOT_PROVEN = {
    "A Bluetooth device dropped out", "A new log is not read", "A runtime it needs is missing", "A test failed",
    "An installer failed with code", "Ended with error", "GPU timeout, the driver recovered", "Missing DLL",
    "The GPU clock stays low under load", "The board stopped without a normal shutdown", "The chip is too hot",
    "The drive reported an error", "The file system is damaged", "The hardware reported an error", "The memory is almost full",
    "The restart hung before the sbl, or waited in the BIOS", "The screen has another description", "The service stopped by itself", "The start",
    "Windows did not install a driver"}


def texts(node):
    """The fixed beginning of each text an argument can be."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    elif isinstance(node, ast.JoinedStr) and isinstance(node.values[0], ast.Constant):
        yield node.values[0].value.rstrip(" :(")
    elif isinstance(node, ast.IfExp):
        yield from texts(node.body)
        yield from texts(node.orelse)
    elif isinstance(node, ast.Subscript):
        yield from texts(node.value)


def findings():
    for path in (Path(ROOT) / "logwatch_manager").glob("*.py"):
        for call in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(call, ast.Call):
                name = getattr(call.func, "id", getattr(call.func, "attr", ""))
                if name in FINDING and len(call.args) > FINDING[name]:
                    yield from (text for text in texts(call.args[FINDING[name]]) if text)


def test_every_finding_is_on_the_page_or_waits_for_proof():
    found = set(findings()) | set(sources.Limits.FINDINGS.values())
    assert len(found) > 15
    table = PAGE.partition("### What you find when")[2].partition("### What is left out")[0]
    assert sorted(text for text in found if text not in table) == sorted(NOT_PROVEN)


def test_every_reason_to_leave_a_log_out_is_on_the_page():
    table = PAGE.partition("### What is left out")[2].partition("\n## ")[0]
    assert sorted({known.why for known in KNOWN if known.kind in (FILES, WINDOWS) and not known.read and known.why not in table}) == []
