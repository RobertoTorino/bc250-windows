# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen in core's full-screen template and shows the chosen drive on its two pages; the version
and the icons are where the checks expect them."""

from __future__ import annotations

from pathlib import Path

import pytest
from fakes import FakeSource, generic, health, hynix, samsung, setups, usage

from ssd_check import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, main_window, smart
from ssd_check.main_window import NONE, WARN, MainWindow

DATA = Path("C:/Users/user/AppData/Local/bc250-windows-suite/win-ssd-check")


def window(source=None, usage_=usage, **kwargs) -> MainWindow:
    w = MainWindow(source=source or FakeSource(), threaded=False, data=DATA, usage=usage_, **kwargs)
    w.resize(1920, 1080)
    w.show()
    return w


def values(*boxes) -> list[str]:
    return [box.value for box in boxes]


def shown_drives(w) -> list[tuple[str, str]]:
    return [(b.text(), b.caption) for b in w.drive_buttons if b.isVisible()]


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_recorded_drive_on_the_drive_page(qapp):
    w = window()
    assert w.windowTitle() == APP_NAME and [p.name for p in w.pages] == ["Drive", "Speed"]
    assert values(w.health_box, w.free_box, w.size_box, w.hours_box, w.days_box) == [
        "99 %", "1.3 TB", "2.0 TB", "1,928", "80"]                              # 1,928 h: 80 full days
    assert values(w.cycles_box, w.read_box, w.written_box, w.firmware_box, w.device_box) == [
        "211", "13.1 TB", "20.3 TB", "1B2QNXH7", "Disk 0"]
    assert w.health_box.color is None and "0.2 years" in w.hours_box.toolTip()
    assert w.device_box.toolTip() == r"\\.\PhysicalDrive0"
    assert shown_drives(w) == [("Drive 1", "Samsung SSD 9100 PRO 2TB")]
    assert w.state.toPlainText().startswith("No problems reported by the drive.\nRead at ")
    w.close()


def test_the_recorded_drive_on_the_speed_page(qapp):
    w = window()
    assert values(w.interface_box, w.speed_box, w.board_box, w.most_box) == ["NVMe 2.0", "PCIe 3.0 x4", NONE, NONE]
    assert values(w.rated_read_box, w.measured_read_box, w.rated_write_box, w.measured_write_box) == [
        "14,700", NONE, "13,400", NONE]
    assert "PCIe 5.0 x4" in w.speed_box.toolTip() and "does not report" in w.board_box.toolTip()
    assert "does not report" in w.verdict.toPlainText()
    w.close()


def test_several_drives_have_a_button_each_and_the_choice_stays_on_refresh(qapp):
    w = window(setups())
    assert [name for name, _model in shown_drives(w)] == ["Drive 1", "Drive 2", "Drive 3"]
    w.drive_buttons[2].click()
    assert w.health_box.value == "0 %" and w.health_box.color == WARN                       # endurance used up
    assert "rated life is used up" in w.state.toPlainText()
    w.refresh()
    assert w.chosen == 2 and w.current().model == "Generic NVMe SSD 512GB"
    assert [bool(b.color) for b in w.drive_buttons] == [False, False, True]                 # the one shown
    w.close()


def test_the_actions_follow_the_last_drive(qapp):
    """No empty place between the drives and the actions, whatever the number of drives."""
    for source, places in ((FakeSource(), (1, 2)), (setups(), (3, 4)), (FakeSource([]), (0, 1))):
        w = window(source)
        found = [w.grid.getItemPosition(w.grid.indexOf(b))[:2] for b in (w.serial_button, w.firmware_button)]
        assert found == [(2, place) for place in places]
        w.close()


def test_more_drives_than_buttons_are_stepped_through(qapp):
    w = window(FakeSource([samsung(0), hynix(1), generic(2), hynix(3)]))
    assert [name for name, _model in shown_drives(w)] == ["Drive 1 of 4"]
    for expected in ("Drive 2 of 4", "Drive 3 of 4", "Drive 4 of 4", "Drive 1 of 4"):
        w.drive_buttons[0].click()
        assert w.drive_buttons[0].text() == expected
    w.close()


def test_a_warning_is_told_and_frames_the_health(qapp):
    disk = samsung()
    disk.health = health(used=4, warning=1)
    w = window(FakeSource([disk]))
    assert w.state.toPlainText().startswith("The drive reports a problem: little spare space left.")
    assert w.health_box.color == WARN
    w.close()


def test_partly_read_and_no_drive_and_windows_not_answering(qapp):
    disk = samsung()
    disk.health, disk.health_error = None, "Windows did not answer (error 1)"
    w = window(FakeSource([disk]))
    assert w.state.toPlainText().startswith("Partly read. Windows did not answer (error 1)")
    assert values(w.health_box, w.hours_box, w.firmware_box) == [NONE, NONE, "1B2QNXH7"]
    w.source = FakeSource([])
    w.refresh()
    assert w.state.toPlainText().startswith("No NVMe drive found") and not shown_drives(w)
    assert {box.value for box in w.boxes} == {NONE}
    assert not any(b.isEnabled() for b in (w.serial_button, w.firmware_button, w.measure_button))
    w.source = FakeSource(down=True)
    w.refresh()
    assert "could not be read" in w.state.toPlainText() and "did not list" in w.state.toPlainText()
    w.close()


def test_the_threaded_read_reports_back(qapp):
    from PyQt6.QtTest import QTest
    w = MainWindow(source=FakeSource(), data=DATA, usage=usage)
    assert w.said == "Reading the drives…"
    for _ in range(100):
        if w.drives:
            break
        QTest.qWait(20)
    assert w.health_box.value == "99 %" and not w.readers and w.said == ""
    w.close()


def test_the_window_reads_the_drives_only_when_asked(qapp):
    """Rule 2: a tick of the window's clock asks Windows nothing about the drives."""
    source, asked = FakeSource(), []
    disks = source.disks
    source.disks = lambda: asked.append(1) or disks()
    w = window(source)
    w.look()
    assert len(asked) == 1
    for button in w.refresh_buttons:                                            # on both pages
        button.click()
    assert len(asked) == 3
    w.close()


