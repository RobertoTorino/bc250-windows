# SPDX-License-Identifier: GPL-3.0-or-later
"""A value of the active power plan, asked from Windows itself. powercfg's answer is in Windows' language, so it is not read."""

from __future__ import annotations

import ctypes
import sys
import uuid

PROCESSOR = "54533251-82be-4824-96c1-47b60b740d00"           # the group of the processor's settings
HIGHEST_STATE = "bc5038f7-23e0-4960-96da-33abaf5935ec"       # its highest state, in % of the top clock


def _guid(text: str) -> ctypes.Array:
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


def plugged_in(group: str, setting: str) -> int | None:
    """The value for a PC on mains, by the GUIDs of the setting; None when the plan does not have it, and off Windows."""
    if sys.platform != "win32":
        return None
    api, plan, value = ctypes.WinDLL("powrprof"), ctypes.c_void_p(), ctypes.c_uint32()
    if api.PowerGetActiveScheme(None, ctypes.byref(plan)):
        return None
    try:
        failed = api.PowerReadACValueIndex(None, plan, ctypes.byref(_guid(group)), ctypes.byref(_guid(setting)), ctypes.byref(value))
        return None if failed else value.value
    finally:
        free = ctypes.WinDLL("kernel32").LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(plan)
