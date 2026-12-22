# SPDX-License-Identifier: GPL-3.0-or-later
"""The window's own parts, built on core's full/pages.py: a value that opens what is behind it, a button framed in its
test's state, the run's output and hints, a table to read from the couch, and the reports dialog."""

from __future__ import annotations

import html
from collections.abc import Sequence
from pathlib import Path

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPen, QSyntaxHighlighter, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit,
    QPushButton, QSplitter, QTableWidget, QVBoxLayout, QWidget,
)

from bc250_core.full import design
from bc250_core.full.pages import ActionButton, Output, ValueBox
from bc250_core.platform import private
from bc250_core.text import window_title
from bc250_core.theme import BLUE, GREEN, GREY, ORANGE, YELLOW, muted, ring
from bc250_core.widgets import accent, current_theme

from . import APP_NAME
from .catalog import TESTS, TestDef
from .logstore import list_logs, read_for_view
from .runner import ERROR, IDLE, INFO, RUNNING, SUCCESS, WARNING, line_level, reports_dir

# A state is the frame of its button. Running is yellow so it is never confused with a
# failed (orange) test.
STATE_COLORS = {IDLE: GREY, RUNNING: YELLOW, SUCCESS: GREEN, WARNING: ORANGE, ERROR: ORANGE, INFO: BLUE}
LINE_COLORS = {
    SUCCESS: "#81c784", INFO: "#64b5f6", WARNING: "#ffb74d", ERROR: "#ffb74d",      # no red: our orange (owner, 05-12-2026)
    "hint": "#ce93d8", "note": "#90a4ae", "header": "#ffffff",
}
STATE_LABEL = {IDLE: "", RUNNING: "running…", SUCCESS: "OK", WARNING: "warning", ERROR: "error", INFO: "info"}
STATE_WORD = {IDLE: "Not run", RUNNING: "Running", SUCCESS: "Passed", WARNING: "Warning", ERROR: "Error",
              INFO: "Information"}
MAX_LINES = 20000


def _frame(widget: QWidget, color: str, width: int, radius: float) -> None:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(color), width))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(QRectF(widget.rect()).adjusted(3, 3, -3, -3), radius, radius)


class ValueButton(ActionButton):
    """A ValueBox that opens what is behind its value."""

    def __init__(self, caption: str, tooltip: str = "") -> None:
        self.value, self.color = "—", None
        super().__init__(caption, caption, tooltip)
        self.setAccessibleName(caption)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(design.VALUE_H * scale))

    def set_value(self, text: str, tooltip: str = "", color: str | None = None) -> None:
        self.setToolTip(tooltip)
        if (text, color) != (self.value, self.color):
            self.value, self.color = text, color
            self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        ValueBox.paintEvent(self, event)
        if self.hasFocus() or self.underMouse():
            _frame(self, accent(), 4 if self.hasFocus() else 2, design.BOX_RADIUS * self.scale)


class StateButton(ActionButton):
    """An action framed in the color of its state, *high* px at full size."""

    HIGH = design.ACTION_H

    def __init__(self, word: str, caption: str, tooltip: str = "") -> None:
        self.color: str | None = None
        super().__init__(word, caption, tooltip)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(self.HIGH * scale))

    def show_state(self, caption: str, color: str | None) -> None:
        if (caption, color) != (self.caption, self.color):
            self.caption, self.color = caption, color
            self.setAccessibleName(f"{self.text()}, {caption}")
            self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().paintEvent(event)
        if self.color and not self.hasFocus():
            _frame(self, self.color, 3, design.SYMBOL_RADIUS * self.scale)


class CategoryButton(StateButton):
    HIGH = design.VALUE_H


class TestButton(StateButton):
    """A test: its name, its number and its newest result. A press runs it."""

    HIGH = 124
    run_requested = pyqtSignal(str)

    def __init__(self, test: TestDef) -> None:
        super().__init__(test.name, test.id, test.checks)
        self.test, self.state = test, IDLE
        self.clicked.connect(lambda: self.run_requested.emit(self.test.id))
        self.set_state(IDLE)

    def set_last_result(self, state: str, when: str | None) -> None:
        """A result of an earlier run, with its date in the tooltip."""
        self.set_state(state)
        if when and state != IDLE:
            self.setToolTip(f"{self.test.checks}\n\nLast result: {STATE_WORD[state].lower()} ({when})")

    def set_state(self, state: str) -> None:
        self.state = state
        self.setToolTip(self.test.checks)
        self.show_state(f"{self.test.id}   {STATE_WORD[state]}", None if state == IDLE else STATE_COLORS[state])


