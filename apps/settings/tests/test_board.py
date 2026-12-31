# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings, on a key of the user's own instead of Windows' real ones."""

from __future__ import annotations

import sys
import uuid

import pytest

from settings_manager import board as b
from settings_manager import keepoff, startup
from settings_manager.catalog import (BALANCED, BY_KEY, DATA_TASKS, DISABLED, HIGH_PERFORMANCE, SETTINGS, SHUT_DOWN, SLEEP,
                                      POWER_SAVER)

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the registry")


class Registry(b.Registry):
    """What is no plain value in memory, the values under a key of the test's own."""

    def __init__(self, root):
        super().__init__(root)
        self.memory = {setting.key: setting.normal for setting in SETTINGS if self.kept_here(setting)}
        self.tasks, self.found = set(), ()

    @staticmethod
    def kept_here(setting):
        return bool(setting.package or setting.plan or setting.hypervisor or setting.updater)

    def find(self):
        return self.found

    def there(self, setting):
        return True if self.kept_here(setting) else super().there(setting)

    def read(self, setting):
        return self.memory[setting.key] if self.kept_here(setting) else super().read(setting)

    def write(self, setting, value):
        if self.kept_here(setting):
            self.memory[setting.key] = value
        else:
            super().write(setting, value)

    def write_entry(self, setting, on):
        self.memory[f"{setting.key} entry"] = on

    def has_task(self, setting):
        return setting.key in self.tasks

    def write_task(self, setting, on):
        (self.tasks.add if on else self.tasks.discard)(setting.key)


@pytest.fixture
def registry():
    """Every setting as Windows has it, under a key that goes away again."""
    import winreg
    root = rf"Software\bc250-test-{uuid.uuid4().hex}"
    found = Registry(root)
    for setting in SETTINGS:
        if setting.service:
            winreg.CloseKey(winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, rf"{root}\{setting.path}"))
        if setting.normal is not None:
            found.write(setting, setting.normal)
    yield found

    def remove(path):
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            names = [winreg.EnumKey(key, n) for n in range(winreg.QueryInfoKey(key)[0])]
        for name in names:
            remove(rf"{path}\{name}")
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
    remove(root)


class Pc:
    """A board whose restart and running programs the test sets."""

    def __init__(self, folder, registry):
        self.folder, self.registry, self.start, self.runs = folder, registry, 1000.0, set()

    def board(self) -> b.Board:
        return b.Board(self.folder, self.registry, lambda: self.start, lambda: self.runs)

    def change(self, wanted) -> list[str]:
        """As the window does it, with the administrator's copy in this process."""
        board = self.board()
        changes = board.prepare(wanted)
        words = b.arguments({key: value for key, value in changes.items() if BY_KEY[key].needs_administrator})
        assert b.elevated_main(words, self.registry) == 0
        board.write_own(changes)
        return board.finish(changes)


@pytest.fixture
def pc(tmp_path, registry):
    return Pc(tmp_path / "app", registry)


ALL_OFF = {setting.key: False for setting in SETTINGS}


def test_all_off_and_back_leaves_what_windows_had(pc):
    before = {setting.key: pc.registry.read(setting) for setting in SETTINGS}
    assert before == {"widgets": 1, "phone": 1, "ai": 2, "location": 3, "inventory": 2, "search": 2, "telemetry": 2,
                      "effects": 1, "powerbutton": SLEEP, "plan": BALANCED, "hypervisor": 1, "integrity": 1, "gamebarapp": 1,
                      "gamebar": 1, "gamingservices": 1}
    assert pc.change(ALL_OFF) == []
    assert {setting.key: pc.registry.read(setting) for setting in SETTINGS} == {
        "widgets": 0, "phone": 0, "ai": DISABLED, "location": DISABLED, "inventory": DISABLED, "search": DISABLED,
        "telemetry": DISABLED, "effects": 0, "powerbutton": SHUT_DOWN, "plan": HIGH_PERFORMANCE, "hypervisor": 0, "integrity": 0,
        "gamebarapp": 0, "gamebar": 0, "gamingservices": 0}
    assert pc.registry.tasks == {"phone"}
    assert pc.change({key: True for key in pc.board().before}) == []
    assert {setting.key: pc.registry.read(setting) for setting in SETTINGS} == before
    assert pc.board().before == {} and not pc.registry.tasks


