# SPDX-License-Identifier: GPL-3.0-or-later
"""create_app(): on Windows an app with .ini settings keeps its settings in an .ini file, never the registry;
open_settings() makes its .ini file."""

from __future__ import annotations

from PyQt6.QtCore import QSettings

from bc250_core import app as app_module
from bc250_core import appinfo
from bc250_core.appinfo import AppInfo


def test_a_bare_qsettings_is_an_ini_file_on_windows(qapp, monkeypatch):
    """Workspace rule 36: on Windows an app with .ini settings keeps a bare QSettings() out of the registry."""
    before = QSettings.defaultFormat()
    try:
        QSettings.setDefaultFormat(QSettings.Format.NativeFormat)
        monkeypatch.setattr(app_module, "WINDOWS", False)
        app_module.create_app(AppInfo(app_id="x-test", name="X", version="0.1.0", settings_org="x-suite",
                                      settings_ini=True))
        assert QSettings.defaultFormat() == QSettings.Format.NativeFormat      # Linux: Qt's default
        monkeypatch.setattr(app_module, "WINDOWS", True)
        app_module.create_app(AppInfo(app_id="x-test", name="X", version="0.1.0", settings_org="x-suite"))
        assert QSettings.defaultFormat() == QSettings.Format.NativeFormat      # no .ini declared: unchanged
        app_module.create_app(AppInfo(app_id="x-test", name="X", version="0.1.0", settings_org="x-suite",
                                      settings_ini=True))
        assert QSettings.defaultFormat() == QSettings.Format.IniFormat
        assert QSettings().format() == QSettings.Format.IniFormat
    finally:
        QSettings.setDefaultFormat(before)
        appinfo.set_current(None)
