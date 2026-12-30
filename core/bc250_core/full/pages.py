# SPDX-License-Identifier: GPL-3.0-or-later
"""The template of an app's window: the full-screen window (window.py) with one or more pages. A page has its own
symbols at the left, its own contents and its own hint. With more than one page their buttons stand at the right end of
the symbols' line, and LB and RB go from page to page.

A page's contents are its boxes: ValueBox for what the app reads, ActionButton for what it does, Output for what a step
prints, Table for rows to read. rows() lays them out over the whole width and at the window's scale.

The app passes gaming.THEME to create_app(): CU Unlock's black with the suite's amber."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QRect, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (QAbstractButton, QAbstractItemView, QBoxLayout, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                             QSizePolicy, QStackedWidget, QTableWidget, QVBoxLayout, QWidget)

from ..appinfo import AppInfo
from ..theme import muted, ring
from ..widgets import Terminal, accent, current_theme, fixed_family
from . import design, marks
from .view import PageButton, _Focusable, _painter, _tint, surface
from .window import FullWindow

LEGEND = "A / Enter  Choose    ☰  Settings    B / Esc  Close"
LEGEND_PAGES = "A / Enter  Choose    LB / RB  Page    ☰  Settings    B / Esc  Close"


def _two_lines(painter: QPainter, rect: QRect, font: QFont, first: tuple[str, int, str], second: tuple[str, int, str],
               gap: int) -> None:
    """Two centered lines, (text, size in px, color) each; a line too wide for *rect* ends in an ellipsis."""
    large, small = QFont(font), QFont(font)
    large.setPixelSize(first[1])
    large.setBold(True)
    small.setPixelSize(second[1])
    painter.setFont(large)
    high = painter.fontMetrics().height()
    painter.setFont(small)
    low = painter.fontMetrics().height()
    top = rect.top() + (rect.height() - high - gap - low) // 2
    for (text, _size, color), used, y, height in ((first, large, top, high), (second, small, top + high + gap, low)):
        painter.setFont(used)
        painter.setPen(QColor(color))
        line = QRect(rect.left(), y, rect.width(), height)
        painter.drawText(line, Qt.AlignmentFlag.AlignCenter,
                         painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, line.width()))


class ValueBox(QWidget):
    """What the app reads: a large value over its caption. A *color* other than None is the box's frame."""

    def __init__(self, caption: str) -> None:
        super().__init__()
        self.caption, self.value, self.color = caption, "—", None
        self.setAccessibleName(caption)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(design.VALUE_H * scale))

    def set_value(self, text: str, tooltip: str = "", color: str | None = None) -> None:
        self.setToolTip(tooltip)
        if (text, color) != (self.value, self.color):
            self.value, self.color = text, color
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, s, painter = current_theme(), self.scale, _painter(self)
        painter.setPen(QPen(QColor(self.color or ring(theme)), 3 if self.color else 2))
        painter.setBrush(surface(self))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), design.BOX_RADIUS * s, design.BOX_RADIUS * s)
        edge = round(16 * s)
        _two_lines(painter, self.rect().adjusted(edge, 0, -edge, 0), self.font(),
                   (self.value, round(design.VALUE_FONT * s), theme.text),
                   (self.caption, round(design.CAPTION_FONT * s), muted(theme)), round(6 * s))


