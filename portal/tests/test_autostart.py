# SPDX-License-Identifier: GPL-3.0-or-later
"""Start at login: the shortcut in the Startup folder and its pill on the Settings page."""

from __future__ import annotations

import sys
from pathlib import Path

from bc250_portal import ROOT, autostart
from bc250_portal import main_window as mw

from test_bigpicture import made, start  # noqa: F401 (the fixture)


def written(link, _target, _arguments="", **_options):
    """Stands in for core's make_shortcut: the file, without PowerShell."""
    link.parent.mkdir(parents=True, exist_ok=True)
    link.write_bytes(b"")


def test_on_and_off(tmp_path):
    assert not autostart.enabled(tmp_path)
    autostart.set_enabled(True, tmp_path, written)
    assert autostart.enabled(tmp_path) and (tmp_path / "BC250 Windows Suite.lnk").is_file()
    autostart.set_enabled(False, tmp_path, written)
    assert not autostart.enabled(tmp_path)
    autostart.set_enabled(False, tmp_path, written)


def test_the_program_it_starts():
    """The installed portal's own program; from a checkout, run.ps1 in a hidden PowerShell window."""
    assert autostart.target(frozen=True) == (Path(sys.executable), "")
    program, arguments = autostart.target(frozen=False)
    assert program.name.lower() == "powershell.exe"
    assert "-WindowStyle Hidden -File" in arguments and arguments.endswith(str(ROOT / "run.ps1"))


def test_windows_writes_the_shortcut(tmp_path):
    if sys.platform != "win32":
        return
    autostart.set_enabled(True, tmp_path)
    assert autostart.enabled(tmp_path) and autostart.shortcut(tmp_path).stat().st_size > 0
    autostart.set_enabled(False, tmp_path)
    assert not autostart.enabled(tmp_path)


def test_the_pill_writes_and_removes_the_shortcut(made, monkeypatch):  # noqa: F811
    real = autostart.set_enabled
    monkeypatch.setattr(autostart, "set_enabled", lambda on: real(on, make_shortcut=written))
    window, _ = made()
    start(window)
    assert not window.login_box.isChecked() and window.login_box.value.text() == "No"
    window.login_box.click()
    assert window.login_box.value.text() == "Yes" and autostart.enabled()
    again, _ = made()
    assert again.login_box.isChecked()                  # read from the Startup folder when the portal opens
    window.login_box.click()
    assert window.login_box.value.text() == "No" and not autostart.enabled()


def test_the_pill_goes_back_when_windows_refuses(made, monkeypatch):  # noqa: F811
    def refused(_on):
        raise RuntimeError("Could not write the shortcut")
    said = []
    monkeypatch.setattr(autostart, "set_enabled", refused)
    monkeypatch.setattr(mw.MessageBox, "warning", lambda *a, **k: said.append(f"{a[1]}\n\n{a[2]}"))
    window, _ = made()
    start(window)
    window.login_box.click()
    assert window.login_box.value.text() == "No" and not window.login_box.isChecked()
    assert "Could not write the shortcut" in said[0]
