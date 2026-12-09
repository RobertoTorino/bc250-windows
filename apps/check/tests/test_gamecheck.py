# SPDX-License-Identifier: GPL-3.0-or-later
"""The verdicts of a session: frame times from PresentMon's CSV, the memory, the heat, the event logs."""

from __future__ import annotations

import pytest

from board_test import gamecheck

# PresentMon's console program: a row per frame, MsBetweenPresents in ms (its README's columns)
HEADER = "Application,ProcessID,SwapChainAddress,PresentRuntime,CPUStartTime,MsBetweenPresents,MsUntilDisplayed"


def presentmon(times: list[float]) -> list[str]:
    return [HEADER] + [f"game.exe,4242,0x1,DXGI,{i * 0.016:.4f},{t},1.0" for i, t in enumerate(times)]


def rows(**columns: list[float]) -> list[dict[str, str]]:
    length = max(len(v) for v in columns.values())
    return [{name: str(values[i]) if i < len(values) else "" for name, values in columns.items()}
            for i in range(length)]


def levels(checks: list[gamecheck.Check]) -> dict[str, str]:
    return {c.title: c.level for c in checks}


def test_frame_times_from_either_column():
    assert gamecheck.frame_times(presentmon([16.7, 0, 33.4, "x"])) == [16.7, 33.4]
    assert gamecheck.frame_times(["FrameTime,Other", "8.3,1", "9.0,2"]) == [8.3, 9.0]
    assert gamecheck.frame_times(["Application,ProcessID"] + ["a,1"] * 20) == []


def test_read_frame_times_joins_the_logs(tmp_path):
    first, second = tmp_path / "1.csv", tmp_path / "2.csv"
    first.write_text("\n".join(presentmon([10.0, 20.0])), encoding="utf-8")
    second.write_text("\n".join(presentmon([30.0])), encoding="utf-8")
    assert gamecheck.read_frame_times([first, tmp_path / "gone.csv", second]) == [10.0, 20.0, 30.0]


def test_frametime_stats():
    assert gamecheck.frametime_stats([10.0] * 99) is None
    ft = gamecheck.frametime_stats([10.0] * 990 + [50.0] * 10)
    assert ft.frames == 1000
    assert ft.avg_fps == pytest.approx(1000 * 1000 / 10400)
    assert ft.low1_fps == pytest.approx(20.0)
    assert ft.low01_fps == pytest.approx(20.0)
    assert ft.stutter_pct == pytest.approx(1.0)


def test_summary_round_trip(tmp_path):
    path = tmp_path / "s.csv"
    assert gamecheck.load_summary(path) == {}
    gamecheck.write_summary(path, {"budget": {"vram_total_mib": 7904}})
    assert gamecheck.load_summary(path) == {"budget": {"vram_total_mib": 7904}}
    gamecheck.summary_path(path).write_text("[1]", encoding="utf-8")
    assert gamecheck.load_summary(path) == {}


def test_no_samples():
    assert levels(gamecheck.session_checks([], {})) == {"No samples": "info"}


def test_frametime_verdicts():
    even = {"frames": 1000, "avg_fps": 60, "low1_fps": 50, "low01_fps": 45, "stutter_pct": 0.2}
    sample = rows(elapsed_s=[600], fps=[60])
    assert levels(gamecheck.session_checks(sample, {"frametime": even}))[
        "Frame times are even, the 1% low is 83% of the average"] == "ok"
    rough = dict(even, low1_fps=20)
    assert "Stutter: the 1% low is 33% of the average" in levels(gamecheck.session_checks(sample, {"frametime": rough}))
    assert levels(gamecheck.session_checks(sample, {}))["Smoothness not judged"] == "info"


def test_no_fps_says_why():
    checks = gamecheck.session_checks(rows(elapsed_s=[600]), {"fps_note": "PresentMon is not installed."})
    assert (checks[0].title, checks[0].text) == ("No FPS recorded", "PresentMon is not installed.")


def test_limit():
    assert "GPU-bound" in levels(gamecheck.session_checks(rows(elapsed_s=[600], game_gpu_pct=[95, 90]), {}))
    assert "Mixed limit" in levels(gamecheck.session_checks(rows(elapsed_s=[600], gpu_pct=[70]), {}))
    checks = gamecheck.session_checks(rows(elapsed_s=[600], gpu_pct=[30], game_cpu_pct=[8]), {})
    limit = next(c for c in checks if c.title == "Not GPU-bound")
    assert "8% of all cores" in limit.text


def test_memory():
    budget = {"budget": {"vram_total_mib": 8000, "shared_total_mib": 4000}}
    found = levels(gamecheck.session_checks(
        rows(elapsed_s=[600, 601], vram_used_mib=[7000, 7700], shared_used_mib=[100], mem_avail_mib=[400, 900]),
        budget))
    assert found["VRAM ran out"] == "error"
    assert found["Shared memory has room"] == "ok"
    assert found["System memory ran low"] == "warn"
    assert "VRAM nearly full" in levels(gamecheck.session_checks(rows(elapsed_s=[600], vram_used_mib=[7000]), budget))
    assert not any("VRAM" in t for t in levels(gamecheck.session_checks(rows(elapsed_s=[600], vram_used_mib=[7000]),
                                                                        {})))


def test_heat_and_clocks_and_fan():
    found = levels(gamecheck.session_checks(rows(elapsed_s=[600], gpu_temp_c=[80, 96], tsi_c=[91], fan_rpm=[0]), {}))
    assert (found["GPU too hot"], found["TSI running hot"], found["No fan speed reported"]) == ("error", "warn", "warn")
    assert "GPU running hot" in levels(gamecheck.session_checks(rows(elapsed_s=[600], gpu_temp_c=[91]), {}))
    assert levels(gamecheck.session_checks(rows(elapsed_s=[600], gpu_temp_c=[60]), {}))["GPU temperature is fine"] \
        == "ok"
    dropping = rows(elapsed_s=[400] * 10, sclk_mhz=[2000] * 2 + [1800] * 6 + [1500] * 2)
    assert levels(gamecheck.session_checks(dropping, {}))["Clocks dropped over the session"] == "warn"
    held = rows(elapsed_s=[400] * 10, sclk_mhz=[2000] * 10)
    assert "Clocks held up" in levels(gamecheck.session_checks(held, {}))
    short = rows(elapsed_s=[100] * 10, sclk_mhz=[2000] * 2 + [1000] * 8)
    assert not any("Clocks" in t for t in levels(gamecheck.session_checks(short, {})))


def test_event_logs():
    sample = rows(elapsed_s=[600])
    assert not any("event" in t.lower() for t in levels(gamecheck.session_checks(sample, {"events": None})))
    assert levels(gamecheck.session_checks(sample, {"events": []}))["Nothing in Windows' event logs"] == "ok"
    checks = gamecheck.session_checks(sample, {"events": ["09-12-2026 17:00:00 Display event 4101: amdkmdag", "b"]})
    event = next(c for c in checks if c.level == "error")
    assert event.title == "2 event(s) in Windows' logs during this session"
    assert event.text.startswith("09-12-2026 17:00:00 Display event 4101") and event.text.endswith("And 1 more.")


def test_short_session():
    assert levels(gamecheck.session_checks(rows(elapsed_s=[30, 60]), {}))["Short session"] == "info"
    assert "Short session" not in levels(gamecheck.session_checks(rows(elapsed_s=[600]), {}))
