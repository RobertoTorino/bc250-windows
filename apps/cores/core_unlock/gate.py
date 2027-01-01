# SPDX-License-Identifier: GPL-3.0-or-later
"""Decides whether the test's own recorded results accept the unlock for Install.

Nothing here runs the test or touches the board. It only reads the files the test keeps in its folder. The verdict
follows the test's own summary. The unlock is accepted only when those files prove:

  - the run reached the bisect phase (the unlock was turned on and the new cores came up)
  - no attempt is still marked as in progress (pending = an interrupted run)
  - the control (the 6 stock cores, before the unlock) never failed
  - post-control, every new core alone and the combined item each have a result for every round, and every one of
    those results is PASS (no hardware error event, verify failure, crash, ...)

The unlock turns on all cores or none, so a single failed item rejects it as a whole. Fewer control rounds than the
rounds now, or attempts that ran a shorter load than the time now, are notes but don't block. The test's own verdict
treats them the same way."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from bc250_core.platform import private

from . import progress

PASS = "PASS"
ABORTED = "ABORTED"


@dataclass
class Attempt:
    round: int
    item: str
    outcome: str
    load: str  # seconds as text, "" when the file has none


@dataclass
class GateResult:
    accepted: bool
    # Lines for people: why it was rejected, or what passed (plus notes).
    reasons: list[str] = field(default_factory=list)
    base_cores: list[int] = field(default_factory=list)
    new_cores: list[int] = field(default_factory=list)
    # Per new core: "good", "bad" (failed every try), "random", or "none" (not tested yet).
    core_verdicts: dict[int, str] = field(default_factory=dict)


def read_runs(path: Path) -> list[Attempt]:
    attempts: list[Attempt] = []
    if not path.is_file():
        return attempts
    for line in path.read_text(errors="replace").splitlines():
        cols = line.split("\t")
        if len(cols) < 6:
            continue
        try:
            rnd = int(cols[2])
        except ValueError:
            continue
        load = cols[11] if len(cols) > 11 and cols[11].isdigit() else ""
        attempts.append(Attempt(rnd, cols[3], cols[5], load))
    return attempts


def verdict(outcomes: list[str]) -> str:
    """The same classification as the test's verdict."""
    if not outcomes:
        return "none"
    fails = sum(o != PASS for o in outcomes)
    if fails == 0:
        return "good"
    return "bad" if fails == len(outcomes) else "random"


def check(state_dir: Path | None = None) -> GateResult:
    state_dir = state_dir or progress.state_dir()
    config, runs, pending = state_dir / "config", state_dir / "runs.tsv", state_dir / "pending"
    if not config.is_file():
        return GateResult(False, reasons=[f"No test results found in {private(state_dir)}. Run the test first."])

    cfg = progress.read_config(config)
    base, new = progress.ids(cfg.get("BASE_CORES", "")), progress.ids(cfg.get("NEW_CORES", ""))
    result = GateResult(False, base_cores=base, new_cores=new)
    attempts = [a for a in read_runs(runs) if a.outcome != ABORTED]

    def outcomes(item: str) -> list[str]:
        return [a.outcome for a in attempts if a.item == item]

    result.core_verdicts = {c: verdict(outcomes(f"core{c}")) for c in new}

    phase = cfg.get("PHASE", "control")
    if phase != "bisect" or not new:
        result.reasons = [
            f"The test of the new cores hasn't started yet. Its phase is {phase}. First the control runs on the "
            "stock cores. Then you turn on the core unlock. Only after that does the test run on the new cores."]
        return result

    if pending.is_file() and pending.stat().st_size:
        result.reasons = ["An attempt is still marked as in progress. Restart and let that run finish. Until then the "
                          "results don't accept the core unlock."]
        return result

    try:
        rounds = int(cfg.get("ROUNDS", "0") or 0)
    except ValueError:
        rounds = 0
    if rounds < 1:
        result.reasons = ["No valid round count recorded in the test's config."]
        return result

    control = outcomes("control")
    if any(o != PASS for o in control):
        result.reasons = [
            "The control failed. It runs on the 6 stock cores, before the core unlock. The board, power, heat or the "
            "load tool is at fault, so the results say nothing about the new cores. Fix that first."]
        return result
    if not control:
        result.reasons = ["The results have no control result."]
        return result

    items = ["post-control", *(f"core{c}" for c in new)]
    if len(new) > 1:
        items.append("combined")

    failed = {it: outcomes(it) for it in items if any(o != PASS for o in outcomes(it))}
    if "post-control" in failed:
        result.reasons = [
            "POST-CONTROL failed. A stock core fails after the core unlock. It destabilizes the whole chip on this "
            "board. Turn the board fully off to revert, and don't keep it."]
        return result
    if failed:
        lines = [f"{it}: {' '.join(o)} ({verdict(o).upper()})" for it, o in failed.items()]
        result.reasons = [
            "Not every new-core item passed. The core unlock can only turn on ALL cores. So with one failing item, "
            "don't keep it. Turn the board fully off to revert.", *lines]
        if any(verdict(o) == "random" for o in failed.values()):
            result.reasons.append("Random failures point to power or heat rather than bad silicon. Improve cooling and "
                                  "retest from the start.")
        return result

    missing = [f"{it} round {r}" for r in range(1, rounds + 1) for it in items
               if not any(a.item == it and a.round == r for a in attempts)]
    if missing:
        result.reasons = [
            f"The test of the new cores isn't finished. {len(missing)} of {rounds * len(items)} attempt(s) are still "
            f"to do, starting with {missing[0]}. Go on in the window."]
        return result

    tested = ["Control", "post-control", *(f"core{c}" for c in new)]
    if len(new) > 1:
        tested.append("combined")
    result.accepted = True
    result.reasons = [f"{', '.join(tested[:-1])} and {tested[-1]} passed every one of {rounds} round(s). "
                      "The 8-core unlock looks safe on this board."]

    notes = []
    if len(control) < rounds:
        notes.append(f"The control ran {len(control)} round(s), fewer than the {rounds} of the other items. You "
                     "raised the rounds after it finished.")
    time = cfg.get("TIME", "")
    shorter = sorted({it for it in ["control", *items] for a in attempts
                      if a.item == it and a.load and a.load != time})
    if shorter:
        notes.append(f"Some attempts ran a different load than the current {time}s ({', '.join(shorter)}). "
                     "The settings changed during the run.")
    result.reasons += [f"Note: {n}" for n in notes]
    return result
