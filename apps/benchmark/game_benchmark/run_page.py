# SPDX-License-Identifier: GPL-3.0-or-later
"""The Benchmark page: the series' runs with what the board did in each, in a card per group, and under them the board as it is
now (owner, 17-12-2026 and 19-12-2026). A value that differs from the start of the series is orange."""

from __future__ import annotations

import re
from collections.abc import Sequence

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core.theme import ORANGE, muted, ring
from bc250_core.widgets import InfoButton, accent, current_theme

from . import board, frames, history, measures, runner

FPS = ("Average", runner.LOW)
GROUPS = (("", ("Run", "State")), ("Frames per second", FPS), *measures.GROUPS)
BOARD = {"Cores": "Cores", "GPU clock limit": "GPU limit", "CPU clock limit": "CPU limit", "Memory split": "Memory split",
         "Windows": "Windows", "GPU driver": "GPU driver", "Update waiting": "Update waiting"}      # as the card names each
BAZZITE = {"Windows": "Kernel", "GPU driver": "Mesa"}       # what a card holds for a series on Bazzite
GAP, EDGE, RADIUS = 12, 12, 16                  # px at full size, as the fonts
GROUP_FONT, NAME_FONT, VALUE_FONT = 20, 18, 21


def _name(group: str, column: str) -> str:
    """GPU load in the group GPU is Load, and GPU power in Power is GPU."""
    short = column.removeprefix(group).removesuffix(" power").strip()
    return short[:1].upper() + short[1:]


def short(name: str, value: str) -> str:
    """A value as it fits a card; the tooltip has all of it."""
    if name == "Cores" and (found := re.fullmatch(r"(\d+) cores, (\d+) threads", value)):
        return f"{found[1]} / {found[2]}"
    if name == "CPU clock limit" and (found := re.match(r"(\d+)% of (\d+) MHz", value)):
        return f"{int(found[1]) * int(found[2]) // 100} MHz"
    if name == "Kernel or build" and (found := re.fullmatch(r"\w+ build ([\d.]+)", value)):      # Windows' version
        return found[1]
    return re.sub(r"\.fc\d+.*", "", value.partition(" build ")[0].removeprefix("Mesa "))      # Fedora's part of the kernel