class ActionButton(_Focusable, QAbstractButton):
    """What the app does: a word over what it works on. Muted while it can do nothing. *kinds* are those of marks.py: such
    a button is filled in the accent color while it can do something, with the symbol of its highest kind."""

    moved = pyqtSignal(str)

    def __init__(self, word: str, caption: str, tooltip: str = "", kinds: Sequence[str] = ()) -> None:
        super().__init__()
        self.caption, self.mark = caption, marks.highest(kinds)
        self.setText(word)
        self.setToolTip(tooltip)
        self.setAccessibleName(f"{word}, {caption}")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(design.ACTION_H * scale))

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, s, painter = current_theme(), self.scale, _painter(self)
        over, marked = self.isEnabled() and self.underMouse(), self.isEnabled() and bool(self.mark)
        place, lit = QRectF(self.rect()).adjusted(3, 3, -3, -3), self.hasFocus() or marked
        painter.setPen(QPen(QColor(accent() if lit else ring(theme)), 4 if self.hasFocus() else 2))
        painter.setBrush(_tint(80 if marked and over else 50) if lit else surface(self, over))
        painter.drawRoundedRect(place, design.SYMBOL_RADIUS * s, design.SYMBOL_RADIUS * s)
        edge = round((design.MARK_LEFT + design.MARK_PX + 6 if marked else 12) * s)
        _two_lines(painter, self.rect().adjusted(edge, 0, -edge, 0), self.font(),
                   (self.text(), round(design.ACTION_FONT * s), theme.text if self.isEnabled() else muted(theme)),
                   (self.caption, round(design.ACTION_CAPTION * s), theme.text if marked else muted(theme)), round(2 * s))
        if marked:
            px = design.MARK_PX * s
            marks.paint(painter, self.mark, QRectF(place.left() + design.MARK_LEFT * s,
                                                   place.bottom() - design.MARK_BOTTOM * s - px, px, px),
                        accent(), design.MARK_LINE * s)


class StateButton(ActionButton):
    """An action framed in the color of its state, *HIGH* px at full size."""

    HIGH = design.ACTION_H

    def __init__(self, word: str, caption: str, tooltip: str = "", kinds: Sequence[str] = ()) -> None:
        self.color: str | None = None
        super().__init__(word, caption, tooltip, kinds)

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
            painter, radius = _painter(self), design.SYMBOL_RADIUS * self.scale
            painter.setPen(QPen(QColor(self.color), 3))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), radius, radius)


class Output(Terminal):
    """What a step prints, at a size to read from the couch."""

    def __init__(self, placeholder: str = "") -> None:
        super().__init__()
        self.setPlaceholderText(placeholder)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def set_scale(self, scale: float) -> None:
        theme = current_theme()
        self.setStyleSheet(f"QPlainTextEdit {{ font-family:'{fixed_family()}'; "
                           f"font-size:{round(design.OUTPUT_FONT * scale)}px; "
                           f"background:qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {theme.button}, "
                           f"stop:1 {theme.button_low}); color:{theme.text}; border:2px solid {ring(theme)}; "
                           f"border-radius:{round(design.SYMBOL_RADIUS * scale)}px; padding:{round(12 * scale)}px; }}")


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


def rows(*lines: Sequence[QWidget], columns: int = 0, rest: QWidget | None = None) -> QWidget:
    """The contents of a page: each of *lines* as a row of equal places over the whole width. Every row has the places
    of the longest one, or *columns*. *rest* gets the height that is left."""
    page = QWidget()
    whole, grid = QVBoxLayout(page), QGridLayout()
    columns = columns or max(len(line) for line in lines)
    for y, line in enumerate(lines):
        for x, widget in enumerate(line):
            grid.addWidget(widget, y, x)
    for x in range(columns):
        grid.setColumnStretch(x, 1)
    whole.setContentsMargins(0, 0, 0, 0)
    whole.addLayout(grid)
    if rest is not None:
        whole.addWidget(rest, 1)
    else:
        whole.addStretch(1)
    return page


class Logo(QWidget):
    """An SVG picture at a height of its own, drawn sharp at every scale."""

    def __init__(self, path: Path | None) -> None:
        super().__init__()
        self.renderer = QSvgRenderer(str(path)) if path else QSvgRenderer()
        self.setVisible(self.renderer.isValid())

    def set_height(self, height: int) -> None:
        size = self.renderer.viewBoxF().size()
        self.setFixedSize(round(height * size.width() / size.height()) if self.renderer.isValid() else 0, height)

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        self.renderer.render(_painter(self), QRectF(self.rect()))


@dataclass(frozen=True)
class Page:
    name: str
    symbols: Sequence[QWidget]          # SymbolButton and InfoSymbol, at the left
    contents: QWidget                   # rows(), or the app's own widget
    hint: str = ""                      # one short line at the bottom


