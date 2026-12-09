# SPDX-License-Identifier: GPL-3.0-or-later
"""What is behind the Warnings, Errors and Hints boxes: the lines and hints of each test the box counts.

For every test a box counts (its newest result), the report of that result is parsed with the same parser as a live
run, and the WARNING, ERROR and INFO lines and the hints of that test are shown. Reports are read only when a box is
clicked, once per file."""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QTextBrowser, QVBoxLayout, QWidget

from bc250_core.platform import private
from bc250_core.text import window_title
from bc250_core.theme import muted
from bc250_core.widgets import current_theme, hint_label

from . import APP_NAME
from .catalog import TESTS
from .runner import ERROR, INFO, WARNING
from .widgets import LINE_COLORS, STATE_LABEL

MAX_LOG_BYTES = 4 * 1024 * 1024

KINDS = {
    # kind: (title, statuses whose tests are listed, line levels shown, include the hints of every test)
    "warnings": ("Warnings", {WARNING}, {WARNING}, False),
    "errors": ("Errors", {ERROR}, {ERROR}, False),
    "hints": ("Hints", set(), set(), True),
}
LEVEL_WORD = {ERROR: "ERROR", WARNING: "WARNING", INFO: "INFO", "hint": "HINT", "note": "NOTE"}


@dataclass
class TestFindings:
    lines: list[tuple[str, str]] = field(default_factory=list)     # (level, text without timestamp and tag)
    hints: list[tuple[str, str]] = field(default_factory=list)     # (severity, text)


@dataclass
class Entry:
    test_id: str
    status: str
    hints: int
    when: str | None
    logs: list[Path]            # candidate files, the first readable one wins


def entries(results: dict[str, tuple[str, int, str, Path]]) -> list[Entry]:
    """The entries of logstore.last_results(): each test's newest status, hints, time and report."""
    return [Entry(t, status, hints, when, [path]) for t, (status, hints, when, path) in results.items() if t in TESTS]


def parse_findings(lines: list[str]) -> dict[str, TestFindings]:
    """Per test: its tagged lines and hints, parsed exactly like a live run."""
    from .runner import _TAG, _TS_PREFIX, TestRunner     # the same parsing rules as the live run

    parser = TestRunner("", elevate=False)
    found: dict[str, TestFindings] = {}

    def on_line(raw: str, level: str, tid: str | None) -> None:
        if tid and level in (ERROR, WARNING, INFO):
            body = _TS_PREFIX.sub("", raw)
            found.setdefault(tid, TestFindings()).lines.append((level, _TAG.sub("", body).strip()))

    parser.line.connect(on_line)
    parser.hint.connect(lambda tid, text, sev: found.setdefault(tid, TestFindings()).hints.append((sev, text)))
    for raw in lines:
        parser._handle_line(raw.rstrip("\r"))
    parser._close_current()
    parser.deleteLater()
    return found


def _read_lines(path: Path) -> list[str] | None:
    try:
        with path.open("rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - MAX_LOG_BYTES))
            return fh.read().decode("utf-8-sig", errors="replace").splitlines()
    except OSError:
        return None


def _tests(n: int) -> str:
    return f"{n} test" if n == 1 else f"{n} tests"


def render(kind: str, items: list[Entry]) -> tuple[str, int]:
    """(HTML, number of tests listed) for the dialog. All text from reports is escaped."""
    title, statuses, levels, all_hints = KINDS[kind]
    gray = muted(current_theme())
    cache: dict[Path, dict[str, TestFindings] | None] = {}

    def findings_for(e: Entry) -> tuple[TestFindings | None, Path | None]:
        for path in e.logs:
            if path not in cache:
                lines = _read_lines(path)
                cache[path] = parse_findings(lines) if lines is not None else None
            if cache[path] is not None:
                return cache[path].get(e.test_id, TestFindings()), path
        return None, None

    shown = [e for e in items if e.status in statuses or (all_hints and e.hints)]
    shown.sort(key=lambda e: (e.status not in statuses, e.test_id))
    if not shown:
        return f"<p style='color:{gray};'>No {title.lower()} in the newest results.</p>", 0
    parts: list[str] = []
    for e in shown:
        test = TESTS.get(e.test_id)
        name = html.escape(test.name if test else "?")
        color = LINE_COLORS.get(e.status, gray)
        when = f" · {html.escape(e.when[:16])}" if e.when else ""
        parts.append(
            f"<h3 style='margin-bottom:2px;'><a href='test:{e.test_id}' style='color:{color}; text-decoration:none;'>"
            f"[{e.test_id}] {name}</a> <span style='font-size:small; font-weight:normal; color:{gray};'>"
            f"{html.escape(STATE_LABEL.get(e.status) or e.status)}{when}</span></h3>")
        f, path = findings_for(e)
        if f is None:
            parts.append(f"<p style='color:{gray};'>The report of this result is gone. "
                         "Run the test again to see the details.</p>")
            continue
        lines = [(lvl, txt) for lvl, txt in f.lines if lvl in levels and e.status in statuses]
        hints = f.hints if (all_hints or e.status in statuses) else []
        rows = [f"<li><span style='color:{LINE_COLORS[lvl]}; font-weight:600;'>{LEVEL_WORD[lvl]}</span> "
                f"{html.escape(txt)}</li>" for lvl, txt in lines]
        rows += [f"<li><span style='color:{LINE_COLORS['note' if sev == 'note' else 'hint']}; font-weight:600;'>"
                 f"{LEVEL_WORD['note' if sev == 'note' else 'hint']}</span> {html.escape(txt)}</li>"
                 for sev, txt in hints]
        if not rows:
            rows = [f"<li style='color:{gray};'>No details in the report.</li>"]
        parts.append("<ul style='margin-top:0;'>" + "".join(rows) + "</ul>")
        parts.append(f"<p style='color:{gray}; font-size:small; margin-top:-6px;'>From "
                     f"{html.escape(private(path))} · <a href='log:{e.test_id}:{quote(str(path))}' "
                     f"style='color:{LINE_COLORS['hint']};'>Show in the report</a></p>")
    return "".join(parts), len(shown)


class FindingsDialog(QDialog):
    """The warnings, errors or hints behind a box; a test's name opens its page."""

    open_test = pyqtSignal(str)
    open_log = pyqtSignal(str, str)     # report path, test id

    def __init__(self, kind: str, items: list[Entry], parent: QWidget | None = None):
        super().__init__(parent)
        title = KINDS[kind][0]
        self.setWindowTitle(window_title(title, APP_NAME))
        self.resize(820, 600)
        layout = QVBoxLayout(self)
        body, count = render(kind, items)
        self.head = QLabel(f"<b>{title}</b> in {_tests(count)}")
        layout.addWidget(self.head)
        layout.addWidget(hint_label("From the newest result of each test. A test's name opens its page."))
        self.view = QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.setHtml(body)
        self.view.anchorClicked.connect(self._link)
        layout.addWidget(self.view, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        layout.addLayout(row)

    def _link(self, url: QUrl) -> None:
        text = url.toString()
        if text.startswith("test:") and text[5:] in TESTS:
            self.open_test.emit(text[5:])
            self.accept()
        elif text.startswith("log:"):
            test_id, _, path = text[4:].partition(":")
            self.open_log.emit(unquote(path), test_id)
