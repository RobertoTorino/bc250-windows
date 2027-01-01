# SPDX-License-Identifier: GPL-3.0-or-later
"""The PyQt6 modules the tools and their tests import later, imported before a widget exists."""

from __future__ import annotations

import importlib

# Python crashed when the garbage collector destroyed a leftover widget inside such an import
# (tools/tests/test_qt_imports.py). QtWebSockets is portal_tour.py's, for the website's picture.
for module in ("QtWebSockets",):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass
