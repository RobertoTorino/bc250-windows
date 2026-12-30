# SPDX-License-Identifier: GPL-3.0-or-later
"""One log on its own: its frame times, its numbers, and which part of it counts. A log runs from the game's start, so
the menus and loading screens around a benchmark are cut off here. The file itself stays as it is."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QDoubleSpinBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget)

from bc250_core import applog
from bc250_core.full import design, popups
from bc250_core.picture_dialog import PictureDialog, share_folder
from bc250_core.symbols import RoundSymbol, camera
from bc250_core.widgets import InfoButton, MetricBox, same_width

from . import APP_ID, frames
from .charts import NUMBERS, Lines, titled, without

LINES_FONT = 12                                 # px of the chart's text at its own size


class LogDialog(QDialog):
    def __init__(self, log: frames.Log, game: str, start: float, end: float, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{game} on {log.system}")
        self.resize(820, 460)
        self.log, self.game = log, game
        self.length = frames.seconds(log.times)
        layout = QVBoxLayout(self)
        self.graphs = QWidget()                     # what the camera prints
        graphs = QVBoxLayout(self.graphs)
        graphs.setContentsMargins(0, 0, 0, 0)
        self.boxes = {key: MetricBox(name) for name, key in NUMBERS}
        self.boxes["stutter"] = MetricBox("Stutter")
        self.boxes["seconds"] = MetricBox("Seconds")
        row = QHBoxLayout()
        same_width(list(self.boxes.values()))
        for box in self.boxes.values():
            row.addWidget(box)
        row.addStretch(1)
        self.info = InfoButton("Set the part that counts, without menus and loading screens. The file stays as it is.",
                               "Which part counts")
        self.print_button = RoundSymbol("Print: a picture of the graph, to save, copy or share", camera)
        self.print_button.clicked.connect(self.print_graph)
        self.symbols = (self.print_button, self.info)               # not in a picture
        for symbol in self.symbols:
            row.addWidget(symbol, 0, Qt.AlignmentFlag.AlignTop)
        graphs.addLayout(row)
        self.lines = Lines()
        self.lines.set_size(popups.px(design.POPUP_CAPTION) / LINES_FONT)
        self.lines.show_times({log.system: log.times})
        graphs.addWidget(self.lines, 1)
        layout.addWidget(self.graphs, 1)
        self.start, self.end = self._second(start), self._second(end if end > 0 else self.length)
        cut = QHBoxLayout()
        for text, field in (("From", self.start), ("To", self.end)):
            cut.addWidget(QLabel(text))
            cut.addWidget(field)
        cut.addStretch(1)
        layout.addLayout(cut)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.start.valueChanged.connect(self.show_part)
        self.end.valueChanged.connect(self.show_part)
        self.show_part()

    def _second(self, value: float) -> QDoubleSpinBox:
        field = QDoubleSpinBox()
        field.setDecimals(1)
        field.setSuffix(" s")
        field.setRange(0, round(self.length + 0.05, 1))
        field.setValue(value)
        return field

    def part(self) -> tuple[float, float]:
        """(start, end) in seconds; an end of 0 is the log's own end."""
        end = self.end.value()
        return self.start.value(), 0.0 if end >= self.end.maximum() - 0.1 else end

    def print_graph(self) -> None:
        applog.action(f"Print the graph: {self.game} on {self.log.system}")
        picture = titled(without(self.graphs, self.symbols), self.game, f"1 {self.log.system} run")
        popups.ask(PictureDialog(picture, f"{self.game} on {self.log.system}", share_folder(APP_ID), self,
                                 preview=popups.picture_size()))

    def show_part(self) -> None:
        start, end = self.part()
        times = frames.cut(self.log.times, start, end)
        found = frames.stats(times)
        for _name, key in NUMBERS:
            self.boxes[key].set_value(f"{getattr(found, key):.1f}" if found else "—")
        self.boxes["stutter"].set_value(f"{found.stutter:.1f}%" if found else "—",
                                        "Frames that took over twice as long as the middle one")
        self.boxes["seconds"].set_value(f"{frames.seconds(times):.0f}")
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(found is not None)
        self.lines.show_kept(start, end)
