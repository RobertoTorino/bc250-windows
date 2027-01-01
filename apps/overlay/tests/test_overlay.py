# SPDX-License-Identifier: GPL-3.0-or-later
"""The overlay window on fake readers: the rows, the formatting, temperature colors and the menu settings."""

from __future__ import annotations

from conftest import FakeAmd, FakeCounters, FakeDriver
from PyQt6.QtCore import Qt

from bc250_core.sensors import CpuLoad, DriverValues, Fan, Reading, Sensors
from bc250_core.gaming import ACCENT, BAD, SILVER
from system_overlay import APP_ID, INFO, LOGO_PATH, ROOT, __version__, overlay


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_format_reading():
    rows = overlay.format_reading(Reading(
        cpu_load=12, cpu_mhz=3000, cpu_temp=72, gpu_load=46, gpu_mhz=2000, gpu_mv=1056, gpu_temp=91, chip_watts=95,
        vram=(900_000_000, 6_000_000_000), ram=(4_700_000_000, 9_400_000_000), nvme_temp=40,
        net=(2_100_000.0, 80_000.0), disk=(150_000_000.0, 0.0),
        fans=(Fan("Fan 2", 1169),)), (3840, 2160, 60.0, 1.5))
    assert rows == {
        "cpu": ("12 % · 3000 MHz", ""),
        "gpu": ("46 % · 2000 MHz", ""),
        "chip": ("95 W", ""),                                       # AMD's driver's value is the whole chip's
        "gpu_volt": ("1056 mV", ""),
        "vram": ("0.9 / 6.0 GB", ""),
        "ram": ("4.7 / 9.4 GB", ""),
        "refresh": ("3840 × 2160 · 150 % · 60 Hz", ""),             # the Screen row
        "fan": ("1169 RPM", ""),
        "cpu_temp": ("72 °C", ""),
        "gpu_temp": ("91 °C", BAD),
        "nvme_temp": ("40 °C", ""),
        "net": ("↓ 2.1 MB/s · ↑ 80.0 KB/s", ""),
        "disk": ("R 150.0 MB/s · W 0 B/s", ""),
    }
    assert [key for key, _ in overlay.ROWS] == list(rows)          # every row has a value, in order


def test_format_missing_values():
    rows = overlay.format_reading(Reading(cpu_mhz=2800), None)
    assert rows["cpu"] == ("2800 MHz", "")
    assert all(text == overlay.DASH for key, (text, _) in rows.items() if key != "cpu")


def test_vram_without_its_size():
    assert overlay._gb((900_000_000, None)) == "0.9 GB"


def test_screen_without_a_refresh_rate():
    assert overlay._screen((1280, 720, 0.0, 1.0)) == "1280 × 720 · 100 %"


def test_warm_is_amber_and_hot_is_orange():
    """Two steps that differ (owner, 22-12-2026): the accent from 80 °C, orange from 90 °C."""
    assert overlay._temp(80.0) == ("80 °C", ACCENT)
    assert overlay._temp(79.4)[1] == "" and overlay._temp(90.0)[1] == BAD != ACCENT


def test_window_shows_the_machine(qapp, machine):
    w = overlay.OverlayWindow(machine)
    texts = {k: label.text() for k, label in w.values.items()}
    assert texts["cpu"] == "25 % · 3000 MHz"                           # the load since the readers opened
    assert texts["net"] == overlay.DASH and texts["gpu"] == overlay.DASH  # Windows' rates need a second reading
    assert texts["chip"] == "95 W" and texts["vram"] == "0.9 / 6.0 GB" and texts["ram"] == "4.7 / 9.4 GB"
    assert texts["cpu_temp"] == "72 °C" and texts["gpu_temp"] == "91 °C" and texts["nvme_temp"] == "40 °C"
    w.refresh()
    assert w.values["gpu"].text() == "46 %"
    assert w.values["net"].text() == "↓ 2.1 MB/s · ↑ 80.0 KB/s"
    assert all(w.values[key].toolTip() == "" for key in ("gpu", "chip", "cpu_temp", "gpu_temp", "nvme_temp"))
    w.close()


def test_without_amds_driver_the_rows_say_why(qapp):
    sensors = Sensors(FakeCounters(), FakeAmd((None, None, None)), CpuLoad(lambda: None), ram=lambda: None,
                      kmt=lambda: 55, vram=lambda: None, nvme=lambda: [], driver=FakeDriver())
    w = overlay.OverlayWindow(sensors)
    assert w.values["gpu_temp"].text() == "55 °C"                  # Task Manager's temperature instead
    for key in overlay.AMD_ROWS:
        assert w.values[key].text() == overlay.DASH and "atiadlxx.dll" in w.values[key].toolTip()
    assert w.values["vram"].text() == "0.9 GB" and "does not say" in w.values["vram"].toolTip()
    assert w.values["nvme_temp"].toolTip() == "No NVMe drive reports a temperature."
    assert "GPU Engine" in w.values["gpu"].toolTip()               # no engine counters on the first read
    assert w.values["gpu_volt"].text() == overlay.DASH and "The board's GPU driver" in w.values["gpu_volt"].toolTip()
    assert w.values["fan"].text() == overlay.DASH and w.values["fan"].toolTip() == "No fan reports a speed."
    w.close()


