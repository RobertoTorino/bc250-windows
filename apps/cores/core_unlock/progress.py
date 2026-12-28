# SPDX-License-Identifier: GPL-3.0-or-later
"""Where a core test stands, read from what the test (bisect.py) keeps in its folder: the phase, the plan, the verdict
of every item and the next attempt. The rules are the test's own (build_plan, the verdict in summary, next_attempt).
No Qt here, and nothing is written but the window's own file, tools-wizard.

The phases of the test: "control" runs on the 6 stock cores. When every control round passed, the window turns on the
unlock: the switch cores.on, which bc250acpi.efi reads at the next start. The phase is then "unlock-pending". The
first run after that restart finds the new cores, and the phase is "bisect": post-control (a stock core after the
unlock), each new core alone and both together (combined)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core import applog
from bc250_core.platform import app_data

from . import APP_ID, cpu

FAIL_RE = re.compile(r"^(CRASH-LOAD|WHEA|VERIFY-FAIL|LOAD-FAIL|OFFLINE|PRIME95-FAIL)$")
CORES = range(cpu.CORE_COUNT)               # the chip's 8 physical cores, 2 threads each


def state_dir() -> Path:
    """%LOCALAPPDATA%\\bc250-windows-suite\\win-core-unlock\\test"""
    return app_data(APP_ID) / "test"


def boot_id() -> str:
    return cpu.boot_id()


def ids(text: str) -> list[int]:
    return [int(t) for t in text.split() if t.isdigit()]


@dataclass
class Attempt:
    round: int
    item: str
    outcome: str
    note: str = ""


def read_runs(path: Path) -> list[Attempt]:
    attempts = []
    try:
        text = path.read_text(errors="replace")
    except OSError as error:
        applog.unreadable(path, error)
        return attempts
    for line in text.splitlines():
        cols = line.split("\t")
        if len(cols) < 6:
            continue
        try:
            rnd = int(cols[2])
        except ValueError:
            continue
        attempts.append(Attempt(rnd, cols[3], cols[5], cols[10] if len(cols) > 10 else ""))
    return attempts


def read_config(path: Path) -> dict[str, str]:
    cfg: dict[str, str] = {}
    try:
        for line in path.read_text(errors="replace").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                cfg.setdefault(key, value)          # the first one counts
    except OSError as error:
        applog.unreadable(path, error)
    return cfg


def verdict(attempts: list[Attempt], item: str) -> str:
    """none, good, bad or random: aborted attempts don't count."""
    outs = [a.outcome for a in attempts if a.item == item and a.outcome != "ABORTED"]
    if not outs:
        return "none"
    fails = sum(1 for o in outs if FAIL_RE.match(o))
    if fails == 0:
        return "good"
    return "bad" if fails == len(outs) else "random"


def attempt_done(attempts: list[Attempt], rnd: int, item: str) -> bool:
    return any(a.round == rnd and a.item == item and a.outcome != "ABORTED" for a in attempts)


