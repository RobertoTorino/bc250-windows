# SPDX-License-Identifier: GPL-3.0-or-later
"""The window offscreen, with settings in memory and no administrator."""

from __future__ import annotations

import time

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from settings_manager import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from settings_manager import board as b
from settings_manager.catalog import BY_KEY, SETTINGS
from settings_manager.main_window import DONE, DONE_NOW, MainWindow


class Registry:
    def __init__(self):
        self.values = {setting.key: setting.normal for setting in SETTINGS}
        self.tasks = set()

    def there(self, setting):
        return True

    def read(self, setting):
        return self.values[setting.key]

    def write(self, setting, value):
        self.values[setting.key] = value

    def has_task(self, setting):
        return setting.key in self.tasks

    def write_task(self, setting, on):
        (self.tasks.add if on else self.tasks.discard)(setting.key)


class Runner(QObject):
    """Windows' question, which the test answers."""
    ended, declined, failed = pyqtSignal(int), pyqtSignal(), pyqtSignal(str)

    def __init__(self, registry):
        super().__init__()
        self.registry, self.commands = registry, []

    def start(self, command):
        self.commands.append(command)

    def yes(self):
        words = self.commands[-1][self.commands[-1].index("--set") + 1:]
        self.ended.emit(b.elevated_main(words, self.registry))


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    registry = Registry()
    made = MainWindow(b.Board(tmp_path / "app", registry, lambda: 1000.0, set), Runner(registry))
    made.resize(1920, 1080)
    made.show()
    yield made
    made.close()


def settle(window):
    """Until the thread that writes the user's own values is done."""
    until = time.monotonic() + 5
    while window.changes and time.monotonic() < until:
        QApplication.processEvents()
    assert not window.changes


def box(window, key):
    return next(one for one in window.boxes if one.setting.key == key)


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_opens_with_every_setting_on(window):
    assert window.windowTitle() == APP_NAME and window.columns == 4
    assert [one.words() for one in window.boxes] == ["On"] * len(SETTINGS)
    assert not window.apply_button.isEnabled() and not window.undo_button.isEnabled()


def test_a_switch_changes_nothing_by_itself(window):
    box(window, "ai").click()
    box(window, "location").click()
    assert box(window, "ai").words() == "Goes off with Apply"
    assert window.apply_button.caption == "2 changes, then a restart" and window.apply_button.isEnabled()
    window.look()                                       # the next look leaves the switch alone
    assert box(window, "ai").words() == "Goes off with Apply"
    assert window.board.registry.values["ai"] == 2 and not window.runner.commands
    window.refresh()
    assert box(window, "ai").words() == "On" and not window.apply_button.isEnabled()


def test_apply_asks_once_and_undo_all_puts_it_back(window):
    before = dict(window.board.registry.values)
    for one in window.boxes:
        one.click()
    window.pad_button("x")
    assert len(window.runner.commands) == 1 and not window.apply_button.isEnabled()
    window.pad_button("x")                              # nothing more while it waits
    assert window.board.registry.values == before       # not even the user's own, before the answer
    window.runner.yes()
    settle(window)
    assert len(window.runner.commands) == 1 and window.said == DONE
    assert {one.words() for one in window.boxes if not one.setting.at_once} == {"Off after a restart"}
    assert {one.words() for one in window.boxes if one.setting.at_once} == {"Off"}
    window.pad_button("y")
    window.runner.yes()
    settle(window)
    assert window.board.registry.values == before and not window.undo_button.isEnabled()


def test_no_administrator_changes_nothing(window):
    before = dict(window.board.registry.values)
    box(window, "phone").click()
    box(window, "ai").click()
    window.apply()
    window.runner.declined.emit()
    assert window.board.registry.values == before and window.board.before == {}
    assert window.said == "Nothing changed: no administrator."
    assert box(window, "ai").words() == "Goes off with Apply" and window.apply_button.isEnabled()


def test_the_users_own_setting_needs_no_administrator(window):
    box(window, "widgets").click()
    window.apply()
    settle(window)
    assert not window.runner.commands and window.board.registry.values["widgets"] == 0 and window.said == DONE


def test_what_windows_refuses_is_said(window):
    box(window, "ai").click()
    window.apply()
    window.runner.ended.emit(1)
    settle(window)
    assert window.said == "Windows did not take: Windows AI Components."
    assert box(window, "ai").words() == "On"


def test_restart_is_there_while_a_change_waits_and_asks_first(window, monkeypatch):
    from settings_manager import restart
    restarts, answers = [], [restart.CANCEL, restart.YES, restart.NO]
    monkeypatch.setattr(restart, "ask", lambda _window: answers.pop(0))
    monkeypatch.setattr(restart, "restart_windows", lambda: restarts.append(1))
    assert not window.restart_button.isEnabled()
    box(window, "widgets").click()
    assert not window.restart_button.isEnabled()        # not before Apply
    window.apply()
    settle(window)
    assert window.restart_button.isEnabled()
    window.restart_button.click()
    assert not restarts and window.isVisible()
    window.restart_button.click()
    assert restarts == [1] and window.isVisible()
    window.restart_button.click()
    assert restarts == [1] and not window.isVisible()


def test_each_button_shows_its_highest_kind(window):
    assert [button.mark for button in (window.apply_button, window.undo_button, window.restart_button)] == [
        "board", "board", "risk"]


def test_the_question_has_yes_no_and_cancel(qapp):
    from settings_manager import restart
    for answer, word in ((restart.YES, "Yes"), (restart.NO, "No"), (restart.CANCEL, "Cancel")):
        question = restart.Question()
        question.show()
        assert question.buttons[answer].text() == word and question.buttons[restart.CANCEL].isDefault()
        question.buttons[answer].click()
        assert question.result() == answer and not question.isVisible()
    question = restart.Question()
    question.show()
    question.reject()                                   # Escape, and B on a controller
    assert question.result() == restart.CANCEL


def test_every_text_fits_its_box(window):
    from PyQt6.QtCore import QRect, Qt
    from PyQt6.QtGui import QFont, QFontMetrics
    from settings_manager import box as look
    for setting in BY_KEY.values():
        font = QFont(window.boxes[0].font())
        font.setPixelSize(look.LOSS_FONT)
        font.setWeight(QFont.Weight.Medium)
        wide = look.W - 2 * look.EDGE
        used = QFontMetrics(font).boundingRect(QRect(0, 0, wide, 500), int(Qt.TextFlag.TextWordWrap), f"Off: {setting.loss}")
        assert used.height() <= 64 and used.width() <= wide, setting.name


def test_every_box_and_button_fits_a_full_hd_screen(window):
    QApplication.processEvents()
    assert window.scroll.verticalScrollBar().maximum() == 0


def test_game_bars_recording_goes_off_without_an_administrator(window):
    box(window, "gamebar").click()
    assert window.apply_button.caption == "1 change"
    window.pad_button("x")
    settle(window)
    assert not window.runner.commands and window.board.registry.values["gamebar"] == 0
    assert window.said == DONE_NOW and box(window, "gamebar").words() == "Off" and not window.restart_button.isEnabled()


def test_the_power_button_alone_needs_no_restart(window):
    box(window, "powerbutton").click()
    assert window.apply_button.caption == "1 change"
    window.pad_button("x")
    window.runner.yes()
    settle(window)
    assert window.said == DONE_NOW and box(window, "powerbutton").words() == "Off"
    assert not window.restart_button.isEnabled()
