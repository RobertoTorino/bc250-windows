# SPDX-License-Identifier: GPL-3.0-or-later
"""The app's look: the suite's one accent color (core's theme, Windows Portable's amber) on core's widgets, laid
out as the Bazzite suite's game managers are (owner, 24-10-2026, BC-250 PCSX2 Manager, the pattern for every
manager): the tabs are pills as the ones above them, the chosen one filled with the accent, and the choice boxes
are flat, outlined like the buttons, on no background of their own. The Bazzite managers' own blue is not carried
over: a suite keeps the design of its system."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QPushButton, QWidget

from bc250_core.theme import THEME, header_font
from bc250_core.widgets import Pill
from bc250_core.theme import OUTLINE

ACCENT = QColor(THEME.accent).name()     # the suite's accent, as #rrggbb
ON_ACCENT = THEME.accent_text           # text on the accent
ARROW = (Path(__file__).resolve().parent / "arrow-down.svg").as_posix()     # a choice box's arrow, a thin chevron
ACCENT_HOVER = QColor(ACCENT).lighter(115).name()
ACCENT_PRESSED = QColor(ACCENT).darker(125).name()
ACCENT_TINT = "#1A" + ACCENT[1:]        # #AARRGGBB: 10 % accent, for hover and every other table row
ACCENT_LINE = "#59" + ACCENT[1:]        # 35 % accent, for outlines
ACCENT_CHOSEN = "#4D" + ACCENT[1:]      # 30 % accent: a table's chosen row, told from the header above the first
                                        # row; the text keeps the theme's color
DISABLED = "#80808080"                  # 50 % gray: a disabled button, readable as such on light and dark

def tinted(colour: str, amount: float = 0.1) -> str:
    """*color* with *amount* of the accent mixed in, opaque: a tint that keeps the surface it is on."""
    base, accent = QColor(colour), QColor(ACCENT)
    mixed = QColor.fromRgbF(*(b * (1 - amount) + a * amount for a, b in zip(accent.getRgbF()[:3], base.getRgbF()[:3])))
    return mixed.name()


# A pill's surface, as core draws it (theme's sheen), for the tabs, which are pills too (owner, 18-11-2026)
SHEEN = (f"qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {THEME.button}, "
         f"stop:1 {THEME.button_low})")
# The pill's surface under the mouse: the theme's sheen with the accent's tint mixed into both of its stops, so it
# stays a sheen (a translucent tint over the pill showed the window behind it instead; owner, 24-10-2026).
HOVER_SHEEN = (f"qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {tinted(THEME.button)}, "
               f"stop:1 {tinted(THEME.button_low)})")


STYLESHEET = f"""
QPushButton {{ border:1px solid {ACCENT_LINE}; border-radius:6px; padding:5px 14px; background:palette(button); }}
QPushButton:hover {{ border-color:{OUTLINE}; background:{ACCENT_TINT}; }}
QPushButton:pressed {{ background:{ACCENT_LINE}; }}
QPushButton:disabled {{ color:{DISABLED}; border-color:{DISABLED}; background:palette(window); }}
QPushButton[primary="true"] {{ background:{ACCENT}; border-color:{ACCENT}; color:{ON_ACCENT}; font-weight:700;
                               padding:5px 18px; }}
QPushButton[primary="true"]:hover {{ background:{ACCENT_HOVER}; border-color:{OUTLINE}; }}
QPushButton[primary="true"]:pressed {{ background:{ACCENT_PRESSED}; border-color:{ACCENT_PRESSED}; }}
QPushButton[primary="true"]:disabled {{ background:palette(window); border-color:{DISABLED};
                                        color:{DISABLED}; }}
QTableWidget {{ border:1px solid {ACCENT_LINE}; border-radius:6px; gridline-color:{ACCENT_TINT};
                alternate-background-color:{ACCENT_TINT}; selection-background-color:{ACCENT_CHOSEN};
                selection-color:{THEME.text}; }}
