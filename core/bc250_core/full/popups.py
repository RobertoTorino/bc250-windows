# SPDX-License-Identifier: GPL-3.0-or-later
"""What opens over the full-screen window, large enough to read from the couch (owner, 19-12-2026): the menu, the text
of an info symbol, the tooltips, which let the picture through, and the dialogs. The dialogs are core's own, dressed here, so every other app keeps
them as they are. The file manager's window to choose a file or a folder is the system's."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PyQt6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPen
from PyQt6.QtWidgets import (QApplication, QBoxLayout, QCheckBox, QDialog, QDialogButtonBox, QLabel, QMenu,
                             QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from .. import applog
from ..theme import header_font, muted, ring
from ..widgets import MetricBox, Popups, RoundSymbol, accent, current_theme, set_popups
from . import design, glyphs

COLORED = "colored"                     # the property of a dialog's button in the accent color

_scale = 1.0


def px(size: int) -> int:
    """A size of design.py at the scale of the window."""
    return round(size * _scale)


def set_scale(scale: float) -> None:
    """FullWindow's scale, for all that opens from now on."""
    global _scale
    _scale = scale
    dark = QColor(current_theme().window)       # a tooltip lets the picture under it through (owner, 01-01-2027)
    set_popups(Popups(px(design.POPUP_FONT), px(design.POPUP_WIDTH), f"{px(12)}px {px(18)}px", f"{px(28)}px {px(34)}px",
                      px(design.POPUP_RADIUS), current_theme().window,
                      f"rgba({dark.red()}, {dark.green()}, {dark.blue()}, {design.TIP_ALPHA})"))


def fit_screen() -> None:
    """The scale from the screen, for an app whose own window is not a FullWindow, such as a game manager."""
    screen = QApplication.primaryScreen()
    high = screen.size().height() if screen is not None else design.FULL_HEIGHT
    set_scale(max(design.SMALLEST, min(1.0, high / design.FULL_HEIGHT)))


def _lit() -> str:
    color = QColor(accent())
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, 50)"


def _menu_style(symbols: bool = True) -> str:
    theme, side = current_theme(), px(design.POPUP_GLYPH)
    left = side + px(36) if symbols else px(22)
    return (f"QMenu {{ background:{theme.window}; border:2px solid {muted(theme)}; border-radius:{px(design.POPUP_RADIUS)}px; "
            f"padding:{px(12)}px; font-size:{px(design.POPUP_FONT)}px; font-weight:600; }}"
            f"QMenu::item {{ min-height:{px(design.POPUP_ROW) - 4}px; border:2px solid transparent; "
            f"border-radius:{px(design.POPUP_ROW_RADIUS)}px; color:{theme.text}; "
            f"padding:0 {side + px(48)}px 0 {left}px; }}"
            f"QMenu::item:selected {{ background:{_lit()}; border-color:{accent()}; color:{theme.text}; }}"
            f"QMenu::item:disabled {{ color:{muted(theme)}; }}"
            f"QMenu::separator {{ height:{max(1, px(2))}px; background:{ring(theme)}; margin:{px(8)}px {px(18)}px; }}"
            "QMenu::indicator { width:0; height:0; }")


def _round(widget: QWidget) -> None:
    widget.setWindowFlag(Qt.WindowType.FramelessWindowHint)
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)


