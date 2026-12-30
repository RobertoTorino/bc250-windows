# SPDX-License-Identifier: GPL-3.0-or-later
"""Before a game (owner, 19-12-2026): the question what else to close that the game can do without, and the closing. Nothing
is closed that is not checked in the dialog. Win Game Loader and Win Game Benchmark ask it (owner, 20-12-2026)."""

from __future__ import annotations

import time
from collections.abc import Callable

from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFrame, QGridLayout, QLabel, QScrollArea, QVBoxLayout,
                             QWidget)

from .. import flight, programs
from ..processes import Detail
from ..programs import Program, programs as open_programs, size
from . import popups

RECORDER = "flight-recorder"                            # its key in the list
KEY = "close/"                                          # in the settings, with the program's key: 1 or 0
CANCEL, PLAY, CLOSE = 0, 1, 2
ROWS, ROW_HIGH = 8, 84                                  # before they scroll
CLOSING = 15                                            # seconds a program gets to close before the game starts anyway
LAUNCHER = 5                                            # seconds before a launcher that only hid its window is ended
STEP = 300                                              # ms between two looks at what closes


def found() -> list[Program]:
    """What to ask about, the recorder last."""
    listed = open_programs()
    if flight.runs():
        listed.append(Program(RECORDER, flight.NAME, True))
    return listed


def worth_asking(listed: list[Program]) -> bool:
    """A large program with perhaps unsaved work in it is no reason to ask by itself."""
    return any(program.closes for program in listed)


def checked(program: Program, settings) -> bool:
    """As the user left it. Before that, whether it can close without a loss."""
    return str(settings.value(KEY + program.key, "1" if program.closes else "0")) == "1"


def close(listed, run=None, then: Callable[[], None] | None = None) -> None:
    """Closes the programs of *listed*; a row without processes of its own, such as the recorder, is left to its owner.
    *run* starts Steam's own command. With *then* it is close_then(window, chosen, then), as the apps called it before."""
    if then is not None:
        close_then(listed, run, then)
        return
    listed = [program for program in listed if program.pids]
    if run is None:
        programs.close(listed)
    else:
        programs.close(listed, run)


def still_open(listed: list[Program], running: list[Detail] | None = None) -> list[Program]:
    return programs.still_open(listed) if running is None else programs.still_open(listed, running)


class CheckDialog(QDialog):
    """A row for each program, checked when it can close without a loss or as you left it. exec() answers CANCEL, PLAY
    or CLOSE, and chosen() has the checked ones. With *start*, the words of its first button, it is the question before a
    benchmark: every row says what happens, and there is no Just play (owner, 20-12-2026)."""

    def __init__(self, title: str, listed: list[Program], settings, parent: QWidget | None = None,
                 start: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Before the benchmark" if start else f"Close these before {title}?")
        self.programs, self.settings = listed, settings
        layout, grid = QVBoxLayout(self), QGridLayout()
        if not start:
            layout.addWidget(QLabel("They use memory or processor time that the game can have."))
        grid.setColumnStretch(0, 1)
        self.boxes: list[QCheckBox] = []
        for row, program in enumerate(listed):
            recorder = program.key == RECORDER
            text = (f"Stop {program.name}" if recorder else f"Close {program.name}" if program.pids else program.name) if start else (
                f"{program.name}, starts again after the game" if recorder else program.name)
            box = QCheckBox(text)
            box.setChecked(checked(program, settings))
            detail = QLabel(("Back after the series" if start else "Not while you play") if recorder else program.note or size(program))
            detail.setStyleSheet("color:palette(placeholder-text);")
            grid.addWidget(box, row, 0)
            grid.addWidget(detail, row, 1)
            self.boxes.append(box)
        if len(listed) > ROWS:
            inside, self.scroll = QWidget(), QScrollArea()
            inside.setLayout(grid)
            self.scroll.setFrameShape(QFrame.Shape.NoFrame)
            self.scroll.setWidgetResizable(True)
            self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.scroll.setWidget(inside)
            self.scroll.setFixedHeight(popups.px(ROWS * ROW_HIGH))
            layout.addWidget(self.scroll)
            for box in self.boxes:
                box.installEventFilter(self)
        else:
            layout.addLayout(grid)
        self.buttons = QDialogButtonBox()
        role = QDialogButtonBox.ButtonRole.ActionRole
        self.close_button = self.buttons.addButton(start or "Close and play", role)
        self.close_button.clicked.connect(self.close_and_play)
        self.play_button = None
        if not start:
            self.play_button = self.buttons.addButton("Just play", role)
            self.play_button.clicked.connect(lambda: self.done(PLAY))
        self.cancel_button = self.buttons.addButton("Cancel", role)
        self.cancel_button.clicked.connect(self.reject)
        layout.addWidget(self.buttons)
        self.close_button.setDefault(True)
        self.close_button.setFocus()

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt override)
        """The row with the focus is in sight, for a controller and the arrow keys."""
        if event.type() == QEvent.Type.FocusIn:
            self.scroll.ensureWidgetVisible(obj)
        return super().eventFilter(obj, event)

    def chosen(self) -> list[Program]:
        return [program for program, box in zip(self.programs, self.boxes) if box.isChecked()]

    def close_and_play(self) -> None:
        for program, box in zip(self.programs, self.boxes):
            self.settings.setValue(KEY + program.key, "1" if box.isChecked() else "0")
        self.settings.sync()
        self.done(CLOSE)


def close_then(window, chosen: list[Program], then: Callable[[], None]) -> None:
    """Closes the programs of *chosen*, the recorder excepted, and calls *then*, unless *window* closed meanwhile."""
    chosen = [program for program in chosen if program.key != RECORDER]
    if chosen:
        programs.close(chosen)
        window.say(f"Closing {', '.join(program.name for program in chosen)}.")
    _wait(window, chosen, then, time.monotonic())


def _wait(window, chosen: list[Program], then: Callable[[], None], began: float, ended: bool = False) -> None:
    if window.closed:
        return
    waited, left = time.monotonic() - began, still_open(chosen) if chosen else []
    if not left or waited >= CLOSING:
        then()
        return
    if waited >= LAUNCHER and not ended:
        programs.end_launchers(left)
        ended = True
    QTimer.singleShot(STEP, lambda: _wait(window, chosen, then, began, ended))
