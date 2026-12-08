# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen with the suite's header and shows the chosen drive's three values and its specs; the
version and the icons are where the checks expect them."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtWidgets import QHBoxLayout, QLabel
from fakes import FakeSource, health, samsung, setups, usage

from bc250_core.theme import GREEN, ORANGE, RED
from ssd_check import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, smart
from ssd_check.main_window import HIDDEN, MainWindow

DATA = Path("C:/Users/user/AppData/Local/bc250-windows-suite/win-ssd-check")


def window(source=None, usage_=usage, **kwargs) -> MainWindow:
    w = MainWindow(source=source or FakeSource(), threaded=False, data=DATA, usage=usage_, **kwargs)
    w.show()
    return w


def edge(box) -> str:
    return box.styleSheet()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_recorded_drive_in_the_header(qapp):
    w = window()
    assert w.windowTitle() == APP_NAME
    assert w.state.text() == "No problems reported" and w.state.kind == "ok" and w.state.colour() == GREEN
    assert [b.caption.text() for b in (w.health_box, w.free_box, w.serial_pill, w.measure_pill)] == [
        "Health", "Free space", "Serial", "Measured R / W MB/s"]
    assert (w.health_box.value.text(), w.cycles_box.value.text(), w.hours_box.value.text(),
            w.days_box.value.text()) == ("99 %", "211", "1,928", "80")          # 1,928 h: 80 full days
    assert GREEN.lower() in edge(w.health_box).lower()
    assert "0.2 years" in w.hours_box.toolTip()
    assert w.drive_box.count() == 1 and not w.drive_box.isEnabled() and w.drive_box.currentText() == "Drive 1"
    assert w.model.text() == "Samsung SSD 9100 PRO 2TB · 2.0 TB"
    assert w.detail.text().startswith("NVMe drive, read at ")
    w.close()


def test_several_drives_are_chosen_from_the_list_and_kept_on_refresh(qapp):
    w = window(setups())
    assert [w.drive_box.itemText(i) for i in range(w.drive_box.count())] == ["Drive 1", "Drive 2", "Drive 3"]
    w.drive_box.setCurrentIndex(2)
    assert w.health_box.value.text() == "0 %" and ORANGE.lower() in edge(w.health_box).lower()   # endurance used up
    w.refresh()
    assert w.drive_box.currentIndex() == 2 and w.model.text().startswith("Generic NVMe SSD 512GB")
    w.close()


def test_a_warning_turns_the_state_and_the_health_red(qapp):
    disk = samsung()
    disk.health = health(used=4, warning=1)
    w = window(FakeSource([disk]))
    assert w.state.text() == "The drive reports a problem" and w.state.kind == "bad"
    assert "little spare space left" in w.state.toolTip()
    assert RED.lower() in edge(w.health_box).lower()
    w.close()


def test_partly_read_and_no_drive_and_windows_not_answering(qapp):
    disk = samsung()
    disk.health, disk.health_error = None, "Windows did not answer (error 1)"
    w = window(FakeSource([disk]))
    assert w.state.text() == "Partly read" and w.state.kind == "warn"
    assert w.health_box.value.text() == "Not reported" and w.hours_box.value.text() == "—"
    assert w.firmware_box.value.text() == "1B2QNXH7"
    w.source = FakeSource([])
    w.refresh()
    assert w.state.text() == "No NVMe drive found" and w.drive_box.count() == 0
    assert w.health_box.value.text() == "—" and not w.update_box.isEnabled()
    w.source = FakeSource(down=True)
    w.refresh()
    assert w.state.text() == "The drives could not be read" and w.state.kind == "bad"
    assert "did not list" in w.detail.text() and w.refresh_button.isEnabled()
    w.close()


def test_the_threaded_read_reports_back(qapp):
    from PyQt6.QtTest import QTest
    w = MainWindow(source=FakeSource(), data=DATA, usage=usage)
    for _ in range(100):
        if w.drives:
            break
        QTest.qWait(20)
    assert w.health_box.value.text() == "99 %" and not w.readers
    w.close()


