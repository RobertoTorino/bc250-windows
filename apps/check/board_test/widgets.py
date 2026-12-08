# SPDX-License-Identifier: GPL-3.0-or-later
"""Reusable widgets: test buttons, terminal, hints panel and the reports dialog."""

from __future__ import annotations

import html
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QIcon, QSyntaxHighlighter, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QSplitter, QStyle,
    QVBoxLayout, QWidget,
)

from bc250_core.platform import private
from bc250_core.text import window_title
from bc250_core.theme import BLUE, GREEN, GREY, ORANGE, OUTLINE, THEME, YELLOW, surface_style

from . import APP_NAME
from .catalog import TestDef
from .logstore import list_logs, read_for_view
from .runner import ERROR, IDLE, INFO, RUNNING, SUCCESS, WARNING, line_level, reports_dir

# A state is the left edge of the button on the theme's surface. Running is yellow so it is never confused with a
# failed (orange) test.
STATE_COLORS = {IDLE: GREY, RUNNING: YELLOW, SUCCESS: GREEN, WARNING: ORANGE, ERROR: ORANGE, INFO: BLUE}
LINE_COLORS = {
    SUCCESS: "#81c784", INFO: "#64b5f6", WARNING: "#ffb74d", ERROR: "#ffb74d",      # no red: our orange (owner, 05-12-2026)
    "hint": "#ce93d8", "note": "#90a4ae", "header": "#ffffff",
}
STATE_LABEL = {IDLE: "", RUNNING: "running…", SUCCESS: "OK", WARNING: "warning", ERROR: "error", INFO: "info"}


class TestButton(QPushButton):
    run_requested = pyqtSignal(str)

    def __init__(self, test: TestDef, parent: QWidget | None = None):
        super().__init__(parent)
        self.test = test
        self.state = IDLE
        self.setToolTip(test.checks)
        self.setMinimumHeight(48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(lambda: self.run_requested.emit(self.test.id))
        self.set_state(IDLE)

    def set_last_result(self, state: str, when: str | None) -> None:
        """Show a result of an earlier run with its date in the tooltip."""
        self.set_state(state)
        last = f"\n\nLast result: {STATE_LABEL[state] or 'not run'} ({when})" if when and state != IDLE else ""
        self.setToolTip(self.test.checks + last)

    def set_state(self, state: str) -> None:
        if state in (RUNNING, IDLE):
            self.setToolTip(self.test.checks)
        self.state = state
        suffix = f"   [{STATE_LABEL[state]}]" if STATE_LABEL[state] else ""
        self.setText(f"{self.test.id}  {self.test.name}{suffix}")
        edge = None if state == IDLE else STATE_COLORS[state]
        self.setStyleSheet(
            surface_style(edge, "QPushButton", 6)
            + "QPushButton { padding:6px 12px; text-align:left; font-weight:600; }"
            f"QPushButton:hover {{ border-color:{OUTLINE}; }}"
            f"QPushButton:disabled {{ color:{THEME.text}; }}"
        )


class Terminal(QPlainTextEdit):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(20000)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.setStyleSheet(f"QPlainTextEdit {{ background:#111418; color:#d0d0d0; border:1px solid {THEME.edge}; }}")
        self.setPlaceholderText("Test output appears here.")

    def append_line(self, text: str, level: str = "") -> None:
        color = LINE_COLORS.get(level)
        safe = html.escape(text).replace(" ", "&nbsp;") or "&nbsp;"
        if color:
            weight = "font-weight:600;" if level == "header" else ""
            safe = f'<span style="color:{color};{weight}">{safe}</span>'
        self.appendHtml(safe)
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())


class LogHighlighter(QSyntaxHighlighter):
    """Colors a stored report like the live terminal: headers, SUCCESS/INFO/WARNING/ERROR, HINT and NOTE lines."""

    def __init__(self, document) -> None:
        super().__init__(document)
        self._formats: dict[str, QTextCharFormat] = {}
        for level, color in LINE_COLORS.items():
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(color))
            if level == "header":
                fmt.setFontWeight(QFont.Weight.DemiBold)
            self._formats[level] = fmt

    def highlightBlock(self, text: str) -> None:  # noqa: N802 (Qt override)
        if fmt := self._formats.get(line_level(text)):
            self.setFormat(0, len(text), fmt)


