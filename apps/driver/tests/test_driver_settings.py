# SPDX-License-Identifier: GPL-3.0-or-later
"""The three driver settings the app changes: what it offers, what the elevated copy writes, Undo, and a driver that says
no. The driver's tool and the registry are made up: no test changes either."""

from __future__ import annotations

import json
import sys

import pytest

from bc250_core import applog
from gpu_driver import APP_ID, driver_settings as ds
from gpu_driver.__main__ import main

FACTORY = {"DpmIdleMHz": 500, "DpmPowerCapW": 0, "OcTier": None, "CpuTempC": None, "DpmMaxMHz": 2000, "CuDisableWgp": None, "CuMode": 24, "FanProfile": 1, "FanMode": 1}
BOARD = {"DpmMaxMHz": 1800, "CuDisableWgp": 16384, "CuMode": 40, "FanProfile": None, "FanMode": 0}


class Tool:
    """bc250kmd_cli.exe state, with *own* as what someone set. It refuses the names in *no*."""

    def __init__(self, own=None, no=()):
        self.own, self.no, self.calls = dict(BOARD if own is None else own), set(no), []

    def __call__(self, *words):
        if words[0] == "snapshot":
            def part(value):
                return {"status": "absent" if value is None else "ok", "value": value}
            items = [{"path": "", "name": name, "kind": "setting", "override": part(value),
                      "effective": part(FACTORY[name] if value is None else value)} for name, value in self.own.items()]
            return json.dumps({"items": [*items, {"path": "", "name": "LastStage", "kind": "record", "record": part(1)}]})
        self.calls.append(words)
        if words[1] in self.no:
            raise OSError("no")
        self.own[words[1]] = int(words[2]) if words[0] == "set" else None
        return ""


class Records:
    def __init__(self, undo=None, running=None):
        self.back, self.runs = undo or {}, running or {}

    def undo(self):
        return self.back

    def running(self):
        return self.runs

    def keep_running(self, values):
        self.runs = values

    def keep_undo(self, own):
        self.back = own


@pytest.mark.parametrize("shown, words", [
    ({"DpmIdleMHz": 500, "DpmPowerCapW": 0, "OcTier": None, "CpuTempC": None}, ["500 MHz", "Off", "Off", "87 °C"]),
    ({"DpmIdleMHz": 0, "DpmPowerCapW": 120, "OcTier": 1, "CpuTempC": 95}, ["Off", "120 W", "Air cooling", "95 °C"]),
    ({}, ["—"] * 4)])
def test_the_settings_that_are_only_shown(shown, words):
    tool = Tool({**BOARD, **shown})
    now = ds.read(tool)
    assert now.shown == shown and not set(ds.SHOWN) & (set(now.own) | set(now.values) | set(ds.NAMES))
    assert [ds.shown_words(name, now.shown) for name in ds.SHOWN] == words


def test_the_words_of_the_board():
    values = ds.read(Tool()).values
    assert [ds.words(what, values) for what in (ds.CLOCK, ds.CUS, ds.FAN)] == ["1800 MHz", "38 Compute Units", "BIOS curve"]
    assert ds.fan({"FanMode": 1, "FanProfile": 0}) == "Own curve"


def test_only_cus_this_board_ran_with():
    assert ds.cu_choices(ds.read(Tool())) == (38, 24)
    assert ds.cu_choices(ds.read(Tool({**BOARD, "CuMode": 24}))) == (38, 24)
    assert ds.cu_choices(ds.read(Tool(dict.fromkeys(BOARD)))) == (24,)


@pytest.mark.parametrize("what, value", [("clock", "2050"), ("clock", "1825"), ("clock", "950"), ("clock", ""), ("cus", "40"),
                                         ("fan", "off"), ("undo", "last"), ("other", "1")])
def test_what_the_app_does_not_offer(what, value):
    tool, records = Tool(), Records()
    assert ds.apply(what, value, tool, records) == ds.BAD_REQUEST and not tool.calls and not records.runs


@pytest.mark.parametrize("what, value, calls, word", [
    ("clock", "1500", [("set", "DpmMaxMHz", "1500")], "1500 MHz"),
    ("cus", "24", [("set", "CuMode", "24")], "24 Compute Units"),
    ("fan", "quiet", [("set", "FanProfile", "2"), ("set", "FanMode", "1")], "Quiet"),
])
def test_a_change_and_its_undo(what, value, calls, word):
    tool, records = Tool(), Records()
    before = ds.read(tool)
    assert ds.apply(what, value, tool, records) == ds.DONE
    now = ds.read(tool)
    assert tool.calls == calls and ds.words(what, now.values) == word
    assert records.runs == before.values and ds.waiting(now, records.runs) == [word]
    assert ds.apply("undo", "last", tool, records) == ds.DONE
    assert tool.own == BOARD and not records.back and ds.waiting(ds.read(tool), records.runs) == []


def test_what_runs_is_written_down_once_per_start():
    tool, records = Tool(), Records()
    ds.apply("clock", "1500", tool, records)
    ds.apply("clock", "1200", tool, records)
    assert records.runs["DpmMaxMHz"] == 1800 and records.back == {"DpmMaxMHz": 1500}


def test_a_driver_that_says_no_keeps_what_was_set():
    tool, records = Tool(no={"FanMode"}), Records({"DpmMaxMHz": 2000})
    assert ds.apply("fan", "quiet", tool, records) == ds.NOT_BACK           # it refuses the way back too
    tool, records = Tool(no={"DpmMaxMHz"}), Records({"CuMode": 40})

    def once(*words):
        try:
            return tool(*words)
        except OSError:
            tool.no.clear()
            raise
    assert ds.apply("clock", "1500", once, records) == ds.NOT_SET
    assert tool.own == BOARD and records.back == {"CuMode": 40}


def test_nothing_changes_without_an_answer_or_a_record():
    def silent(*_words):
        return "{}"
    assert ds.apply("clock", "1500", silent, Records()) == ds.NOT_READ

    class Full(Records):
        def keep_undo(self, own):
            raise OSError(5, "Access is denied")
    tool = Tool()
    assert ds.apply("clock", "1500", tool, Full()) == ds.NOT_KEPT and not tool.calls


def test_every_exit_code_has_words():
    assert set(ds.WORDS) == {ds.BAD_REQUEST, ds.NOT_READ, ds.NOT_KEPT, ds.NOT_SET, ds.NOT_BACK}


def test_the_elevated_copy_opens_no_window(monkeypatch):
    asked, logs = [], []
    monkeypatch.setattr(applog, "setup", lambda app, private: logs.append((app, private)))
    monkeypatch.setattr(ds, "apply", lambda what, value: asked.append((what, value)) or 5)
    monkeypatch.setattr(sys, "argv", ["gpu_driver", "--driver-setting", "clock", "1500"])
    assert main() == 5 and asked == [("clock", "1500")] and logs == [(APP_ID, True)]
