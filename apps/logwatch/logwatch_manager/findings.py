# SPDX-License-Identifier: GPL-3.0-or-later
"""What went wrong, in a few words: from an event of Windows, a crash report of Windows, a line of the driver or a line of
one of our own apps. Only what was seen to mean trouble is here. A good series has 60 to 130 lines about preemption and
start-up lines with the words fail and fault in them (read on Windows on BC-250, 27-12-2026), so those say nothing."""

from __future__ import annotations

import functools
import re
import sys
from dataclasses import dataclass

from .records import CRITICAL, ERROR, INFO, WARNING

GPU, BOARD, DRIVE, NETWORK = "GPU driver", "Windows", "Drive", "Network"
# Windows' own codes: a blue screen, or a report of the kernel that Windows survived
CODES = {0x116: "the GPU did not recover from a timeout", 0x117: "GPU timeout", 0x141: "GPU timeout",
         0x1A8: "Black screen", 0x1B0: "the GPU driver failed", 0x1B8: "Black screen"}
GPU_CODES = {0x116, 0x117, 0x141, 0x1A8, 0x1B0, 0x1B8}
_DLL = re.compile(r"([\w.+-]+\.dll)\b", re.IGNORECASE)
_TROUBLE = re.compile(r"timeout seq \d+|^wddm: \*\*\*|\*\*\* TDR|engine fault|recovery required|restart required|"
                      r"RestartFromTimeout(?::| succeeded| failed)|ResetFromTimeout(?::| failed)|ResetEngine node|start failed")
_TIMEOUT = re.compile(r"timeout seq \d+ fence")
_DRAWING = re.compile(r"^[0-9a-f]+:(err|warn|fixme):")
_DRIVE_FAILED = {3, 4, 0xB}             # the medium, the hardware, or it gave up
# The services sound, Bluetooth and the network need, by the names that are the same in every language. Others stop at every
# shutdown, so those say nothing
SERVICES = {"audiosrv", "audioendpointbuilder", "bthserv", "btagservice", "dhcp", "dnscache", "wlansvc"}
# Windows' two messages about memory that runs out, by their numbers, and their titles in English
MEMORY = {0xC00002C8: "Virtual Memory Minimum Too Low", 0xC000012D: "Out of Virtual Memory"}
_DOUBT = re.compile(r"\bfailed 0x(?!0+\b)|\bNOT (?:delivered|dispatched)\b|\bemergency\b|power lost")


@dataclass(frozen=True)
class Finding:
    level: int
    name: str
    text: str


def of_code(code: int, blue: bool) -> Finding:
    """A blue screen, or a report of the kernel, by its code."""
    what = CODES.get(code, "")
    name = GPU if code in GPU_CODES else BOARD
    if blue:
        return Finding(CRITICAL, name, f"Blue screen 0x{code:X}" + (f": {what}" if what else ""))
    return Finding(ERROR, name, f"{what[0].upper() + what[1:]}, Windows report 0x{code:X}" if what else
                   f"Windows report 0x{code:X}")


def _number(text: str) -> int:
    try:
        return int(text, 0)
    except ValueError:
        return 0


def _service(value: str) -> str:
    """A service's own name: the last value of its event, as the bytes of UTF-16."""
    try:
        return bytes.fromhex(value).decode("utf-16-le").partition("\0")[0].lower()
    except ValueError:
        return ""


@functools.cache
def memory_titles() -> tuple[str, ...]:
    """The titles of Windows' messages about memory that runs out, in the language of Windows."""
    if sys.platform != "win32":
        return tuple(MEMORY.values())
    import ctypes
    kernel, found = ctypes.WinDLL("kernel32"), []
    kernel.GetModuleHandleW.restype = ctypes.c_void_p
    kernel.FormatMessageW.argtypes = [ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_wchar_p,
                                      ctypes.c_uint32, ctypes.c_void_p]
    for number, english in MEMORY.items():
        words = ctypes.create_unicode_buffer(2048)      # "{the title}", and then the message. 0xA00: from ntdll, as it is
        kernel.FormatMessageW(0xA00, kernel.GetModuleHandleW("ntdll.dll"), number, 0, words, len(words), None)
        title = re.match(r"\{(.+?)\}", words.value)
        found.append(title[1] if title else english)
    return tuple(found)


