# SPDX-License-Identifier: GPL-3.0-or-later
"""portal_link: the way back to the portal, with a fake portal folder, socket and start (never the real portal)."""

from __future__ import annotations

from bc250_core import instance, portal_link


def installed(tmp_path, monkeypatch, there=True):
    monkeypatch.setattr(portal_link, "app_data", lambda app_id: tmp_path / app_id)
    program = tmp_path / "portal" / "app" / portal_link.PROGRAM
    if there:
        program.parent.mkdir(parents=True)
        program.write_bytes(b"exe")
    return program


def test_the_program_is_the_installed_portals(tmp_path, monkeypatch):
    program = installed(tmp_path, monkeypatch)
    assert portal_link.program() == program
    program.unlink()
    assert portal_link.program() is None


def test_an_open_portal_comes_to_the_front(tmp_path, monkeypatch):
    installed(tmp_path, monkeypatch)
    asked, started, front = [], [], []
    how = portal_link.open(lambda message, name: asked.append((message, name)) or True, started.append,
                           lambda: front.append(True) or True)
    assert how == portal_link.SHOWN and started == [] and front == [True]
    assert asked == [(instance.SHOW, instance.server_name("bc250-windows-suite"))]


def test_a_closed_portal_is_started(tmp_path, monkeypatch):
    program = installed(tmp_path, monkeypatch)
    started = []
    assert portal_link.open(lambda message, name: False, started.append, lambda: True) == portal_link.STARTED
    assert started == [[str(program)]]


def test_without_a_portal_nothing_starts(tmp_path, monkeypatch):
    installed(tmp_path, monkeypatch, there=False)
    started = []
    assert portal_link.open(lambda message, name: False, started.append, lambda: False) == ""
    assert started == []
