# SPDX-License-Identifier: GPL-3.0-or-later
"""The window and the helper over a real pipe; the helper runs in a thread, with a made-up TV."""

from __future__ import annotations

import threading
import time

from bc250_core import elevated
from hdmi_cec import helper
from hdmi_cec.helper import Link
from tv import Tv


class Started:
    """What Windows starts as administrator: here a thread."""

    def __init__(self, tv, argv):
        self.code = None
        self.thread = threading.Thread(target=lambda: setattr(self, "code", helper.serve(argv[-1], lambda: tv)), daemon=True)
        self.thread.start()

    def poll(self):
        return self.code


def until(qapp, what):
    end = time.monotonic() + 10
    while not what() and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.01)
    assert what()


def test_the_window_talks_to_the_helper_and_closing_ends_it(qapp):
    tv, started, said = Tv(), [], []
    link = Link(launch=lambda argv: started.append(Started(tv, argv)) or started[-1])
    link.answered.connect(lambda *reply: said.append(reply))
    link.say("ask")
    link.say("up")                              # before the helper is there: it waits, and Windows asks once
    until(qapp, lambda: len(said) == 2)
    link.say("rm -rf")
    until(qapp, lambda: len(said) == 3)
    assert said[:2] == [("ask", 0, ""), ("up", None, "")] and said[2][0] == "" and said[2][2]
    link.close()
    until(qapp, lambda: started[0].code is not None)
    assert len(started) == 1 and started[0].code == helper.DONE
    assert tv.masks[-1] == (0, False) and tv.closed


def test_no_driver_is_said_and_the_helper_stays(qapp):
    said = []

    def nothing():
        raise OSError("The GPU driver has no HDMI-CEC.")

    class Without(Started):
        def __init__(self, argv):
            self.code = None
            threading.Thread(target=lambda: setattr(self, "code", helper.serve(argv[-1], nothing)), daemon=True).start()
    link = Link(launch=Without)
    link.answered.connect(lambda *reply: said.append(reply))
    link.say("ask")
    until(qapp, lambda: said)
    assert said == [("ask", None, "The GPU driver has no HDMI-CEC.")] and link.ready
    link.close()


def test_a_no_at_windows_question_is_told(qapp):
    lost = []

    def no(_argv):
        raise elevated.Declined
    link = Link(launch=no)
    link.lost.connect(lambda *why: lost.append(why))
    link.say("ask")
    until(qapp, lambda: lost)
    assert lost[0][1] and not link.ready


def test_only_a_pipe_of_the_window_is_opened():
    assert helper.serve(r"..\other") == helper.NO_WINDOW
