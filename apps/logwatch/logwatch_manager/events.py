# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows' own events (wevtapi), as they come: a subscription to every log an administrator or an operator reads, asked
every few seconds, which costs nothing while there is none. At a start it goes on from the last event the recorder had.

Left out: Security, and the logs of PowerShell, since they can hold a whole script with a key in it."""

from __future__ import annotations

import ctypes
import re
import sys
import time as clock
import xml.etree.ElementTree as ElementTree
from datetime import UTC, datetime

from . import findings
from .records import CRITICAL, ERROR, INFO, LONGEST, WARNING, Record

LEFT_OUT = re.compile(r"^Security$|PowerShell", re.IGNORECASE)
CLASSIC = ("System", "Application", "Setup")
CHANNELS = r"SOFTWARE\Microsoft\Windows\CurrentVersion\WINEVT\Channels"
AT_ONCE = 200                           # logs in one subscription: Windows takes 256 at most
MOST = 2000                             # events in one look, so the first one does not hold up the other sources
BATCH = 64
LEVELS = {1: CRITICAL, 2: ERROR, 3: WARNING}
SPACE = "{http://schemas.microsoft.com/win/2004/08/events/event}"
SUBSCRIBE_OLDEST, TOLERATE = 2, 0x1000
RENDER_XML, MESSAGE_EVENT = 1, 1


def parse(xml: str, message: str = "") -> tuple[Record, tuple[str, int]] | None:
    """An event as a line, and what tells it from every other one: its log and its number in there."""
    try:
        root = ElementTree.fromstring(xml)
        system = root.find(SPACE + "System")
        provider = system.find(SPACE + "Provider").get("Name", "")
        number = int(system.find(SPACE + "EventID").text)
        level = int(system.findtext(SPACE + "Level") or 0)
        stamp = system.find(SPACE + "TimeCreated").get("SystemTime", "")
        channel, row = system.findtext(SPACE + "Channel") or "", int(system.findtext(SPACE + "EventRecordID") or 0)
        time = datetime.fromisoformat(stamp[:26].rstrip("Z")).replace(tzinfo=UTC).timestamp()
    except (ElementTree.ParseError, AttributeError, TypeError, ValueError):
        return None
    data = {}
    for part in (root.find(SPACE + "EventData"), root.find(SPACE + "UserData")):
        for place, value in enumerate(part.iter() if part is not None else ()):
            if len(value) == 0 and value is not part:
                data[value.get("Name") or str(place - 1)] = (value.text or "").strip()
    found = findings.of_event(provider, number, data)
    text = " ".join((message or ", ".join(v for v in data.values() if v)).split())
    short = provider.removeprefix("Microsoft-Windows-")
    name = found.name if found else short
    return (Record(time, found.level if found else LEVELS.get(level, INFO), "system", name,
                   f"{short} {number}: {text}"[:LONGEST], found.text if found else ""), (channel, row))


def channels() -> list[str]:
    """The logs that are on and meant to be read, not the ones for tracing."""
    import winreg
    found = list(CLASSIC)
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, CHANNELS) as top:
        for place in range(winreg.QueryInfoKey(top)[0]):
            name = winreg.EnumKey(top, place)
            try:
                with winreg.OpenKey(top, name) as key:
                    on, kind = winreg.QueryValueEx(key, "Enabled")[0], winreg.QueryValueEx(key, "Type")[0]
            except OSError:
                continue
            if on and kind in (0, 1) and name not in found and not LEFT_OUT.search(name):
                found.append(name)
    return found


def query(names: list[str], since: float, full: bool) -> str:
    """The question for Windows: everything in *names* from *since* on, or without *full* from WARNING up."""
    from xml.sax.saxutils import escape, quoteattr
    moment = datetime.fromtimestamp(since, UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    level = "" if full else " and (Level=1 or Level=2 or Level=3)"
    what = escape(f"*[System[TimeCreated[@SystemTime>='{moment}']{level}]]")
    rows = "".join(f"<Select Path={quoteattr(name)}>{what}</Select>" for name in names)
    return f"<QueryList><Query Id=\"0\" Path=\"System\">{rows}</Query></QueryList>"


class Events:
    """The subscription. poll() gives what came since the call before."""

    def __init__(self, memory: dict, full: bool, weeks: int) -> None:
        self.memory, self.full = memory, full
        self.memory.setdefault("events", 0.0)
        self.since = max(self.memory["events"], clock.time() - weeks * 7 * 86400)
        # Each log's last event the recorder has, its number and time: they come oldest first, so a start in the middle of
        # a long read goes on there. The numbers begin again when a log is cleared, but the times do not.
        self.seen: dict[str, list] = memory.setdefault("seen", {})
        self.had = {name: tuple(place) for name, place in self.seen.items()}
        self.newest = self.since
        self.handles: list = []
        self.signals: list = []
        self.publishers: dict[str, object] = {}
        self.api = self.kernel = None
        if sys.platform == "win32":
            self._open()

    def _open(self) -> None:
        api, kernel = ctypes.WinDLL("wevtapi", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
        handle, word, text = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p
        kernel.CreateEventW.restype = handle
        kernel.CreateEventW.argtypes = [handle, ctypes.c_int, ctypes.c_int, text]
        kernel.CloseHandle.argtypes = [handle]
        api.EvtSubscribe.restype = api.EvtOpenPublisherMetadata.restype = handle
        api.EvtSubscribe.argtypes = [handle, handle, text, text, handle, handle, handle, word]
        api.EvtNext.argtypes = [handle, word, ctypes.POINTER(handle), word, word, ctypes.POINTER(word)]
        api.EvtRender.argtypes = [handle, handle, word, word, handle, ctypes.POINTER(word), ctypes.POINTER(word)]
        api.EvtOpenPublisherMetadata.argtypes = [handle, text, text, word, word]
        api.EvtFormatMessage.argtypes = [handle, handle, word, word, handle, word, word, handle, ctypes.POINTER(word)]
        api.EvtClose.argtypes = [handle]
        self.api, self.kernel = api, kernel
        names = channels()
        for start in range(0, len(names), AT_ONCE):
            signal = kernel.CreateEventW(None, 1, 1, None)
            found = api.EvtSubscribe(None, signal, None, query(names[start:start + AT_ONCE], self.since, self.full), None, None,
                                     None, SUBSCRIBE_OLDEST | TOLERATE)
            if found:
                self.handles.append(found)
                self.signals.append(signal)
            else:
                kernel.CloseHandle(signal)

    def _xml(self, event) -> str:
        used, count = ctypes.c_uint32(), ctypes.c_uint32()
        self.api.EvtRender(None, event, RENDER_XML, 0, None, ctypes.byref(used), ctypes.byref(count))
        buffer = ctypes.create_unicode_buffer(used.value // 2 + 1)
        return buffer.value if self.api.EvtRender(None, event, RENDER_XML, used.value, buffer, ctypes.byref(used),
                                                  ctypes.byref(count)) else ""

    def _message(self, event, provider: str) -> str:
        if provider not in self.publishers:
            self.publishers[provider] = self.api.EvtOpenPublisherMetadata(None, provider, None, 0, 0)
        publisher = self.publishers[provider]
        if not publisher:
            return ""
        used, size = ctypes.c_uint32(), LONGEST
        buffer = ctypes.create_unicode_buffer(size)
        return buffer.value if self.api.EvtFormatMessage(publisher, event, 0, 0, None, MESSAGE_EVENT, size, buffer,
                                                         ctypes.byref(used)) else ""

    def poll(self, _now: float) -> list[Record]:
        found: list[Record] = []
        whole = True
        for handle in self.handles:
            left = MOST // len(self.handles)
            while left > 0:
                batch, count = (ctypes.c_void_p * BATCH)(), ctypes.c_uint32()
                if not self.api.EvtNext(handle, BATCH, batch, 0, 0, ctypes.byref(count)):
                    break
                left -= count.value
                for event in batch[:count.value]:
                    try:
                        xml = self._xml(event)
                        provider = re.search(r"<Provider Name='([^']*)'", xml)
                        read = parse(xml, self._message(event, provider[1]) if provider else "")
                    finally:
                        self.api.EvtClose(event)
                    if read is not None and self._new(*read):
                        found.append(read[0])
            whole = whole and left > 0
        if whole:                       # else a start in the middle of a long read would miss what is left
            self.memory["events"] = self.newest
        return found

    def _new(self, record: Record, place: tuple[str, int]) -> bool:
        """Whether the recorder does not have it yet: after a start the last ones come again."""
        channel, row = place
        last_row, last_time = self.had.get(channel, (0, 0.0))
        if record.time < self.since or (row <= last_row and record.time <= last_time):
            return False
        self.newest = max(self.newest, record.time)
        self.seen[channel] = [row, record.time]
        return True

    def close(self) -> None:
        for handle in (*self.handles, *(p for p in self.publishers.values() if p)):
            self.api.EvtClose(handle)
        for signal in self.signals:
            self.kernel.CloseHandle(signal)
        self.handles, self.signals, self.publishers = [], [], {}
