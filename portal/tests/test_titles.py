# SPDX-License-Identifier: GPL-3.0-or-later
"""A title is one line (owner, 22-12-2026): the name under every app and every quickfix fits on one line of its tile. It
is measured as the tile shows it, in Windows' own font, which the portal draws it in, so the test runs on Windows only."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from bc250_portal import MANIFEST
from bc250_portal.design import NAME_FONT, SMALLEST, TILE_W
from bc250_portal.main_window import short_name
from bc250_portal.manifest import load

FONT = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "segoeuib.ttf"
EDGES = 20                      # px beside the name, as Tile.paintEvent has them
TITLES = [tile.short or short_name(tile.name) for entry in load(MANIFEST) for tile in entry.tiles()]
needs_font = pytest.mark.skipif(not FONT.is_file(), reason="Windows' font is not here")


def fits(title: str) -> bool:
    from PyQt6.QtGui import QFont, QFontDatabase, QFontMetrics
    family = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(FONT)))[0]
    for scale in (1.0, SMALLEST):
        font = QFont(family)
        font.setPixelSize(NAME_FONT.at(scale))
        font.setBold(True)
        if QFontMetrics(font).horizontalAdvance(title) > round(TILE_W * scale) - EDGES:
            return False
    return True


@needs_font
@pytest.mark.parametrize("title", TITLES)
def test_a_title_is_one_line(qapp, title):
    assert fits(title), f"{title}: a title is one line, so give it a shorter name"


@needs_font
def test_a_long_title_is_caught(qapp):
    assert not fits("Performance Log Users")
