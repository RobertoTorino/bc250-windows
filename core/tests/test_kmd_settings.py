# SPDX-License-Identifier: GPL-3.0-or-later
"""The GPU driver's settings, read and written without its tool (owner, 01-01-2027). The registry is made up, with the
store as it was read on Windows on BC-250 that day: no test touches the driver's own."""

from __future__ import annotations

import contextlib
import ctypes
import os
import sys

import pytest

from bc250_core import applog, kmd_settings as ks

ACTIVE = "485cd8e7b1d449e688167e75e750d351"
GENERATION = rf"{ks.STATE}\Generations\{ACTIVE}"
TEXT, NUMBER = 1, 4


class Key:
    def __init__(self, path: str, access: int):
        self.path, self.access = path, access

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        return False


class Registry:
    """winreg, as far as the settings need it. *calls* is what was written, in order."""
    HKEY_LOCAL_MACHINE, KEY_READ, KEY_WRITE = "HKLM", 1, 2

    def __init__(self, own=None, catalog=ks.CATALOG, ready=ks.SCHEMA, frozen=0):
        own = {"DpmMaxMHz": 1800, "FanMode": 0, "CuDisableWgp": 16384, "CuMode": 40} if own is None else own
        records = {"CuModeLastApplied": (40, NUMBER), "LastStage": (50, NUMBER), "StageHistory": ("30 31 50 ", TEXT)}
        self.keys = {ks.STATE: {"Active": (ACTIVE, TEXT), "Frozen": (frozen, NUMBER)},
                     GENERATION: {"CatalogId": (catalog, TEXT), "Ready": (ready, NUMBER)},
                     GENERATION + r"\Data": {**records, **{name: (value, NUMBER) for name, value in own.items()}},
                     ks.DEFAULTS: {"CatalogId": (catalog, TEXT), "Schema": (2, NUMBER), "CuMode": (24, NUMBER),
                                   "DpmIdleMHz": (500, NUMBER), "DpmMaxMHz": (2000, NUMBER), "DpmMode": (1, NUMBER)}}
        self.calls, self.locked, self.after = [], [], None

    @contextlib.contextmanager
    def lock(self):
        self.locked.append("taken")
        try:
            yield
        finally:
            self.locked.append("given back")

    def OpenKey(self, key, sub, _reserved=0, access=1):
        path = sub if key == self.HKEY_LOCAL_MACHINE else rf"{key.path}\{sub}"
        if path not in self.keys:
            raise FileNotFoundError(2, "no such key", path)
        return Key(path, access)

    def QueryValueEx(self, key, name):
        if name not in self.keys[key.path]:
            raise FileNotFoundError(2, "no such value", name)
        return self.keys[key.path][name]

    def QueryInfoKey(self, key):
        return 0, len(self.keys[key.path]), 0

    def EnumValue(self, key, index):
        name, (value, kind) = list(self.keys[key.path].items())[index]
        return name, value, kind

    def SetValueEx(self, key, name, _reserved, kind, value):
        assert key.access & self.KEY_WRITE and self.locked == ["taken"] and key.path.endswith("Data")
        self.keys[key.path][name] = (value, kind)
        self.calls.append(("set", name, value))

    def DeleteValue(self, key, name):
        assert key.access & self.KEY_WRITE and self.locked == ["taken"] and key.path.endswith("Data")
        if name not in self.keys[key.path]:
            raise FileNotFoundError(2, "no such value", name)
        del self.keys[key.path][name]
        self.calls.append(("clear", name))

    def FlushKey(self, _key):
        self.calls.append(("on the disk",))
        if self.after:
            self.after()


def test_the_store_of_the_board():
    store = ks.read(Registry())
    assert store.catalog == ks.CATALOG and store.own == {"DpmMaxMHz": 1800, "FanMode": 0, "CuDisableWgp": 16384, "CuMode": 40}
    # what somebody set, else the install's default, else the default in the driver's code, else nothing
    assert [store.value(name) for name in ("DpmMaxMHz", "DpmIdleMHz", "FanProfile", "OcTier")] == [1800, 500, 1, None]
    assert store.record("CuModeLastApplied") == 40 and store.record("DpmMaxMHz") is None
    assert store.value("CuModeLastApplied") is None and "StageHistory" not in store.data     # a record is no setting
    assert all(store.has(name) for name in ks.SETTINGS) and not store.has("Other")


