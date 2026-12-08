# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen with the suite's header; the version and the icons are where the checks expect them."""

from __future__ import annotations

from board_test import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from board_test.main_window import MainWindow


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_window_opens_with_the_suites_header(qapp):
    window = MainWindow()
    window.show()
    assert window.windowTitle() == APP_NAME
    assert window.state.text() == "Ready" and window.state.kind == "ok"
    # No words beside the name (owner, 08-12-2026): the state is a symbol at the right end, None the stretch.
    row = [window.header.title_row.itemAt(i).widget() for i in range(window.header.title_row.count())]
    assert row == [window.header.title, None, window.state, window.refresh_button, window.info]
    assert window.state.toolTip() == "Board test: Ready"
    assert window.status_box.caption.text() == "Status"
    window.refresh_button.click()               # the refresh symbol in the title row
    assert window.width() == window.card_width(window.status_box.minimumWidth())
    window.close()
