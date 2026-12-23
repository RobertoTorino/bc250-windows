# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings, on a key of the user's own instead of Windows' real ones."""

from __future__ import annotations

import sys
import uuid

import pytest

from settings_manager import board as b
from settings_manager.catalog import BY_KEY, DISABLED, SETTINGS, SHUT_DOWN, SLEEP

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the registry")


class Registry(b.Registry):
    """The packages and the tasks in memory, the values under a key of the test's own."""

    def __init__(self, root):
        super().__init__(root)
        self.packages, self.tasks = {"widgets"}, set()

    def there(self, setting):
        return True if setting.package else super().there(setting)

    def read(self, setting):
        return int(setting.key in self.packages) if setting.package else super().read(setting)

    def write(self, setting, value):
        if setting.package:
            (self.packages.add if value else self.packages.discard)(setting.key)
        else:
            super().write(setting, value)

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
        words = b.arguments({key: value for key, value in changes.items() if b.needs_administrator(key)})
        assert b.elevated_main(words, self.registry) == 0
        board.write_own(changes)
        return board.finish(changes)


@pytest.fixture
def pc(tmp_path, registry):
    return Pc(tmp_path / "app", registry)


ALL_OFF = {setting.key: False for setting in SETTINGS}


def test_all_off_and_back_leaves_what_windows_had(pc):
    before = {setting.key: pc.registry.read(setting) for setting in SETTINGS}
    assert before == {"widgets": 1, "phone": 1, "ai": 2, "location": 3, "inventory": 2, "powerbutton": SLEEP,
                      "gamebar": 1}
    assert pc.change(ALL_OFF) == []
    assert {setting.key: pc.registry.read(setting) for setting in SETTINGS} == {
        "widgets": 0, "phone": 0, "ai": DISABLED, "location": DISABLED, "inventory": DISABLED, "powerbutton": SHUT_DOWN,
        "gamebar": 0}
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
    assert states.pop("powerbutton") == states.pop("gamebar") == b.OFF              # these two need no restart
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
    assert board.finish(changes) == ["Windows AI Components"]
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
    words = b.arguments({key: value for key, value in changes.items() if b.needs_administrator(key)})
    assert b.elevated_main(words, pc.registry) == 1
    board.write_own(changes)
    assert board.finish(changes) == ["Windows AI Components"]
    assert set(board.before) == {"widgets", "phone", "location", "inventory", "powerbutton", "gamebar"}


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


@pytest.mark.parametrize("word", ["ai", "ai=", "ai=5", "ai=-", "other=4", "phone=2", "widgets=0", "ai=4 & calc"])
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
    assert set(b.Board(tmp_path).states()) == set(BY_KEY)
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
    assert not b.needs_administrator("gamebar")
    assert pc.change({"gamebar": False}) == []
    assert registry.read(BY_KEY["gamebar"]) == 0 and pc.board().states()["gamebar"] == b.OFF
    registry.write(BY_KEY["gamebar"], 1)                # Windows turns it on by itself
    assert pc.board().states()["gamebar"] == b.ON
    assert pc.change({"gamebar": False}) == [] and pc.change({"gamebar": True}) == []
    assert registry.read(BY_KEY["gamebar"]) == 1 and pc.board().before == {}


def test_powercfgs_answer_is_read():
    answer = ("    Power Setting GUID: 7648efa3-dd9c-4e3e-b566-50f929386280  (Power button action)\n"
              "    Current AC Power Setting Index: 0x00000003\n    Current DC Power Setting Index: 0x00000001\n")
    assert b.power_value(answer) == SHUT_DOWN and b.power_value("") is None


def test_the_power_button_is_read_off_this_pc():
    """The real power plan, read only: one of the five actions Windows has."""
    assert b.Registry().read(BY_KEY["powerbutton"]) in BY_KEY["powerbutton"].allowed
