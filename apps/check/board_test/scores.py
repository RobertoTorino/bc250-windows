# SPDX-License-Identifier: GPL-3.0-or-later
"""The counts of the newest results, the health score made from them, and the results card: a picture of the boxes
to share. The window shows the counts in core's MetricBox row; the card draws the same values offscreen."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core.theme import (ACCENT, BLUE, GREEN, GREY, ORANGE, RED, SILVER_TEXT, THEME, header_font, muted,
                              surface_style)

from .runner import ERROR, INFO, SUCCESS, WARNING

# The performance scores are against a stock board, not good or bad: the CPU takes the amber, the GPU the suite's
# blue, so the two are easy to tell apart. The system scores are silver, unlike any other box.
CPU_SCORE, GPU_SCORE = ACCENT, BLUE
SYSTEM_SCORE = SILVER_TEXT

# Share of a full pass each result earns toward the health score.
SCORE_WEIGHT = {SUCCESS: 1.0, INFO: 1.0, WARNING: 0.5, ERROR: 0.0}


@dataclass
class Stats:
    total: int
    passed: int = 0
    warnings: int = 0
    failures: int = 0
    info: int = 0
    hints: int = 0

    @property
    def ran(self) -> int:
        return self.passed + self.warnings + self.failures + self.info

    @property
    def unrun(self) -> int:
        return max(0, self.total - self.ran)

    @property
    def score(self) -> int | None:
        if not self.ran:
            return None
        earned = (self.passed * SCORE_WEIGHT[SUCCESS] + self.info * SCORE_WEIGHT[INFO]
                  + self.warnings * SCORE_WEIGHT[WARNING] + self.failures * SCORE_WEIGHT[ERROR])
        return round(100 * earned / self.ran)

    @classmethod
    def from_results(cls, total: int, results: dict[str, str], hints: int) -> Stats:
        values = list(results.values())
        return cls(total, values.count(SUCCESS), values.count(WARNING), values.count(ERROR),
                   values.count(INFO), hints)


def score_color(score: int | None) -> str:
    if score is None:
        return GREY
    return GREEN if score >= 90 else ORANGE if score >= 70 else RED


def _shown(value: int | None, unit: str = "") -> str:
    return "—" if value is None else f"{value}{unit}"


def card_tiles(stats: Stats, cpu: int | None = None, gpu: int | None = None) -> list[tuple[str, str, str]]:
    """The window's boxes as (value, caption, color): the five counts, then the health score and the performance
    scores. Passed holds the tests that only informed, as the window's box does."""
    score = stats.score
    return [
        (str(stats.passed + stats.info), "Passed", GREEN),
        (str(stats.warnings), "Warnings", ORANGE if stats.warnings else GREY),
        (str(stats.failures), "Errors", ORANGE if stats.failures else GREY),
        (str(stats.hints), "Hints", BLUE),
        (str(stats.unrun), "Not run", GREY),
        (str(stats.total), "Tests", GREY),
        (_shown(score, "%"), "Health score", score_color(score)),
        (_shown(cpu), "CPU score", GREY if cpu is None else CPU_SCORE),
        (_shown(gpu), "GPU score", GREY if gpu is None else GPU_SCORE),
    ]


def _tile(value: str, caption: str, colour: str, value_px: int, caption_px: int, pad: int) -> QFrame:
    """A box as the window draws it: the theme's surface, *colour* as its left edge (GRAY: the suite's blue)."""
    frame = QFrame()
    frame.setStyleSheet(surface_style(BLUE if colour == GREY else colour, radius=6)
                        + "QLabel { background:transparent; border:none; }")
    frame.setMinimumWidth(120)
    col = QVBoxLayout(frame)
    col.setContentsMargins(6, pad - 1, 9, pad - 1)     # 10, pad, 10, pad inside the border
    col.setSpacing(0)
    for text, px, weight in ((value, value_px, 800), (caption, caption_px, 600)):
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet(header_font() + f"font-size:{px}px; font-weight:{weight}; color:{THEME.text};")
        col.addWidget(label)
    return frame


def results_card(stats: Stats, base: int | None = None, extended: int | None = None, cpu: int | None = None,
                 gpu: int | None = None) -> QPixmap:
    """A compact picture to share: the logo and the title on top, the Base and Extended System scores as two large
    tiles, the window's boxes as a 3x3 grid below, drawn offscreen."""
    from . import APP_NAME, LOGO_PATH, __version__

    card = QWidget()
    card.setObjectName("resultsCard")
    card.setStyleSheet(f"#resultsCard {{ background:{THEME.window}; }}")
    col = QVBoxLayout(card)
    col.setContentsMargins(16, 14, 16, 10)
    col.setSpacing(10)

    head = QHBoxLayout()
    head.setSpacing(10)
    logo = QLabel()
    pix = QPixmap(str(LOGO_PATH))
    if not pix.isNull():
        logo.setPixmap(pix.scaled(44, 44, Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation))
    head.addWidget(logo)
    title = QLabel(f"{APP_NAME} Results")
    title.setStyleSheet(header_font() + f"font-size:17px; font-weight:800; color:{THEME.text};")
    head.addWidget(title, 1)
    col.addLayout(head)

    grid = QGridLayout()
    grid.setSpacing(6)
    for column, (value, caption) in enumerate(((base, "Base System"), (extended, "Extended System"))):
        grid.addWidget(_tile(_shown(value), caption, GREY if value is None else SYSTEM_SCORE, 26, 11, 8),
                       0, column * 3, 1, 3)
    for i, (value, caption, colour) in enumerate(card_tiles(stats, cpu, gpu)):
        grid.addWidget(_tile(value, caption, colour, 16, 9, 5), 1 + i // 3, (i % 3) * 2, 1, 2)
    col.addLayout(grid)

    foot = QLabel(f"{APP_NAME} v{__version__} — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    foot.setStyleSheet(f"font-size:9px; color:{muted()};")
    foot.setAlignment(Qt.AlignmentFlag.AlignRight)
    col.addWidget(foot)

    card.adjustSize()
    return card.grab()