def test_it_puts_back_what_the_user_had_not_what_windows_has(pc):
    pc.registry.write(BY_KEY["ai"], 3)
    pc.change({"ai": False})
    pc.change({"ai": True})
    assert pc.registry.read(BY_KEY["ai"]) == 3


def test_undo_leaves_alone_what_the_user_turned_off(pc):
    pc.registry.write(BY_KEY["location"], DISABLED)
    pc.change(ALL_OFF)
    assert "location" not in pc.board().before


def test_a_change_counts_after_a_restart(pc):
    pc.runs = {"wsaifabricsvc", "crossdeviceresume.exe"}
    assert set(pc.board().states().values()) == {b.ON}
    pc.change(ALL_OFF)
    pc.start += 30                                  # Windows set its clock
    states = pc.board().states()
    at_once = {setting.key for setting in SETTINGS if setting.at_once}
    assert at_once == {"effects", "powerbutton", "plan", "gamebarapp", "gamebar"}
    assert {states.pop(key) for key in at_once} == {b.OFF}
    assert set(states.values()) == {b.OFF_LATER}
    pc.start += 5000
    pc.runs = {"crossdeviceresume.exe"}
    assert pc.board().states() == {key: b.STAYS if key == "phone" else b.OFF for key in BY_KEY}
    pc.change({"ai": True})
    assert pc.board().states()["ai"] == b.ON_LATER


def test_a_process_without_a_name_is_nobodys(pc):
    """Windows lists its idle process with an empty name: Widgets and the phone link then seemed to run (20-12-2026)."""
    pc.change(ALL_OFF)
    pc.start += 5000
    pc.runs = {""}
    assert set(pc.board().states().values()) == {b.OFF}


def test_back_in_the_same_start_waits_for_nothing(pc):
    pc.change({"ai": False})
    pc.change({"ai": True})
    assert pc.board().states()["ai"] == b.ON


def test_a_service_that_is_not_there_is_never_made(pc):
    import winreg
    setting = BY_KEY["ai"]
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, rf"{pc.registry.root}\{setting.path}")
    assert pc.board().states()["ai"] == b.ABSENT
    assert pc.board().prepare({"ai": False}) == {}
    assert b.elevated_main(["ai=4"], pc.registry) == 1 and not pc.registry.there(setting)


def test_what_windows_refuses_is_named(pc):
    board = pc.board()
    changes = board.prepare({"ai": False, "location": False})
    b.elevated_main(["location=4"], pc.registry)
    assert board.finish(changes) == [BY_KEY["ai"]]
    assert set(board.before) == {"location"}


def test_one_refusal_does_not_hold_back_the_others(pc, monkeypatch):
    """Windows refused one setting, and the app's first version skipped the rest (Windows on BC-250, 20-12-2026)."""
    write = pc.registry.write

    def guarded(setting, value):
        if setting.key == "ai":
            raise PermissionError(13, "Access is denied")
        write(setting, value)
    monkeypatch.setattr(pc.registry, "write", guarded)
    board = pc.board()
    changes = board.prepare(ALL_OFF)
    words = b.arguments({key: value for key, value in changes.items() if BY_KEY[key].needs_administrator})
    assert b.elevated_main(words, pc.registry) == 1
    board.write_own(changes)
    assert board.finish(changes) == [BY_KEY["ai"]]
    assert set(board.before) == set(BY_KEY) - {"ai"}


def test_a_missing_task_comes_with_the_next_change(pc):
    """The first version turned the phone link off without its task."""
    pc.change({"phone": False})
    pc.registry.tasks.clear()
    pc.start += 5000
    pc.change({"widgets": False})
    assert pc.registry.tasks == {"phone"} and pc.registry.read(BY_KEY["phone"]) == 0
    pc.change({"phone": True})
    assert not pc.registry.tasks and pc.registry.read(BY_KEY["phone"]) == 1


