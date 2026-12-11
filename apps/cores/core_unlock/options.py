# SPDX-License-Identifier: GPL-3.0-or-later
"""The window's choices as the test's command line (bisect.py), and their check. No Qt here.

The test takes few settings: the unlock is all-or-nothing, so there is no mask to pick and no choice of items. Only
the load time, the number of rounds, the load tool and Same boot matter."""

from __future__ import annotations

from dataclasses import dataclass

# The test's own defaults (bisect.py: rounds 3, time 600).
DEFAULT_TIME_SECS = 600
DEFAULT_ROUNDS = 3
MIN_TIME_SECS = 60
MIN_ROUNDS = 1
MAX_ROUNDS = 9

# --load values of the test; stress-ng is its default. The choice shows the value itself, so the field stays narrow.
# What each one is, is in LOAD_TIPS, the choice's tooltip.
LOAD_TOOLS = ("stress-ng", "prime95", "both")
DEFAULT_LOAD_TOOL = "stress-ng"
LOAD_TIPS: dict[str, str] = {
    "stress-ng": "stress-ng --verify checks its own results. It is the default.",
    "prime95": "Prime95's torture test is a much heavier AVX/FMA load that checks every result. So it catches silent "
               "miscalculation that stress-ng misses.",
    "both": "stress-ng, then Prime95. An attempt takes twice the load time.",
}


@dataclass
class BisectOptions:
    time_secs: int = DEFAULT_TIME_SECS
    rounds: int = DEFAULT_ROUNDS
    same_boot: bool = False
    load_tool: str = DEFAULT_LOAD_TOOL  # --load

    def validate(self) -> list[str]:
        errors = []
        if self.time_secs < MIN_TIME_SECS:
            errors.append(f"Load time must be at least {MIN_TIME_SECS} seconds.")
        if not MIN_ROUNDS <= self.rounds <= MAX_ROUNDS:
            errors.append(f"Rounds must be between {MIN_ROUNDS} and {MAX_ROUNDS}.")
        if self.load_tool not in LOAD_TOOLS:
            errors.append(f"Load tool must be one of: {', '.join(LOAD_TOOLS)}.")
        return errors

    def to_args(self) -> list[str]:
        args = ["-t", str(self.time_secs), "-r", str(self.rounds)]
        if self.load_tool != DEFAULT_LOAD_TOOL:
            args += ["--load", self.load_tool]
        if self.same_boot:
            args.append("--same-boot")
        return args