class Menu(QMenu):
    """A menu with a symbol or an icon before each entry, and a check in the accent behind one that is on. Without
    *symbols* the words alone, for a menu whose entries have none of their own. With *keep* it can open again."""

    def __init__(self, parent: QWidget, symbols: bool = True, keep: bool = False) -> None:
        super().__init__(parent)
        _round(self)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, not keep)
        self.setStyleSheet(_menu_style(symbols))
        self.symbols = symbols
        self.glyphs: dict[QAction, glyphs.Glyph | QIcon | None] = {}

    def add(self, glyph: glyphs.Glyph | None, text: str, chosen: Callable[[], None], on: bool | None = None) -> QAction:
        action = self.addAction(text)
        if on is not None:
            action.setCheckable(True)
            action.setChecked(on)
        action.triggered.connect(lambda _checked=False: chosen())
        self.glyphs[action] = glyph
        return action

    def add_menu(self, text: str) -> Menu:
        """A menu of its own behind the entry *text*, in the same look."""
        menu = Menu(self, self.symbols, keep=True)      # it opens again while this one is open
        menu.setTitle(text)
        self.addMenu(menu)
        return menu

    def add_icon(self, icon: QIcon, text: str) -> QAction:
        """An entry with an *icon* of its own. What it does is the menu's triggered to say."""
        action = self.addAction(text)
        self.glyphs[action] = icon
        return action

    def open_under(self, button: QWidget) -> None:
        """Under *button*, in line with its right edge, with the focus on the first entry."""
        self.popup(button.mapToGlobal(QPoint(button.width() - self.sizeHint().width(), button.height())))
        self.setActiveAction(self.actions()[0])

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().paintEvent(event)
        painter, side = QPainter(self), px(design.POPUP_GLYPH)
        for action in self.actions():
            glyph, row = self.glyphs.get(action), self.actionGeometry(action)
            top = row.center().y() - side // 2 + 1
            if glyph is not None:
                icon = glyph if isinstance(glyph, QIcon) else glyphs.icon(glyph, current_theme().text)
                icon.paint(painter, QRect(row.left() + px(18), top, side, side), Qt.AlignmentFlag.AlignCenter,
                           QIcon.Mode.Normal if action.isEnabled() else QIcon.Mode.Disabled)
            if action.isChecked():
                glyphs.icon(glyphs.check, accent()).paint(painter, QRect(row.right() - px(18) - side, top, side, side))


class _Shade(QWidget):
    """The window darkened behind a dialog."""

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.setGeometry(window.rect())
        self.show()
        self.raise_()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        QPainter(self).fillRect(self.rect(), QColor(0, 0, 0, 170))


class _Look(QObject):
    """Paints a dialog's rounded window, and its check boxes as large as the text."""

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt override)
        if event.type() != QEvent.Type.Paint:
            return False
        theme, painter = current_theme(), QPainter(watched)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if isinstance(watched, QDialog):
            painter.setPen(QPen(QColor(muted(theme)), 2))
            painter.setBrush(QColor(theme.window))
            radius = px(design.POPUP_RADIUS)
            painter.drawRoundedRect(QRectF(watched.rect()).adjusted(1, 1, -1, -1), radius, radius)
            return True
        side, left, radius = px(design.POPUP_GLYPH), px(16), px(design.POPUP_ROW_RADIUS)
        if watched.hasFocus():
            tint = QColor(accent())
            tint.setAlpha(50)
            painter.setPen(QPen(QColor(accent()), 2))
            painter.setBrush(tint)
            painter.drawRoundedRect(QRectF(watched.rect()).adjusted(1, 1, -1, -1), radius, radius)
        box = QRect(left, (watched.height() - side) // 2, side, side)
        painter.setPen(QPen(QColor(theme.text), 3 * _scale))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(box).adjusted(2, 2, -2, -2), px(8), px(8))
        if watched.isChecked():
            glyphs.icon(glyphs.check, accent()).paint(painter, box.adjusted(px(3), px(3), -px(3), -px(3)))
        painter.setPen(QColor(theme.text))
        painter.setFont(watched.font())
        painter.drawText(watched.rect().adjusted(left + side + px(20), 0, 0, 0),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, watched.text())
        return True


def color(button: QPushButton, on: bool) -> None:
    """The accent color of a button that changes the board or asks for an administrator, as an ActionButton has it."""
    button.setProperty(COLORED, on)
    button.style().unpolish(button)
    button.style().polish(button)


