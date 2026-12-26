# SPDX-License-Identifier: GPL-3.0-or-later
"""The box with what the chosen row of a table says, and the three texts it shows: a console's history, a version's
notes and a system's region codes. A text too long for the box takes the focus, and up and down scroll it."""

from __future__ import annotations

import html
from collections.abc import Callable

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QTextEdit

from bc250_core.full import design
from bc250_core.full.keys import Keys
from bc250_core.full.view import ARROWS
from bc250_core.theme import muted, ring
from bc250_core.widgets import accent, current_theme

from .history import Console
from .regions import Section
from .versions import Entry, Series

TITLE_FONT = 34
Write = Callable[[Callable[[int], int], str], str]          # px() for the sizes, the muted color -> the HTML


class Text(QTextEdit):
    moved = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.verticalScrollBar().rangeChanged.connect(self._range_changed)
        self.scale, self.write = 1.0, None

    def _range_changed(self, _low: int, high: int) -> None:
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus if high else Qt.FocusPolicy.NoFocus)

    def show_text(self, write: Write) -> None:
        self.write = write
        self.setHtml(write(lambda size: round(size * self.scale), muted(current_theme())))
        self.verticalScrollBar().setValue(0)

    def set_scale(self, scale: float) -> None:
        theme, self.scale = current_theme(), scale
        self.setStyleSheet(f"QTextEdit {{ font-size:{round(design.OUTPUT_FONT * scale)}px; "
                           f"background:{theme.button_low}; color:{theme.text}; border:2px solid {ring(theme)}; "
                           f"border-radius:{round(design.SYMBOL_RADIUS * scale)}px; padding:{round(18 * scale)}px; }}"
                           f"QTextEdit:focus {{ border-color:{accent()}; }}")
        if self.write is not None:
            self.show_text(self.write)

    def scroll_to(self, direction: str) -> bool:
        """Three lines up or down; False at the end of the text."""
        bar, step = self.verticalScrollBar(), 3 * self.fontMetrics().lineSpacing()
        before = bar.value()
        bar.setValue(before + (step if direction == "down" else -step))
        return bar.value() != before

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.key() in ARROWS:
            self.moved.emit(ARROWS[event.key()])
        else:
            super().keyPressEvent(event)


class TextKeys(Keys):
    """Core's keys, with up and down for the text that has the focus. At its end the focus leaves it."""

    def move(self, direction: str) -> None:
        focus = self.app.focusWidget()
        if (self.app.activePopupWidget() is None and isinstance(focus, Text) and direction in ("up", "down")
                and focus.scroll_to(direction)):
            return
        super().move(direction)


# --- The texts ------------------------------------------------------------------------------------------------

def _title(text: str, px: Callable[[int], int]) -> str:
    return f"<div style='font-size:{px(TITLE_FONT)}px; font-weight:700;'>{html.escape(text)}</div>"


def _gap(px: Callable[[int], int], size: int = 12) -> str:
    return f"<div style='font-size:{px(size)}px;'>&nbsp;</div>"


def _lines(text: str, style: str = "") -> str:
    return "".join(f"<div style='{style}'>{html.escape(line) or '&nbsp;'}</div>" for line in text.split("\n"))


def console_html(console: Console) -> Write:
    def write(px, dim):
        titles = "\n".join(line.rstrip(",") for line in console.titles.split("\n"))
        return (_title(console.short_name, px) + _lines(f"{console.year}, {console.sold}", f"color:{dim};") + _gap(px)
                + _lines(titles) + _gap(px) + _lines(console.legacy))
    return write


def version_html(series: Series, entry: Entry) -> Write:
    def write(px, dim):
        region = entry.region + (f" [{entry.region_code}]" if entry.region_code else "")
        facts = (("Series", series.heading), ("Region", region), ("Model", entry.model), ("Color", entry.color),
                 ("Size", entry.size), *entry.specs)
        facts_text = "\n".join(f"{name}: {value}" for name, value in facts if value)
        return (_title(entry.short_version, px) + _lines(entry.release_date, f"color:{dim};")
                + (_gap(px) + _lines(facts_text, f"color:{dim};") if facts_text else "")
                + (_gap(px) + "".join(_lines(note, f"margin-bottom:{px(8)}px;") for note in entry.notes)
                   if entry.notes else ""))
    return write


def region_html(section: Section) -> Write:
    def write(px, dim):
        parts = [_title(section.console, px), _gap(px, 6)]
        if section.coming_soon:
            parts.append(_lines("Coming soon…", f"color:{dim};"))
        if section.table is not None:
            cell = f"padding:{px(5)}px {px(28)}px {px(5)}px 0;"
            head = "".join(f"<td style='{cell} color:{dim}; font-weight:700;'>{html.escape(name)}</td>"
                           for name in section.table.headers)
            body = "".join("<tr>" + "".join(f"<td style='{cell}'>{html.escape(value)}</td>" for value in row) + "</tr>"
                           for row in section.table.rows)
            parts.append(f"<table cellspacing='0'><tr>{head}</tr>{body}</table>")
        if section.intro:
            parts.append(_gap(px) + _lines(section.intro))
        if section.footer:
            parts.append(_gap(px) + _lines(section.footer, f"color:{dim};"))
        return "".join(parts)
    return write
