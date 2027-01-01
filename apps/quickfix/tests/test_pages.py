# SPDX-License-Identifier: GPL-3.0-or-later
"""The pages Tools, Rescue and VC: a box for each tool, a group's button runs install-tools.ps1 with its option, a complete
group cannot be installed again, the Vulkan SDK's button opens LunarG's page, and Rescue turns on and off."""

from __future__ import annotations

from quickfix import state
from quickfix.pages import RescuePage, ToolsPage, VirtualControllerPage


def _page(tmp_path, launched, opened=None):
    script = tmp_path / state.SCRIPT
    script.write_text("# x", encoding="utf-8")
    page = ToolsPage(launch=launched.append, script=script, folder=tmp_path / "tools",
                     opener=(opened.append if opened is not None else lambda url: True))
    page.refresh()
    return page


def _found(page):
    return [name for name, box in page.boxes.items() if box.value == "Installed"]


def test_nothing_found_and_every_group_installs(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "pf"))
    launched: list[str] = []
    page = _page(tmp_path, launched)
    assert len(page.boxes) == 8 and _found(page) == []
    assert all(button.isEnabled() and button.text() == "Install" for button in page.buttons.values())
    page.buttons["-Bins"].click()
    page.all_button.click()
    assert launched == [f"& '{tmp_path / state.SCRIPT}' -Bins", f"& '{tmp_path / state.SCRIPT}' -All"]


def test_a_complete_group_is_installed(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "pf"))
    names = ["memtest_vulkan", "vkpeak", "PresentMon"]
    for name in names:
        exe = tmp_path / "tools" / name / f"{name}.exe"
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"MZ")
    page = _page(tmp_path, [])
    assert _found(page) == names
    assert not page.buttons["-Bins"].isEnabled() and page.buttons["-Bins"].text() == "Installed"
    assert page.buttons["-SpeedTest"].isEnabled() and page.all_button.isEnabled()


def test_without_the_script_nothing_installs(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(state, "script", lambda: None)
    page = ToolsPage(folder=tmp_path)
    page.refresh()
    assert not page.all_button.isEnabled() and not any(button.isEnabled() for button in page.buttons.values())
    assert state.SCRIPT in page.hint


def test_a_terminal_that_does_not_open_is_said(qapp, tmp_path):
    def refused(_command):
        raise RuntimeError("No terminal")
    page, said = _page(tmp_path, []), []
    page.launch, page.say = refused, lambda text, _level: said.append(text)
    page.install("-All")
    assert said == ["No terminal"]


def test_the_vulkan_sdk_opens_its_page(qapp, tmp_path):
    opened: list[str] = []
    _page(tmp_path, [], opened).sdk_button.click()
    assert opened == [state.VULKAN_SDK_URL]


def test_rescue_turns_on_and_off(qapp):
    now = {"armed": False, "runs": False}

    def turn(on):
        def change():
            now["armed"] = now["runs"] = on
            return True
        return change
    pads: list[object] = []
    page = RescuePage(turn(True), turn(False), lambda: now["runs"], lambda: now["armed"], lambda: pads,
                      lambda: "")
    page.refresh()
    assert [page.boxes[name].value for name in page.BOXES] == ["None", "Off", "0"]
    assert page.on_button.isEnabled() and not page.off_button.isEnabled()
    assert page.on_button.colored and page.off_button.colored
    page.on_button.click()
    assert page.boxes["Controller service"].value == "Runs" and "Connect" in page.hint
    assert not page.on_button.isEnabled() and page.off_button.isEnabled()
    pads.append("edge")
    now["runs"] = False
    page.refresh()
    assert page.boxes["Controller service"].value == "Stopped" and "Hold PS and Create" in page.hint
    assert page.on_button.isEnabled() and page.off_button.isEnabled()
    page.off_button.click()
    assert page.boxes["Controller service"].value == "Off"


def test_rescue_says_when_it_did_not_start(qapp):
    said: list[str] = []

    def refused():
        raise RuntimeError("Could not write the shortcut")
    page = RescuePage(lambda: False, refused, lambda: False, lambda: True, list, lambda: "")
    page.say = lambda text, _level: said.append(text)
    page.refresh()
    page.on_button.click()
    page.off_button.click()
    assert said == ["The controller service did not start.", "Could not write the shortcut"]


def test_a_shortcut_that_does_not_start_rescue_is_said_and_turn_on_repairs_it(qapp):
    trouble = ["Rescue's shortcut cannot start, because its Python is gone. Turn on writes it again."]
    page = RescuePage(lambda: not trouble.clear(), lambda: True, lambda: True, lambda: True, lambda: ["edge"],
                      lambda: trouble[0] if trouble else "")
    page.refresh()
    assert page.hint == trouble[0] and page.on_button.isEnabled()
    page.on_button.click()
    assert "Hold PS and Create" in page.hint and not page.on_button.isEnabled()


def test_the_virtual_controller_needs_its_driver_then_turns_on_and_off(qapp, tmp_path):
    now = {"bus": "", "on": False, "runs": False}
    launched: list[str] = []
    pads: list[object] = ["edge"]

    def turn(on):
        def change():
            now["on"], now["runs"] = on, True
            return ""
        return change
    script = tmp_path / state.VIGEMBUS
    page = VirtualControllerPage(turn(True), turn(False), lambda: now["bus"], lambda: now["on"],
                                 lambda: now["on"] and bool(pads), lambda: now["runs"], lambda: pads, launched.append, script)
    page.refresh()
    assert [page.boxes[name].value for name in page.BOXES] == ["Missing", "Off", "1"]
    assert not page.on_button.isEnabled() and not page.off_button.isEnabled() and "ViGEmBus" in page.hint
    page.install_button.click()
    assert launched == [f"& '{script}'"]
    now["bus"] = "there"
    page.refresh()
    assert page.install_button.text() == "Installed" and not page.install_button.isEnabled()
    page.on_button.click()
    assert page.boxes["Virtual Controller"].value == "Plugged in" and not page.on_button.isEnabled()
    pads.clear()
    page.refresh()
    assert page.boxes["Virtual Controller"].value == "Waiting" and "Connect" in page.hint
    now["runs"] = False                                 # Rescue was turned off
    page.refresh()
    assert page.boxes["Virtual Controller"].value == "Stopped" and page.on_button.isEnabled()
    page.off_button.click()
    assert page.boxes["Virtual Controller"].value == "Off" and not page.off_button.isEnabled()


def test_the_virtual_controller_says_what_went_wrong(qapp):
    said: list[str] = []
    page = VirtualControllerPage(lambda: "ViGEmBus is not installed.", lambda: "", lambda: "there", lambda: False,
                                 lambda: False, lambda: False, list)
    page.say = lambda text, _level: said.append(text)
    page.refresh()
    page.on_button.click()
    assert said == ["ViGEmBus is not installed."]
