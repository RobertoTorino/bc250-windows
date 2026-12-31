# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen, with a made-up link; the version and the icons are where the checks expect them."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QObject, pyqtSignal

from hdmi_cec import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, bus, main_window
from hdmi_cec.driver import Reply
from hdmi_cec.main_window import MainWindow, place


class Link(QObject):
    answered = pyqtSignal(str, object, str)
    lost = pyqtSignal(str, bool)
    ready, closed = True, False

    def __init__(self):
        super().__init__()
        self.said = []

    def say(self, word):
        self.said.append(word)

    def close(self):
        self.closed = True


@pytest.fixture
def window(qapp):
    yield MainWindow(lambda: Reply(flags=0x75, physical=0x1000), lambda: "Mi TV", Link())


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_opens(window):
    window.resize(1280, 720)
    window.show()
    assert window.windowTitle() == APP_NAME and window.footer.text() == ""
    assert not window.link.said                                 # nothing goes to the TV before refresh()
    window.refresh_button.click()
    window.link.answered.emit("ask", 0, "")
    assert [box.value for box in (window.power_box, window.name_box, window.input_box)] == ["On", "Mi TV", "HDMI 1"]
    assert window.link.said == ["ask"] and window.hint == main_window.HINT
    window.close()
    assert window.link.closed


def test_each_button_says_its_word(window, monkeypatch):
    logged = []
    monkeypatch.setattr(main_window.applog, "action", logged.append)
    for button in window.buttons.values():
        button.click()
    assert window.link.said == ["on", "standby", "switch", "down", "mute", "up"] and set(window.link.said) < set(bus.WORDS)
    window.link.answered.emit("switch", None, "")
    assert logged == ["The TV was asked to show this board"]


def test_after_a_change_of_power_the_tv_is_asked_again(window):
    window.link.answered.emit("up", None, "")
    assert not any(timer.isActive() for timer in window.later)
    window.link.answered.emit("standby", None, "")
    assert all(timer.isActive() for timer in window.later)
    window.later[0].timeout.emit()
    assert window.link.said == ["ask"]


def test_what_went_wrong_is_shown_until_it_works(window):
    window.link.answered.emit("ask", None, "The TV does not answer.")
    assert window.power_box.value == "—" and window.said == "The TV does not answer."
    window.link.answered.emit("ask", 1, "")
    assert window.power_box.value == "Standby" and window.said == ""
    window.link.lost.emit("Windows asked for permission and got a no.", True)
    assert window.power_box.value == "—" and "Press a button" in window.said


def test_without_the_drivers_command_the_buttons_are_off(qapp):
    window = MainWindow(lambda: None, lambda: "", Link())
    window.refresh()
    assert not window.link.said and not any(button.isEnabled() for button in window.buttons.values())
    assert "39v10" in window.said


def test_the_input_is_named():
    assert [place(one) for one in (0x1000, 0x3000, 0x1200, 0, 0xFFFF)] == ["HDMI 1", "HDMI 3", "1.2.0.0", "—", "—"]
