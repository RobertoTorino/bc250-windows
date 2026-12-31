# SPDX-License-Identifier: GPL-3.0-or-later
"""The active power plan, read from Windows itself and not from powercfg's words."""

from __future__ import annotations

import sys

import pytest

from bc250_core import powerplan


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' power plans")
def test_the_real_plan_is_read():
    assert 0 < powerplan.plugged_in(powerplan.PROCESSOR, powerplan.HIGHEST_STATE) <= 100
    assert powerplan.plugged_in(powerplan.PROCESSOR, "00000000-0000-0000-0000-000000000001") is None


def test_off_windows_there_is_none(monkeypatch):
    monkeypatch.setattr(powerplan.sys, "platform", "linux")
    assert powerplan.plugged_in(powerplan.PROCESSOR, powerplan.HIGHEST_STATE) is None
