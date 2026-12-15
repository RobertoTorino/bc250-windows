# SPDX-License-Identifier: GPL-3.0-or-later
"""The window offscreen: the card's header and rows, the driver it reads and the mock's pills."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QMessageBox

from bc250_core.card import CardWindow
from gpu_driver import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, driver, mock
from gpu_driver.main_window import MOCK, MainWindow


@pytest.fixture
def asked(monkeypatch):
    """Every question, answered with yes."""
    texts: list[str] = []
    monkeypatch.setattr(QMessageBox, "question",
                        lambda _w, _t, text, *a: texts.append(text) or QMessageBox.StandardButton.Yes)
    return texts


def on(window: MainWindow) -> set[str]:
    return {action for action, pill in window.pills.items() if pill.isEnabled()}


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_is_the_suites_card(qapp):
    window = MainWindow(lambda: (driver.RIGHT, driver.VERSION))
    window.show()
    assert isinstance(window, CardWindow) and window.windowTitle() == APP_NAME
    row = [window.header.title_row.itemAt(i).widget() for i in range(window.header.title_row.count())]
    assert row == [window.header.title, None, window.state, window.refresh_button, window.info]
    assert window.width() == window.card_width(window.driver_box.minimumWidth())
    window.close()


@pytest.mark.parametrize("reading, word, version, kind", [
    ((driver.RIGHT, driver.VERSION), "Installed", "0.7.216.117", "ok"),
    ((driver.OTHER, "1.2.3.4"), "Other", "1.2.3.4", "warn"),
    ((driver.NONE, ""), "None", "\u2014", "warn"),
    ((driver.NO_BOARD, ""), "No BC-250", "\u2014", "neutral"),
])
def test_the_boxes_show_the_driver(qapp, reading, word, version, kind):
    window = MainWindow(lambda: reading)
    assert (window.driver_box.value.text(), window.version_box.value.text()) == (word, version)
    assert (window.state.text(), window.state.kind) == (word, kind)
    assert reading[1] in window.version_box.toolTip()


def test_a_failed_reading_is_said(qapp):
    def fail():
        raise OSError("no")

    assert MainWindow(fail).driver_box.value.text() == "Unknown"


def test_the_steps_never_change_what_was_read(qapp, asked):
    readings = []
    window = MainWindow(lambda: readings.append(1) or (driver.RIGHT, driver.VERSION))
    width = window.driver_box.minimumWidth()
    assert on(window) == {mock.INSTALL} and window.mock_box.value.text() == "None"
    for action in (mock.INSTALL, mock.RESTART, mock.FINISH):
        window.pills[action].click()
        assert window.driver_box.minimumWidth() == width            # the places do not jump
        assert asked[-1].endswith(MOCK) and window.output.toPlainText().startswith("Mock.")
    assert window.mock_box.value.text() == "Installed" and on(window) == {mock.REPAIR, mock.REMOVE}
    window.pills[mock.REMOVE].click()
    assert window.driver_box.value.text() == "Installed" and len(readings) == 1


def test_a_no_does_nothing(qapp, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    window = MainWindow(lambda: (driver.NONE, ""))
    window.pills[mock.INSTALL].click()
    assert window.board.phase == mock.ABSENT and window.output.toPlainText() == ""