def test_the_firmware_button_opens_the_makers_page_or_a_search(qapp, monkeypatch):
    """The owner, 07-12-2026: Windows has no firmware catalog, so the button links to the maker's page."""
    opened = []
    monkeypatch.setattr(main_window, "open_path", opened.append)
    w = window(setups())
    assert w.firmware_button.caption == "Samsung" and "Samsung's firmware page" in w.firmware_button.toolTip()
    w.firmware_button.click()
    w.drive_buttons[2].click()
    assert w.firmware_button.caption == "Search the web"
    w.firmware_button.click()
    assert opened == [smart.FIRMWARE_PAGES[0][2], smart.firmware_page("Generic NVMe SSD 512GB")[1]]
    w.close()


def test_the_serial_shows_only_in_its_dialog(qapp):
    seen = []
    w = window(setups(), ask=lambda dialog: seen.append((dialog.windowTitle(), dialog.serial.text())) or 0)

    def words() -> str:
        return " ".join(f"{b.text()} {b.caption} {b.toolTip()}" for b in (*w.drive_buttons, w.serial_button)) \
            + w.state.toPlainText() + w.verdict.toPlainText()
    w.serial_button.click()
    w.drive_buttons[1].click()
    w.serial_button.click()
    assert seen == [("Serial number of drive 1", "S0TESTSERIAL0000000X"), ("Serial number of drive 2", "HYNIX-SERIAL")]
    assert "SERIAL0" not in words() and "HYNIX" not in words()
    w.drive_buttons[2].click()                                          # a drive without a serial
    assert not w.serial_button.isEnabled()
    w.close()


def test_the_board_holding_the_drive_back_is_orange(qapp):
    w = window(setups())
    w.drive_buttons[2].click()
    assert w.board_box.color == WARN and w.most_box.value == "1,970"
    assert "holds this drive back" in w.verdict.toPlainText() and "about 3,940 MB/s" in w.verdict.toPlainText()
    assert values(w.rated_read_box, w.rated_write_box) == ["Unknown", "Unknown"]
    w.drive_buttons[1].click()
    assert w.board_box.color is None and "fast enough" in w.verdict.toPlainText()
    w.close()


