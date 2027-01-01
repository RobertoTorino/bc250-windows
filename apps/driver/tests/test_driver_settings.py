# SPDX-License-Identifier: GPL-3.0-or-later
"""The three driver settings the app changes: what it offers, what the elevated copy writes, Undo, and a driver that says
no. The driver's store and the registry are made up: no test changes either."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from bc250_core import applog, kmd_settings
from gpu_driver import APP_ID, driver_settings as ds
from gpu_driver.__main__ import main

DEFAULTS = {"DpmIdleMHz": 500, "DpmMaxMHz": 2000, "CuMode": 24}         # of the install, as read on Windows on BC-250
BOARD = {"DpmMaxMHz": 1800, "CuDisableWgp": 16384, "CuMode": 40, "FanProfile": None, "FanMode": 0}


class Tool:
    """Core's kmd_settings, with *own* as what someone set. It refuses the names in *no*."""

    def __init__(self, own=None, no=(), catalog=kmd_settings.CATALOG):
        self.own, self.no, self.catalog, self.calls = dict(BOARD if own is None else own), set(no), catalog, []

    def read(self):
        data = {name: value for name, value in self.own.items() if value is not None}
        return kmd_settings.Store(self.catalog, {**data, "LastStage": 1}, DEFAULTS if self.catalog == kmd_settings.CATALOG else {})

    def write(self, values):
        for name, value in values.items():
            self.calls.append(("clear", name) if value is None else ("set", name, str(value)))
            if name in self.no:
                raise OSError("no")
            self.own[name] = value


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
    ({}, ["—"] * 4)])                   # a driver of another catalog, that gives none of them a value
def test_the_settings_that_are_only_shown(shown, words):
    tool = Tool({**BOARD, **shown}, catalog=kmd_settings.CATALOG if shown else "other")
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

    class Once:
        read = tool.read

        @staticmethod
        def write(values):
            try:
                tool.write(values)
            except OSError:
                tool.no.clear()
                raise
    assert ds.apply("clock", "1500", Once, records) == ds.NOT_SET
    assert tool.own == BOARD and records.back == {"CuMode": 40}


def test_nothing_changes_without_an_answer_or_a_record():
    class Silent:
        @staticmethod
        def read():
            raise OSError("no driver")
    assert ds.apply("clock", "1500", Silent, Records()) == ds.NOT_READ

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


def test_what_undo_needs_is_written_down_and_read_back(monkeypatch):
    """The app's own Records, with a made-up registry in place of winreg: the other tests use a stand-in for Records."""
    kept: dict[tuple[str, str], str] = {}

    class Key:
        def __init__(self, path):
            self.path = path

        def __enter__(self):
            return self

        def __exit__(self, *_error):
            return None

    def value(key, name):
        if (key.path, name) not in kept:
            raise FileNotFoundError(name)
        return kept[key.path, name], 1

    def drop(key, name):
        value(key, name)
        del kept[key.path, name]

    registry = SimpleNamespace(
        HKEY_LOCAL_MACHINE=0, KEY_READ=0, KEY_SET_VALUE=0, KEY_WOW64_64KEY=0, REG_SZ=1,
        OpenKey=lambda _root, path, _reserved, _access: Key(path), CreateKeyEx=lambda _root, path, _reserved, _access: Key(path),
        CloseKey=lambda _key: None, QueryValueEx=value, DeleteValue=drop,
        SetValueEx=lambda key, name, _reserved, _kind, text: kept.__setitem__((key.path, name), text))
    monkeypatch.setitem(sys.modules, "winreg", registry)
    monkeypatch.setattr(ds, "_volatile_key", lambda: None)
    records, own = ds.Records(), {"DpmMaxMHz": 1800, "FanProfile": None}
    assert records.undo() == {} and records.running() == {}
    records.keep_undo(own)
    records.keep_running(BOARD)
    assert records.undo() == own and records.running() == BOARD
    records.keep_undo({})
    assert records.undo() == {} and records.running() == BOARD
