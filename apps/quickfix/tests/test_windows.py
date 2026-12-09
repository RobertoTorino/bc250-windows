# SPDX-License-Identifier: GPL-3.0-or-later
"""Quickfix's window: a mark for each tool the tests find, a group's pill runs install-tools.ps1 with its option, a
complete group cannot be installed again, and the Vulkan SDK's pill opens LunarG's page."""

from __future__ import annotations

from quickfix import state
from quickfix.windows import ToolsWindow


def _window(tmp_path, launched, opened=None):
    script = tmp_path / state.SCRIPT
    script.write_text("# x", encoding="utf-8")
    return ToolsWindow(launch=launched.append, script=script, folder=tmp_path / "tools",
                       opener=(opened.append if opened is not None else lambda url: True))


def test_nothing_found_and_every_group_installs(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "pf"))
    launched: list[str] = []
    window = _window(tmp_path, launched)
    assert window.found_box.value.text() == "0/6"
    assert all(b.isEnabled() and b.caption.text() == "Install" for b in window.buttons.values())
    window.buttons["-Bins"].click()
    window.all_button.click()
    assert launched == [f"& '{tmp_path / state.SCRIPT}' -Bins", f"& '{tmp_path / state.SCRIPT}' -All"]
    window.close()


def test_a_complete_group_is_installed(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "pf"))
    for name in ("memtest_vulkan", "vkpeak", "PresentMon"):
        exe = tmp_path / "tools" / name / f"{name}.exe"
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"MZ")
    launched: list[str] = []
    window = _window(tmp_path, launched)
    assert window.found_box.value.text() == "3/6"
    assert not window.buttons["-Bins"].isEnabled() and window.buttons["-Bins"].caption.text() == "Installed"
    assert window.buttons["-SpeedTest"].isEnabled() and window.all_button.isEnabled()
    window.close()


def test_the_vulkan_sdk_opens_its_page(qapp, tmp_path):
    opened: list[str] = []
    window = _window(tmp_path, [], opened)
    window.sdk_button.click()
    assert opened == [state.VULKAN_SDK_URL]
    window.close()