@pytest.mark.parametrize("answer, there", [(PermissionError(13, "Access is denied"), True),
                                          (FileNotFoundError(2, "Not found"), False)])
def test_a_task_that_the_user_may_not_read_is_there(monkeypatch, answer, there):
    """Without it every Apply wrote the phone link again, with a question for an administrator (20-12-2026)."""
    import winreg

    def refuse(*_):
        raise answer
    monkeypatch.setattr(winreg, "OpenKey", refuse)
    assert b.Registry().has_task(BY_KEY["phone"]) is there


def test_the_tasks_command():
    words = b.task_command(BY_KEY["phone"], True)
    assert words[0].lower().endswith(r"system32\schtasks.exe") and words[words.index("/tn") + 1] == "BC250 settings phone"
    assert words[-1].lower().endswith(r"system32\taskkill.exe /f /im crossdeviceresume.exe")
    assert b.task_command(BY_KEY["phone"], False)[1:] == ["/delete", "/tn", "BC250 settings phone", "/f"]


def test_a_package_is_found_by_its_whole_name(registry):
    import winreg
    family = BY_KEY["widgets"].package
    path = rf"{registry.root}\Packages"
    for name in ("MicrosoftWindows.Client.WebExperienceTwo_1.0_x64__cw5n1h2txyewy", "MicrosoftWindows.Client.WebExperience_1.0_x64__other"):
        winreg.CloseKey(winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, rf"{path}\{name}"))
    assert not b._has_package(winreg.HKEY_CURRENT_USER, path, family)
    winreg.CloseKey(winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, rf"{path}\MicrosoftWindows.Client.WebExperience_526.1_x64__cw5n1h2txyewy"))
    assert b._has_package(winreg.HKEY_CURRENT_USER, path, family)


@pytest.mark.parametrize("word", ["ai", "ai=", "ai=5", "ai=-", "other=4", "phone=2", "widgets=0", "ai=4 & calc", "plan=1", "run-000000000000=0"])
def test_the_administrators_copy_takes_only_the_catalog(registry, word):
    before = {setting.key: registry.read(setting) for setting in SETTINGS}
    assert b.elevated_main(["location=4", word], registry) == 1
    assert {setting.key: registry.read(setting) for setting in SETTINGS} == before


def test_a_broken_file_is_no_reason_to_stop(pc):
    pc.folder.mkdir(parents=True)
    (pc.folder / "before.json").write_text('{"before": {"ai": 99, "x": 1}, "changed": {}}', encoding="utf-8")
    assert pc.board().before == {}
    (pc.folder / "before.json").write_text("[", encoding="utf-8")
    assert pc.board().before == {}


def test_this_pc_is_read_without_an_error(tmp_path):
    """Reads Windows itself, and changes nothing."""
    board = b.Board(tmp_path)
    assert set(board.states()) == set(BY_KEY)
    board.find()
    assert set(board.states()) == {setting.key for setting in board.settings} >= set(BY_KEY)
    assert b.started() > 0


def test_the_power_button_counts_at_once(pc, registry):
    """A value of the power plan needs no restart: the box says Off at once, and Undo all puts Sleep back."""
    assert pc.change({"powerbutton": False}) == []
    board = pc.board()
    assert registry.read(BY_KEY["powerbutton"]) == SHUT_DOWN and board.states()["powerbutton"] == b.OFF
    assert pc.change({"powerbutton": True}) == []
    assert registry.read(BY_KEY["powerbutton"]) == SLEEP and pc.board().states()["powerbutton"] == b.ON


def test_game_bars_recording_needs_no_restart_and_no_administrator(pc, registry):
    """Windows turned it on again after a new GPU driver, and a benchmark ran with it (23-12-2026)."""
    assert not BY_KEY["gamebar"].needs_administrator
    assert pc.change({"gamebar": False}) == []
    assert registry.read(BY_KEY["gamebar"]) == 0 and pc.board().states()["gamebar"] == b.OFF
    registry.write(BY_KEY["gamebar"], 1)                # Windows turns it on by itself
    assert pc.board().states()["gamebar"] == b.ON
    assert pc.change({"gamebar": False}) == [] and pc.change({"gamebar": True}) == []
    assert registry.read(BY_KEY["gamebar"]) == 1 and pc.board().before == {}


