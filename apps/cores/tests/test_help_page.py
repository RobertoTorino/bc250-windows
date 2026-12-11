# SPDX-License-Identifier: GPL-3.0-or-later
"""The Help page made from the test's own --help: its title, its sections and its tables."""

from __future__ import annotations

from core_unlock.bisect import help_text
from core_unlock.help_page import WINDOW, help_html


def test_the_tests_help_becomes_a_page():
    page = help_html(help_text())
    assert page.startswith("<h1>win-core-unlock test</h1><p class='lead'>finds out whether the BC-250&#x27;s 2 "
                           "switched-off")
    assert page.index("<h2>How it works</h2>") < page.index("<h2>Options</h2>")
    assert "<td class='name'><b>control</b></td>" in page and "<td class='name'><b>post-control</b></td>" in page
    assert "<td class='name'><code>-t, --time SECS</code></td><td>CPU load per attempt" in page
    assert "<td class='name'><code>--load TOOL</code></td><td>load tool" in page
    assert page.count("<td class='name'><code>-") == 13                       # every option of Usage
    assert "More in the wiki: <a href='https://robertotorino.github.io/bc250-windows/apps/cores/'>" in page


def test_a_sentence_above_a_list_of_terms_is_its_paragraph():
    """'For a longer, harsher burn-in ...' then --load: a paragraph and a table, not one run-on line."""
    page = help_html(help_text())
    assert "<p>For a longer, harsher burn-in there is an optional extra, off by default:</p><table>" in page
    assert "<td class='name'><b>--load prime95|both</b></td>" in page


def test_what_the_window_does_is_the_first_paragraph():
    page = help_html(help_text(), WINDOW)
    first = page.index("<p>This window runs the test for you")
    assert page.index("<p class='lead'>") < first < page.index("<h2>How it works</h2>")


def test_text_is_escaped_and_an_empty_help_says_so():
    assert "&lt;b&gt;" in help_html("tool - a <b> test")
    assert help_html("") == "<p>No help text.</p>"
