# SPDX-License-Identifier: AGPL-3.0-or-later
"""Steam's Guide Button Focus Steam from the app (steam_settings.py), on Steam folders made in a temp folder: reading
and writing localconfig.vdf, and the change with Steam running (closed, changed, started again) or not."""

from __future__ import annotations

from pathlib import Path

import pytest

from bc250_core import steam as core_steam

from consoles_link import jobs, steam_settings
from consoles_link.steam_settings import KEY, SteamError

CONFIG = '''"UserLocalConfigStore"
{
\t"apps"
\t{
\t\t"851670"
\t\t{
\t\t\t"OverlayAppEnable"\t\t"0"
\t\t}
\t}
%s}
'''


def _steam(tmp_path: Path, *values: str | None) -> Path:
    """A Steam folder with one user per value: the key's value, or None for a user without it."""
    steam = tmp_path / "Steam"
    for n, value in enumerate(values):
        config = steam / "userdata" / str(1000 + n) / "config" / "localconfig.vdf"
        config.parent.mkdir(parents=True)
        config.write_bytes((CONFIG % (f'\t"{KEY}"\t\t"{value}"\n' if value is not None else "")).encode())
    return steam


def test_find_steam(tmp_path):
    assert steam_settings.find_steam(tmp_path / "Steam") is None      # no users: Steam was never used here
    steam = _steam(tmp_path, "1")
    assert steam_settings.find_steam(steam) == steam.resolve()


@pytest.mark.parametrize("values, on", [(("0",), False), (("1",), True), ((None,), True), (("0", "1"), True),
                                        (("0", "0"), False), ((), None)])
def test_read(tmp_path, values, on):
    steam = _steam(tmp_path, *values)
    assert steam_settings.guide_focus(steam_settings.user_configs(steam)) is on


def test_write_keeps_the_rest_of_the_file(tmp_path):
    steam = _steam(tmp_path, "1", None)
    first, second = steam_settings.user_configs(steam)
    steam_settings.write_guide_focus(first, False)
    steam_settings.write_guide_focus(second, False)                 # missing: added at the end of the top block
    # Byte for byte: Steam writes LF on Windows too (the owner's PC, 08-12-2026), and gets them back.
    assert first.read_bytes() == (CONFIG % f'\t"{KEY}"\t\t"0"\n').encode()
    assert second.read_bytes() == (CONFIG % f'\t"{KEY}"\t\t"0"\n').encode()
    assert not list(first.parent.glob("*.bc250-tmp"))
    windows = first.parent / "crlf.vdf"                       # a file with Windows' line ends keeps them too
    windows.write_bytes((CONFIG % f'\t"{KEY}"\t\t"1"\n').replace("\n", "\r\n").encode())
    steam_settings.write_guide_focus(windows, False)
    assert windows.read_bytes() == (CONFIG % f'\t"{KEY}"\t\t"0"\n').replace("\n", "\r\n").encode()
    assert steam_settings.guide_focus([windows]) is False
    steam_settings.write_guide_focus(first, True)
    assert steam_settings.guide_focus([first]) is True
    broken = first.parent / "broken.vdf"
    broken.write_text("nothing")
    with pytest.raises(SteamError):
        steam_settings.write_guide_focus(broken, True)


def test_change_while_steam_runs(tmp_path):
    steam = _steam(tmp_path, "1")
    commands, state = [], {"running": True, "polls": 0}

    def run(command):
        commands.append(command)
        if command[-1] == "-shutdown":
            state["closing"] = True

    def running():
        if state.get("closing"):
            state["polls"] += 1
            if state["polls"] > 2:                              # closes after a moment
                state["running"] = False
        return state["running"]
    assert steam_settings.set_guide_focus(False, steam, run, running, sleep=lambda s: None) is True
    assert commands == [core_steam.shutdown_command(), core_steam.start_command()]
    assert commands[0][-1] == "-shutdown" and "-silent" not in commands[1]
    assert steam_settings.guide_focus(steam_settings.user_configs(steam)) is False


def test_steam_that_does_not_close_changes_nothing(tmp_path):
    steam = _steam(tmp_path, "1")
    commands = []
    with pytest.raises(SteamError, match="did not close"):
        steam_settings.set_guide_focus(False, steam, commands.append, lambda: True, timeout=1.0, sleep=lambda s: None)
    assert commands == [core_steam.shutdown_command()]              # not started again: it never closed
    assert steam_settings.guide_focus(steam_settings.user_configs(steam)) is True


def test_change_without_steam_running(tmp_path):
    steam = _steam(tmp_path, "0")
    commands = []
    assert steam_settings.set_guide_focus(True, steam, commands.append, lambda: False) is False
    assert commands == [] and steam_settings.guide_focus(steam_settings.user_configs(steam)) is True


def test_job_says_what_happened(tmp_path):
    steam = _steam(tmp_path, "1")
    done = jobs.steam_guide_focus(False, steam, run=lambda c: None, running=lambda: False)
    assert done.ok and done.message == "Steam no longer comes to the front on the PS button." and done.value is False
    failed = jobs.steam_guide_focus(False, tmp_path / "nowhere")
    assert not failed.ok and "Steam has no users" in failed.message
