# SPDX-License-Identifier: GPL-3.0-or-later
"""The switch for the driver's logs. The registry is never written here: the writer is a stand-in. On Windows the
folder's access rules are set on a temporary folder."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

import pytest

from bc250_core import applog
from gpu_driver import APP_ID, game_logs
from gpu_driver.__main__ import main


def test_the_time_left():
    now = 1_800_000_000
    assert game_logs.filetime(0) == 116_444_736_000_000_000                    # 1970, as Windows writes it
    assert game_logs.minutes_left(game_logs.filetime(now + 600), now) == 10
    assert game_logs.minutes_left(game_logs.filetime(now + 61), now) == 2       # rounded up
    assert game_logs.minutes_left(game_logs.filetime(now - 1), now) == 0 == game_logs.minutes_left(0, now)


def test_the_folder_comes_before_the_setting(monkeypatch, tmp_path):
    monkeypatch.setenv("ProgramData", str(tmp_path))
    done = []
    assert game_logs.apply("60", lambda where: done.append(where), lambda until: done.append(until)) == game_logs.DONE
    assert done[0] == tmp_path / "amdgpu-wddm" / "logs" / "games" and game_logs.minutes_left(done[1]) == 60


def test_off_removes_the_setting_and_leaves_the_folder():
    done = []
    assert game_logs.apply("0", lambda where: done.append("folder"), lambda until: done.append(until)) == 0
    assert done == [0]


@pytest.mark.parametrize("minutes", ["", "5000", "-1", "60.0", "ten", "060"])
def test_only_the_apps_own_times(minutes):
    def never(_value):
        raise AssertionError

    assert game_logs.apply(minutes, never, never) == game_logs.BAD_REQUEST


def test_a_failure_turns_nothing_on():
    def fail(_value):
        raise OSError("no")

    written = []
    assert game_logs.apply("10", fail, written.append) == game_logs.NO_FOLDER and not written
    assert game_logs.apply("10", lambda _where: None, fail) == game_logs.NO_VALUE
    assert {game_logs.BAD_REQUEST, game_logs.NO_FOLDER, game_logs.NO_VALUE} == set(game_logs.WORDS)


def test_the_elevated_copy_opens_no_window(monkeypatch):
    asked, logs = [], []
    monkeypatch.setattr(applog, "setup", lambda app, private: logs.append((app, private)))
    monkeypatch.setattr(game_logs, "apply", lambda minutes: asked.append(minutes) or 3)
    monkeypatch.setattr(sys, "argv", ["gpu_driver", "--game-logs", "30"])
    assert main() == 3 and asked == ["30"] and logs == [(APP_ID, True)]


def test_logs_are_counted_and_never_deleted(tmp_path):
    assert game_logs.count(tmp_path / "none") == 0
    (tmp_path / "a.log").write_text("x")
    (tmp_path / "folder").mkdir()
    assert game_logs.count(tmp_path) == 1
    tree = ast.parse(Path(game_logs.__file__).read_text(encoding="utf-8"))
    used = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert not used & {"unlink", "rmtree", "remove", "rmdir", "DeleteKey", "Popen", "run", "system", "startfile"}
    assert (game_logs.KEY, game_logs.VALUE) == (r"SOFTWARE\amdgpu-wddm\Diagnostics", "GameLogUntil")


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows' access rules")
def test_the_folders_access_rules(tmp_path):
    import ctypes
    if not ctypes.windll.shell32.IsUserAnAdmin():
        pytest.skip("needs an administrator")
    where = tmp_path / "amdgpu-wddm" / "logs" / "games"
    for _ in range(2):                                          # again when it is there already
        game_logs.prepare(where)
        rules = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Acl -LiteralPath '{where}').Sddl"],
                               capture_output=True, text=True).stdout.strip()
        assert rules.startswith("O:BAG:BAD:P") and "(A;;0x1200af;;;BU)" in rules and "(A;OIIO;FA;;;CO)" in rules
        assert rules.count("(A;") == 4


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows' links")
def test_a_link_in_the_path_is_refused(tmp_path):
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "amdgpu-wddm").mkdir()
    subprocess.run(["cmd", "/c", "mklink", "/J", str(tmp_path / "amdgpu-wddm" / "logs"), str(tmp_path / "elsewhere")],
                   capture_output=True, check=True)
    with pytest.raises(OSError):
        game_logs.prepare(tmp_path / "amdgpu-wddm" / "logs" / "games")
    assert not list((tmp_path / "elsewhere").iterdir())