def of_event(provider: str, number: int, data: dict[str, str]) -> Finding | None:
    """*data*: the event's values by their names, or by "0", "1" and so on for an event without names. What Windows says about
    it is in the language of Windows, so that is not read."""
    values = list(data.values())
    if provider == "Microsoft-Windows-StorPort" and number == 549:
        # What the drive answered. 5: it does not know the question, 0 and 6: nothing is wrong (Windows on BC-250, 29-12-2026)
        if _number(data.get("SenseKey", "")) in _DRIVE_FAILED:
            return Finding(ERROR, DRIVE, "The drive reported an error")
        return Finding(INFO, DRIVE, "")
    if provider == "Service Control Manager" and number in (7023, 7024, 7031, 7034) and values and _service(values[-1]) in SERVICES:
        return Finding(ERROR, values[0], "The service stopped by itself")
    if provider == "Microsoft-Windows-NetworkProfile" and number == 10001:
        return Finding(INFO, NETWORK, "")               # at every shutdown too, so events.py makes the finding
    if provider == "HidBth" and number == 2:
        return Finding(WARNING, "Devices", "A Bluetooth device dropped out")
    if (provider == "Microsoft-Windows-Resource-Exhaustion-Detector" and number == 2004
            or provider == "Application Popup" and values and any(title in values[0] for title in memory_titles())):
        return Finding(WARNING, BOARD, "The memory is almost full")
    if provider == "Microsoft-Windows-Kernel-Power" and number == 41:
        return Finding(CRITICAL, BOARD, "The board stopped without a normal shutdown")
    if provider == "Application Error" and number == 1000 and values:
        module = data.get("ModuleName", values[3] if len(values) > 3 else "")
        return Finding(ERROR, data.get("AppName", values[0]), f"Crashed in {module}" if module else "Crashed")
    if provider == "Application Hang" and number == 1002 and values:
        return Finding(ERROR, data.get("AppName", values[0]), "Stopped responding and was closed")
    if provider == "Display" and number == 4101:
        return Finding(ERROR, GPU, "GPU timeout, the driver recovered")
    if provider == "Microsoft-Windows-WHEA-Logger" and number in (1, 18, 19, 20, 46, 47):
        return Finding(ERROR, BOARD, "The hardware reported an error")
    if provider == "Application Popup" and number == 26:
        caption, text = (values + ["", ""])[:2]
        missing = _DLL.search(text)
        if missing and " - " in caption:
            return Finding(ERROR, caption.split(" - ")[0], f"Missing DLL: {missing[1]}")
    if provider == "SideBySide" and number in (33, 59, 72, 80):
        return Finding(ERROR, re.split(r"[\\/]", values[0])[-1] if values else BOARD, "A runtime it needs is missing")
    if provider in ("disk", "stornvme", "storahci") and number in (7, 11, 51, 129, 153):
        return Finding(ERROR, DRIVE, "The drive reported an error")
    if provider in ("Ntfs", "Microsoft-Windows-Ntfs") and number in (55, 98) and number == 55:
        return Finding(ERROR, DRIVE, "The file system is damaged")
    return None


def of_driver(text: str) -> tuple[int, str]:
    """The level of a line of the driver, and its finding."""
    if _TROUBLE.search(text):
        return ERROR, "GPU timeout in the driver" if _TIMEOUT.search(text) else ""
    return (WARNING if _DOUBT.search(text) else INFO), ""


def of_drawing(text: str) -> int:
    """The level of a line the driver wrote about a program that draws. Two copies of one program share a cache on the
    disk, and the second one is refused it: that is no fault."""
    if match := _DRAWING.match(text):
        return INFO if "disk_cache_notify_blob_insert" in text else ERROR if match[1] == "err" else WARNING
    return INFO


def of_app(level: int, text: str) -> str:
    """The finding of a line of our own apps: its last line names an uncaught error."""
    lines = [line for line in text.splitlines() if line.strip()]
    if level == CRITICAL:
        return "The app stopped by itself"
    if level != ERROR or not lines:
        return ""
    if lines[0].startswith("Uncaught error") and len(lines) > 1:
        return f"Error in the code: {lines[-1].strip()}"[:160]
    return lines[0][:160]