def test_the_specs_are_pills(qapp):
    w = window()
    assert [b.caption.text() for b in w.specs] == [
        "Power cycles", "Power-on hours", "Power-on days", "Drive",
        "Host reads", "Host writes", "Firmware", "Update",
        "Interface", "Speed", "Board link", "Rated R / W MB/s"]
    assert [b.value.text() for b in w.specs] == [
        "211", "1,928", "80", "Disk 0",
        "13.1 TB", "20.3 TB", "1B2QNXH7", "Samsung",
        "NVMe 2.0", "PCIe 3.0 x4", "—", "14,700 / 13,400"]
    assert w.device_box.toolTip() == r"\\.\PhysicalDrive0" and "PCIe 5.0 x4" in w.speed_box.toolTip()
    assert "does not report" in w.board_box.toolTip()
    assert w.serial_pill.value.text() == HIDDEN and w.measure_pill.value.text() == "Test"
    assert len({b.minimumWidth() for b in w.specs}) == 1                 # all as wide as the widest
    w.close()


def test_update_opens_the_makers_firmware_page_or_a_search(qapp, monkeypatch):
    """The owner, 07-12-2026: Windows has no firmware catalog, so Update links to the maker's page."""
    from ssd_check import main_window
    opened = []
    monkeypatch.setattr(main_window, "open_path", opened.append)
    w = window(setups())
    assert w.update_box.isEnabled() and "Samsung's firmware page" in w.update_box.toolTip()
    w.update_box.click()
    w.drive_box.setCurrentIndex(2)
    assert w.update_box.value.text() == "Search" and "search the web" in w.update_box.toolTip()
    w.update_box.click()
    assert opened == [smart.FIRMWARE_PAGES[0][2], smart.firmware_page("Generic NVMe SSD 512GB")[1]]
    w.close()


def test_the_serial_shows_in_a_popup_and_the_pill_keeps_its_width(qapp):
    w = window(setups())
    width = w.serial_pill.width()
    assert w.serial_pill.value.text() == HIDDEN and "SERIAL" not in w.serial_pill.toolTip()
    w.serial_pill.click()
    labels = w.serial_popup.findChildren(QLabel)
    assert [label.text() for label in labels] == ["S0TESTSERIAL0000000X"] and w.serial_popup.isVisible()
    assert w.serial_pill.value.text() == HIDDEN and w.serial_pill.width() == width
    w.drive_box.setCurrentIndex(1)                                      # another drive: the popup goes
    assert w.serial_popup is None
    w.serial_pill.click()
    assert w.serial_popup.findChildren(QLabel)[0].text() == "HYNIX-SERIAL"
    w.refresh()                                                         # and after a refresh
    assert w.serial_popup is None
    w.drive_box.setCurrentIndex(2)                                      # a drive without a serial
    assert w.serial_pill.value.text() == "—" and not w.serial_pill.isEnabled()
    w.close()


def test_the_board_holding_the_drive_back_is_orange(qapp):
    w = window(setups())
    w.drive_box.setCurrentIndex(2)
    assert ORANGE.lower() in edge(w.board_box).lower()
    assert "about 1,970 MB/s" in w.board_box.toolTip() and "holds it back" in w.board_box.toolTip()
    assert w.rated_box.value.text() == "Unknown" and "about 3,940 MB/s" in w.rated_box.toolTip()
    w.drive_box.setCurrentIndex(1)
    assert GREEN.lower() in edge(w.board_box).lower() and "fast enough" in w.board_box.toolTip()
    w.close()


def test_measuring_shows_the_speeds_per_drive(qapp, tmp_path, monkeypatch):
    from ssd_check import main_window
    monkeypatch.setattr(main_window.speedtest, "measure", lambda folder: (3127.4, 2913.6))
    w = window(setups())
    monkeypatch.setattr(w, "test_folder", lambda drive: tmp_path if drive.device == "Disk 0" else None)
    w.show_drive()
    assert w.measure_pill.value.text() == "Test" and w.measure_pill.isEnabled()
    w.measure_pill.click()
    assert w.measure_pill.value.text() == "3,127 / 2,914" and w.speed_test is None
    w.drive_box.setCurrentIndex(2)                                      # no drive letter: nothing to measure
    assert w.measure_pill.value.text() == "—" and not w.measure_pill.isEnabled()
    assert "drive letter" in w.measure_pill.toolTip()
    w.drive_box.setCurrentIndex(0)
    assert w.measure_pill.value.text() == "3,127 / 2,914"
    monkeypatch.setattr(main_window.speedtest, "measure", lambda folder: (_ for _ in ()).throw(
        main_window.speedtest.SpeedError("Not enough free space on the drive")))
    w.measure_pill.click()
    assert w.measure_pill.value.text() == "Failed" and "free space" in w.measure_pill.toolTip()
    w.close()