def test_measuring_shows_the_speeds_per_drive(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(main_window.speedtest, "measure", lambda folder: (3127.4, 2913.6))
    w = window(setups())
    monkeypatch.setattr(w, "test_folder", lambda drive: tmp_path if drive.device == "Disk 0" else None)
    w.show_drive()
    speeds = (w.measured_read_box, w.measured_write_box)
    assert w.measure_button.isEnabled() and "about 1 GB" in w.verdict.toPlainText()
    w.measure_button.click()
    assert values(*speeds) == ["3,127", "2,914"] and w.speed_test is None
    w.drive_buttons[2].click()                                          # nowhere to write: nothing to measure
    assert values(*speeds) == [NONE, NONE] and not w.measure_button.isEnabled()
    assert "To measure, the drive needs" in w.verdict.toPlainText()
    w.drive_buttons[0].click()
    assert values(*speeds) == ["3,127", "2,914"]
    monkeypatch.setattr(main_window.speedtest, "measure", lambda folder: (_ for _ in ()).throw(
        main_window.speedtest.SpeedError("Not enough free space on the drive")))
    w.measure_button.click()
    assert "The measurement failed. Not enough free space" in w.verdict.toPlainText()
    assert values(*speeds) == [NONE, NONE] and w.measure_button.isEnabled()
    w.close()


def test_the_test_goes_in_the_apps_folder_when_it_is_on_the_drive(qapp):
    w = window(setups())
    assert w.test_folder(w.drives[0]) == Path("C:/Users/user/AppData/Local/bc250-windows-suite/win-ssd-check")
    w.close()


def test_the_camera_saves_the_window_as_a_png(qapp, tmp_path, shown):
    from PyQt6.QtGui import QImage
    w = window(setups(), pictures_=tmp_path / "shots")
    for button in w.shot_buttons:                                       # on both pages; the second in one second: (2)
        button.click()
    files = sorted((tmp_path / "shots").iterdir())
    assert len(files) == 2 and all(f.suffix == ".png" and f.name.startswith(f"{APP_NAME} ") for f in files)
    image = QImage(str(files[0]))
    assert not image.isNull() and image.width() == w.width()
    assert w.said.startswith(f"Saved: {APP_NAME} ")
    assert sorted(shown) == files                                       # Explorer shows each
    w.close()


def test_a_screenshot_that_cannot_be_written_says_so(qapp, tmp_path, shown):
    blocker = tmp_path / "file"
    blocker.write_text("")                                              # a file where the folder should be
    w = window(pictures_=blocker / "shots")
    w.shot_buttons[0].click()
    assert w.said == "The screenshot could not be saved" and shown == []
    w.close()


def test_screenshot_names_never_overwrite(tmp_path):
    import datetime
    from ssd_check.main_window import screenshot_path
    now = datetime.datetime(2026, 11, 5, 18, 4, 9)
    first = screenshot_path(tmp_path, now)
    assert first.name == "Win SSD Check 2026-11-05 18-04-09.png"
    first.write_bytes(b"")
    assert screenshot_path(tmp_path, now).name == "Win SSD Check 2026-11-05 18-04-09 (2).png"


def test_the_free_space_counts_each_volume_once(qapp):
    """D:\\ is also mounted in a folder. The tooltip names no mount path: a folder's holds the user name."""
    w = window(setups())
    w.drive_buttons[1].click()
    assert w.free_box.value == "1.0 TB"
    assert w.free_box.toolTip() == "1.0 TB free of 2.0 TB, on 1 mounted volume"
    assert "\\" not in w.free_box.toolTip()
    w.close()
    w = window(usage_=lambda point: (_ for _ in ()).throw(OSError(5, "Access is denied")))
    assert w.free_box.value == NONE and "drive letter" in w.free_box.toolTip()
    w.close()


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_nothing_overlaps_on_a_small_screen(qapp, size):
    w = window(setups())
    w.resize(*size)
    for number, page in enumerate(w.pages):
        w.open_page(number)
        qapp.processEvents()
        places = [child.geometry() for child in page.contents.children() if child.isWidgetType() and child.isVisible()]
        assert not [1 for i, a in enumerate(places) for b in places[i + 1:] if a.intersects(b)]
        assert all(page.contents.rect().contains(place) for place in places)
    w.close()


@pytest.mark.parametrize("text", ["udisks", "fwupd", "SATA SSD reports", "root", "/dev"])
def test_no_linux_words_in_the_about_text(text):
    from ssd_check.main_window import ABOUT
    assert text not in ABOUT
