# SPDX-License-Identifier: GPL-3.0-or-later
"""The full-screen window: the line under the title, the controller, what opens over it, and the template's pages."""

from __future__ import annotations

import datetime

import pytest
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QColor, QIcon, QKeyEvent, QPainter, QPixmap
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QLabel, QPushButton, QWidget

from bc250_core import dualsense, hid, keep, portal_link, theme, widgets
from bc250_core.full import design, glyphs, keys, popups, status
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, StateButton, Table, ValueBox, rows
from bc250_core.full.view import BatteryMark, CheckRow, GameBox, GameTile, InfoSymbol, SymbolButton
from bc250_core.keep_dialog import KeepDialog
from bc250_core.sensors import Reading


def test_the_line_leaves_out_what_the_board_does_not_report(monkeypatch):
    monkeypatch.setattr(status, "clock", lambda: "now")
    board = Reading(cpu_load=4, cpu_temp=44, vram=(2 * status.GB, 8 * status.GB), ram=(10 * status.GB, 16 * status.GB))
    assert status.line(board) == "CPU 4% 44°C | VRAM 2.0 of 8.0 GB | RAM 6.0 GB free | now"
    assert status.line(Reading(vram=(status.GB, None))) == "VRAM 1.0 GB | now" and status.line(Reading()) == "now"


def test_the_clock_reads_as_the_portals():
    zone = datetime.timezone(datetime.timedelta(hours=1), "CET")
    assert status.clock(datetime.datetime(2026, 12, 19, 14, 7, tzinfo=zone)) == "Saturday 12/19/26 | 02:07 PM CET"


def test_the_controller_rests_behind_another_window(qapp):
    class Source:
        def events(self):
            return []

        def close(self):
            pass

    reader = keys.Keys(qapp, source_factory=Source)
    reader.source = Source()
    reader._state_changed(Qt.ApplicationState.ApplicationActive)
    assert reader.timer.isActive()
    reader._state_changed(Qt.ApplicationState.ApplicationInactive)
    assert not reader.timer.isActive()
    reader.stop()
    qapp.removeEventFilter(reader)


@pytest.fixture
def full_size(qapp):
    yield popups.set_scale(1.0)
    widgets.set_popups(widgets.Popups())


def test_an_info_text_is_read_from_the_couch(full_size):
    button = widgets.InfoButton("What it does. " * 30)
    button.show()
    button.show_text()
    label = button.popup.findChild(QLabel)
    assert label.font().pixelSize() == design.POPUP_FONT and 380 < label.width() <= design.POPUP_WIDTH
    button.popup.close()


def test_another_app_keeps_its_small_popups(qapp):
    assert "font-size" not in widgets.Popups().style("red", "1px") and widgets.Popups().width == 380


def test_the_menu_shows_what_is_on_and_acts(full_size):
    window, chosen = QWidget(), []
    menu = popups.Menu(window)
    on = menu.add(glyphs.full, "Full screen", lambda: chosen.append("full"), on=True)
    wiki = menu.add(glyphs.wiki, "The wiki", lambda: chosen.append("wiki"))
    window.show()
    menu.open_under(window)
    assert menu.activeAction() is on and on.isChecked() and not wiki.isCheckable()
    assert menu.actionGeometry(on).height() >= design.POPUP_ROW
    menu.grab()
    wiki.trigger()
    assert chosen == ["wiki"]
    menu.close()


def test_a_menu_of_words_alone_with_a_menu_behind_an_entry(full_size):
    window, chosen = QWidget(), []
    menu = popups.Menu(window, symbols=False)
    more = menu.add_menu("Rows")
    row = more.add(None, "CPU", lambda: chosen.append("cpu"), on=True)
    assert not more.symbols and not more.testAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    assert menu.actions()[0].menu() is more and more.styleSheet() == menu.styleSheet()
    more.popup(window.pos())
    more.grab()
    row.trigger()
    assert chosen == ["cpu"]
    more.close()
    menu.close()


def test_a_dialog_darkens_its_window_only_while_it_is_open(full_size, monkeypatch):
    window = QWidget()
    window.show()
    items = [keep.Item(str(n), f"log {n}", ()) for n in range(9)]
    dialog, seen = KeepDialog("Delete logs", items, window, high=300), []

    def look(opened):
        shade = window.findChild(popups._Shade)
        seen.append((shade.isVisible(), [label.text() for label in opened.findChildren(QLabel)][:20]))
        opened.grab()
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", look)
    assert popups.ask(dialog) == QDialog.DialogCode.Accepted
    assert seen[0][0] and "Delete logs" in seen[0][1]
    assert dialog.boxes[0].minimumHeight() == design.POPUP_ROW and dialog.boxes[0].font().pixelSize() == design.POPUP_FONT
    assert not window.findChild(popups._Shade) or not window.findChild(popups._Shade).isVisible()
    QApplication.processEvents()