def test_the_power_button_is_read_off_this_pc():
    """The real power plan, read only: one of the five actions Windows has."""
    assert b.Registry().read(BY_KEY["powerbutton"]) in BY_KEY["powerbutton"].allowed


# --- What starts with Windows -----------------------------------------------------------------------------------------

STEAM = startup.run_setting("Steam", "Run", True)
BRAVE = startup.updater_setting(next(one for one in startup.UPDATERS if one.key == "update-brave"))


def test_a_program_goes_off_as_task_manager_does_it(pc, registry):
    """The odd first byte is off, and the program's own entry stays."""
    import winreg
    registry.found = (STEAM,)
    board = pc.board()
    board.find()
    assert board.states()[STEAM.key] == b.ON and not STEAM.needs_administrator
    changes = board.prepare({STEAM.key: False})
    board.write_own(changes)
    assert board.finish(changes) == [] and board.states()[STEAM.key] == b.OFF
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{registry.root}\{STEAM.path}") as key:
        value, kind = winreg.QueryValueEx(key, "Steam")
    assert kind == winreg.REG_BINARY and len(value) == 12 and value[0] == 3 and any(value[4:])
    later = pc.board()                                  # another start of the app: found again, and put back
    later.find()
    changes = later.prepare({STEAM.key: True})
    later.write_own(changes)
    assert later.finish(changes) == [] and later.before == {} and registry.read(STEAM) is None


def test_an_updater_is_the_administrators_and_its_entry_the_users(pc, registry):
    registry.found, registry.memory[BRAVE.key] = (BRAVE,), 1
    board = pc.board()
    board.find()
    changes = board.prepare({BRAVE.key: False})
    assert BRAVE.needs_administrator and b.elevated_main(b.arguments(changes), registry) == 0
    board.write_own(changes)
    assert board.finish(changes) == [] and registry.memory[BRAVE.key] == 0 and registry.memory[f"{BRAVE.key} entry"] is False


def test_the_parts_of_an_updater_go_off_and_come_back_as_they_were(registry, monkeypatch):
    """Google's tasks are for an administrator's eyes only, so its copy keeps a note of each part."""
    starts, tasks = {"GoogleUpdaterService1": 2, "GoogleUpdaterInternalService1": 3}, {r"\GoogleSystem\GoogleUpdater\x": 1}
    chrome = next(one for one in startup.UPDATERS if one.key == "update-chrome")
    monkeypatch.setattr(startup, "set_task", lambda path, on: tasks.update({path: int(on)}))
    monkeypatch.setattr(registry, "_write_start", lambda service, start: starts.update({service: start}))
    before = (dict(starts), dict(tasks))
    registry._change_parts("x", startup.parts(chrome, tasks, starts), False)
    assert set(starts.values()) == {DISABLED} and set(tasks.values()) == {0} and len(registry.note("x")) == 3
    registry._change_parts("x", startup.parts(chrome, tasks, starts), False)         # a second time forgets nothing
    registry._change_parts("x", startup.parts(chrome, tasks, starts), True)
    assert (starts, tasks) == before and registry.note("x") is None


def test_one_part_that_windows_refuses_does_not_hold_back_the_others(registry, monkeypatch):
    done = []

    def set_task(path, _on):
        if path == "a":
            raise OSError(1, "schtasks")
        done.append(path)
    monkeypatch.setattr(startup, "set_task", set_task)
    with pytest.raises(OSError, match="a: "):
        registry._change_parts("x", [startup.Part("task", "a", 1), startup.Part("task", "b", 1)], False)
    assert done == ["b"]


def test_the_tasks_of_windows_are_read():
    text = """<Tasks>
<!-- \\Ubisoft\\Ubisoft Connect Background Update -->
<Task><Triggers><CalendarTrigger><Enabled>true</Enabled></CalendarTrigger></Triggers><Settings><Enabled>false</Enabled></Settings></Task>
<!-- \\BraveSoftwareUpdateTaskUserS-1Core -->
<Task><Triggers><LogonTrigger><Enabled>false</Enabled></LogonTrigger></Triggers><Settings><Hidden>true</Hidden></Settings></Task>
</Tasks>"""
    assert startup.parse_tasks(text) == {r"\Ubisoft\Ubisoft Connect Background Update": False,
                                         r"\BraveSoftwareUpdateTaskUserS-1Core": True}