class RunOutput(Output):
    """What a run prints, each line in the color of its level."""

    def __init__(self, placeholder: str) -> None:
        super().__init__(placeholder)
        self.setMaximumBlockCount(MAX_LINES)

    def append_line(self, text: str, level: str = "") -> None:
        self.appendHtml(_line_html(text, level))
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())


class Hints(Output):
    """The advice of a run, under the name of the test that gave it."""

    def __init__(self) -> None:
        super().__init__("Hints appear here.")
        self.given: list[tuple[str, str, str]] = []

    def add_hint(self, test_id: str, text: str, severity: str) -> None:
        if not self.given or self.given[-1][0] != test_id:
            if self.given:
                self.appendPlainText("")
            self.appendHtml(_line_html(f"{test_id}  {TESTS[test_id].name if test_id in TESTS else ''}", "header"))
        self.given.append((test_id, text, severity))
        color = LINE_COLORS["hint" if severity in (WARNING, ERROR) else "note"]
        self.appendHtml(f'<span style="color:{color};">{html.escape(text)}</span>')
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())

    def clear(self) -> None:
        self.given = []
        super().clear()


def _line_html(text: str, level: str) -> str:
    safe = html.escape(text).replace(" ", "&nbsp;") or "&nbsp;"
    color = LINE_COLORS.get(level)
    if not color:
        return safe
    return f'<span style="color:{color};{"font-weight:600;" if level == "header" else ""}">{safe}</span>'


def _mix(a: str, b: str, share: float) -> str:
    first, second = QColor(a), QColor(b)
    return QColor(*(round(x + (y - x) * share) for x, y in ((first.red(), second.red()), (first.green(), second.green()),
                                                            (first.blue(), second.blue())))).name()


class Table(QTableWidget):
    """Rows to choose from with the mouse, the arrow keys or a controller. At its edges the focus leaves it."""

    moved = pyqtSignal(str)

    def __init__(self, columns: Sequence[str], wide: int, several: bool = False) -> None:
        """Column *wide* takes the width that is left. *several*: more than one row can be chosen."""
        super().__init__(0, len(columns))
        self.setHorizontalHeaderLabels(list(columns))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        mode = QAbstractItemView.SelectionMode
        self.setSelectionMode(mode.ExtendedSelection if several else mode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setShowGrid(False)
        self.setTabKeyNavigation(False)
        self.verticalHeader().hide()
        header = self.horizontalHeader()
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(wide, QHeaderView.ResizeMode.Stretch)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        theme, font = current_theme(), round(design.OUTPUT_FONT * scale)
        dim = _mix(theme.base, accent(), 0.35)          # a third of the accent, so the theme's text stays readable
        self.setStyleSheet(
            f"QTableWidget {{ outline:0; font-size:{font}px; background:{theme.button_low}; color:{theme.text}; "
            f"border:2px solid {ring(theme)}; border-radius:{round(design.SYMBOL_RADIUS * scale)}px; }}"
            f"QTableWidget:focus {{ border-color:{accent()}; }}"
            f"QTableWidget::item {{ padding:0 {round(12 * scale)}px; }}"
            f"QTableWidget::item:selected {{ background:{dim}; color:{theme.text}; }}"
            f"QHeaderView {{ background:transparent; border:none; font-size:{font}px; font-weight:700; }}"
            f"QHeaderView::section {{ background:transparent; color:{muted(theme)}; border:none; "
            f"font-size:{font}px; font-weight:700; padding:0 {round(12 * scale)}px; }}")
        self.horizontalHeader().setFixedHeight(round(48 * scale))
        self.verticalHeader().setDefaultSectionSize(round(48 * scale))

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        key, row = event.key(), self.currentRow()
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            self.moved.emit("left" if key == Qt.Key.Key_Left else "right")
        elif key == Qt.Key.Key_Up and row <= 0 and event.spontaneous():
            self.moved.emit("up")
        elif key == Qt.Key.Key_Down and row >= self.rowCount() - 1 and event.spontaneous():
            self.moved.emit("down")
        else:
            super().keyPressEvent(event)


class Terminal(QPlainTextEdit):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(20000)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.setStyleSheet(f"QPlainTextEdit {{ background:{current_theme().base}; color:{current_theme().text}; border:1px solid {current_theme().edge}; }}")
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


class LogsDialog(QDialog):
    """The engine's reports on the left, newest first; the selected one on the right, colored as the terminal."""

    def __init__(self, scope: str | list[str] | None = None, parent: QWidget | None = None,
                 files: list[Path] | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title("Reports", APP_NAME))
        self.resize(1100, 680)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Stored in {private(reports_dir())}"))
        split = QSplitter()

        left = QWidget()
        left_col = QVBoxLayout(left)
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.addWidget(QLabel("Newest first"))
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
        split.setSizes([400, 1000])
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