def test_the_hover_text_lets_the_picture_through(full_size):
    """70 % dark in the window's color (owner, 01-01-2027). An app window's own tooltip stays solid."""
    dark = QColor(widgets.current_theme().window)
    see_through = f"rgba({dark.red()}, {dark.green()}, {dark.blue()}, 180)"
    assert design.TIP_ALPHA == 180 and widgets._popups.tip_background == see_through
    tip = widgets.RoundedToolTip()
    assert f"background:{see_through};" in tip.label.styleSheet()
    widgets.set_popups(widgets.Popups())
    tip.restyle()
    assert "background:palette(window);" in tip.label.styleSheet()


def test_what_opens_over_the_view_is_as_dark_as_the_window(full_size):
    """Black in the suite's themes, not the lists' gray (owner, 26-12-2026)."""
    window = widgets.current_theme().window
    assert widgets._popups.background == window
    assert "background:rgba(" not in widgets._popups.style("red", "1px")         # the text of an info symbol
    parent = QWidget()
    assert f"QMenu {{ background:{window};" in popups.Menu(parent).styleSheet()
    dialog = QDialog()
    dialog.resize(400, 300)
    popups._round(dialog)
    look = popups._Look(dialog)
    dialog.installEventFilter(look)
    assert dialog.grab().toImage().pixelColor(200, 150).name() == window


def test_a_menu_takes_an_icon_and_opens_again(full_size):
    icon = QIcon(QPixmap(16, 16))
    window = QWidget()
    menu = popups.Menu(window, keep=True)
    action = menu.add_icon(icon, "Open")
    action.setEnabled(False)
    menu.grab()
    assert menu.glyphs[action] is icon and not menu.testAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)


def test_a_message_and_a_question_in_the_views_look(full_size, monkeypatch):
    seen = []

    def press(words):
        def opened(dialog):
            buttons = {b.text().replace("&", ""): b for b in dialog.findChildren(QPushButton)}
            seen.append((dialog.windowTitle(), dialog.findChild(QLabel).textFormat(), sorted(buttons),
                         [text for text, b in buttons.items() if b.isDefault()]))
            if words:
                buttons[words].click()
        return opened
    box, yes = popups.MessageBox, popups.MessageBox.Button.Yes
    monkeypatch.setattr(popups, "ask", press("Remove"))
    assert box.question(None, "Remove it?", "<b>it</b>", yes="Remove", no="Cancel") == yes
    monkeypatch.setattr(popups, "ask", press(""))
    assert box.question(None, "Remove it?", "it", rich=True) != yes              # closed without an answer
    monkeypatch.setattr(popups, "ask", press("OK"))
    assert box.warning(None, "It failed", "why") == box.Button.Ok
    assert seen[0] == ("Remove it?", Qt.TextFormat.PlainText, ["Cancel", "Remove"], ["Cancel"])
    assert seen[1][1] == Qt.TextFormat.RichText and seen[2][2] == ["OK"]


def test_a_message_closes_by_itself(qapp, full_size):
    assert popups.MessageBox.warning(None, "Gone", "It is not there.", close_ms=50) == popups.MessageBox.Button.Cancel


def test_the_scale_of_an_app_without_a_full_window(qapp, full_size):
    popups.fit_screen()
    high = QApplication.primaryScreen().size().height()
    assert popups.px(1000) == round(1000 * max(design.SMALLEST, min(1.0, high / design.FULL_HEIGHT)))


# --- The template (pages.py) -------------------------------------------------------------------------------------

class Sensors:
    """Counts how often it is read and whether it is closed."""

    reads = closed = 0

    def read(self):
        self.reads += 1
        return Reading(cpu_load=1)

    def close(self):
        self.closed += 1


