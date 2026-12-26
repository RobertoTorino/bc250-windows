# SPDX-License-Identifier: GPL-3.0-or-later
"""The static content: the region tables are square, and the texts are plain text in HTML."""

from __future__ import annotations

from datstation import ROOT, history, regions
from datstation.text import console_html, region_html


def test_every_console_has_a_name_and_a_year():
    assert [console.short_name for console in history.CONSOLES][:2] == ["PlayStation", "PlayStation 2"]
    assert all(console.year.isdigit() for console in history.CONSOLES)
    assert history.search_url("Sony PSX (2003)") == "https://www.google.com/search?q=Sony%20PSX%20%282003%29&tbm=isch"


def test_the_text_of_a_console_is_escaped():
    console = history.Console("A & B (2000)", "1M sold", "2 titles,\n<b>", "None")
    text = console_html(console)(lambda size: size, "#888")
    assert "A &amp; B" in text and "&lt;b&gt;" in text and "2 titles<" in text


def test_no_console_pictures_ship():
    assert not (ROOT / "images" / "consoles").exists()


def test_the_region_tables_are_square():
    for section in regions.SECTIONS:
        if section.table is not None:
            assert all(len(row) == len(section.table.headers) for row in section.table.rows), section.console
            assert section.table.rows[0][0] in region_html(section)(lambda size: size, "#888")