def dress(dialog: QDialog) -> None:
    """*dialog* in the view's look: no title bar but its title in it, and everything in it at the popups' size."""
    theme, font = current_theme(), px(design.POPUP_FONT)
    edge = f"border:2px solid {ring(theme)}; background:{theme.alt}; color:{theme.text};"
    dialog.setStyleSheet(
        f"QLabel, QCheckBox, QPushButton, QLineEdit, QAbstractSpinBox {{ font-size:{font}px; }}"
        f"QPushButton {{ {edge} border-radius:{px(design.SYMBOL_RADIUS)}px; font-weight:700; padding:0 {px(28)}px; "
        f"min-width:{px(design.POPUP_BUTTON_W)}px; min-height:{px(design.POPUP_ROW)}px; }}"
        f"QPushButton:hover, QPushButton:focus {{ border-color:{accent()}; background:{_lit()}; }}"
        f"QPushButton[{COLORED}=\"true\"] {{ border-color:{accent()}; background:{_lit()}; }}"
        f"QPushButton[{COLORED}=\"true\"]:focus {{ border-width:4px; min-height:{px(design.POPUP_ROW) - 4}px; }}"
        f"QPushButton:disabled {{ color:{muted(theme)}; }}"
        f"QLineEdit, QAbstractSpinBox {{ {edge} border-radius:{px(8)}px; padding:{px(8)}px {px(12)}px; }}"
        f"QLineEdit:focus, QAbstractSpinBox:focus {{ border-color:{accent()}; }}"
        f"QComboBox {{ {edge} border-radius:{px(8)}px; padding:{px(8)}px {px(12)}px; min-height:{px(design.POPUP_ROW) - 20}px; }}"
        f"QComboBox, QComboBox QAbstractItemView {{ font-size:{px(design.POPUP_FONT)}px; }}"
        f"QComboBox:focus {{ border-color:{accent()}; }}"
        "QAbstractSpinBox::up-button, QAbstractSpinBox::down-button { width:0; border:none; }"
        "QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; }"
        + _menu_style())
    _round(dialog)
    look = _Look(dialog)
    dialog.installEventFilter(look)
    for box in dialog.findChildren(QCheckBox):
        box.setMinimumHeight(px(design.POPUP_ROW))
        box.ensurePolished()
        box.setMinimumWidth(box.fontMetrics().horizontalAdvance(box.text()) + px(design.POPUP_GLYPH + 56))
        box.installEventFilter(look)
    for button in dialog.findChildren(QPushButton):
        button.setIcon(QIcon())                         # the system's own is too small beside the text
    for metric in dialog.findChildren(MetricBox):
        metric.set_fonts(font, px(design.POPUP_CAPTION))
    for symbol in dialog.findChildren(RoundSymbol):
        symbol.SIZE = px(design.POPUP_ROW)
        symbol.restyle()
    dialog.sizeHint()                                   # Qt's own dialogs make their layout only now
    layout = dialog.layout()
    layout.setContentsMargins(px(44), px(36), px(44), px(40))
    layout.setSpacing(px(design.ROW_GAP))
    if isinstance(layout, QBoxLayout):
        title = QLabel(dialog.windowTitle())
        title.setStyleSheet(header_font() + f"font-size:{px(design.POPUP_TITLE)}px; font-weight:800;")
        layout.insertWidget(0, title)
    for area in dialog.findChildren(QScrollArea):
        area.setMinimumWidth(area.widget().sizeHint().width() + area.verticalScrollBar().sizeHint().width())
    if not dialog.testAttribute(Qt.WidgetAttribute.WA_Resized):        # Qt would keep it under 2/3 of the screen
        edges = layout.contentsMargins().left() + layout.contentsMargins().right()
        row = max((box.sizeHint().width() for box in dialog.findChildren(QDialogButtonBox)), default=0) + edges
        wide = max(px(design.POPUP_WIDTH), layout.totalMinimumSize().width(), row)      # no button's words are cut off
        screen = dialog.screen().availableGeometry()
        while layout.totalHeightForWidth(wide) > screen.height() * 9 // 10 and wide < screen.width() * 9 // 10:
            wide += px(100)                                 # a long text goes wider: its buttons stay on the screen
        tall = layout.totalHeightForWidth(wide)
        dialog.resize(wide, tall if tall > 0 else layout.totalSizeHint().height())


def ask(dialog: QDialog) -> int:
    """*dialog* in the view's look, over its darkened window. Returns what exec() does."""
    parent = dialog.parentWidget()
    shade = _Shade(parent.window()) if parent is not None else None
    dress(dialog)
    try:
        return dialog.exec()
    finally:
        if shade is not None:
            shade.hide()
            shade.deleteLater()


