# SPDX-License-Identifier: GPL-3.0-or-later
"""One line of a log, whatever it came from: when, how bad, from which source, whose, and the text. A line that says
something went wrong also has a *finding*, a few words for the Findings page."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime

INFO, WARNING, ERROR, CRITICAL = range(4)
LEVELS = ("INFO", "WARNING", "ERROR", "CRITICAL")
# The switches in the settings, in their order, and the word the window shows for each
SOURCES = {"driver": "Driver", "sbl": "sbl", "system": "System", "apps": "Apps", "games": "Games",
           "counters": "Counters", "network": "Network"}
SERVICE = "Logwatch Service"
CUT_OFF = "The recording was cut off"  # its finding after a freeze or a power loss
# What kind of line one of our own apps wrote (owner, 27-12-2026): Logwatch | INFO | Win Loader | ACTION | text
KINDS = ("START", "ACTION", "RESULT", "CHANGE", "END")
LONGEST = 8000                          # characters of one line: a longer one is cut
# A window's title and a message's words can be anything, so no mask knows what is private in them. They stand at the end of
# a line, and go out of it as a whole
TITLE, SAYS, GAVE = " | Title: ", " | It says: ", " | In full: "


@dataclass(frozen=True, slots=True)
class Record:
    time: float                         # seconds since 1970
    level: int
    source: str                         # a key of SOURCES
    name: str                           # the app, the game, the driver or the part of Windows
    text: str
    finding: str = ""

    @property
    def day(self) -> str:
        """The day it belongs to, in the board's own time: its file."""
        return datetime.fromtimestamp(self.time).strftime("%Y-%m-%d")


def without_free_text(text: str) -> str:
    """*text* without the title of a window, the words of a message and a screen's description, which has its serial number."""
    ends = [text.index(mark) for mark in (TITLE, SAYS, GAVE) if mark in text]
    return text[:min(ends)] + " | <left out>" if ends else text


def own(name: str, level: int, text: str, time: float, finding: str = "") -> Record:
    """A line of one of the suite's own apps, with the tags a search finds it by: Logwatch | ERROR | Win Loader | text."""
    return Record(time, level, "apps", name, f"Logwatch | {LEVELS[level]} | {name} | {text}", finding)


def to_json(record: Record) -> str:
    found = {"time": datetime.fromtimestamp(record.time).astimezone().isoformat(timespec="milliseconds"),
             "level": LEVELS[record.level], "source": SOURCES[record.source], "name": record.name,
             "text": record.text[:LONGEST]}
    if record.finding:
        found["finding"] = record.finding
    return json.dumps(found, ensure_ascii=False)


_KEYS = {title: key for key, title in SOURCES.items()}


def from_json(line: str | bytes) -> Record | None:
    """The record of a line in a day's file; None for one a power loss cut off."""
    try:
        found = json.loads(line)
        return Record(datetime.fromisoformat(found["time"]).timestamp(), LEVELS.index(found["level"]),
                      _KEYS[found["source"]], str(found["name"]), str(found["text"]), str(found.get("finding", "")))
    except (ValueError, KeyError, TypeError):
        return None
