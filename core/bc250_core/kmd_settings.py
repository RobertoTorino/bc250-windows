# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings of the board's GPU driver (bc250kmd, of bc250-windows-driver), read and written without its tool
bc250kmd_cli.exe (owner, 01-01-2027). The driver keeps them in the registry, in a store of its own:

  HKLM\\SYSTEM\\CurrentControlSet\\Services\\bc250kmd
    SharedState\\StateV2                      Active names the generation in use, Frozen is 1 while an install moves it
      Generations\\<Active>                   Ready is the store's schema (2) once it is whole, CatalogId names its catalog
        Data                                 what somebody set (a setting) and what the driver wrote down (a record)
    Parameters\\DefaultsV2                    the driver's own defaults of this install, by name

A setting counts from the next start of Windows. What the driver takes is what somebody set, else the install's
default, else the default in the driver's code. Reading is open to every user, writing needs an administrator.

A write follows upstream's own steps (driver/state/windows.c and windows_lock.c of D-Ogi/amdgpu-wddm at the commit
bc250-windows-driver pins, e5210d3): take the writers' lock, check that the store is whole, not frozen and still the
same generation, check the value against the setting's rule, write it, have Windows put it on the disk, and check the
store again.

SETTINGS and RECORDS are from upstream's catalog of that commit (driver/state/catalog.json), CATALOG its name. Only
the settings the suite reads or writes have a rule here. When the pin moves, compare both with the new catalog: a
store of another catalog is read and written all the same, and the app log says so once."""

from __future__ import annotations

import contextlib
import ctypes
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

from . import applog

SERVICE = r"SYSTEM\CurrentControlSet\Services\bc250kmd"
STATE = SERVICE + r"\SharedState\StateV2"
DEFAULTS = SERVICE + r"\Parameters\DefaultsV2"
SCHEMA = 2                              # what Ready holds in a whole store
CATALOG = "10a842d7bc8cc70f80a65bbb4583ea2dc60e72395444b997d1eae76e85688e3c"
MUTEX = r"Global\amdgpu-wddm-StateV2-Writer"      # one writer at a time: the driver's tool, its installer and this
MUTEX_RULE = "D:P(A;;0x1f0001;;;SY)(A;;0x1f0001;;;BA)"      # only SYSTEM and the administrators may hold it
MUTEX_SECONDS = 30
FULL = 0xFFFFFFFF


@dataclass(frozen=True)
class Rule:
    """What the driver takes for a setting: from *low* to *high*, and only one of *allowed* when there are any. *code*
    is the default in the driver's code, for a setting the install gives none."""
    low: int
    high: int
    allowed: tuple[int, ...] = ()
    code: int | None = None

    def takes(self, value: int) -> bool:
        return self.low <= value <= self.high and (not self.allowed or value in self.allowed)


SETTINGS = {
    "DpmMaxMHz": Rule(1000, 0x8fc, (), 2000),
    "CuDisableWgp": Rule(0, 0xfffff, ()),
    "CuMode": Rule(0, FULL, (24, 40), 24),
    "FanProfile": Rule(0, 0x3, (), 1),
    "FanMode": Rule(0, FULL, (0, 1), 1),
    "DpmIdleMHz": Rule(0, FULL, (0, 500, 550, 600, 650, 700, 750, 800, 850, 900, 950), 500),
    "DpmPowerCapW": Rule(0, 0x96, (), 0),
    "OcTier": Rule(0, FULL, (0, 1, 2)),
    "CpuTempC": Rule(85, 0x64, ()),
    "DpmMode": Rule(0, FULL, (0, 1, 2), 0),
}
# What the driver itself writes down beside the settings, in the same place: never a setting somebody changed
RECORDS = frozenset({
    "CoreMaskConfirmed", "CoreMaskPending", "CpuConfirmed", "CpuLastReason", "CpuPending", "CuModeChosen",
    "CuModeClosedReason", "CuModeConfirmed", "CuModeLastApplied", "CuModeLastReason", "CuModePending",
    "DpmClosedReason", "DpmConfirmed", "DpmCurveConfirmed", "DpmCurveLastReason", "DpmCurvePending", "DpmLastMode",
    "DpmLastReason", "DpmPending", "DpmSession", "InteropClosedReason", "InteropLastEnd", "InteropLastReason",
    "InteropLastState", "InteropSession", "KeepStatus", "LastStage", "OcTierLastReason", "StageHistory",
    "UnconfirmedStarts",
})
NUMBER = 4                              # REG_DWORD: every setting, and every record the suite reads, is one
SYNCHRONIZE, MUTEX_MODIFY_STATE, READ_CONTROL = 0x00100000, 0x0001, 0x00020000
KERNEL_OBJECT, DACL = 6, 4
TAKEN, ABANDONED = 0, 0x80              # an abandoned lock is taken too: the store is checked after it anyway


