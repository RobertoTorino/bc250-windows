# SPDX-License-Identifier: GPL-3.0-or-later
"""The Help page's paths (owner, 03-11-2026: the privacy rule, the user's folders as %LOCALAPPDATA% and %APPDATA%)."""

from __future__ import annotations

from upscaler.help import help_html


def test_the_help_page_shows_the_users_folders_by_their_names(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    html = help_html(str(tmp_path / "Local" / "payload"), str(tmp_path / "Roaming" / "deployments.json"),
                     str(tmp_path / "Local" / "work"))
    assert "<code>%LOCALAPPDATA%\\payload</code>" in html and "<code>%APPDATA%\\deployments.json</code>" in html
    assert "%LOCALAPPDATA%\\work" in html and str(tmp_path) not in html