def test_a_store_that_is_not_the_boards():
    for registry in (Registry(ready=1), Registry(ready=0)):
        with pytest.raises(OSError, match="not whole"):     # an install that did not finish
            ks.read(registry)
    for active in ("", "485C" + ACTIVE[4:], ACTIVE + "0", rf"..\{ACTIVE}"[:32], 5):
        registry = Registry()
        registry.keys[ks.STATE]["Active"] = (active, TEXT)
        with pytest.raises(OSError, match="which ones are in use"):
            ks.read(registry)
    registry = Registry()
    del registry.keys[ks.STATE]                             # a machine without the driver
    with pytest.raises(OSError):
        ks.read(registry)
    registry = Registry()
    del registry.keys[ks.DEFAULTS]                          # without its defaults nothing says what the driver takes
    with pytest.raises(OSError):
        ks.read(registry)


def test_another_catalog_is_read_and_named(monkeypatch):
    said = []
    monkeypatch.setattr(applog, "once", said.append)
    store = ks.read(Registry({"DpmMaxMHz": 1500}, catalog="f" * 64))
    assert store.value("DpmMaxMHz") == 1500 and len(said) == 1 and "a different catalog" in said[0]
    assert store.has("DpmIdleMHz") and not store.has("OcTier")      # only what that driver gives a value for


def test_a_value_the_driver_does_not_take_is_no_value(monkeypatch):
    said = []
    monkeypatch.setattr(applog, "once", said.append)
    store = ks.read(Registry({"DpmMaxMHz": 900, "CuMode": 32, "FanMode": 0}))
    assert store.own == {"FanMode": 0} and store.value("DpmMaxMHz") is None and store.value("CuMode") is None
    assert len(said) == 2 and "DpmMaxMHz holds 900" in said[0]


def test_a_write_is_locked_checked_and_put_on_the_disk():
    registry = Registry()
    ks.write({"FanProfile": 2, "FanMode": 1, "DpmMaxMHz": None, "OcTier": None}, registry, registry.lock)
    assert registry.calls == [("set", "FanProfile", 2), ("on the disk",), ("set", "FanMode", 1), ("on the disk",),
                              ("clear", "DpmMaxMHz"), ("on the disk",), ("on the disk",)]   # nobody set OcTier: fine
    assert registry.locked == ["taken", "given back"]
    store = ks.read(registry)
    assert store.own == {"FanProfile": 2, "FanMode": 1, "CuDisableWgp": 16384, "CuMode": 40} and store.value("DpmMaxMHz") == 2000
    assert registry.keys[GENERATION + r"\Data"]["FanProfile"] == (2, NUMBER)


@pytest.mark.parametrize("values", [{"Other": 1}, {"CuModeLastApplied": 24}, {"DpmMaxMHz": 999}, {"DpmMaxMHz": 2301},
                                    {"CuMode": 32}, {"FanProfile": 4}, {"DpmMaxMHz": 1500, "OcTier": 3}])
def test_what_the_driver_would_not_take_is_never_written(values):
    registry = Registry()
    with pytest.raises(OSError):
        ks.write(values, registry, registry.lock)
    assert not registry.calls and not registry.locked


def test_a_store_an_install_keeps_is_left_alone():
    frozen = Registry(frozen=1)
    with pytest.raises(OSError, match="keeps its settings closed"):
        ks.write({"DpmMaxMHz": 1500}, frozen, frozen.lock)
    unfinished = Registry(ready=1)
    with pytest.raises(OSError, match="not whole"):
        ks.write({"DpmMaxMHz": 1500}, unfinished, unfinished.lock)
    moved = Registry()
    moved.after = lambda: moved.keys[ks.STATE].update(Active=("0" * 32, TEXT))     # an install moved it meanwhile
    with pytest.raises(OSError, match="moved by an install"):
        ks.write({"DpmMaxMHz": 1500, "CuMode": 24}, moved, moved.lock)
    assert not frozen.calls and not unfinished.calls and moved.calls == [("set", "DpmMaxMHz", 1500), ("on the disk",)]
    assert frozen.locked == unfinished.locked == moved.locked == ["taken", "given back"]


@pytest.mark.skipif(sys.platform != "win32", reason="the lock is Windows' own")
def test_the_writers_lock_is_the_administrators_own():
    """On a name of the test's own, never the driver's."""
    name = rf"Local\bc250-windows-suite-test-{os.getpid()}"
    with ks.writer_lock(1, name + "-a"):
        pass
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    other = kernel.CreateMutexW(None, False, name + "-b")           # made first, by a program without that rule
    try:
        with pytest.raises(OSError, match="not the administrators' own"), ks.writer_lock(1, name + "-b"):
            pass
    finally:
        kernel.CloseHandle(other)
