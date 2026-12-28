# SPDX-License-Identifier: GPL-3.0-or-later
"""What happens when the service itself fails: it ends when it hangs, Windows' task knows of it, and the user is told."""

from __future__ import annotations

import logging
import threading
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import QSettings

from logwatch_manager import control, notify, service
from logwatch_manager.notify import AGAIN, DOWN, END, STEADY, STOPPED, Watch

LOG = logging.getLogger("test")
USER = "S-1-5-21-1-2-3-1001"


def loop_of(step):
    return service.Loop(SimpleNamespace(start=lambda _now: None, step=step, stop=lambda _now, _why: None), LOG)


def test_a_recording_that_hangs_ends_the_service(monkeypatch):
    monkeypatch.setattr(service, "TICK", 0.001)
    loop, ended = loop_of(lambda _now: 1), []
    loop.watch(ended.append)
    assert ended == [1] and loop.looks == service.FIRST                 # the first reading has longer
    loop.looks, loop.most = 0, service.STUCK
    loop.watch(ended.append)
    assert ended == [1, 1] and loop.looks == service.STUCK


def test_a_good_look_counts_and_a_failed_one_does_not():
    loop = loop_of(None)
    answers = iter([1, OSError("the disk is full")])

    def step(_now):
        answer = next(answers)
        loop.wake.set()
        if isinstance(answer, OSError):
            seen.append((loop.looks, loop.most))
            loop.looks = 7
            loop.tell(service.STOP)
            raise answer
        return answer
    seen, loop.recorder.step, loop.looks = [], step, 5
    loop.run()
    assert seen == [(0, service.STUCK)] and loop.looks == 7


def test_turning_it_off_is_no_failure(monkeypatch):
    monkeypatch.setattr(service, "TICK", 0.001)
    loop, ended = loop_of(lambda _now: 1), []
    loop.tell(service.STOP)
    watcher = threading.Thread(target=loop.watch, args=(ended.append,))
    watcher.start()
    watcher.join(5)
    assert not watcher.is_alive() and ended == []


def test_the_task_runs_the_users_app_with_the_users_rights():
    text = control.task(r"C:\Users\A & B\AppData\Local", USER)
    root = ET.fromstring(text.split("?>", 1)[1])
    at = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
    program = root.findtext(".//t:Command", namespaces=at).replace("/", "\\")
    assert program == r"C:\Users\A & B\AppData\Local\bc250-windows-suite\win-logwatch\app\Logwatch-Manager.exe"
    assert root.findtext(".//t:RunLevel", namespaces=at) == "LeastPrivilege"
    assert {e.text for e in root.iterfind(".//t:UserId", at)} == {USER}
    query = ET.fromstring(root.findtext(".//t:Subscription", namespaces=at))
    assert "EventID=7031" in query.findtext(".//Select") and "'Logwatch Service'" in query.findtext(".//Select")


@pytest.mark.parametrize(("event", "states", "said"), [
    (True, [None], [END]),                                              # turned off
    (True, [1] + [4] * STEADY, ["", AGAIN] + [""] * (STEADY - 2) + [END]),
    (True, [1] * DOWN, [""] * (DOWN - 1) + [STOPPED]),
    (True, [4, *[1] * DOWN], [AGAIN, *[""] * (DOWN - 1), STOPPED]),     # it failed once more
    (False, [1, 4], ["", END]),                                         # signed in, and it runs
    (False, [1] * DOWN, [""] * (DOWN - 1) + [STOPPED])])
def test_what_is_said(event, states, said):
    watch = Watch(event)
    assert [watch.look(state, False) for state in states] == said


def test_a_game_comes_first():
    watch = Watch(True)
    assert [watch.look(4, True), watch.look(4, True), watch.look(4, False)] == ["", "", AGAIN]
    watch = Watch(False)
    assert {watch.look(1, True) for _ in range(DOWN + 5)} == {""} and watch.look(1, False) == STOPPED


def test_the_same_message_once_an_hour(tmp_path):
    settings = QSettings(str(tmp_path / "x.ini"), QSettings.Format.IniFormat)
    assert notify.is_news(settings, AGAIN, 10000.0) and not notify.is_news(settings, AGAIN, 13000.0)
    assert notify.is_news(settings, STOPPED, 13000.0) and notify.is_news(settings, AGAIN, 13700.0)