def test_the_test_goes_in_the_apps_folder_when_it_is_on_the_drive(qapp):
    w = window(setups())
    assert w.test_folder(w.drives[0]) == Path("C:/Users/user/AppData/Local/bc250-windows-suite/win-ssd-check")
    w.close()


def test_screenshot_saves_the_window_as_a_png_beside_the_drive_list(qapp, tmp_path, shown):
    from PyQt6.QtGui import QImage
    w = window(setups(), pictures_=tmp_path / "shots")
    assert w.shot_button.text() == "Screenshot"
    button, chooser = w.shot_button.geometry(), w.drive_box.geometry()
    assert abs(button.center().y() - chooser.center().y()) <= 2 and button.left() > chooser.right()   # its line
    w.shot_button.click()
    w.shot_button.click()                                                   # a second in the same second: (2)
    files = sorted((tmp_path / "shots").iterdir())
    assert len(files) == 2 and all(f.suffix == ".png" and f.name.startswith(f"{APP_NAME} ") for f in files)
    image = QImage(str(files[0]))
    assert not image.isNull() and image.width() == w.width()
    assert w.shot_note.text().startswith(f"Saved: {APP_NAME} ") and w.serial_pill.value.text() == HIDDEN
    assert sorted(shown) == files                                           # Explorer shows each
    w.close()


def test_a_screenshot_that_cannot_be_written_says_so(qapp, tmp_path, shown):
    blocker = tmp_path / "file"
    blocker.write_text("")                                                  # a file where the folder should be
    w = window(pictures_=blocker / "shots")
    w.shot_button.click()
    assert w.shot_note.text() == "The screenshot could not be saved" and shown == []
    w.close()


def test_screenshot_names_never_overwrite(tmp_path):
    import datetime
    from ssd_check.main_window import screenshot_path
    now = datetime.datetime(2026, 11, 5, 18, 4, 9)
    first = screenshot_path(tmp_path, now)
    assert first.name == "Win SSD Check 2026-11-05 18-04-09.png"
    first.write_bytes(b"")
    assert screenshot_path(tmp_path, now).name == "Win SSD Check 2026-11-05 18-04-09 (2).png"


def test_the_free_space_beside_the_health(qapp):
    """Owner, 28-11-2026: the drive's free space in the top row. Each volume counts once (D:\\ is also mounted in a
    folder), and the tooltip names no mount path."""
    w = window(setups())
    w.drive_box.setCurrentIndex(1)
    assert w.free_box.value.text() == "1.0 TB"
    assert w.free_box.toolTip() == "1.0 TB free of 2.0 TB, on 1 mounted volume"
    assert "\\" not in w.free_box.toolTip()
    w.close()
    w = window(usage_=lambda point: (_ for _ in ()).throw(OSError(5, "Access is denied")))
    assert w.free_box.value.text() == "—" and "drive letter" in w.free_box.toolTip()
    w.close()


def test_refresh_and_the_i_at_the_right_of_the_top_row(qapp):
    """Owner, 28-11-2026: no Refresh pill; the refresh symbol and then the i at the right end of the title row, and
    the window as wide as its widest row and the margin after it: the four pills, or the boxes under them once they
    have a drive's values (no icon, owner, 04-12-2026)."""
    w = window()
    title_row = next(layout for layout in w.findChildren(QHBoxLayout) if layout.indexOf(w.about) >= 0)
    assert title_row.indexOf(w.refresh_button) == title_row.indexOf(w.about) - 1
    assert title_row.indexOf(w.about) == title_row.count() - 1                    # the last, at the right
    right = max(box.mapTo(w, box.rect().topRight()).x() for box in (w.measure_pill, w.rated_box))  # the widest row
    assert w.width() == w.sizeHint().width() and 0 < w.width() - right <= 24      # the margin after it
    calls = []
    w.refresh = lambda: calls.append(1)
    w.refresh_button.click()
    assert calls == [1]
    w.close()


@pytest.mark.parametrize("text", ["udisks", "fwupd", "SATA SSD reports", "root", "/dev"])
def test_no_linux_words_in_the_about_text(text):
    from ssd_check.main_window import ABOUT
    assert text not in ABOUT