QHeaderView::section {{ background:{ACCENT}; color:{ON_ACCENT}; font-weight:700; border:none;
                        border-right:1px solid {ACCENT_HOVER}; padding:5px 8px; }}
QPlainTextEdit {{ border:1px solid {ACCENT_LINE}; border-radius:6px; }}
QComboBox {{ border:1px solid {ACCENT_LINE}; border-radius:6px; padding:3px 8px; background:transparent; }}
QComboBox:hover {{ border-color:{OUTLINE}; background:{ACCENT_TINT}; }}
QComboBox:disabled {{ color:{DISABLED}; border-color:{DISABLED}; background:palette(window); }}
QComboBox::drop-down {{ border:none; width:24px; subcontrol-origin:padding; subcontrol-position:center right; }}
QComboBox::down-arrow {{ image:url({ARROW}); width:10px; height:10px; }}
QComboBox QAbstractItemView {{ border:1px solid {ACCENT_LINE}; selection-background-color:{ACCENT};
                               selection-color:{ON_ACCENT}; }}
QTabWidget::pane {{ border:none; }}
QTabBar::tab {{ padding:17px 6px; min-width:80px; min-height:24px; font-size:17px; font-weight:800; margin-right:8px;
                background:{SHEEN}; color:{THEME.text}; border:1px solid {THEME.edge};
                border-left:4px solid {ACCENT}; border-radius:8px; }}
QTabBar::tab:last {{ margin-right:0; }}
QTabBar::tab:selected {{ background:{ACCENT}; color:{ON_ACCENT}; }}
QTabBar::tab:hover:!selected {{ background:{HOVER_SHEEN}; }}
"""


def apply(window: QWidget) -> None:
    """The style sheet, and the accent as the window's selection color."""
    # The tabs in the pills' own type (core's header font, known once the application runs)
    window.setStyleSheet(STYLESHEET + f"QTabBar::tab {{ {header_font()} }}")
    palette = window.palette()
    palette.setColor(QPalette.ColorRole.Highlight, QColor(ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(ON_ACCENT))
    window.setPalette(palette)


def link(widget: QWidget, url: str, text: str) -> str:
    """A link in rich text, in the accent. Colored in the HTML: a QLabel under a style
    sheet draws links in the default blue, whatever its palette says."""
    return f"<a href='{url}' style='color:{ACCENT};'>{text}</a>"


CAPTION = "font-size:12px; font-weight:600;"        # a pill's caption (core's MetricBox): Click to refresh


def caption_link(widget: QWidget, url: str, text: str) -> str:
    """A link that reads as a pill's caption (owner, 18-11-2026: the release notes and the wiki as Click to
    refresh): the window's own text color and no underline; a click still opens it. For a label styled CAPTION."""
    colour = widget.palette().color(QPalette.ColorRole.WindowText).name()
    return f"<a href='{url}' style='color:{colour}; text-decoration:none;'>{text}</a>"


def primary_button(text: str, tooltip: str = "") -> QPushButton:
    """A main action, filled with the accent (core's accent_button is outlined)."""
    button = QPushButton(text)
    button.setToolTip(tooltip)
    button.setProperty("primary", True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def action_pill(value: str, caption: str, tooltip: str) -> Pill:
    """A pill that does something (Refresh, Install RPCS3…), as the boxes beside it: the accent's left edge only,
    also under the mouse and the keyboard focus (owner, 24-10-2026: no border all round); the accent's tint under the
    mouse says it can be clicked, as a button's hover does. The keyboard focus alone changes nothing: the first
    pill has it when the window opens, and showed another background than the boxes beside it (owner,
    24-10-2026)."""
    pill = Pill(value, caption, tooltip, ACCENT)
    pill.setStyleSheet(pill.styleSheet()
                       + f"#pill:focus {{ border-color:{THEME.edge}; border-left-color:{ACCENT}; }}"
                       f"#pill:hover {{ border-color:{THEME.edge}; border-left-color:{ACCENT}; "
                       f"background:{HOVER_SHEEN}; }}")
    return pill