def test_each_updater_takes_only_its_own_parts():
    listed = {r"\MicrosoftEdgeUpdateTaskMachineCore": True, r"\GoogleSystem\GoogleUpdater\GoogleUpdaterTaskSystem1": True,
              r"\BraveSoftwareUpdateTaskUserS-1UA": True, r"\Ubisoft\Ubisoft Connect Background Update": True,
              r"\Microsoft\Windows\UpdateOrchestrator\Schedule Scan": True}
    starts = {"edgeupdate": 2, "edgeupdatem": 3, "GoogleUpdaterService160.0.8193.0": 2, "brave": 2,
              "GoogleChromeElevationService": 3, "BraveElevationService": 3, "wuauserv": 3}
    found = {one.key: {part.name for part in startup.parts(one, listed, starts)} for one in startup.UPDATERS}
    assert found == {
        "update-chrome": {r"\GoogleSystem\GoogleUpdater\GoogleUpdaterTaskSystem1", "GoogleUpdaterService160.0.8193.0"},
        "update-brave": {r"\BraveSoftwareUpdateTaskUserS-1UA", "brave"},
        "update-edge": {r"\MicrosoftEdgeUpdateTaskMachineCore", "edgeupdate", "edgeupdatem"},
        "update-ubisoft": {r"\Ubisoft\Ubisoft Connect Background Update"}}


@pytest.mark.parametrize("entry, name", [("Steam", "Steam"), ("GogGalaxy", "GOG Galaxy"), ("DS4Windows.lnk", "DS4Windows"),
                                         ("MicrosoftEdgeAutoLaunch_5EFC0ECB77A7585FE9DCDD0B2E946A2B", "Microsoft Edge")])
def test_an_entry_has_a_name_for_the_user(entry, name):
    assert startup.shown_name(entry) == name


def test_our_own_programs_and_windows_security_are_never_listed(monkeypatch, tmp_path):
    import winreg
    mine = r'"C:\Users\x\AppData\Local\bc250-windows-suite\win-quickfix\app\Win-Quickfix.exe" --rescue'
    monkeypatch.setattr(startup, "_values", lambda place, path: [
        ("SecurityHealth", "SecurityHealthSystray.exe"), ("Ours", mine), ("BraveSoftware Update", "x"), ("Steam", "steam.exe")]
        if path == startup.RUN and place == winreg.HKEY_CURRENT_USER else [])
    monkeypatch.setattr(startup, "_keys", lambda _place, _path: [])
    (tmp_path / "ours.lnk").write_bytes(b"L" + mine.encode("utf-16-le"))
    (tmp_path / "Other.lnk").write_bytes(b"other")
    (tmp_path / "desktop.ini").write_bytes(b"")
    monkeypatch.setattr("bc250_core.hourly.startup_folder", lambda: tmp_path)
    monkeypatch.setenv("ProgramData", str(tmp_path / "none"))
    assert [setting.name for setting in startup.programs()] == ["Steam", "Other"]


# --- Virtualization, the power plan and the rest ----------------------------------------------------------------------

def test_the_hypervisor_is_read_from_the_note_and_else_from_windows(registry, monkeypatch):
    setting, run = BY_KEY["hypervisor"], []
    monkeypatch.setattr(Registry, "kept_here", staticmethod(lambda setting: bool(setting.package or setting.plan)))
    monkeypatch.setattr(b, "_tool", lambda *words: run.append(words))
    monkeypatch.setattr(registry, "hypervisor_runs", lambda: True)
    assert registry.read(setting) == 1
    registry.write(setting, 0)
    assert registry.read(setting) == 0 and run == [("bcdedit", "/set", "hypervisorlaunchtype", "off")]
    registry.write(setting, 1)
    assert registry.read(setting) == 1 and run[-1][-1] == "auto"