class App(PagedWindow):
    def __init__(self, info, pages=2, **given):
        super().__init__(info, "https://example.org/", "Made by a test", **given)
        self.opened: list[Sensors] = []
        self.off, self.go = SymbolButton(glyphs.stop, "Stop"), SymbolButton(glyphs.record, "Record: now")
        self.off.setEnabled(False)
        self.box, self.button, self.output = ValueBox("State"), ActionButton("Do", "It"), Output("Nothing yet.")
        self.set_pages(*(Page("One", (self.off, self.go, InfoSymbol("What it does.")), rows([self.box, ValueBox("B")]),
                              "First."),
                         Page("Two", (), rows([self.button], columns=5, rest=self.output), "Second."))[:pages])

    def open_sensors(self):
        self.opened.append(Sensors())
        return self.opened[-1]


@pytest.fixture
def app(qapp, full_size, info, settings_dir):
    made = App(info)
    made.resize(1280, 720)
    made.show()
    yield made
    made.close()


def test_the_way_back_to_the_portal_is_in_the_title_row(qapp, full_size, info, settings_dir, monkeypatch, tmp_path):
    """A house left of Settings (owner, 27-12-2026). It brings the portal to the front or starts it, and the app
    stays open. An app that closed the portal for its own work says why it stays closed."""
    opened = []
    monkeypatch.setattr(portal_link, "program", lambda: tmp_path / "Windows-Suite.exe")
    monkeypatch.setattr(portal_link, "open", lambda: opened.append(True) or portal_link.STARTED)
    window = App(info)
    window.show()
    assert window.portal_button.isVisible() and window.portal_button.toolTip().startswith("Portal")
    assert window.header.indexOf(window.portal_button) == window.header.indexOf(window.menu_button) - 1
    assert window.portal_button in window.symbols
    window.portal_button.click()
    assert opened == [True] and window.isVisible() and window.said == ""
    window.portal_stays_closed = lambda: "The portal stays closed during a series."
    window.portal_button.click()
    assert opened == [True] and window.said == "The portal stays closed during a series."
    window.close()


def test_without_an_installed_portal_there_is_no_way_back(qapp, full_size, info, settings_dir, monkeypatch):
    monkeypatch.setattr(portal_link, "program", lambda: None)
    window = App(info)
    window.show()
    assert not window.portal_button.isVisible()
    window.close()


def test_a_page_brings_its_own_symbols_contents_and_hint(app):
    assert app.go.isVisible() and app.message.text() == "First." and "LB / RB" in app.keys.text()
    app.page_buttons[1].click()
    assert not app.go.isVisible() and app.button.isVisible() and app.message.text() == "Second."
    assert [button.lit for button in app.page_buttons] == [False, True]
    app.step_page(1)                                            # round to the first
    assert app.page == 0 and app.go.isVisible()


def test_the_focus_starts_on_what_can_be_done_and_follows_the_page(app):
    assert app.first() is app.go
    app.go.setFocus()
    app.open_page(1)
    assert app.first() is app.menu_button and app.focusWidget() is app.menu_button


def test_one_page_has_no_page_buttons(qapp, full_size, info, settings_dir):
    window = App(info, pages=1)
    assert window.page_buttons == [] and "LB" not in window.keys.text()
    window.step_page(1)
    assert window.page == 0
    window.close()


def test_the_parts_follow_the_windows_height(app):
    assert app.scale == pytest.approx(0.72)
    assert app.box.height() == round(design.VALUE_H * 0.72) and app.button.height() == round(design.ACTION_H * 0.72)
    app.resize(2560, 1440)
    QApplication.processEvents()
    assert app.box.height() == design.VALUE_H
    app.box.set_value("A value that is far too long for its box " * 9, "All of it", "#2e7d32")
    app.grab()


def test_a_table_follows_the_scale_and_lets_the_focus_leave_at_its_sides(qapp, full_size, info, settings_dir):
    window, moved = PagedWindow(info, "https://example.org/"), []
    table = Table(("One", "Two"), wide=1)
    window.set_pages(Page("One", (), rows([ValueBox("A")], rest=table)))
    window.moved.connect(moved.append)
    window.resize(1280, 720)
    window.show()
    assert table.verticalHeader().defaultSectionSize() == round(48 * 0.72)
    for key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
        QApplication.sendEvent(table, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))
    assert moved == ["left", "right"]                           # once each
    window.close()


def test_a_state_button_shows_its_state_as_caption_and_frame(qapp):
    button = StateButton("Scan", "Later")
    button.set_scale(1.0)
    button.resize(300, button.height())
    plain = button.grab().toImage()
    button.show_state("Done", "#00ff00")
    assert button.caption == "Done" and button.accessibleName() == "Scan, Done"
    assert button.grab().toImage().pixelColor(150, 3).green() > plain.pixelColor(150, 3).green()


