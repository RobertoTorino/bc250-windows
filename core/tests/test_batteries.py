# SPDX-License-Identifier: GPL-3.0-or-later
"""The battery levels Windows has of the connected devices, which the portal's header and the full-screen window's
title row show."""

from __future__ import annotations

from bc250_core import batteries

def test_the_query_answers_in_its_form():
    """This machine's devices with a battery, as Windows lists them: a level from 0 to 100 each."""
    for found in batteries.pnp_query():
        assert 0 <= found["percent"] <= 100 and isinstance(found["name"], str)
        assert all(isinstance(name, str) for name in found["categories"])