class Card(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("card")


def _label(text: str, part: str) -> QLabel:
    """*part* is what the page's style sheet knows it by."""
    label = QLabel(text)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setProperty("part", part)
    return label


def _show(label: QLabel, text: str, part: str) -> None:
    label.setText(text)
    if label.property("part") != part:
        label.setProperty("part", part)
        label.style().unpolish(label)
        label.style().polish(label)


class RunPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.whole = QVBoxLayout(self)
        self.whole.setContentsMargins(0, 0, 0, 0)
        self.runs_info = InfoButton("", "Which runs count, and the board check")
        self.rows: list[dict[str, QLabel]] = []         # one for each run that counts
        self.runs: list[dict] = []                      # every run of the series, with the warm-ups
        self.grids: list[tuple[QGridLayout, Sequence[str]]] = []
        self.cards = QHBoxLayout()
        for group, columns in GROUPS:
            card, grid = Card(), QGridLayout()
            card.setLayout(grid)
            if group:
                grid.addWidget(_label(group, "group"), 0, 0, 1, len(columns))
            else:
                grid.addWidget(self.runs_info, 0, 0, 1, len(columns), Qt.AlignmentFlag.AlignCenter)
            for number, column in enumerate(columns):
                grid.addWidget(_label(_name(group, column), "name"), 1, number)
            self.cards.addWidget(card, len(columns) if group else 0)
            self.grids.append((grid, columns))
        self.whole.addLayout(self.cards)
        self.settings_row = QHBoxLayout()
        self.board: dict[str, QLabel] = {}
        self.board_names: dict[str, QLabel] = {}
        self.system = frames.WINDOWS
        self.board_boxes: list[QVBoxLayout] = []
        for name, title in BOARD.items():
            card, box = Card(), QVBoxLayout()
            card.setLayout(box)
            self.board_names[name] = _label(title, "name")
            box.addWidget(self.board_names[name])
            self.board[name] = _label(board.NONE, "setting")
            box.addWidget(self.board[name])
            self.board_boxes.append(box)
            self.settings_row.addWidget(card, 1)
        self.whole.addLayout(self.settings_row)
        self.whole.addStretch(1)
        self.rescale(lambda size: size)
        self.show_game("")
        self.reset()

    def rescale(self, px) -> None:
        theme = current_theme()
        self.setStyleSheet(
            f"#card {{ background:{theme.alt}; border:{max(1, px(2))}px solid {ring(theme)}; border-radius:{px(RADIUS)}px; }}"
            f"#card QLabel {{ background:transparent; border:none; font-size:{px(VALUE_FONT)}px; color:{theme.text}; }}"
            f'#card QLabel[part="group"] {{ font-size:{px(GROUP_FONT)}px; font-weight:800; color:{accent()}; }}'
            f'#card QLabel[part="name"] {{ font-size:{px(NAME_FONT)}px; font-weight:700; color:{muted(theme)}; }}'
            f'#card QLabel[part="fps"], #card QLabel[part="setting"] {{ font-weight:800; }}'
            f'#card QLabel[part="muted"] {{ color:{muted(theme)}; }}'
            f'#card QLabel[part="changed"] {{ font-weight:800; color:{ORANGE}; }}')
        for row in (self.cards, self.settings_row):
            row.setSpacing(px(GAP))
        self.whole.setSpacing(px(GAP))
        for grid, _columns in self.grids:
            grid.setContentsMargins(px(EDGE), px(EDGE), px(EDGE), px(EDGE))
            grid.setHorizontalSpacing(px(18))
            grid.setVerticalSpacing(px(9))
        for box in self.board_boxes:
            box.setContentsMargins(px(6), px(8), px(6), px(8))
            box.setSpacing(px(2))

    def show_game(self, title: str) -> None:
        self.runs_info.set_text(
            (f"{title}'s own benchmark, {runner.RUNS} times. " if title else
             f"A game's own benchmark, {runner.RUNS} times. Only a game the app knows can run. ") +
            "The first run builds the shaders. It does not count and has no row here. The app writes the agreed settings first. A run "
            "with other settings stops the series.<br>Keep your hands off the keys while it runs. The app minimizes "
            "while the game runs.<br>The values are the means over the run. The app reads the GPU's load, clock, temperature and "
            "power every 5 seconds. It reads the temperatures of the CPU and the SSD every 10 seconds, and the rest once a second. RAM and swap are those of "
            "the whole board. Swap is Windows' page file.<br>When a run hangs, the app ends the game. Resume goes on with the runs "
            "that are left, after a new warm-up. That also works after a restart of the board.<br>The app reads the board before "
            "every run. A run starts only on the board the series started on. Windows does not show how many CUs run, so check them yourself.")

    def reset(self, saved: dict | None = None, places: int = runner.COUNTED) -> None:
        """A new series' rows; with *saved*, the rows of a series to resume and its board. At least *places* rows: a warm-up has
        none, as it does not count (owner, 29-12-2026)."""
        rows = (saved or {}).get("runs", [])
        for row in self.rows:
            for label in row.values():
                label.hide()
                label.deleteLater()
        self.rows, self.runs = [], []
        for place in range(places):
            self._show_place(place, "Waiting", board.NONE, "")
        self.runs = [dict(run) for run in rows]
        for place, run in zip(history.places(self.runs), rows):
            if place is not None:
                self._show_place(place, run["state"], run["average"], run["note"])
                self._show_values(place, run.get("gpu", {}))
        for label in self.board.values():
            _show(label, board.NONE, "setting")
            label.setToolTip("")
        if saved and saved.get("board"):
            self.show_board(saved["board"], saved["board"])

    def set_system(self, system: str) -> None:
        """The system of the series that is shown: Bazzite has a kernel and a driver of its own."""
        self.system = system
        for name, label in self.board_names.items():
            label.setText(BAZZITE.get(name, BOARD[name]) if system == frames.BAZZITE else BOARD[name])

    def show_board(self, start: dict[str, str], now: dict[str, str]) -> None:
        for name, label in self.board.items():
            key = BAZZITE.get(name, name) if self.system == frames.BAZZITE else name
            value, first = now.get(key, board.NONE), start.get(key, board.NONE)
            _show(label, short(name, value), "setting" if value == first else "changed")
            label.setToolTip(value if value == first else f"{value}. At the start of the series: {first}")

    def _add_row(self) -> None:
        row: dict[str, QLabel] = {}
        for grid, columns in self.grids:
            for number, column in enumerate(columns):
                row[column] = _label(board.NONE, "value")
                grid.addWidget(row[column], len(self.rows) + 2, number)
        self.rows.append(row)

    def show_run(self, run: int, state: str, average: str, note: str) -> None:
        """*run*: its number in the whole series, from 0, with the warm-ups."""
        while run >= len(self.runs):
            self.runs.append({"state": "Waiting", "note": "", "counts": False})
        self.runs[run] = {"state": state, "note": note, "counts": state == "Done" and not note}
        if (place := history.places(self.runs)[run]) is not None:
            self._show_place(place, state, average, note)
            if state == "Running":
                self._show_values(place, {})            # those of a run that failed here before

    def _show_place(self, place: int, state: str, average: str, note: str) -> None:
        while place >= len(self.rows):
            self._add_row()
        row = self.rows[place]
        for column, text in (("Run", str(place + 1)), ("State", state), ("Average", average)):
            row[column].setText(text)
        for column, label in row.items():
            _show(label, label.text(), "changed" if note and column == "State" else "fps" if column == "Average" else "value")
        row["State"].setToolTip(note)

    def show_measured(self, run: int, values: dict[str, str]) -> None:
        if (place := history.places(self.runs)[run]) is not None:
            self._show_values(place, values)

    def _show_values(self, place: int, values: dict[str, str]) -> None:
        for column in (runner.LOW, *measures.COLUMNS):
            self.rows[place][column].setText(values.get(column, board.NONE))

    def text(self, run: int, column: str) -> str:
        return self.rows[run][column].text()