def test_a_question_can_name_both_answers(full_size, monkeypatch):
    window, seen = QWidget(), []
    monkeypatch.setattr(popups, "ask", lambda dialog: seen.extend(b.text() for b in dialog.findChildren(QPushButton)))
    assert not popups.confirm(window, "Did it freeze?", "It did not finish.", "I restarted it", "Yes")
    assert sorted(seen) == ["I restarted it", "Yes"]


def test_the_board_is_read_only_while_the_window_is_looked_at(app):
    app.start_looking()
    app.start_looking()                                         # once is enough
    app.tick()
    assert app.status.text().startswith("CPU 1%") and app.opened[0].reads == 1
    app.set_active(False)
    app.tick()
    assert (app.opened[0].closed, app.opened[0].reads, app.sensors) == (1, 1, None) and not app.timer.isActive()
    app.set_active(True)
    assert len(app.opened) == 2 and app.timer.isActive()
    app.close()
    assert app.opened[1].closed == 1 and not app.timer.isActive()


def test_every_symbol_draws(qapp):
    for name in ("play", "pause", "stop", "record", "add", "remove", "refresh", "info", "log", "leave", "menu", "minimize",
                 "close", "camera", "save", "view", "edit", "delete", "folder", "full", "wiki", "check"):
        picture = glyphs.icon(getattr(glyphs, name), "#ffffff").pixmap(64, 64).toImage()
        assert any(picture.pixelColor(x, y).alpha() for x in range(64) for y in range(64)), name


def test_the_box_of_a_running_game_draws_its_state(qapp):
    box = GameBox("A game", "GOG", QIcon())
    box.set_scale(1.0)
    ready = box.grab().toImage()
    box.set_state("Running", True)
    assert box.grab().toImage() != ready


def test_a_square_shows_its_picture_or_else_its_title(qapp):
    def picture(color, round_one=False):
        found = QPixmap(512, 512)
        found.fill(QColor(0, 0, 0, 0) if round_one else QColor(color))
        if round_one:
            painter = QPainter(found)
            painter.setBrush(QColor(color))
            painter.drawEllipse(found.rect())
            painter.end()
        return QIcon(found)

    def drawn(icon, title="A game"):
        tile = GameTile(title, "PS4", icon)
        tile.set_side(200)
        assert (tile.width(), tile.height(), tile.accessibleName()) == (200, 200, f"{title}, PS4")
        return tile.grab().toImage()
    full, round_one = drawn(picture("#00ff00")), drawn(picture("#00ff00", True))
    assert all(full.pixelColor(x, y) == QColor("#00ff00") for x, y in ((100, 100), (8, 100), (100, 191)))
    assert full.pixelColor(4, 4) != QColor("#00ff00")                      # rounded corners
    assert round_one.pixelColor(100, 100) == QColor("#00ff00") != round_one.pixelColor(8, 100)
    assert drawn(picture("#00ff00"), "Another") == full                    # a picture stands alone
    assert drawn(None) != drawn(None, "Another")


def test_a_long_question_goes_wider_and_stays_on_the_screen(qapp, full_size, monkeypatch):
    seen = []
    monkeypatch.setattr(popups, "ask", lambda dialog: (popups.dress(dialog), seen.append(dialog.size()), 0)[2])
    room, parent = qapp.primaryScreen().availableGeometry(), QWidget()
    popups.set_scale(room.height() / 1080 * 0.5)
    for words in (5, 900):
        popups.MessageBox.question(parent, "Continue?", "word " * words)
    assert seen[1].width() > seen[0].width() and seen[1].height() <= room.height()


def _dualsense(name, status, bus="usb", report=None):
    """A controller and its newest report, *status* the byte with the battery."""
    info = hid.Info(name, name, dualsense.VENDOR, 0x0CE6, 1, 5, bus, 64, 63, 64)
    data = bytearray(64 if bus == "usb" else 78)
    data[0] = report or (dualsense.REPORT_USB if bus == "usb" else dualsense.REPORT_BT)
    data[dualsense.STATUS + (1 if bus == "usb" else 2)] = status
    return dualsense.Controller(name, 0x0CE6, bus, info), bytes(data)


