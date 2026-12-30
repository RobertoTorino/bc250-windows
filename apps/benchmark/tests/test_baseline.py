# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings a series needs, on a Windows and a GPU driver of the test's own."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from bc250_core.platform import NO_WINDOW
from game_benchmark import baseline

KEEP = {"Screen": "1920x1080 at 60 Hz", "Display scale": "100%"}


def snapshot(**changed: int) -> list[str]:
    """bc250kmd_cli.exe state snapshot, with the shape read on the Windows board, 20-12-2026."""
    absent = {"status": "absent", "value": None}
    items = [{"name": name, "kind": "setting", "override": {"status": "ok", "value": value}} for name, value in changed.items()]
    items += [{"name": "KeepLog", "kind": "setting", "override": absent}, {"name": "CuModeChosen", "kind": "record", "record": absent}]
    return [json.dumps({"abi": 1, "command": "snapshot", "error": 0, "items": items})]


@pytest.fixture
def board(tmp_path):
    found = {**dict.fromkeys(baseline.FIXED, True), "keep": dict(KEEP)}
    tool = SimpleNamespace(answer=snapshot(DpmMaxMHz=1800))
    tool.lines = lambda *_asked: tool.answer
    it = SimpleNamespace(found=found, tool=tool, speeds=[], measured=0)

    def speed():
        it.measured += 1
        return it.speeds.pop(0)
    it.look = baseline.Baseline(tmp_path / "app", lambda: found, tool, speed)
    return it


def test_a_right_board_is_remembered(board):
    assert board.look.check() == []
    assert board.look.remember() == ["Settings: Screen 1920x1080 at 60 Hz, Display scale 100%, GPU driver setting DpmMaxMHz 1800"]
    assert board.look.check() == []


@pytest.mark.parametrize("key", baseline.FIXED)
def test_each_fixed_setting_is_named(board, key):
    board.found[key] = False
    assert board.look.check() == [baseline.FIXED[key]]
    del board.found[key]                                # not read is not right either
    assert board.look.check() == [baseline.FIXED[key]]


def test_what_changed_since_the_last_series(board):
    board.look.check()
    board.look.remember()
    board.found["keep"]["Display scale"] = "125%"
    board.tool.answer = snapshot(KeepLogs=1)
    wrong = ["Display scale is 125%. It must be 100%.",
             "GPU driver setting DpmMaxMHz is factory value. In the last series: 1800.",
             "GPU driver setting KeepLogs is 1. In the last series: factory value."]
    assert board.look.check() == wrong
    assert board.look.check() == wrong                  # until a series starts with it
    board.look.remember()
    assert board.look.check() == wrong[:1]              # one right value, whatever the last series had


def test_the_desktop_must_be_1920_x_1080_at_100(board):
    board.found["keep"].update({"Screen": "3840x2160 at 120 Hz", "Display scale": "200%"})
    lines = ["Screen is 3840x2160 at 120 Hz. It must be 1920x1080.", "Display scale is 200%. It must be 100%."]
    assert board.look.check() == lines                  # a first series too
    board.found["keep"].update(KEEP)
    board.look.check()
    board.look.remember()
    board.found["keep"]["Screen"] = "1920x1080 at 120 Hz"
    assert board.look.check() == ["Screen is 1920x1080 at 120 Hz. In the last series: 1920x1080 at 60 Hz."]
    assert baseline.desktop("x at  Hz", "0%") == {}     # Windows did not say


def test_no_answer_is_not_right(board):
    board.look.check()
    board.look.remember()
    board.tool.answer = []
    assert board.look.check() == [baseline.UNREAD_DRIVER]
    board.found.clear()
    assert board.look.check() == [baseline.UNREAD]


def test_a_change_of_the_mitigations_is_named(board):
    board.found["keep"]["Processor mitigations"] = "default"
    board.look.check()
    board.look.remember()
    board.found["keep"]["Processor mitigations"] = "3 mask 3"
    assert board.look.check() == ["Processor mitigations is 3 mask 3. In the last series: default."]


def test_powershell_opens_no_window():
    asked = []

    def run(argv, **options):
        asked.append(options)
        return SimpleNamespace(stdout='{"search": true}')
    assert baseline.query(run) == {"search": True} and asked[0]["creationflags"] == NO_WINDOW


def test_the_speed_is_measured_once_after_each_start(board):
    board.speeds = [8268.0, 8300.0, 7800.0, 8200.0]
    assert board.look.check("boot-1") == board.look.check("boot-1") == [] and board.measured == 1
    assert "GPU speed 8268" in board.look.remember()[0]
    assert board.look.check("boot-2") == [] and board.look.now[baseline.SPEED] == "8268"
    assert board.look.check("boot-3") == ["The GPU's speed is 7800 GFLOPS. In the last series: 8268."]
    assert board.look.check("boot-3") == [] and board.measured == 4         # put right, so measured again
    assert board.look.check() == []                     # at the end of a series: not measured


def test_no_vkpeak_is_said(board, monkeypatch):
    board.speeds = [None]
    assert board.look.check("boot-1") == [baseline.NO_VKPEAK]
    monkeypatch.setattr(baseline.shutil, "which", lambda _name: None)
    assert baseline.vkpeak(lambda *_a, **_o: pytest.fail("started")) is None


def test_vkpeak_is_found_where_quickfix_puts_it(data_dir, monkeypatch):
    monkeypatch.setattr(baseline.shutil, "which", lambda _name: None)
    program = baseline.suite_data(baseline.SUITE) / "tools" / "vkpeak" / "vkpeak.exe"
    program.parent.mkdir(parents=True)
    program.write_bytes(b"")
    asked = []

    def run(argv, **options):
        asked.append((argv, options["creationflags"]))
        return SimpleNamespace(stdout="device       = AMD BC-250\nfp32-scalar  = 8272.91 GFLOPS\n")
    assert baseline.vkpeak(run) == 8272.91 and asked == [([str(program), "0", "fp32-scalar"], NO_WINDOW)]


def test_a_change_of_defender_stops_once(board, tmp_path):
    game, look = tmp_path / "Games" / "Cyberpunk 2077", board.look
    assert look.check() == [] and look.defender("Cyberpunk 2077", game, [str(game)]) == ""
    look.remember()
    assert look.check() == []                           # not a setting that check() can see
    said = look.defender("Cyberpunk 2077", game, ["C:/another"])
    assert said.startswith("Windows Defender: Cyberpunk 2077 is not excluded. In its last series it was excluded.")
    assert look.defender("Cyberpunk 2077", game, []) == ""
    look.remember()
    assert look.defender("Cyberpunk 2077", game, []) == ""


def test_a_folder_above_the_game_counts():
    game = Path("/Games/Cyberpunk 2077")
    assert baseline.excluded(game, ["/Games/"]) and not baseline.excluded(game, ["/Games/Cyber", ""])
