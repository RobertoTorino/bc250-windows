# SPDX-License-Identifier: GPL-3.0-or-later
"""The app's look: the game managers' black design with the suite's amber (core's gaming), in one style sheet,
app-wide, applied over core's start-up. Properties on widgets pick the variants: a tile, a card, a primary button, a
muted or a title label."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QApplication, QFrame, QLabel, QPushButton, QWidget

from bc250_core import gaming, theme
from bc250_core.app import switch_theme

BLACK = "#000000"
DESIGN = gaming.THEME                   # the managers' black window and silver text, whatever theme the suite has
OUTLINE = gaming.OUTLINE
BLUE = gaming.ACCENT                    # the suite's amber, in the place of Bazzite's gaming blue
BLUE_HOVER = gaming.ACCENT_HOVER
BLUE_PRESSED = gaming.ACCENT_PRESSED
BLUE_TINT = gaming.ACCENT_TINT          # #AARRGGBB: 10 % amber, under the mouse
BLUE_LINE = gaming.ACCENT_LINE          # 35 % amber, for outlines
ON_BLUE = gaming.ON_ACCENT              # text on the amber: dark, as silver does not read on it
# The surfaces on the black window, and the theme's text: the managers' own.
CARD = DESIGN.button
CARD_LINE = gaming.LINE
CONTROL = DESIGN.base
TEXT = DESIGN.text
MUTED = theme.muted(DESIGN)
LINK = gaming.ACCENT                    # the amber reads as a link on black
# A pill's and a button's sheen: the managers' own.
SHEEN = gaming.SHEEN
GREEN = theme.GREEN
RED = gaming.BAD                        # our orange: no red
GOLD = "#FFD700"
SILVER = "#C0C0C0"
BRONZE = "#CD7F32"
DISABLED = MUTED

STYLESHEET = f"""
QWidget {{ color: {TEXT}; }}
QMainWindow, QMainWindow > QWidget, QStackedWidget, QStackedWidget > QWidget {{ background: {BLACK}; }}
QLabel {{ background: transparent; }}
QLabel[muted="true"] {{ color: {MUTED}; }}
QLabel[title="true"] {{ font-size: 22px; font-weight: 800; }}
QLabel[headline="true"] {{ font-size: 40px; font-weight: 900; }}
QLabel[big="true"] {{ font-size: 34px; font-weight: 900; }}
QLabel[huge="true"] {{ font-size: 64px; font-weight: 900; }}
QFrame[card="true"] {{
    background: {CARD}; border: 1px solid {CARD_LINE}; border-radius: 12px;
}}
QPushButton, QToolButton {{
    background: {SHEEN}; color: {TEXT}; font-weight: 700;
    border: 1px solid {BLUE_LINE}; border-radius: 10px; padding: 8px 16px;
}}
QPushButton:hover, QToolButton:hover {{ border-color: {OUTLINE}; background: {BLUE_TINT}; }}
QPushButton:pressed, QToolButton:pressed {{ background: {CONTROL}; }}
QPushButton:focus, QToolButton:focus {{ border: 2px solid {OUTLINE}; }}
QPushButton:disabled, QToolButton:disabled {{ background: {CONTROL}; color: {DISABLED}; border-color: {CARD_LINE}; }}
QPushButton[primary="true"] {{ background: {BLUE}; color: {ON_BLUE}; border-color: {BLUE}; }}
QPushButton[primary="true"]:hover {{ background: {BLUE_HOVER}; border-color: {OUTLINE}; }}
QPushButton[primary="true"]:pressed {{ background: {BLUE_PRESSED}; }}
QPushButton[quiet="true"], QToolButton[quiet="true"] {{ background: transparent; border: 1px solid {CARD_LINE}; }}
QPushButton[quiet="true"]:hover, QToolButton[quiet="true"]:hover {{ border-color: {OUTLINE}; }}
QPushButton[link="true"] {{
    background: transparent; border: none; color: {LINK}; text-align: left; padding: 2px 0; font-weight: 700;
}}
QPushButton[link="true"]:hover {{ text-decoration: underline; }}
QPushButton[tile="true"] {{
    background: {CARD}; border: 1px solid {CARD_LINE}; border-left: 4px solid {BLUE}; border-radius: 12px;
    padding: 0; text-align: left;
}}
QPushButton[tile="true"]:hover {{ background: {BLUE_TINT}; border-color: {CARD_LINE}; border-left-color: {BLUE}; }}
QPushButton[tile="true"]:focus {{ border: 2px solid {OUTLINE}; border-left: 4px solid {BLUE}; }}
QPushButton[tile="true"]:disabled {{
    background: {CONTROL}; border-color: {CARD_LINE}; border-left-color: {CARD_LINE};
}}
QPushButton[tile="true"]:pressed {{ background: {CONTROL}; border-color: {BLUE}; }}
QPushButton[soon="true"]:disabled {{
    background: transparent; border: 1px dashed {CARD_LINE}; color: {DISABLED};
    font-size: 15px; font-weight: 700; text-align: center;
}}
QPushButton[option="true"] {{ font-size: 15px; padding: 12px 16px; text-align: left; }}
QPushButton[option="true"][result="right"] {{ background: {GREEN}; border-color: {GREEN}; }}
QPushButton[option="true"][result="wrong"] {{ background: {RED}; border-color: {RED}; }}
QPushButton[option="true"]:disabled[result="right"] {{ background: {GREEN}; color: white; }}
QPushButton[option="true"]:disabled[result="wrong"] {{ background: {RED}; color: white; }}
QToolButton::menu-indicator {{ image: none; width: 0; }}
QProgressBar {{
    background: {CONTROL}; border: none; border-radius: 4px; height: 8px; text-align: center;
}}
QProgressBar::chunk {{ background: {BLUE}; border-radius: 4px; }}
QProgressBar[low="true"]::chunk {{ background: {RED}; }}
QListWidget, QTextBrowser, QTableWidget, QPlainTextEdit {{
    background: {CONTROL}; border: 1px solid {CARD_LINE}; border-radius: 10px; padding: 6px;
    selection-background-color: {BLUE}; selection-color: {ON_BLUE};
}}
QListWidget::item {{ padding: 2px 6px; border-radius: 6px; }}
QListWidget::item:selected {{ background: {BLUE}; color: {ON_BLUE}; }}
QListWidget::item:hover {{ background: {CARD}; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {CARD_LINE}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {CARD_LINE}; border-radius: 5px; min-width: 30px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QMenu {{ background: {BLACK}; border: 1px solid {CARD_LINE}; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {BLUE}; color: {ON_BLUE}; }}
QMenu::separator {{ height: 1px; background: {CARD_LINE}; margin: 4px 8px; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {LINK}; }}
QStatusBar {{ color: {MUTED}; background: {BLACK}; }}
"""

# The text colors of the HTML pages (QTextBrowser does not take them from the style sheet).
HTML_CSS = f"""
body {{ color: {TEXT}; font-size: 14px; }}
h2 {{ color: {TEXT}; font-size: 20px; margin-bottom: 4px; }}
h3 {{ color: {LINK}; font-size: 16px; margin-top: 18px; margin-bottom: 4px; }}
p {{ margin-top: 2px; margin-bottom: 6px; }}
a {{ color: {LINK}; text-decoration: none; font-weight: bold; }}
.muted {{ color: {MUTED}; }}
.accent {{ color: {LINK}; font-weight: bold; }}
.card {{ background-color: {CARD}; }}
th {{ background-color: {BLUE}; color: {ON_BLUE}; padding: 4px 10px; text-align: left; }}
td {{ padding: 4px 10px; border-bottom: 1px solid {CARD_LINE}; }}
"""


def apply_theme(app: QApplication) -> None:
    """The managers' theme on a black window with the amber as its accent and the style sheet after it, for every
    window of the app."""
    switch_theme(DESIGN, STYLESHEET)
    palette = app.palette()
    palette.setColor(palette.ColorRole.Window, QColor(BLACK))
    palette.setColor(palette.ColorRole.Highlight, QColor(BLUE))
    palette.setColor(palette.ColorRole.HighlightedText, QColor(ON_BLUE))
    palette.setColor(palette.ColorRole.Link, QColor(LINK))
    app.setPalette(palette)


def html_page(body: str) -> str:
    """A page for a QTextBrowser, with the app's text colors."""
    return f"<html><head><style>{HTML_CSS}</style></head><body>{body}</body></html>"


def flag(widget: QWidget, name: str, value: object = True) -> None:
    """Set a style property and have the widget redrawn with it (a property set after the first show is only
    picked up after unpolish/polish)."""
    widget.setProperty(name, value)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def primary_button(text: str, tooltip: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setToolTip(tooltip)
    button.setProperty("primary", True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def quiet_button(text: str, tooltip: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setToolTip(tooltip)
    button.setProperty("quiet", True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def link_button(text: str, tooltip: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setToolTip(tooltip)
    button.setProperty("link", True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def card() -> QFrame:
    frame = QFrame()
    frame.setProperty("card", True)
    return frame


def label(text: str = "", *, muted: bool = False, title: bool = False, big: bool = False, huge: bool = False,
          headline: bool = False, wrap: bool = False, align: Qt.AlignmentFlag | None = None) -> QLabel:
    widget = QLabel(text)
    if muted:
        widget.setProperty("muted", True)
    if title:
        widget.setProperty("title", True)
    if big:
        widget.setProperty("big", True)
    if huge:
        widget.setProperty("huge", True)
    if headline:
        widget.setProperty("headline", True)
    widget.setWordWrap(wrap)
    if align is not None:
        widget.setAlignment(align)
    return widget
