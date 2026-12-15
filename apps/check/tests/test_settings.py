# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings, as Bazzite's: kept in the app's .ini beside the test options, never the registry; the panel over
the window with its sections; the System overview from what Windows gives any user; the results card's Save, Copy
and Show in folder; and the notice after a long run."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QKeyEvent, QPixmap
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget

from board_test import APP_ID, SUITE, hardware, notify, sysoverview
from board_test.pages import Options
from board_test.results_dialog import PREVIEW, SHARE_NAME, ResultsCardDialog
from board_test.settings import AppSettings, SettingsOverlay
from bc250_core.theme import GREY, ORANGE


def test_settings_share_the_test_options_ini(settings_dir):
    settings = AppSettings()
    assert Path(settings.qsettings.fileName()) == settings_dir / SUITE / f"{APP_ID}.ini"
    assert Path(Options()._store.fileName()) == Path(settings.qsettings.fileName())
    assert (settings.keep_history, settings.store_system_details, settings.mask_logs, settings.run_as_admin,
            settings.notify, settings.copy_to_desktop) == (True, False, True, True, True, False)
    changed = []
    settings.changed.connect(changed.append)
    settings.set("run/copy_to_desktop", True)
    settings.set("run/copy_to_desktop", True)                # the same value: no second signal
    assert changed == ["run/copy_to_desktop"] and AppSettings().copy_to_desktop
    Options().set(stress_seconds=300)
    assert AppSettings().copy_to_desktop and Options().stress_seconds == 300