def test_the_boards_driver_fills_the_rows_of_amds_driver(qapp):
    board = DriverValues(gpu_mhz=500, gpu_mv=824, gpu_temp=50, chip_watts=53, cpu_temp=48, fans=(Fan("Fan 2", 1166),))
    sensors = Sensors(FakeCounters(), FakeAmd((None, None, None)), CpuLoad(lambda: None), ram=lambda: None,
                      kmt=lambda: 1 / 0, vram=lambda: None, nvme=lambda: [], driver=FakeDriver(board))
    w = overlay.OverlayWindow(sensors)
    assert (w.values["cpu_temp"].text(), w.values["gpu_temp"].text(), w.values["chip"].text()) == \
        ("48 °C", "50 °C", "53 W")
    assert (w.values["gpu"].text(), w.values["gpu_volt"].text(), w.values["fan"].text()) == \
        ("500 MHz", "824 mV", "1166 RPM")                          # the load needs a second reading
    assert w.values["fan"].toolTip() == "Fan 2: 1166 RPM"
    assert all(w.values[key].toolTip() == "" for key in (*overlay.AMD_ROWS, "gpu_volt"))
    w.close()


def test_window_flags(qapp, machine):
    w = overlay.OverlayWindow(machine)
    flags = w.windowFlags()
    assert flags & Qt.WindowType.FramelessWindowHint and flags & Qt.WindowType.WindowStaysOnTopHint
    assert w.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    w.set_on_top(False)
    assert not w.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
    w.close()


def test_rows_can_be_hidden(qapp, machine):
    w = overlay.OverlayWindow(machine)
    w.show()
    height = w.height()
    rows = next(a.menu() for a in w.build_menu().actions() if a.text() == "Rows")
    next(a for a in rows.actions() if a.text() == "Disk").trigger()
    assert w.values["disk"].isHidden() and w.captions["disk"].isHidden()
    assert w.height() < height                                     # the window shrinks with it
    w.close()
    again = overlay.OverlayWindow(machine)
    assert again.hidden_rows() == {"disk"} and again.values["disk"].isHidden()
    again.set_row_visible("disk", True)
    assert again.hidden_rows() == set()
    again.close()


def test_the_text_is_read_from_the_couch(qapp, machine):
    """Owner, 22-12-2026: 20 px in silver, a hot value in its own color."""
    w = overlay.OverlayWindow(machine)
    for label in (w.captions["cpu"], w.values["cpu"], w.values["gpu_temp"]):
        label.ensurePolished()
        assert label.font().pixelSize() == overlay.FONT_PX == 20
    assert SILVER in w.values["cpu"].styleSheet() and BAD in w.values["gpu_temp"].styleSheet()
    w.close()


def test_the_style_is_set_only_when_the_color_changes(qapp, machine, monkeypatch):
    w = overlay.OverlayWindow(machine)
    changed = []
    for label in w.values.values():
        monkeypatch.setattr(label, "setStyleSheet", changed.append)
    w.refresh()
    assert changed == []
    w.close()


def test_it_opens_inside_the_screen(qapp, machine):
    """A place saved at the right edge by a smaller window."""
    w = overlay.OverlayWindow(machine)
    room = w.screen().availableGeometry()
    w.move(room.right() - 100, room.bottom() - 50)
    w.close()
    again = overlay.OverlayWindow(machine)
    assert room.contains(again.geometry())
    again.close()


def test_the_menu_opens_its_rows_twice(qapp, machine):
    """A menu behind an entry stays while its own menu is open."""
    w = overlay.OverlayWindow(machine)
    w.show()
    menu = w.build_menu()
    rows = next(a.menu() for a in menu.actions() if a.text() == "Rows")
    for _ in range(2):
        rows.popup(w.pos())
        rows.grab()
        rows.close()
        qapp.sendPostedEvents(None, 52)             # DeferredDelete
        assert len(rows.actions()) == len(overlay.ROWS) and rows.actions()[0].isChecked()
    w.close()


def test_the_last_row_stays(qapp, machine):
    w = overlay.OverlayWindow(machine)
    for key, _ in overlay.ROWS:
        w.set_row_visible(key, False)
    assert len(w.hidden_rows()) == len(overlay.ROWS) - 1
    w.close()


def test_menu_choices_are_remembered(qapp, machine):
    w = overlay.OverlayWindow(machine)
    menu = w.build_menu()
    background = next(a.menu() for a in menu.actions() if a.text() == "Background")
    next(a for a in background.actions() if a.text() == "Very see-through").trigger()
    next(a for a in menu.actions() if a.text() == "Always on top").trigger()
    w.close()
    again = overlay.OverlayWindow(machine)
    assert again.settings.get("background") == 35 and again.settings.get("on_top") is False
    assert not again.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
    again.close()


def test_position_is_remembered(qapp, machine):
    w = overlay.OverlayWindow(machine)
    w.move(123, 45)
    w.close()
    again = overlay.OverlayWindow(machine)
    assert (again.x(), again.y()) == (123, 45)
    again.close()


def test_closing_the_window_ends_the_app(qapp, machine, monkeypatch):
    """A Qt.Tool window does not count for quitOnLastWindowClosed: Quit, Escape and Windows' close end the app
    themselves, or it runs on without a window."""
    ended = []
    monkeypatch.setattr(overlay.QApplication, "quit", lambda: ended.append(True))
    w = overlay.OverlayWindow(machine)
    w.show()
    quit_action = next(a for a in w.build_menu().actions() if a.text() == "Quit")
    quit_action.trigger()
    assert ended == [True] and not w.isVisible()