def test_the_batteries_of_the_connected_controllers():
    """The level comes from the controller's own report. One another program has alone, one with an error and one that
    sends the short Bluetooth report give none."""
    made = [_dualsense("a", 0x08), _dualsense("b", 0x11, "bluetooth"), _dualsense("c", 0x2A), _dualsense("d", 0xA0),
            _dualsense("e", 0x08, "bluetooth", report=0x01), _dualsense("held", 0x08)]
    reports = {controller.node: data for controller, data in made}

    class Device:
        def __init__(self, info):
            if info.path == "held":
                raise OSError("in use")
            self.data = reports[info.path]

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            pass

        def latest(self, timeout_ms):
            assert timeout_ms == status.REPORT_MS
            return self.data
    found = status.batteries(lambda: [controller for controller, _data in made], Device, list)
    assert found == [status.Battery("DualSense", 85, False), status.Battery("DualSense", 15, True),
                     status.Battery("DualSense", 100, False)]

    def none():
        raise OSError("no HID")
    assert status.batteries(none, query=list) == []


def test_the_wait_for_a_report_is_longer_than_the_time_between_two():
    """A DualSense Edge at rest sends a report every 60 to 90 ms over Bluetooth (read on Windows on BC-250,
    01-01-2027). With a wait of 50 ms the read came back empty and the battery left the title row."""
    assert status.REPORT_MS >= 2 * 90


def test_the_batteries_of_every_device_windows_has_a_level_of():
    """A mouse and a keyboard stand after the controllers, in Windows' order, each with its name. Windows keeps no
    charging state. A device without a level gives none, and neither does a Windows that does not answer."""
    controller, data = _dualsense("a", 0x08)

    class Device:
        def __init__(self, _info):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            pass

        def latest(self, _timeout_ms):
            return data
    listed = [{"name": " Satechi M1 Mouse ", "percent": 86, "categories": ["Input.Mouse"]},
              {"name": "Rii X9", "percent": 130, "categories": ["Input.Keyboard"]},
              {"name": "", "percent": 7, "categories": []}, {"name": "No level"}, {"name": "Odd", "percent": "full"}]
    assert status.batteries(lambda: [controller], Device, lambda: listed) == [
        status.Battery("DualSense", 85, False), status.Battery("Satechi M1 Mouse", 86, False),
        status.Battery("Rii X9", 100, False), status.Battery("Device", 7, False)]
    assert status.batteries(list, Device, lambda: listed[:1]) == [status.Battery("Satechi M1 Mouse", 86, False)]

    def silent():
        raise OSError("no answer")
    assert status.batteries(lambda: [controller], Device, silent) == [status.Battery("DualSense", 85, False)]


def test_the_batteries_stand_in_the_title_row_when_the_app_asks(qapp, full_size, info, settings_dir, monkeypatch):
    looked = []
    monkeypatch.setattr(status, "batteries", lambda: looked.append(1) or [status.Battery("DualSense", 85, False),
                                                                          status.Battery("DualSense", 15, True)])
    plain, window = App(info), App(info, batteries=True)
    for one in (plain, window):
        one.resize(1280, 720)
        one.show()
        one.start_looking()
        one.tick()
    assert plain.battery_row.count() == 0 and window.battery_row.count() == 2 and looked == [1]
    marks = [window.battery_row.itemAt(i).widget() for i in range(2)]
    assert marks[0].scale == pytest.approx(0.72) and "85 %" in marks[0].toolTip()
    window.tick()
    assert looked == [1]                                        # once a minute, not at every look
    window.resize(2560, 1440)
    QApplication.processEvents()
    assert window.battery_row.itemAt(0).widget().scale == 1.0
    plain.close()
    window.close()


def test_a_low_battery_is_orange_and_a_full_one_green(qapp):
    def colors(percent):
        image = BatteryMark(status.Battery("DualSense", percent, False), 1.0).grab().toImage()
        return {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())}
    assert theme.GREEN in colors(80) and theme.ORANGE not in colors(80)
    assert theme.ORANGE in colors(20) and theme.GREEN not in colors(20)


def test_a_row_is_unchecked_by_a_key_and_moves_the_focus(qapp):
    row, moves = CheckRow("Recycle Bin", "Every drive", "3 files", "3.0 MB"), []
    row.moved.connect(moves.append)
    QTest.keyClick(row, Qt.Key.Key_Space)
    assert not row.isChecked()
    row.click()
    QTest.keyClick(row, Qt.Key.Key_Down)
    assert row.isChecked() and moves == ["down"]
    row.set_scale(0.7)
    assert row.height() == round(design.CHECK_H * 0.7)
    row.resize(800, row.height())
    row.grab()
