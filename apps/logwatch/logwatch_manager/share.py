# SPDX-License-Identifier: GPL-3.0-or-later
"""The zip for sharing: the lines of a period as plain text and as JSON, the findings and the counters. Everything in it is
masked first (core's sharing.py): the user's and the PC's name, accounts, e-mail and network addresses, serial numbers and
the user's folder. What the machine is, such as its driver and its BIOS version, stays."""

from __future__ import annotations

import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

from bc250_core import sharing

from . import store
from .records import LEVELS, Record, from_json


def plain(record: Record) -> str:
    when = datetime.fromtimestamp(record.time).strftime("%d-%m-%Y %H:%M:%S")
    return f"{when} {LEVELS[record.level]} [{record.name}] {record.text}"


def make(folder: Path, target: Path, since: float, until: float = 0.0) -> Counter:
    """The zip *target* with the days from *since* to *until* (0: now). Gives how much of each kind was masked."""
    first = datetime.fromtimestamp(since).strftime("%Y-%m-%d") if since else ""
    last = datetime.fromtimestamp(until).strftime("%Y-%m-%d") if until else "9"
    chosen = [day for day in reversed(store.days(folder)) if first <= day <= last]
    new = target.with_name(target.name + ".new")
    with tempfile.TemporaryDirectory(prefix="logwatch-") as room:
        files, found = [Path(room, "findings.txt")], [r for r in store.findings(folder) if first <= r.day <= last]
        files[0].write_text("".join(f"{plain(r).split(' [')[0]} [{r.name}] {r.finding}\n" for r in found), encoding="utf-8")
        for day in chosen:
            text = Path(room, f"{day}.txt")
            with (folder / (day + store.TEXT)).open("rb") as source, text.open("w", encoding="utf-8", newline="\n") as out:
                out.writelines(plain(record) + "\n" for line in source if (record := from_json(line)))
            files += [text, folder / (day + store.TEXT)]
            if (folder / (day + store.COUNTERS)).is_file():
                files.append(folder / (day + store.COUNTERS))
        try:
            count = sharing.pack(files, new, sharing.names())
            new.replace(target)
        finally:
            new.unlink(missing_ok=True)
    return count
