# SPDX-License-Identifier: GPL-3.0-or-later
"""Help: the app's chapter of the wiki, read in the app (MANUAL.md in a release, the chapter in the checkout)."""

from __future__ import annotations

from board_test import readme


def test_manual_is_the_chapter(tmp_path):
    assert readme.manual_path() == readme.ROOT.parents[1] / "docs" / "apps" / "check.md"      # checkout
    (tmp_path / "MANUAL.md").write_text("# staged\n")                                         # a staged release
    assert readme.manual_path(tmp_path) == tmp_path / "MANUAL.md"
    program = tmp_path / "app"                                       # installed: beside Win-Board-Test.exe
    program.mkdir()
    (program / "MANUAL.md").write_text("# installed\n")
    assert readme.manual_path(tmp_path / "_internal", program) == program / "MANUAL.md"
    assert readme.manual_path(tmp_path / "nothing") == tmp_path / "nothing" / "README.md"


def test_manual_markdown_for_qt(tmp_path):
    text = readme.manual_markdown("![logo](../assets/check/x.webp){ .app-logo }\n", tmp_path)
    assert text == f"![logo]({(tmp_path / 'images').as_posix()}/x.webp)\n"


def test_other_chapters_open_online():
    base = readme.SUITE_MANUAL_URL
    assert base == "https://robertotorino.github.io/bc250-windows/"
    assert readme.online_url("quickfix.md") == base + "apps/quickfix/"
    assert readme.online_url("../SECURITY.md#verifying-a-download") == base + "SECURITY/#verifying-a-download"
    assert readme.online_url("../development/index.md") == base + "development/"
    assert readme.online_url("../index.md") == base


def test_manual_view_shows_the_chapter(qapp):
    view = readme.ReadmeView()
    text = view.browser.toPlainText()
    assert "Read-only diagnostics of the board." in text and "{ .app-logo }" not in text
    view.close()


def test_help_is_a_readable_page(qapp):
    """The chapter in a column, its sections on the left, a search field, Back and Wiki."""
    view = readme.ReadmeView()
    titles = [view.contents.item(row).text() for row in range(view.contents.count())]
    assert titles[0] == "Win Board Test" and view.contents.item(0).font().bold() and "The tests" in titles
    assert not view.back.isEnabled() and view.wiki_url() == readme.SUITE_MANUAL_URL + "apps/check/"
    assert "app-logo" not in view.browser.toHtml() and "<img" in view.browser.toHtml()        # the icon, not the picture
    view.find.setText("vkpeak")
    view.find_next()
    assert view.browser.textCursor().selectedText() == "vkpeak"
    view.close()


def test_a_local_page_opens_and_back_returns(qapp, tmp_path):
    manual = tmp_path / "MANUAL.md"
    manual.write_text("# Manual\n\n[Other](other.md)\n", encoding="utf-8")
    (tmp_path / "other.md").write_text("# Other page\n", encoding="utf-8")
    view = readme.ReadmeView(manual)
    view._follow(readme.QUrl("other.md"))
    assert "Other page" in view.browser.toPlainText() and view.back.isEnabled()
    assert view.wiki_url() == readme.SUITE_MANUAL_URL + "apps/other/"
    view._go_back()
    assert view.contents.item(0).text() == "Manual" and not view.back.isEnabled()
    view.close()


def test_an_unreadable_page_names_no_folder(qapp, tmp_path):
    view = readme.ReadmeView(tmp_path / "gone.md")
    assert str(tmp_path) not in view.browser.toPlainText() and "gone.md" in view.browser.toPlainText()
    view.close()


def test_the_contents_skip_code_blocks():
    text = "# Title\n\n## One\n\n```powershell\n# a comment\n```\n\n## Two\n### Deeper\n"
    assert readme.headings(text) == [(1, "Title"), (2, "One"), (2, "Two")]
