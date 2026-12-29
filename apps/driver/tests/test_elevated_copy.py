# SPDX-License-Identifier: GPL-3.0-or-later
"""The copy of the app that Windows starts as administrator, for the driver's logs."""

from __future__ import annotations

import sys

from bc250_core import applog, driver_logs
from gpu_driver import APP_ID
from gpu_driver.__main__ import main


def test_the_elevated_copy_opens_no_window(monkeypatch):
    asked, logs = [], []
    monkeypatch.setattr(applog, "setup", lambda app, private: logs.append((app, private)))
    monkeypatch.setattr(driver_logs, "apply", lambda minutes: asked.append(minutes) or 3)
    monkeypatch.setattr(sys, "argv", ["gpu_driver", "--game-logs", "30"])
    assert main() == 3 and asked == ["30"] and logs == [(APP_ID, True)]
