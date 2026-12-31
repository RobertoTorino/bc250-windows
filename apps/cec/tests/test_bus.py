# SPDX-License-Identifier: GPL-3.0-or-later
"""What goes over the HDMI-CEC bus, with a made-up TV."""

from __future__ import annotations

import pytest

from hdmi_cec import bus, driver
from hdmi_cec.bus import Bus, Trouble
from tv import THERE, Tv


def on_the_bus(tv):
    time = iter(range(10_000))
    return Bus(tv, clock=lambda: next(time) / 10, sleep=lambda _s: None)


@pytest.mark.parametrize(("word", "heard"), [
    ("on", ["4004", "4f821000"]), ("standby", ["4036"]), ("switch", ["4f821000"]),
    ("up", ["404441", "4045"]), ("down", ["404442", "4045"]), ("mute", ["404443", "4045"])])
def test_each_word_sends_its_messages(word, heard):
    tv = Tv()
    assert on_the_bus(tv).do(word) is None
    assert tv.heard == ["4f84100004", *heard]           # first the board says where it is


@pytest.mark.parametrize("power", [0, 1])
def test_the_tv_says_whether_it_is_on(power):
    assert on_the_bus(Tv(power)).do("ask") == power


def test_the_mask_always_has_the_bit_the_cable_wants():
    tv = Tv(taken=(4,))                                 # another player has the first address
    board = on_the_bus(tv)
    board.do("ask")
    board.do("ask")
    assert tv.masks == [(0x8000, True), (0x8100, True)] and board.place == 8     # joined once
    tv.on = False                                       # the TV went away and came back
    board.do("ask")
    assert len(tv.masks) == 4


@pytest.mark.parametrize(("tv", "why"), [
    (Tv(flags=0), "sees no TV"), (Tv(flags=driver.CONNECTED), "does not pass"),
    (Tv(flags=THERE & ~driver.ADDRESS), "which input"), (Tv(taken=bus.PLACES), "No address"),
    (Tv(silent=True), "does not answer")])
def test_what_is_wrong_is_said(tv, why):
    with pytest.raises(Trouble, match=why):
        on_the_bus(tv).do("ask")


def test_a_tv_that_takes_the_question_but_says_nothing():
    tv = Tv()
    board = on_the_bus(tv)
    tv.waiting = type("Deaf", (list,), {"append": lambda *_: None})()
    with pytest.raises(Trouble, match="did not say"):
        board.do("ask")


def test_a_word_it_does_not_know_goes_nowhere():
    tv = Tv()
    with pytest.raises(Trouble):
        on_the_bus(tv).do("40 36")
    assert not tv.heard and not tv.masks


@pytest.mark.parametrize(("asked", "answer"), [
    ("0446", ["404742432d323530"]), ("0483", ["4f84100004"]), ("048f", ["409000"]), ("049f", ["409e05"]),
    ("04ff", ["4000ff00"]), ("0400ff00", []), ("0436", []), ("0f85", [])])
def test_what_the_tv_asks_is_answered(asked, answer):
    tv = Tv()
    board = on_the_bus(tv)
    board.join()
    tv.heard, tv.waiting = [], [bytes.fromhex(asked)]
    assert board.listen() and tv.heard == answer and not board.listen()


def test_who_is_shown_is_answered_only_while_it_is_this_board():
    tv = Tv()
    board = on_the_bus(tv)
    board.do("switch")
    tv.heard, tv.waiting = [], [b"\x0f\x85", b"\x8f\x82\x20\x00", b"\x0f\x85"]
    while board.listen():
        pass
    assert tv.heard == ["4f821000"]
