# SPDX-License-Identifier: GPL-3.0-or-later
"""The results file of BC-250 CU Unlock on Bazzite: which Compute Units (CUs) this board has on when it is stock, which it
has on after the unlock, and which ones failed the test. No Qt here.

The file is bc250-cu-unlock-results-<board>.json. It counts only for the board that ran the test. The app keeps a copy of
it, the one file it writes, and checks its sha256 at every read."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core.platform import app_data

from . import APP_ID

ROWS, WGPS = ("SE0.SH0", "SE0.SH1", "SE1.SH0", "SE1.SH1"), 5
BAD, RANDOM, GOOD = "bad", "random", "good"
FILTER = "Results of BC-250 CU Unlock (bc250-cu-unlock-results*.json)"
MAX_BYTES = 5_000_000
Masks = tuple[int, ...]                     # a number for each row, with a bit for each WGP that is on


@dataclass(frozen=True)
class Results:
    board: str
    stock: Masks | None = None
    unlocked: Masks | None = None           # the masks that passed their test together
    verdicts: dict[tuple[int, int], tuple[str, int, int]] = field(default_factory=dict)     # with the passed and all tests


def count(masks: Masks) -> int:
    return 2 * sum(mask.bit_count() for mask in masks)


def kept_file() -> Path:
    return app_data(APP_ID) / "results.json"


def _masks(text: str) -> Masks | None:
    if not re.fullmatch(r"0x[01]?[0-9a-fA-F](,0x[01]?[0-9a-fA-F]){3}", text):
        return None
    return tuple(int(part, 16) for part in text.split(","))


def _runs(text: str) -> list[tuple[str, str, bool]]:
    """(what was tested, with which masks, did it pass) of each finished test."""
    lines = [line.split("\t") for line in text.splitlines()]
    return [(line[3], line[4], line[5] == "PASS") for line in lines if len(line) > 5 and line[5] != "ABORTED"]


def load(path: Path) -> Results:
    """ValueError says why the file is not used, OSError that it could not be read."""
    with path.open("rb") as file:
        raw = file.read(MAX_BYTES + 1)
    not_ours = "This is not a results file of BC-250 CU Unlock."
    try:
        body = json.loads(raw) if len(raw) <= MAX_BYTES else None
        board, files, digest = body["board"], body["files"], body["sha256"]
    except (ValueError, TypeError, KeyError, RecursionError):
        raise ValueError(not_ours) from None
    if not (isinstance(board, str) and isinstance(files, dict) and all(isinstance(text, str) for text in files.values())):
        raise ValueError(not_ours)
    plain = json.dumps({"board": board, "files": files}, sort_keys=True, separators=(",", ":"))
    if hashlib.sha256(plain.encode()).hexdigest() != digest:
        raise ValueError("The file is damaged or changed: its checksum is wrong.")
    stock, passed = None, {}
    for what, masks, good in _runs(files.get("bisect-runs.tsv", "")):
        if what == "control":
            stock = stock or _masks(masks)
        elif found := re.fullmatch(r"(SE[01]\.SH[01])\.WGP([0-4])", what):
            passed.setdefault((ROWS.index(found[1]), int(found[2])), []).append(good)
    if not passed:
        raise ValueError("The file has no finished test of a Compute Unit.")
    chosen = re.search(r"^BASE=(\S+)", files.get("umr-config", ""), re.M)
    together = [good for what, masks, good in _runs(files.get("umr-runs.tsv", ""))
                if chosen and what == "control" and masks.lower() == chosen[1].lower()]
    unlocked = _masks(chosen[1]) if together and together[-1] else None
    return Results(board, stock, unlocked, {place: (GOOD if all(runs) else RANDOM if any(runs) else BAD, sum(runs), len(runs))
                                            for place, runs in passed.items()})


def keep(path: Path) -> None:
    """The app's own copy of the file, in place of an older one."""
    target = kept_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    new = target.with_suffix(".new")
    new.write_bytes(path.read_bytes())
    new.replace(target)
