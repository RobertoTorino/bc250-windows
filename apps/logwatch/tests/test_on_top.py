# SPDX-License-Identifier: GPL-3.0-or-later
"""The message on top of the portal, and when it waits."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt

from logwatch_manager import notify, on_top

HOME = r"C:\Users\A.B\AppData\Local"
SUITE = HOME + r"\bc250-windows-suite"


@pytest.mark.parametrize(("program", "ours"), [
    (SUITE + r"\portal\app\Windows-Suite.exe", True),
    (SUITE.upper() + r"\win-loader\app\Win-Game-Loader.exe", True),
    (SUITE + r"\win-console-link\app\Win-PS-Remote-Play.exe", False),       # a console's game
    (SUITE + r"\win-shadps4\emulator\shadps4.exe", False),
    (SUITE + r"\portal\app\deeper\game.exe", False),
    (r"D:\Games\bc250-windows-suite\portal\app\game.exe", False),
    ("", False)])
def test_which_program_is_ours(program, ours):
    assert on_top.is_ours(program, HOME) == ours


@pytest.mark.parametrize(("full", "ours", "waits", "where"), [
    (False, False, False, "by Windows"), (True, True, False, "on top"), (True, False, True, None)])
def test_a_game_waits_and_the_portal_does_not(qapp, monkeypatch, full, ours, waits, where):
    said = []
    monkeypatch.setattr(notify, "full_screen", lambda: full)
    monkeypatch.setattr(on_top, "ours_in_front", lambda: ours)
    monkeypatch.setattr(on_top, "show", lambda *words: said.append(("on top", *words)))
    monkeypatch.setattr(notify.shown, "notify", lambda _app, *words: said.append(("by Windows", *words[:2])))
    assert notify.busy() == waits
    if where:
        assert notify.tell("a", "b") == where and said == [(where, "a", "b")]


def test_it_takes_no_focus_and_fits(qapp):
    on_top.show("Logwatch Service", "It does not run. <b>Nothing</b> is recorded now. " * 9)
    message, area = on_top._shown[0], qapp.primaryScreen().geometry()
    assert message.isVisible() and area.contains(message.geometry()) and message.labels[1].wordWrap()
    assert message.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    for flag in (Qt.WindowType.WindowTransparentForInput, Qt.WindowType.WindowDoesNotAcceptFocus):
        assert message.windowFlags() & flag
    on_top.show("a", "b")
    assert len(on_top._shown) == 1
    on_top.hide()
    assert on_top._shown == []