@dataclass(frozen=True)
class Store:
    """The driver's store, read once."""
    catalog: str = ""
    data: dict[str, int] = field(default_factory=dict)          # what somebody set, and what the driver wrote down
    defaults: dict[str, int] = field(default_factory=dict)      # the install's defaults
    refused: frozenset[str] = frozenset()                       # set to a value the driver does not take

    @property
    def own(self) -> dict[str, int]:
        """The settings somebody set."""
        return {name: value for name, value in self.data.items() if name not in RECORDS}

    def record(self, name: str) -> int | None:
        return self.data.get(name) if name in RECORDS else None

    def has(self, name: str) -> bool:
        """Whether this driver has the setting. Of another catalog only what it gives a value for is known."""
        return name in self.data or name in self.defaults or (self.catalog == CATALOG and name in SETTINGS)

    def value(self, name: str) -> int | None:
        """What the driver takes for a setting at its next start. None when nothing says, as the driver's tool did."""
        if name in RECORDS or name in self.refused:
            return None
        rule = SETTINGS.get(name)
        for found in (self.data.get(name), self.defaults.get(name), rule.code if rule else None):
            if found is not None:
                return found
        return None


def _winreg():
    import winreg
    return winreg


def _numbers(registry, key) -> dict[str, int]:
    found = (registry.EnumValue(key, index) for index in range(registry.QueryInfoKey(key)[1]))
    return {name: value for name, value, kind in found if kind == NUMBER and isinstance(value, int)}


def _generation(registry, root) -> str:
    """The generation in use. OSError when the store does not name one."""
    active = registry.QueryValueEx(root, "Active")[0]
    if not (isinstance(active, str) and len(active) == 32 and set(active) <= set("0123456789abcdef")):
        raise OSError("the driver's settings do not say which ones are in use")
    return active


def _whole(registry, generation) -> str:
    """The catalog of a whole store. OSError for one that an install did not finish."""
    if registry.QueryValueEx(generation, "Ready")[0] != SCHEMA:
        raise OSError("the driver's settings are not whole")
    catalog = registry.QueryValueEx(generation, "CatalogId")[0]
    if catalog != CATALOG:
        applog.once("The GPU driver's settings have a different catalog from the one the suite knows "
                    f"({str(catalog)[:12]}).")
    return str(catalog)


def read(registry=None) -> Store:
    """The store as it is now, for a user without administrator rights. OSError when the driver has none, or when it
    is not whole."""
    registry = registry or _winreg()
    with registry.OpenKey(registry.HKEY_LOCAL_MACHINE, STATE) as root:
        with registry.OpenKey(root, rf"Generations\{_generation(registry, root)}") as generation:
            catalog = _whole(registry, generation)
            with registry.OpenKey(generation, "Data") as data:
                values = _numbers(registry, data)
    with registry.OpenKey(registry.HKEY_LOCAL_MACHINE, DEFAULTS) as key:
        defaults = _numbers(registry, key)
    broken = [name for name, value in values.items() if name in SETTINGS and not SETTINGS[name].takes(value)]
    for name in broken:                 # the driver's tool gives no value for such a one either
        applog.once(f"The GPU driver's setting {name} holds {values.pop(name)}, which the driver does not take.")
    return Store(catalog, values, defaults, frozenset(broken))