@pytest.fixture
def overlay(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(sysoverview, "collect", lambda _history, **_kw: {key: sysoverview.Item("1", GREY, "tip")
                                                                         for key, _label in sysoverview.BOXES})
    window = QWidget()
    window.resize(1000, 700)
    window.show()
    panel = SettingsOverlay(AppSettings(), window, reports=tmp_path)
    yield panel
    window.close()


def test_the_panel_opens_over_the_window(overlay):
    assert overlay.isHidden()
    assert [overlay.sections.item(i).text() for i in range(overlay.sections.count())] == list(overlay.SECTIONS)
    overlay.open("System overview")
    assert overlay.isVisible() and overlay.pages.currentIndex() == 2
    assert overlay.overview.boxes["bios"].value.text() == "1"            # read when the page is shown
    assert overlay.geometry() == overlay.parentWidget().rect()
    QApplication.sendEvent(overlay, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
    assert overlay.isHidden()
    overlay.open()
    overlay.close_button.click()
    assert overlay.isHidden()


def test_a_check_box_is_its_setting(overlay):
    overlay.privacy.mask_logs.setChecked(False)
    overlay.general.copy_desktop.setChecked(True)
    assert not AppSettings().mask_logs and AppSettings().copy_to_desktop
    assert overlay.privacy.run_as_admin.isEnabled() and overlay.privacy.run_as_admin.isChecked()
    overlay.privacy.system_details.setChecked(True)
    assert AppSettings().store_system_details


def test_without_admin_the_setting_is_off_for_the_session(qapp):
    window = QWidget()
    panel = SettingsOverlay(AppSettings(), window, admin_locked=True)
    assert not panel.privacy.run_as_admin.isEnabled() and "--no-admin" in panel.privacy.admin_hint.text()
    assert not panel.privacy.run_as_admin.isChecked() and AppSettings().run_as_admin    # the stored setting stays


def test_the_pages_ask_the_window(overlay):
    asked = []
    overlay.cleanup_requested.connect(lambda: asked.append("cleanup"))
    overlay.print_results_requested.connect(lambda: asked.append("print"))
    overlay.logs.button.click()
    overlay.print_page.button.click()
    assert asked == ["cleanup", "print"]
    overlay.set_running(True)
    assert not overlay.logs.button.isEnabled() and not overlay.logs.busy.isHidden()
    overlay.logs.button.click()
    assert asked == ["cleanup", "print"]                             # no cleanup while tests run
    overlay.set_running(False)
    assert overlay.logs.button.isEnabled()


def test_the_overview_from_what_windows_gives(tmp_path):
    (tmp_path / sysoverview.SPEEDTEST_HISTORY_NAME).write_text(
        "date,adapter,link_mbps,server,isp,ping_ms,jitter_ms,down_mbps,up_mbps\n"
        "2026-12-01 10:00:00,Ethernet,1000,A,B,9,1,500.4,48.6\n2026-12-09 10:00:00,Ethernet,1000,A,B,9,1,912.2,95.1\n",
        encoding="utf-8")
    items = sysoverview.collect(None, tmp_path, tmp_path, hardware.Smbios("AMI", "P5.00", "05/03/2022"), (6, 12),
                                [hardware.Drive(0, "SAMSUNG", "x", hardware.BUS_NVME, 1_024_209_543_168)], 0)
    assert items["bios"].value == "P5.00" and "latest stock BIOS" in items["bios"].tip
    assert (items["cores"].value, items["threads"].value) == ("6/8", "12/16")
    assert "this is stock" in items["cores"].tip
    assert (items["down"].value, items["up"].value) == ("912 Mbps", "95 Mbps")
    assert items["disk"].value == "1.02 TB" and "NVMe" in items["disk"].tip
    assert set(items) == {key for key, _label in sysoverview.BOXES}
    nothing = sysoverview.collect(None, tmp_path / "missing", tmp_path / "missing", hardware.Smbios(), None, [],
                                  None)
    assert all(nothing[key].value == "—" for key in ("bios", "cus", "cores", "threads", "down", "up", "disk",
                                                     "pkgs"))


class FakeHistory:
    def latest_config(self, column):
        return {"cus": (40, "2026-12-08 10:00"), "cores": (8, "2026-12-08 10:00"),
                "threads": (16, "2026-12-08 10:00")}[column]

    def latest_metric(self, key):
        return {"net.down_mbps": (870.0, "2026-12-09 11:00"), "pkg.total": (214.0, "2026-12-07 09:00")}.get(key)

    def latest_run_metrics(self, key):
        return {"pkg.total": 214.0, "pkg.sources": 3.0}


def test_the_overview_reads_the_test_history(tmp_path):
    items = sysoverview.collect(FakeHistory(), tmp_path, tmp_path, hardware.Smbios(), None, [], None)
    assert items["cus"].value == "40/40" and "unlocked" in items["cus"].tip
    assert (items["cores"].value, items["threads"].value) == ("8/8", "16/16")     # Windows gave none: the history
    assert "From the test history" in items["cores"].tip
    assert items["down"].value == "870 Mbps" and items["up"].value == "—"
    assert items["pkgs"].value == "214" and "Sources: 3" in items["pkgs"].tip


def test_the_bios_is_rated_as_test_00_does():
    assert sysoverview.bios_rating("P5.00") == (1.0, "latest stock BIOS")
    assert sysoverview.bios_rating("P3.00")[0] == 0.6
    assert sysoverview.bios_rating("P5.00 meimei")[1] == "modded BIOS"
    assert sysoverview.bios_rating("X1")[0] == 0.5
    older = sysoverview.collect(None, Path.home(), Path("missing"), hardware.Smbios("AMI", "P3.00", ""), (6, 12), [],
                                None)
    assert older["bios"].color == ORANGE


def test_the_overview_reads_this_board():
    """On any Windows, under a user's rights: the BIOS, the cores and the drive Windows runs from."""
    items = sysoverview.collect(None, reports=Path("missing"))
    assert set(items) == {key for key, _label in sysoverview.BOXES}


def test_the_results_card_saves_copies_and_shows(qapp, tmp_path, monkeypatch):
    card = QPixmap(1200, 900)
    card.fill()
    saved, shown, said = [], [], []
    dialog = ResultsCardDialog(card, saved.append, tmp_path / "cards", show=lambda path: shown.append(path) or True)
    dialog.shared.connect(said.append)
    picture = dialog.picture.pixmap()
    assert picture.width() <= PREVIEW.width() and picture.height() <= PREVIEW.height()   # scaled to fit
    dialog.save_button.click()
    assert saved == [card]
    dialog.copy_button.click()
    assert QApplication.clipboard().pixmap().size() == card.size() and said[-1].startswith("Results card copied")
    dialog.folder_button.click()
    assert shown == [tmp_path / "cards" / SHARE_NAME] and shown[0].is_file()
    assert said[-1].startswith("Explorer shows the card")
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a[2]))
    dialog.reveal = lambda path: False
    assert dialog.show_in_folder().startswith("Explorer did not open") and warned


def test_a_long_run_in_the_background_gets_the_notice(qapp, monkeypatch):
    assert notify.wanted(60, active=False, on=True)
    assert not notify.wanted(59, active=False, on=True)
    assert not notify.wanted(600, active=True, on=True)
    assert not notify.wanted(600, active=False, on=False)
    from PyQt6.QtWidgets import QSystemTrayIcon
    shown, alerted = [], []
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: True))
    monkeypatch.setattr(QSystemTrayIcon, "showMessage", lambda self, title, text, icon, ms: shown.append((title, text)))
    monkeypatch.setattr(QApplication, "alert", staticmethod(lambda widget, ms=0: alerted.append(widget)))
    from bc250_core import notify as desktop
    monkeypatch.setattr(desktop, "_tray", None)
    window = QWidget()
    assert notify.notify("All tests finished", "40 of 40 tests finished.", window)
    assert shown == [("All tests finished", "40 of 40 tests finished.")] and alerted == [window]
    tray = desktop._tray
    tray.messageClicked.emit()                                           # the window comes to the front
    assert not tray.isVisible()
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: False))
    assert not notify.notify("x", "y")
    tray.hide()
