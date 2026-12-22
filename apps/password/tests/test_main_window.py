# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen in the suite's full-screen template with a password. Copy puts it on the clipboard for a
while. A new password, the end of the time and closing take it off again. Nothing is written to a file."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QGuiApplication

from bc250_core.widgets import accent
from password_generator import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from password_generator.generator import LONG, SHORT, meets_rules
from password_generator.main_window import ABOUT, CLIPBOARD_SECONDS, SECRET_FORMATS, STANDARD, MainWindow


@pytest.fixture
def window(qapp):
    QGuiApplication.clipboard().clear()
    window = MainWindow()
    window.show()
    yield window
    window.close()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_window_opens_with_a_password_and_its_buttons(window):
    assert window.windowTitle() == APP_NAME and [page.name for page in window.pages] == ["Password"]
    assert meets_rules(window.password) and window.password_label.text() == window.password
    assert len(window.password) == SHORT
    assert [button.text() for button in window.length_buttons.values()] == ["8 characters", "15 characters"]
    assert window.length_buttons[SHORT].color == accent() and window.length_buttons[LONG].color is None
    assert (window.copy_button.text(), window.copy_button.caption) == ("Copy", "For 60 seconds")
    assert QGuiApplication.clipboard().text() == ""            # nothing is copied until you ask


def test_the_password_is_in_a_fixed_width_font(window):
    assert window.password_label.fontInfo().fixedPitch()


def test_the_password_is_shown_as_plain_text(window):
    """A password with angle brackets is shown as it is, not read as markup."""
    from PyQt6.QtCore import Qt
    assert window.password_label.textFormat() == Qt.TextFormat.PlainText


@pytest.mark.parametrize("length", [SHORT, LONG])
def test_each_length_makes_a_new_password_of_its_length(window, length):
    seen = {window.password}
    for _ in range(20):
        window.length_buttons[length].click()
        assert meets_rules(window.password, length) and window.password_label.text() == window.password
        seen.add(window.password)
    assert len(seen) == 21
    assert [size for size, button in window.length_buttons.items() if button.color == accent()] == [length]
    window.new_button.click()                                   # another one of the same length
    assert meets_rules(window.password, length) and window.password not in seen


def test_the_info_symbol_names_the_standards_with_both_lengths(window):
    assert "NIST SP 800-63B" in STANDARD and "OWASP" in STANDARD and STANDARD in ABOUT
    assert "8 characters only for an account that also has a second sign-in step" in STANDARD
    assert "15 characters where the password is the only step" in STANDARD


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1280, 800)])
def test_a_long_password_fits_the_window(window, qapp, size):
    window.resize(*size)
    window.length_buttons[LONG].click()
    qapp.processEvents()
    assert window.password_label.sizeHint().width() <= window.password_label.width()


def test_copy_puts_the_password_on_the_clipboard_as_a_secret(window):
    window.copy_button.click()
    clipboard = QGuiApplication.clipboard()
    assert clipboard.text() == window.password
    for name in ("ExcludeClipboardContentFromMonitorProcessing", "CanIncludeInClipboardHistory",
                 "CanUploadToCloudClipboard"):
        format_name = f'application/x-qt-windows-mime;value="{name}"'
        assert SECRET_FORMATS[format_name] == b"\x00\x00\x00\x00"      # a DWORD of zero: not in the history
        assert bytes(clipboard.mimeData().data(format_name)) == SECRET_FORMATS[format_name]
    assert window.timer.isActive() and window.seconds_left == CLIPBOARD_SECONDS
    assert window.copy_button.caption == "On the clipboard, 60 s left" and window.copy_button.color == accent()


def test_the_clipboard_is_cleared_when_the_time_is_over(window):
    window.copy_button.click()
    for second in range(CLIPBOARD_SECONDS - 1):
        window.count_down()
        assert QGuiApplication.clipboard().text() == window.password
        assert window.copy_button.caption == f"On the clipboard, {CLIPBOARD_SECONDS - 1 - second} s left"
    window.count_down()
    assert QGuiApplication.clipboard().text() == ""
    assert not window.timer.isActive() and window.copy_button.caption == "For 60 seconds"
    assert window.copy_button.color is None
    assert window.password_label.text() == window.password      # still in the window, to copy again


def test_a_new_password_takes_the_old_one_off_the_clipboard(window):
    window.copy_button.click()
    window.length_buttons[LONG].click()
    assert QGuiApplication.clipboard().text() == ""
    assert not window.timer.isActive() and window.copy_button.caption == "For 60 seconds"


def test_what_you_copied_elsewhere_stays_on_the_clipboard(window):
    window.copy_button.click()
    QGuiApplication.clipboard().setText("something else")
    window.count_down()
    assert QGuiApplication.clipboard().text() == "something else"
    assert not window.timer.isActive() and window.copy_button.caption == "For 60 seconds"
    window.close()
    assert QGuiApplication.clipboard().text() == "something else"


def test_closing_ends_the_password(qapp):
    window = MainWindow()
    window.show()
    window.copy_button.click()
    window.close()
    assert QGuiApplication.clipboard().text() == ""
    assert window.password == "" and window.password_label.text() == ""


def test_nothing_is_written(window, settings_dir, tmp_path, monkeypatch):
    """The folder the settings would go to stays empty."""
    window.copy_button.click()
    window.length_buttons[LONG].click()
    window.close()
    assert not settings_dir.exists() or not any(settings_dir.rglob("*"))


def test_the_package_opens_no_file_and_keeps_no_setting():
    for source in (ROOT / "password_generator").glob("*.py"):
        text = source.read_text(encoding="utf-8")
        if source.name in ("main_window.py", "generator.py"):
            for word in ("open(", "write_text", "write_bytes", "QSettings", "open_settings", "logging", "print("):
                assert word not in text, f"{source.name}: {word}"