def confirm(window: QWidget, question: str, facts: str, yes: str, no: str = "Cancel") -> bool:
    """One *question* with what will happen under it. Cancel, or *no*, has the focus, so a press too many changes
    nothing."""
    dialog = QDialog(window)
    dialog.setWindowTitle(question)
    text = QLabel(facts)
    text.setWordWrap(True)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    buttons.addButton(yes, QDialogButtonBox.ButtonRole.AcceptRole).setAutoDefault(False)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout = QVBoxLayout(dialog)
    layout.addWidget(text)
    layout.addWidget(buttons)
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(no)
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setFocus()
    agreed = ask(dialog) == QDialog.DialogCode.Accepted
    applog.answered(question, yes if agreed else no)
    return agreed


class MessageBox:
    """Qt's QMessageBox in the view's look, with the same calls and answers: a question, or a message with OK. The text
    is never read as HTML unless *rich* says so, since a server or a file may have written it. *yes* and *no* are the
    words on those buttons. Closed without an answer it is Cancel. The app's log has the message, and of a question the
    answer."""

    Button = QMessageBox.StandardButton

    @staticmethod
    def show(parent: QWidget | None, title: str, text: str, buttons: QMessageBox.StandardButton = Button.Ok,
             default: QMessageBox.StandardButton = Button.NoButton, *, yes: str = "", no: str = "", rich: bool = False,
             close_ms: int = 0, level: int = logging.INFO) -> QMessageBox.StandardButton:
        asks = buttons != QMessageBox.StandardButton.Ok
        if not asks:
            applog.shown(title if rich else f"{title}: {text}", level)
        dialog = QDialog(parent)
        dialog.setWindowTitle(title)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton(buttons.value))
        for kind, words in ((QDialogButtonBox.StandardButton.Yes, yes), (QDialogButtonBox.StandardButton.No, no)):
            if words and box.button(kind) is not None:
                box.button(kind).setText(words)
        chosen: list[int] = []

        def clicked(button) -> None:
            chosen.append(box.standardButton(button).value)
            dialog.accept()
        box.clicked.connect(clicked)
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.RichText if rich else Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        layout = QVBoxLayout(dialog)
        layout.addWidget(label)
        layout.addWidget(box)
        first = box.button(QDialogButtonBox.StandardButton(default.value)) if default.value else None
        if first is not None:
            first.setDefault(True)
            first.setFocus()
        if close_ms:
            QTimer.singleShot(close_ms, dialog.reject)
        ask(dialog)
        answer = QMessageBox.StandardButton(chosen[0]) if chosen else QMessageBox.StandardButton.Cancel
        if asks:
            button = box.button(QDialogButtonBox.StandardButton(answer.value))
            applog.answered(title, button.text().replace("&", "") if button is not None else "Cancel")
        dialog.deleteLater()
        return answer

    @staticmethod
    def information(parent: QWidget | None, title: str, text: str, *args, **kwargs) -> QMessageBox.StandardButton:
        return MessageBox.show(parent, title, text, *args, **kwargs)

    @staticmethod
    def warning(parent: QWidget | None, title: str, text: str, *args, **kwargs) -> QMessageBox.StandardButton:
        return MessageBox.show(parent, title, text, *args, **{"level": logging.WARNING} | kwargs)

    @staticmethod
    def critical(parent: QWidget | None, title: str, text: str, *args, **kwargs) -> QMessageBox.StandardButton:
        return MessageBox.show(parent, title, text, *args, **{"level": logging.ERROR} | kwargs)

    @staticmethod
    def question(parent: QWidget | None, title: str, text: str,
                 buttons: QMessageBox.StandardButton = Button.Yes | Button.No,
                 default: QMessageBox.StandardButton = Button.No, **kwargs) -> QMessageBox.StandardButton:
        return MessageBox.show(parent, title, text, buttons, default, **kwargs)


def picture_size() -> QSize:
    """The preview of core's PictureDialog."""
    return QSize(*(px(side) for side in design.POPUP_PICTURE))