@contextlib.contextmanager
def writer_lock(seconds: int = MUTEX_SECONDS, name: str = MUTEX) -> Iterator[None]:
    """The writers' lock of the driver's store, as upstream's windows_lock.c takes it. OSError when somebody without
    administrator rights made a lock of that name, or when another writer keeps it longer than *seconds*."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)

    class Attributes(ctypes.Structure):
        _fields_ = (("size", ctypes.c_uint32), ("rule", ctypes.c_void_p), ("inherit", ctypes.c_int32))

    kernel.CreateMutexExW.restype = ctypes.c_void_p
    kernel.CreateMutexExW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32)
    kernel.LocalFree.argtypes = kernel.CloseHandle.argtypes = kernel.ReleaseMutex.argtypes = (ctypes.c_void_p,)
    kernel.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    kernel.WaitForSingleObject.restype = ctypes.c_uint32
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = (
        ctypes.c_wchar_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p)
    advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = (
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p)
    advapi.GetSecurityInfo.restype = ctypes.c_uint32
    advapi.GetSecurityInfo.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                                       ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))

    rule = ctypes.c_void_p()
    if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(MUTEX_RULE, 1, ctypes.byref(rule), None):
        raise ctypes.WinError(ctypes.get_last_error())
    attributes = Attributes(ctypes.sizeof(Attributes), rule, 0)
    mutex = kernel.CreateMutexExW(ctypes.byref(attributes), name, 0, SYNCHRONIZE | MUTEX_MODIFY_STATE | READ_CONTROL)
    error = ctypes.get_last_error()
    kernel.LocalFree(rule)
    if not mutex:
        raise ctypes.WinError(error)
    try:
        found, text = ctypes.c_void_p(), ctypes.c_void_p()
        if error := advapi.GetSecurityInfo(mutex, KERNEL_OBJECT, DACL, None, None, None, None, ctypes.byref(found)):
            raise ctypes.WinError(error)
        known = advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW(found, 1, DACL, ctypes.byref(text), None)
        rule_found = ctypes.wstring_at(text.value) if known else ""
        kernel.LocalFree(text)
        kernel.LocalFree(found)
        if rule_found.lower() != MUTEX_RULE.lower():
            raise OSError("the lock of the driver's settings is not the administrators' own")
        if kernel.WaitForSingleObject(mutex, seconds * 1000) not in (TAKEN, ABANDONED):
            raise OSError(f"another program kept the driver's settings for {seconds} seconds")
        try:
            yield
        finally:
            kernel.ReleaseMutex(mutex)
    finally:
        kernel.CloseHandle(mutex)


def _may_write(registry, root, active: str) -> None:
    """OSError unless the store is still the one that was opened, and no install is moving it."""
    if _generation(registry, root) != active:
        raise OSError("the driver's settings were moved by an install")
    if registry.QueryValueEx(root, "Frozen")[0] != 0:
        raise OSError("an install of the driver keeps its settings closed")


def write(values: dict[str, int | None], registry=None,
          lock: Callable[[], contextlib.AbstractContextManager] = writer_lock) -> None:
    """Sets each setting of *values*, in their order. None takes away what somebody set, so the driver's own value
    counts again. Needs an administrator. OSError when a rule, the store or Windows says no. A value the driver would
    not take is refused before anything is written."""
    for name, value in values.items():
        if name not in SETTINGS:
            raise OSError(f"{name} is not a setting the suite writes")
        if value is not None and not SETTINGS[name].takes(value):
            raise OSError(f"the driver does not take {value} for {name}")
    registry = registry or _winreg()
    with lock(), registry.OpenKey(registry.HKEY_LOCAL_MACHINE, STATE, 0, registry.KEY_READ | registry.KEY_WRITE) as root:
        active = _generation(registry, root)
        with registry.OpenKey(root, rf"Generations\{active}") as generation:
            _whole(registry, generation)
            with registry.OpenKey(generation, "Data", 0, registry.KEY_READ | registry.KEY_WRITE) as data:
                for name, value in values.items():
                    _may_write(registry, root, active)
                    if value is None:
                        with contextlib.suppress(FileNotFoundError):
                            registry.DeleteValue(data, name)
                    else:
                        registry.SetValueEx(data, name, 0, NUMBER, value)
                    registry.FlushKey(data)         # on the disk before the next one: a power cut keeps what is done
                    _may_write(registry, root, active)
