# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen, with a made-up board; the version and the icons are where the checks expect them."""

from __future__ import annotations

import time

import pytest

from bc250_core.full import popups
from memory_manager import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, board, main_window, request
from memory_manager.main_window import MainWindow


class Use:
    closed = False

    def read(self):
        return round(0.34 * 1024 * board.MB), round(3.8 * 1024 * board.MB)

    def close(self):
        self.closed = True


class Helper:
    """The window with a board of *split* MB, and what it asked the elevated copy."""

    def __init__(self, monkeypatch, split=8192, program=True):
        self.now, self.sent, self.questions, self.yes = board.Board(split, program, time.time() - 600), [], [], True
        monkeypatch.setattr(popups, "confirm", lambda _w, question, *_rest: self.questions.append(question) or self.yes)
        self.open()

    def open(self):
        self.window = MainWindow(lambda: self.now, Use())
        self.window.admin.start = lambda argv: self.sent.append(argv[-1])

    def restart(self, split):
        """The board restarts with *split*, and the app opens again."""
        started = self.window.kept.get("split/when") + 1e-6
        self.window.close()
        self.now = board.Board(split, True, started)
        self.open()

    def after(self):
        return self.window.after_box.value


@pytest.fixture
def helper(qapp, monkeypatch):
    return Helper(monkeypatch)


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_opens(helper):
    window = helper.window
    window.resize(1280, 720)
    window.show()
    window.refresh_button.click()
    assert window.windowTitle() == APP_NAME and window.footer.text() == ""
    assert [box.value for box in (window.split_box, window.after_box, window.gpu_box, window.ram_box)] == [
        "8 GB", "No change", "0.3 of 8 GB", "3.8 of 8 GB"]
    assert window.change_button.isEnabled() and not window.undo_button.isEnabled() and window.hint == main_window.HINT
    window.close()
    assert window.use.closed


def test_a_change_waits_for_the_restart_and_undo_puts_it_back(helper):
    helper.window.change(6144)
    assert helper.sent == ["6144"] and helper.after() == "No change"        # not before the elevated copy is done
    helper.window.asked(request.DONE)
    assert helper.after() == "6 GB" and helper.window.split_box.value == "8 GB" and not helper.window.said
    helper.restart(6144)
    assert (helper.window.split_box.value, helper.after()) == ("6 GB", "No change")
    helper.window.undo()
    helper.window.asked(request.DONE)
    assert helper.sent == ["6144", "8192"] and helper.after() == "8 GB"
    assert helper.questions == ["Change the VRAM split to 6 GB?", "Put the VRAM split back to 8 GB?"]


@pytest.mark.parametrize("take_back", [lambda window: window.undo(), lambda window: window.change(8192)])
def test_a_request_that_waits_can_be_taken_away(helper, take_back):
    helper.window.change(6144)
    helper.window.asked(request.DONE)
    take_back(helper.window)
    helper.window.asked(request.DONE)
    assert helper.sent == ["6144", request.CANCEL] and helper.after() == "No change"
    assert not helper.window.undo_button.isEnabled()


def test_a_restart_without_the_split_is_said(helper):
    helper.window.change(6144)
    helper.window.asked(request.DONE)
    helper.restart(8192)
    assert helper.after() == "Not changed" and "without the split of 6 GB" in helper.window.said
    helper.window.undo()
    assert helper.sent == ["6144", request.CANCEL]


def test_a_no_changes_nothing(helper):
    helper.yes = False
    helper.window.change(6144)
    assert helper.sent == [] and helper.questions
    helper.window.change(8192)                      # what the board has already
    assert len(helper.questions) == 1
    helper.yes = True
    helper.window.change(6144)
    helper.window.admin.declined.emit()
    assert helper.after() == "No change" and "got a no" in helper.window.said
    helper.window.asked(request.NO_PROGRAM)
    assert helper.after() == "No change" and helper.window.said == f"Nothing changed. {request.WORDS[request.NO_PROGRAM]}"


def test_without_the_bootloader_the_split_only_shows(qapp, monkeypatch):
    window = Helper(monkeypatch, program=False).window
    assert window.split_box.value == "8 GB" and window.hint == main_window.NO_PROGRAM
    assert not window.change_button.isEnabled() and not window.undo_button.isEnabled()


def test_a_board_that_does_not_say_its_split(qapp, monkeypatch):
    window = Helper(monkeypatch, split=None).window
    assert [box.value for box in (window.split_box, window.after_box, window.gpu_box, window.ram_box)] == ["—"] * 4
    assert not window.change_button.isEnabled()


def test_every_choice_is_a_split_the_program_writes():
    assert all(request.valid(str(split)) for split in main_window.CHOICES)
