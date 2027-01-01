# SPDX-License-Identifier: GPL-3.0-or-later
"""A development app's shortcut on the Desktop, as its own install.ps1 makes it: the name, what it starts and the
icon."""

from __future__ import annotations

import re
import struct

from nexus_dashboard import CHECKOUT, checkout, shortcuts


def _app(key: str) -> checkout.DevApp:
    return next(app for app in checkout.dev_apps(CHECKOUT) if app.key == key)


def test_the_shortcut_starts_the_app_in_the_checkout_without_a_terminal(tmp_path):
    made = []
    app = _app("sounds")
    found = shortcuts.add(tmp_path / "Desktop", app, CHECKOUT, lambda *a, **k: made.append((a, k)), home=tmp_path / "data")
    (link, target, arguments), options = made[0]
    assert found == link == tmp_path / "Desktop" / "Nexus Sound Lab.lnk"
    assert target == CHECKOUT / ".venv-windows" / "Scripts" / "pythonw.exe"
    assert arguments == f'"{CHECKOUT / "tools" / "start.pyw"}" "{app.folder}"'
    assert options["workdir"] == app.folder and options["icon"] == tmp_path / "data" / "nexus-sound-lab.ico"
    assert (CHECKOUT / "tools" / "start.pyw").is_file()


def test_it_is_the_shortcut_of_the_apps_own_installer():
    """install.ps1 writes the same name, program, arguments and icon, so its --uninstall removes this one too."""
    for app in checkout.dev_apps(CHECKOUT):
        script = (app.folder / "install.ps1").read_text(encoding="utf-8")
        assert f"$AppName = '{app.name}'" in script and f"$AppId = '{app.app_id}'" in script, app.key
        assert '$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"' in script, app.key
        assert "$shortcut.TargetPath = Join-Path $Repo '.venv-windows\\Scripts\\pythonw.exe'" in script, app.key
        assert "$shortcut.Arguments = \"`\"$(Join-Path $Repo 'tools\\start.pyw')`\" `\"$App`\"" in script, app.key
        assert re.search(r'\$Icon = Join-Path \$DataDir "\$AppId\.ico"', script), app.key


def test_the_icon_is_the_apps_picture_and_is_written_once(tmp_path):
    app = _app("nrt")
    picture = sorted((app.folder / "images").glob("*-128.png"))[0].read_bytes()
    found = shortcuts.icon(app, tmp_path)
    data = found.read_bytes()
    assert found == tmp_path / f"{app.app_id}.ico"
    assert struct.unpack("<HHH", data[:6]) == (0, 1, 1) and data[6:8] == bytes([128, 128])
    assert struct.unpack("<II", data[14:22]) == (len(picture), 22) and data[22:] == picture
    found.write_bytes(b"the installer's own")
    assert shortcuts.icon(app, tmp_path).read_bytes() == b"the installer's own"


def test_the_desktop_is_a_folder_of_the_user():
    assert shortcuts.desktop_dir().name
