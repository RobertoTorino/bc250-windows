# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows' own events (wevtapi), as they come: a subscription to every log an administrator or an operator reads, asked
every few seconds, which costs nothing while there is none. At a start it goes on from the last event the recorder had.

Left out: Security, which is about who signs in, and what PowerShell runs: those are whole scripts, thousands of lines a
day. Of PowerShell only the errors are read."""

from __future__ import annotations

import ctypes
import re
import sys
import time as clock
import xml.etree.ElementTree as ElementTree
from dataclasses import replace
from datetime import UTC, datetime

from . import findings
from .records import CRITICAL, ERROR, INFO, LONGEST, WARNING, Record

LEFT_OUT = re.compile(r"^Security$|PowerShell", re.IGNORECASE)
SHELL, SHELL_ERROR = "Microsoft-Windows-PowerShell/Operational", 4100       # of this one only the errors, never a script
# A script by its path alone. The line of the program that ran it can end in .ps1 too, and has the whole command
_SCRIPT = re.compile(r"= ([A-Za-z]:\\(?:(?!\.exe\b)[^:\r\n])*\.ps1)\s*$", re.MULTILINE | re.IGNORECASE)
_GUID = re.compile(r"<Data Name='Guid'>([^<]*)<")
CLASSIC = ("System", "Application", "Setup")
CHANNELS = r"SOFTWARE\Microsoft\Windows\CurrentVersion\WINEVT\Channels"
AT_ONCE = 200                           # logs in one subscription: Windows takes 256 at most
MOST = 2000                             # events in one look, so the first one does not hold up the other sources
BATCH = 64
LEVELS = {1: CRITICAL, 2: ERROR, 3: WARNING}
SPACE = "{http://schemas.microsoft.com/win/2004/08/events/event}"
SUBSCRIBE_OLDEST, TOLERATE = 2, 0x1000
RENDER_XML, MESSAGE_EVENT = 1, 1
# Off and on: the network and the Bluetooth devices go with it, and that is no fault. The board does not sleep
PAUSES = ("Kernel-Power 109:", "Kernel-General 12:", "Kernel-General 13:")
AROUND = 60                             # s before and after such a pause, and how long a network may be gone before that is told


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
    if number == SHELL_ERROR and channel == SHELL:
        level, message = shell_error(data, level)
    text = " ".join((message or ", ".join(v for v in data.values() if v)).split())
    found = findings.of_event(provider, number, data)
    short = provider.removeprefix("Microsoft-Windows-")
    name = found.name if found else short
    return (Record(time, found.level if found else LEVELS.get(level, INFO), "system", name,
                   f"{short} {number}: {text}"[:LONGEST], found.text if found else ""), (channel, row))


def shell_error(data: dict[str, str], level: int) -> tuple[int, str]:
    """An error of PowerShell: the error itself, and the script it was in. The rest of the event has the whole command, which can
    have a key in it. An error without a second line, its number, is what loading a part of .NET gives, and the script goes on."""
    lines = [line for line in data.get("Payload", "").splitlines() if line.strip()]
    script = _SCRIPT.search(data.get("ContextInfo", ""))
    for place in {0, len(lines) - 1} if lines else ():
        lines[place] = lines[place].partition(" = ")[2] or lines[place]     # without its label, in Windows' language
    return level if len(lines) > 1 else 0, " ".join([*lines, *([f"In {script[1]}"] if script else [])]) or "An error"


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
            if on and kind in (0, 1) and name not in found and (name == SHELL or not LEFT_OUT.search(name)):
                found.append(name)
    return found


def query(names: list[str], since: float, full: bool) -> str:
    """The question for Windows: everything in *names* from *since* on, or without *full* from WARNING up."""
    from xml.sax.saxutils import escape, quoteattr
    moment = datetime.fromtimestamp(since, UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    level = "" if full else " and (Level=1 or Level=2 or Level=3)"

    def what(name: str) -> str:
        only = f" and EventID={SHELL_ERROR}" if name == SHELL else ""
        return escape(f"*[System[TimeCreated[@SystemTime>='{moment}']{level}{only}]]")
    rows = "".join(f"<Select Path={quoteattr(name)}>{what(name)}</Select>" for name in names)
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

    def poll(self, now: float) -> list[Record]:
        found: list[tuple[Record, str]] = []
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
                        network = _GUID.search(xml) if read[0].text.startswith("NetworkProfile ") else None
                        found.append((read[0], network[1] if network else ""))
            whole = whole and left > 0
        if whole:                       # else a start in the middle of a long read would miss what is left
            self.memory["events"] = self.newest
        return self._pauses(found) + (self._networks(now) if whole else [])

    def _pauses(self, found: list[tuple[Record, str]]) -> list[Record]:
        """A Bluetooth device that dropped out because of a shutdown is no finding. *found*: each event, and the number of its
        network. The networks wait for _networks()."""
        made, waiting = [], self.memory.setdefault("networks", [])
        for record, network in found:
            if record.text.startswith(PAUSES):
                self.memory["pause"] = record.time
                waiting.append([record.time, "pause", ""])
            elif record.text.startswith("HidBth 2:") and 0 <= record.time - self.memory.get("pause", 0.0) < AROUND:
                record = replace(record, level=INFO, finding="")
            elif record.text.startswith("NetworkProfile 10001:"):
                waiting.append([record.time, "gone", network])
            elif record.text.startswith("NetworkProfile 10000:"):
                waiting.append([record.time, "back", network])
            made.append(record)
        return made

    def _networks(self, now: float) -> list[Record]:
        """A network that was gone while the board was on: once it is back, or when it stays away. Each log is read by itself,
        so this waits until all are read: else a shutdown can come before what happened hours earlier."""
        made: list[Record] = []
        steps, self.memory["networks"] = sorted(self.memory.get("networks", [])), []
        for time, what, network in [*steps, [now, "", ""]]:
            away = self.memory.get("network away")
            paused = away and self.memory.get("network pause", 0.0) > away["time"] - AROUND
            if away and not away["told"] and not paused and time - away["time"] >= AROUND:
                away["told"] = True
                made.append(Record(away["time"], WARNING, "system", findings.NETWORK,
                                   f"The network was gone for more than {AROUND} seconds.", "The network was gone"))
            if what == "pause":
                self.memory["network pause"] = time
            elif what == "gone":
                self.memory["network away"] = {"time": time, "network": network, "told": False}
            elif what == "back" and away and away["network"] == network:
                # While Windows still looks at a network, that has a number of its own
                del self.memory["network away"]
                if away["told"] or not paused:
                    text = f"The network is back after {max(1, round(time - away['time']))} seconds."
                    made.append(Record(time, INFO, "system", findings.NETWORK, text) if away["told"] else
                                Record(time, WARNING, "system", findings.NETWORK, text, "The network was gone"))
        return made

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
