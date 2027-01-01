# SPDX-License-Identifier: GPL-3.0-or-later
"""Where Quickfix looks for a tool, as the engine's Find-Tool does: PATH, then anywhere under the tools folder."""

from __future__ import annotations

from quickfix import ROOT, state


def _exe(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"MZ")
    return path


def test_tools_folder_is_the_suites(tmp_path):
    assert state.tools_dir(tmp_path) == tmp_path / "bc250-windows-suite" / "tools"


def test_a_tool_on_path_comes_first(tmp_path):
    on_path = _exe(tmp_path / "bin" / "vkpeak.exe")
    _exe(tmp_path / "tools" / "vkpeak" / "vkpeak.exe")
    assert state.find_tool("vkpeak", tmp_path / "tools", path=str(on_path.parent)).lower() == str(on_path).lower()


def test_a_tool_in_a_subfolder_of_the_tools_folder(tmp_path):
    exe = _exe(tmp_path / "tools" / "vkpeak-20260527-windows" / "vkpeak.exe")
    assert state.find_tool("vkpeak", tmp_path / "tools", path="") == str(exe)
    assert state.find_tool("memtest_vulkan", tmp_path / "tools", path="") == ""


def test_vulkaninfo_is_a_tool_as_the_others(tmp_path, monkeypatch):
    """The GPU driver does not ship it anymore (owner, 01-01-2027): its tools folder is not looked in."""
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "pf"))
    _exe(tmp_path / "pf" / "amdgpu-wddm" / "tools" / "vulkaninfo.exe")
    assert state.find_tool("vulkaninfo", tmp_path / "tools", path="") == ""
    exe = _exe(tmp_path / "tools" / "vulkaninfo" / "vulkaninfo.exe")
    assert state.find_tool("vulkaninfo", tmp_path / "tools", path="") == str(exe)
    assert [group.option for group in state.GROUPS if any(tool.command == "vulkaninfo" for tool in group.tools)] == ["-Vulkaninfo"]


def test_the_script_beside_the_package_and_in_a_given_folder(tmp_path):
    assert state.script() == ROOT / state.SCRIPT
    assert state.script(tmp_path) is None
    (tmp_path / state.SCRIPT).write_text("# x", encoding="utf-8")
    assert state.script(tmp_path) == tmp_path / state.SCRIPT
