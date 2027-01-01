# SPDX-License-Identifier: GPL-3.0-or-later
"""The window offscreen: core's template with a page per quickfix. A quickfix's key opens its page, and a page reads when
it opens and when the window has the focus again. The version and the icons are where the checks expect them."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QWidget

from bc250_core.full.pages import PagedWindow
from bc250_core.sensors import Reading
from quickfix import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from quickfix.catalog import QUICKFIXES
from quickfix.main_window import MainWindow
from quickfix.pages import QuickfixPage


class Sensors:
    def read(self):
        return Reading()

    def close(self):
        pass


class Counted(QuickfixPage):
    reads = 0

    def __init__(self, key: str) -> None:
        super().__init__(key, "Info")
        self.contents = QWidget()

    def refresh(self) -> None:
        self.reads += 1
        self.hint = f"{self.quickfix.key} {self.reads}"


@pytest.fixture
def made(qapp, monkeypatch):
    """Makes windows with pages that only count, and closes them."""
    monkeypatch.setattr(MainWindow, "open_sensors", lambda _self: Sensors())
    windows: list[MainWindow] = []

    def make(quickfix: str = "") -> MainWindow:
        windows.append(MainWindow(quickfix, [Counted(entry.key) for entry in QUICKFIXES]))
        return windows[-1]
    yield make
    for window in windows:
        window.close()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_is_the_suites_template_with_a_page_per_quickfix(made):
    window = made()
    window.resize(1280, 720)
    window.show()
    assert isinstance(window, PagedWindow) and window.windowTitle() == APP_NAME
    assert [page.name for page in window.pages] == ["Tools", "Frame rate", "Rescue", "VC"] and window.page == 0
    window.grab()


def test_a_quickfixs_key_opens_its_page(made):
    window = made("rescue")
    assert window.page == 2 and window.message.text() == "rescue 1"
    window.open_quickfix("perflog")                     # a second launch, from another tile of the portal
    assert window.page == 1 and window.message.text() == "perflog 1"
    window.open_quickfix("no such quickfix")
    assert window.page == 1


def test_only_the_open_page_reads_and_never_on_the_timer(made):
    window = made("rescue")
    page = window.quickfixes[2]
    window.tick()
    assert page.reads == 1 and window.quickfixes[1].reads == 0
    window.set_active(False)
    window.set_active(True)
    assert page.reads == 2
    window.say("What a step said")
    window.set_active(False)
    window.set_active(True)
    assert window.message.text() == "What a step said"
    page.refresh_button.click()
    assert page.reads == 4 and window.message.text() == "rescue 4"
