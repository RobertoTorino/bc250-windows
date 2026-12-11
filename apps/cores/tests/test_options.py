# SPDX-License-Identifier: GPL-3.0-or-later
"""The window's Advanced choices as the test's command line."""

from __future__ import annotations

import pytest

from core_unlock import bisect
from core_unlock.options import LOAD_TOOLS, BisectOptions


def test_defaults_are_the_tests_own():
    assert BisectOptions().to_args() == ["-t", "600", "-r", "3"]
    assert BisectOptions().validate() == []
    run = bisect.parse([])
    assert (run.time_secs, run.rounds, run.load_tool) == (600, 3, "stress-ng")


def test_every_switch_reaches_the_command_line():
    opts = BisectOptions(time_secs=900, rounds=5, same_boot=True, load_tool="both")
    assert opts.to_args() == ["-t", "900", "-r", "5", "--load", "both", "--same-boot"]
    run = bisect.parse(opts.to_args())
    assert (run.opt_time, run.opt_rounds, run.opt_load, run.same_boot) == ("900", "5", "both", True)


@pytest.mark.parametrize(("opts", "message"), [
    (BisectOptions(time_secs=30), "at least 60 seconds"),
    (BisectOptions(rounds=0), "between 1 and 9"),
    (BisectOptions(rounds=10), "between 1 and 9"),
    (BisectOptions(load_tool="y-cruncher"), "Load tool must be one of"),
])
def test_validation(opts, message):
    assert any(message in error for error in opts.validate())


def test_load_tools_are_the_tests():
    assert LOAD_TOOLS == bisect.LOAD_TOOLS == ("stress-ng", "prime95", "both")