def test_the_plan_that_the_user_had_comes_back(pc, registry):
    registry.memory["plan"] = POWER_SAVER
    pc.change({"plan": False})
    assert pc.board().before == {"plan": POWER_SAVER}                    # also from the file, though the number is long
    pc.change({"plan": True})
    assert registry.memory["plan"] == POWER_SAVER


def test_this_pcs_power_plan_and_hypervisor_are_read():
    assert BY_KEY["plan"].fits(b.Registry().read(BY_KEY["plan"]))
    assert isinstance(b.hypervisor_runs(), bool)


def test_memory_integrity_that_windows_never_turned_on_is_off(registry):
    registry.write(BY_KEY["integrity"], None)
    assert registry.read(BY_KEY["integrity"]) == 0


def test_the_links_of_a_package_are_made_and_go_away(registry, monkeypatch):
    import winreg
    monkeypatch.setattr(b, "CLASSES", rf"{registry.root}\classes")
    setting = BY_KEY["gamebarapp"]
    own = rf"{b.CLASSES}\ms-gamebar\shell"
    winreg.CloseKey(winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, own))             # another program opens this one
    registry._links(setting, True)
    registry._links(setting, True)
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{b.CLASSES}\ms-gamingoverlay\shell\open\command") as key:
        assert winreg.QueryValueEx(key, "")[0].lower().endswith("systray.exe")
    registry._links(setting, False)
    assert startup._keys(winreg.HKEY_CURRENT_USER, b.CLASSES) == ["ms-gamebar"]


def test_the_data_tasks_are_paths_of_windows():
    assert len(set(DATA_TASKS)) == 16 and all(task.startswith("\\Microsoft\\Windows\\") for task in DATA_TASKS)


# --- Keep off ---------------------------------------------------------------------------------------------------------

def test_what_came_back_goes_off_again(pc, registry):
    """Game Bar's recording came back after a new GPU driver (Windows on BC-250, 23-12-2026)."""
    pc.change({"gamebar": False, "ai": False, "location": False})
    board = pc.board()
    board.keep_off("gamebar", True)
    board.keep_off("ai", True)
    registry.write(BY_KEY["gamebar"], 1)
    registry.write(BY_KEY["ai"], 2)
    registry.write(BY_KEY["location"], 3)                # no pin: it stays on
    asked, waited = [], []

    def ask(words):
        asked.append(words)
        return b.elevated_main(words, registry) == 0
    assert keepoff.run(pc.board(), ask, waited.append) == 0
    assert asked == [["ai=4"]] and waited == [keepoff.SETTLE]
    assert registry.read(BY_KEY["gamebar"]) == 0 and registry.read(BY_KEY["ai"]) == DISABLED
    assert registry.read(BY_KEY["location"]) == 3
    keepoff.run(pc.board(), ask, waited.append)
    assert len(asked) == 1                              # nothing came back, so nothing is asked


def test_without_an_administrator_the_users_own_still_goes_off(pc, registry):
    pc.change({"gamebar": False, "ai": False})
    for key, value in (("gamebar", 1), ("ai", 2)):
        pc.board().keep_off(key, True)
        registry.write(BY_KEY[key], value)
    keepoff.run(pc.board(), lambda _words: False, lambda _seconds: None)
    assert registry.read(BY_KEY["gamebar"]) == 0 and registry.read(BY_KEY["ai"]) == 2
    assert pc.board().kept == {"gamebar", "ai"} and "ai" not in pc.board().before


def test_a_setting_that_the_user_turns_on_loses_its_pin(pc):
    pc.change({"gamebar": False})
    pc.board().keep_off("gamebar", True)
    pc.change({"gamebar": True})
    assert pc.board().kept == set()


def test_no_pin_no_wait(pc):
    assert keepoff.run(pc.board(), wait=lambda _seconds: pytest.fail("it waits")) == 0


def test_the_shortcut_is_there_only_with_a_pin(tmp_path):
    keepoff.set_shortcut(True, tmp_path)
    assert keepoff.shortcut(tmp_path).is_file()
    keepoff.set_shortcut(False, tmp_path)
    keepoff.set_shortcut(False, tmp_path)
    assert not list(tmp_path.iterdir())