class HintsPanel(QListWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWordWrap(True)
        self.setAlternatingRowColors(True)
        # Separate the hints clearly: padding, a gap and a divider, else wrapped hints read as one text.
        self.setSpacing(3)
        self.setStyleSheet("QListWidget::item { padding:6px 4px; border-bottom:1px solid palette(midlight); }")
        style = self.style()
        self._icons = {
            "warn": style.standardIcon(QStyle.StandardPixmap.SP_MessageBoxWarning),
            "info": style.standardIcon(QStyle.StandardPixmap.SP_MessageBoxInformation),
        }

    def add_hint(self, test_id: str, text: str, severity: str) -> None:
        icon: QIcon = self._icons["warn" if severity in (WARNING, ERROR) else "info"]
        self.addItem(QListWidgetItem(icon, f"[{test_id}] {text}"))
        self.scrollToBottom()

    def clear_test(self, test_id: str) -> None:
        for row in reversed(range(self.count())):
            if self.item(row).text().startswith(f"[{test_id}] "):
                self.takeItem(row)


class LogsDialog(QDialog):
    """The engine's reports on the left, newest first; the selected one on the right, colored as the terminal."""

    def __init__(self, scope: str | list[str] | None = None, parent: QWidget | None = None,
                 files: list[Path] | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title("reports", APP_NAME))
        self.resize(1100, 680)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Stored in {private(reports_dir())}"))
        split = QSplitter()

        left = QWidget()
        left_col = QVBoxLayout(left)
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.addWidget(QLabel("<b>Runs</b>"))
        self.files = QListWidget()
        left_col.addWidget(self.files, 1)

        self.path_label = QLabel()
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.viewer = Terminal()
        self._highlighter = LogHighlighter(self.viewer.document())
        right = QWidget()
        right_col = QVBoxLayout(right)
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.addWidget(self.path_label)
        right_col.addWidget(self.viewer, 1)

        split.addWidget(left)
        split.addWidget(right)
        split.setSizes([340, 760])
        layout.addWidget(split, 1)

        row = QHBoxLayout()
        self.all_btn = QPushButton("Show all reports")
        self.all_btn.setVisible(scope is not None or files is not None)
        self.all_btn.clicked.connect(lambda: self._populate(None))
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        row.addWidget(self.all_btn)
        row.addStretch(1)
        row.addWidget(close)
        layout.addLayout(row)

        self.files.currentItemChanged.connect(self._show_run)
        self._populate(scope, files)

    def _populate(self, scope: str | list[str] | None, files: list[Path] | None = None) -> None:
        """The reports of scope(s) (None = all), or only the given files."""
        self.files.clear()
        self.viewer.clear()
        for path in (files if files is not None else list_logs(scope)):
            item = QListWidgetItem(path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            self.files.addItem(item)
        if self.files.count():
            self.files.setCurrentRow(0)
        else:
            self.viewer.setPlaceholderText("No reports stored yet.")

    def show_test(self, test_id: str) -> bool:
        """Scroll the shown report so the header of test_id is at the top; False when it is not in the report."""
        found = self.viewer.document().find(f"[TEST {test_id}]")
        if found.isNull():
            return False
        bar = self.viewer.verticalScrollBar()
        bar.setValue(bar.maximum())             # so the header can end up at the top, not at the bottom
        self.viewer.setTextCursor(QTextCursor(found.block()))
        self.viewer.ensureCursorVisible()
        return True

    def _show_run(self, item: QListWidgetItem | None) -> None:
        self.viewer.clear()
        if item is None:
            return
        path = Path(item.data(Qt.ItemDataRole.UserRole))
        self.path_label.setText(private(path))
        self.viewer.setPlainText(read_for_view(path))
