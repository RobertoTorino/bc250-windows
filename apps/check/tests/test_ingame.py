# SPDX-License-Identifier: GPL-3.0-or-later
"""The Game details page: the launch line, the games and their settings, the newest session's boxes and verdicts, a
session's graphs and the launch lines in Steam that will not start. Steam is a temp folder or none."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PyQt6.QtCore import QCoreApplication, QEvent
from PyQt6.QtWidgets import QLabel, QLineEdit

from board_test import gamecfg, gamemon, ingame

from test_steamlines import steam_with

FIELDS = ",".join(gamemon.FIELDS)


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(gamecfg, "CONFIG_PATH", tmp_path / "data" / "games.ini")
    monkeypatch.setattr(gamecfg, "LOG_DIR", tmp_path / "data" / "game-logs")
    return tmp_path / "data" / "game-logs"


def page(qapp, graphs: list | None = None, steam: Path | None = None, presentmon: Path | None = None):
    return ingame.InGamePage((graphs if graphs is not None else []).append, steam=lambda: steam,
                             presentmon=lambda: presentmon)


def session(folder: Path, key: str, stamp: str, rows: list[str], summary: dict | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"bc250-game-{key}-{stamp}.csv"
    path.write_text("\n".join([FIELDS, *rows]) + "\n", encoding="utf-8")
    if summary is not None:
        path.with_suffix(".json").write_text(json.dumps(summary), encoding="utf-8")
    return path


def row(**values) -> str:
    return ",".join(str(values.get(name, "")) for name in gamemon.FIELDS)


def labels(widget) -> list[str]:
    return [w.text() for w in widget.findChildren(QLabel)]


def test_helpers(tmp_path):
    assert (ingame.fmt_duration(30), ingame.fmt_duration(600), ingame.fmt_duration(3900)) == \
        ("< 1 min", "10 min", "1 h 05 min")
    path = session(tmp_path, "k", "1", [row(elapsed_s=2.0), row(elapsed_s=754.5)])
    assert ingame.session_duration(path) == 754.5
    assert ingame.session_duration(tmp_path / "gone.csv") is None
    stats = ingame.session_stats([{"fps": "50"}, {"fps": "70"}], {})
    assert (stats["fps"], stats["fps_low"]) == (60.0, 50.0)
    ft = {"avg_fps": 61.0, "low1_fps": 40.0, "stutter_pct": 0.5}
    assert ingame.session_stats([{"fps": "50"}], {"frametime": ft})["fps_low"] == 40.0


def test_empty_page(qapp):
    p = page(qapp)
    assert p.cmd.text() == gamemon.launch_line()
    assert p.games.count() == 0 and not p.empty.isHidden()
    assert not p.enabled.isEnabled() and not p.graph_pill.isEnabled()
    assert "PresentMon is not installed, so no FPS is recorded. Win Quickfix installs it." in labels(p)
    assert ingame.NO_SESSION in labels(p)


def test_a_game_with_sessions(qapp, data):
    gamecfg.save(gamecfg.GameConfig("steam-1", "Zeta Game", interval_s=5, last_runtime_s=600, total_runtime_s=4000))
    gamecfg.save(gamecfg.GameConfig("hades", "Hades"))
    session(data, "steam-1", "20261201-100000", [row(elapsed_s=2)])
    newest = session(data, "steam-1", "20261209-100000",
                     [row(elapsed_s=2, gpu_pct=90, gpu_temp_c=70, gpu_power_w=60, vram_used_mib=7800),
                      row(elapsed_s=700, gpu_pct=94, gpu_temp_c=72, gpu_power_w=62, vram_used_mib=7000)],
                     {"budget": {"vram_total_mib": 7904}, "fps_note": "PresentMon recorded fewer than 100 frames.",
                      "events": []})
    graphs: list[Path] = []
    p = page(qapp, graphs, presentmon=Path(r"C:\Tools\PresentMon.exe"))
    assert [p.games.item(i).text() for i in range(p.games.count())] == ["Hades", "Zeta Game"]
    assert "FPS comes from PresentMon." in labels(p)
    p.games.setCurrentRow(1)
    assert p.game_title.text() == "Zeta Game"
    assert p.playtime.text() == "Played 1 h 06 min, the last session 10 min."
    assert (p.interval.value(), p.enabled.isChecked(), p.sessions.count()) == (5.0, True, 2)
    assert (p.box_sessions.value.text(), p.box_gpu.value.text(), p.box_temp.value.text(),
            p.box_power.value.text(), p.box_fps.value.text()) == ("2", "92%", "71 °C", "61 W", "—")
    texts = labels(p.checks_frame)
    assert any("VRAM ran out" in t for t in texts) and any("No FPS recorded" in t for t in texts)
    assert any("Nothing in Windows' event logs" in t for t in texts)
    p.graph_pill.click()
    assert graphs == [newest]


def test_settings_are_saved(qapp):
    gamecfg.save(gamecfg.GameConfig("steam-1", "Game"))
    p = page(qapp)
    p.enabled.setChecked(False)
    p.interval.setValue(10)
    cfg = gamecfg.load("steam-1")
    assert (cfg.enabled, cfg.interval_s) == (False, 10.0)


def test_page_lists_the_games_that_will_not_start(qapp, tmp_path):
    old = f'"{tmp_path / "moved" / "Win-Board-Test.exe"}" --gamemon %command%'
    steam = steam_with(tmp_path, {"1": {"297860": old}})
    p = page(qapp, steam=steam)
    assert any("1 game in Steam will not start." in t for t in labels(p))
    assert gamemon.gamemon_prefix() + " %command%" in [w.text() for w in p.findChildren(QLineEdit)]
    (steam / "userdata" / "1" / "config" / "localconfig.vdf").write_text(
        (steam / "userdata" / "1" / "config" / "localconfig.vdf").read_text(encoding="utf-8").replace(
            old.replace("\\", "\\\\").replace('"', '\\"'), "%command%"), encoding="utf-8")
    p.reload()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not any("will not start" in t for t in labels(p))
