# SPDX-License-Identifier: GPL-3.0-or-later
"""The window offscreen: the map of an unlocked and of a stock board, and what it says without the values."""

from __future__ import annotations

import logging

import pytest
from PyQt6.QtWidgets import QFileDialog

from bc250_core.full import popups
from bc250_core.theme import STATE_COLORS
from conftest import STOCK, UNLOCKED, answer
from cu_unlock import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, board, results
from cu_unlock.main_window import MainWindow

ALL = [["On"] * 5, ["On"] * 5, ["On"] * 4 + ["Off"], ["On"] * 5]
UNKNOWN = [["—"] * 5] * 4


@pytest.fixture
def opened(qapp, monkeypatch):
    windows = []
    monkeypatch.setattr(MainWindow, "open_sensors", lambda _self: None)

    def make(mode=UNLOCKED, off=0x4000, read=None) -> MainWindow:
        window = MainWindow(read or (lambda: board.read(lambda: answer(mode, off))))
        windows.append(window)
        window.resize(1280, 720)
        window.show()
        qapp.processEvents()
        return window
    yield make
    for window in windows:
        window.close()


def words(window) -> list[list[str]]:
    return [[box.value for box in line] for line in window.map.boxes]


def masks(window) -> list[str]:
    return [text.value for text in window.map.mask_texts]


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_an_unlocked_board(opened, qapp, results_file, kept):
    results.keep(results_file())
    window = opened()
    assert window.windowTitle() == APP_NAME and window.hint.startswith("38 of 40") and window.said == ""
    assert masks(window) == ["0x1f", "0x1f", "0x0f", "0x1f"] and window.map.mask_texts[2].caption == "01111"
    bad, random = window.map.boxes[2][4], window.map.boxes[1][3]
    assert (bad.value, bad.color) == ("Off, bad", STATE_COLORS["warn"]) and "passed 0 of 2 tests" in bad.toolTip()
    assert random.value == "On, random" and window.map.boxes[0][0].color == STATE_COLORS["ok"]
    for size in ((1920, 1080), (1280, 720)):                                # the lowest row is on the page
        window.resize(*size)
        qapp.processEvents()
        window.grab()
        assert window.map.boxes[3][0].geometry().bottom() <= window.map.height()


def test_a_stock_board_shows_its_24(opened, results_file):
    results.keep(results_file())
    window = opened(STOCK)
    assert window.hint.startswith("24 of 40") and masks(window) == ["0x07", "0x07", "0x07", "0x0b"]
    assert words(window)[3] == ["On", "On", "Off", "On", "Off"] and words(window)[2][4] == "Off, bad"


def test_an_unlocked_board_needs_no_file(opened):
    """It showed only dashes until a file was chosen (owner, 31-12-2026)."""
    window = opened()
    assert words(window) == ALL and masks(window) == ["0x1f", "0x1f", "0x0f", "0x1f"]
    assert window.hint.startswith("38 of 40") and "which ones are bad" in window.hint


def test_a_stock_board_without_a_file_only_has_the_number(opened):
    window = opened(STOCK)
    assert words(window) == UNKNOWN and window.hint.startswith("24 of 40") and "results file" in window.hint


def test_another_unlock_than_in_the_file(opened, results_file):
    results.keep(results_file())
    window = opened(off=0x4010)
    assert masks(window) == ["0x0f", "0x1f", "0x0f", "0x1f"] and words(window)[2][4] == "Off"
    assert "36 of 40" in window.said and "not used" in window.said


def test_no_driver_and_no_answer(opened):
    def fail(error):
        raise error
    assert "not installed" in opened(read=lambda: fail(FileNotFoundError())).hint
    window = opened(read=lambda: fail(OSError("no")))
    assert window.hint == "The GPU's driver did not answer: no." and words(window) == UNKNOWN


def test_choosing_a_file(opened, monkeypatch, results_file, kept, caplog):
    window, asked, path = opened(), [], results_file()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))
    monkeypatch.setattr(popups, "confirm", lambda _w, question, facts, _yes: asked.append(facts))
    window.results_button.click()
    assert "board-9" in asked[0] and not kept.exists() and words(window) == ALL     # a no
    monkeypatch.setattr(popups, "confirm", lambda *_: True)
    with caplog.at_level(logging.INFO, logger=APP_ID):
        window.results_button.click()
    assert kept.is_file() and words(window)[2][4] == "Off, bad" and "board-9" not in caplog.text
    results_file(board="other")
    window.results_button.click()
    assert "checksum" in window.said and words(window)[2][4] == "Off, bad"        # the copy stays


def test_a_damaged_copy_is_said(opened, kept):
    kept.parent.mkdir(parents=True)
    kept.write_text("{", encoding="utf-8")
    assert "not a results file" in opened().said