@dataclass
class Progress:
    started: bool = False
    phase: str = "control"
    base_cores: list[int] = field(default_factory=list)
    new_cores: list[int] = field(default_factory=list)
    rounds: int = 3
    time_secs: int = 600
    load_tool: str = "stress-ng"
    attempts: list[Attempt] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)   # round item start threads secs tool time of an unfinished one
    last_boot: str = ""
    base_threads: int = 0                    # the threads online when the unlock was turned on

    @property
    def items(self) -> list[str]:
        """The items of the phase, as build_plan."""
        if self.phase != "bisect":
            return ["control"]
        items = ["post-control", *(f"core{c}" for c in self.new_cores)]
        if len(self.new_cores) > 1:
            items.append("combined")
        return items

    def total(self, only: str = "") -> int:
        return self.rounds * sum(1 for it in self.items if not only or it == only)

    def done(self, only: str = "") -> int:
        return sum(1 for r in range(1, self.rounds + 1) for it in self.items
                   if (not only or it == only) and attempt_done(self.attempts, r, it))

    def next_attempt(self, only: str = "") -> tuple[int, str] | None:
        for r in range(1, self.rounds + 1):
            for it in self.items:
                if (not only or it == only) and not attempt_done(self.attempts, r, it):
                    return r, it
        return None

    def verdict(self, item: str) -> str:
        return verdict(self.attempts, item)

    def rounds_state(self, item: str) -> str:
        """none, running (rounds left, none failed), passed or failed, for control and post-control."""
        v = self.verdict(item)
        if v in ("bad", "random"):
            return "failed"
        if item == "control":
            if self.phase != "control":
                return "passed"                     # the test moves on only after every round passed
            left = self.next_attempt("control") is not None
        else:
            if self.phase != "bisect":
                return "none"
            left = self.next_attempt(item) is not None
        if left:
            return "none" if v == "none" else "running"
        return "passed"

    @property
    def control(self) -> str:
        return self.rounds_state("control") if self.started else "none"

    @property
    def post_control(self) -> str:
        return self.rounds_state("post-control") if self.started else "none"

    @property
    def crashed(self) -> bool:
        """An attempt of an earlier start did not finish: the test asks what happened."""
        return len(self.pending) >= 3 and self.pending[2] != boot_id()

    @property
    def this_boot_used(self) -> bool:
        """An attempt ran in this start already, so the next one needs a warm restart first."""
        return self.last_boot == boot_id()

    def bad(self) -> list[str]:
        return [it for it in self.items if it != "post-control" and self.verdict(it) == "bad"]

    def random(self) -> list[str]:
        return [it for it in self.items if it != "post-control" and self.verdict(it) == "random"]

    @property
    def finished(self) -> bool:
        return self.started and self.phase == "bisect" and self.next_attempt() is None

    @property
    def healthy(self) -> bool:
        """Every item passed every round: the test's "The unlock looks safe on this board"."""
        return (self.finished and self.control == "passed"
                and all(self.verdict(it) == "good" for it in self.items))


def load(folder: Path | None = None) -> Progress:
    folder = folder or state_dir()
    cfg = read_config(folder / "config")

    def number(key: str, default: int) -> int:
        try:
            return int(cfg.get(key, "") or default)
        except ValueError:
            return default
    pending: list[str] = []
    try:
        pending = (folder / "pending").read_text().split()
    except OSError:
        pass
    try:
        last_boot = (folder / "lastboot").read_text().strip()
    except OSError:
        last_boot = ""
    return Progress(bool(cfg), cfg.get("PHASE") or "control", ids(cfg.get("BASE_CORES", "")),
                    ids(cfg.get("NEW_CORES", "")), number("ROUNDS", 3), number("TIME", 600),
                    cfg.get("LOAD_TOOL") or "stress-ng", read_runs(folder / "runs.tsv"), pending, last_boot,
                    number("BASE_THREADS", 0))


# ------------------------------------------------------------------------------------------- the cores online now

def online_cores(read=cpu.thread_cores) -> list[int]:
    """The physical cores Windows runs, sorted and once each."""
    return cpu.online_core_ids(read())


# ------------------------------------------------------------------------------------------------ the window's own
# tools-wizard: key=value lines. phase: "stock" when you chose to stay at 6 cores. warnings: the warnings you accepted
# for this test, so they are asked once. switch: on or off, what the window last did to cores.on or read of it.
# installed: 1 while Install keeps cores.on for good. unlock_boot, install_boot: the start an action ran in.

def wizard_file(folder: Path | None = None) -> Path:
    return (folder or state_dir()) / "tools-wizard"


def read_wizard(folder: Path | None = None) -> dict[str, str]:
    return read_config(wizard_file(folder))


def write_wizard(values: dict[str, str], folder: Path | None = None) -> None:
    path = wizard_file(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = read_wizard(folder)
    data.update(values)
    path.write_text("".join(f"{k}={v}\n" for k, v in data.items() if v != ""))


def forget(folder: Path | None = None) -> None:
    """Start over: the window's own file goes with the test's --reset, except what it knows of the switch."""
    kept = {k: v for k, v in read_wizard(folder).items() if k in ("switch", "installed")}
    wizard_file(folder).unlink(missing_ok=True)
    if kept:
        write_wizard(kept, folder)


# --------------------------------------------------------------------------------------------- the start unlock

def unlock_installed(folder: Path | None = None) -> bool:
    """Whether Install keeps cores.on for good: bc250acpi.efi then turns all 8 cores on at every start."""
    wizard = read_wizard(folder)
    return wizard.get("installed") == "1" and wizard.get("switch") == "on"