class PagedWindow(FullWindow):
    """An app makes its pages and hands them to set_pages(). What it reads at every look goes in look()."""

    def __init__(self, info: AppInfo, wiki: str, footer: str = "", legend: str = "", logo: Path | None = None,
                 batteries: bool = False) -> None:
        """*footer*: a few words in the accent at the bottom right, such as whose work the app runs on. With a *logo*,
        an SVG file, they stand before it in the text's color."""
        super().__init__(info, wiki, legend or LEGEND, batteries)
        self.own_legend = bool(legend)
        self.pages: list[Page] = []
        self.page = 0
        self.page_buttons: list[PageButton] = []
        self.stack = QStackedWidget()
        self.footer, self.logo = QLabel(footer), Logo(logo)

    def set_pages(self, *pages: Page) -> None:
        self.pages = list(pages)
        if len(pages) > 1:
            self.page_buttons = [PageButton(page.name) for page in pages]
            if not self.own_legend:
                self.keys.setText(LEGEND_PAGES)
        for number, button in enumerate(self.page_buttons):
            button.clicked.connect(lambda _checked=False, number=number: self.open_page(number))
        for page in pages:
            self.stack.addWidget(page.contents)
            for widget in (*page.contents.findChildren(ActionButton), *page.contents.findChildren(Table)):
                widget.moved.connect(self.moved)
        self.build([symbol for page in pages for symbol in page.symbols], self.stack, self.page_buttons)
        # The footer shares the keys' line: as much room at its left keeps the keys in the middle.
        self.whole.removeWidget(self.keys)
        self.bottom, self.balance = QHBoxLayout(), QWidget()
        for widget, stretch in ((self.balance, 0), (self.keys, 1), (self.footer, 0), (self.logo, 0)):
            self.bottom.addWidget(widget, stretch)
        self.whole.addLayout(self.bottom)
        self.open_page(0)

    def open_page(self, number: int) -> None:
        held = self.focusWidget()           # asked before it hides: Qt would hand the focus to the page's button
        self.page = number
        page = self.pages[number]
        for other in self.pages:
            for symbol in other.symbols:
                symbol.setVisible(other is page)
        for index, button in enumerate(self.page_buttons):
            button.set_lit(index == number)
        self.stack.setCurrentIndex(number)
        self.hint = page.hint
        self.say("")
        if self.isVisible() and (held is None or not held.isVisible()):
            self.first().setFocus()

    def step_page(self, step: int) -> None:
        """LB and RB (core's exit_keys)."""
        if len(self.pages) > 1:
            self.open_page((self.page + step) % len(self.pages))

    def first(self) -> QWidget:
        """The first symbol of the open page that can do something."""
        found = [symbol for symbol in self.pages[self.page].symbols if symbol.isEnabled()]
        return found[0] if found else self.menu_button

    def rescale(self, px: Callable[[int], int]) -> None:
        for page in self.pages:
            for widget in page.contents.findChildren(QWidget):
                if isinstance(widget, ValueBox | ActionButton | Output | Table):
                    widget.set_scale(self.scale)
            for layout in (page.contents.layout(), *page.contents.findChildren(QGridLayout)):
                if isinstance(layout, QBoxLayout | QGridLayout):
                    layout.setSpacing(px(design.GAP))
            if page.contents.layout() is not None:
                page.contents.layout().setContentsMargins(0, px(design.PAGE_TOP), 0, 0)
        drawn = self.logo.renderer.isValid()
        size, color = (design.LOGO_FONT, current_theme().text) if drawn else (design.FOOTER_FONT, accent())
        self.footer.setStyleSheet(f"font-size:{px(size)}px; font-weight:700; color:{color}; "
                                  f"padding-right:{px(8) if drawn else 0}px;")
        self.footer.ensurePolished()
        self.bottom.setSpacing(0)
        self.logo.set_height(px(design.LOGO_H) if drawn else 0)
        self.balance.setFixedWidth((self.footer.sizeHint().width() if self.footer.text() else 0) + self.logo.width() * drawn)

    def open(self) -> None:
        super().open()
        if not self.looking:
            self.start_looking()
            self.tick()
