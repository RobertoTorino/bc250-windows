# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the logs are found: the Windows runs the Run tab copied, and the Bazzite runs Add copied."""

from __future__ import annotations

from samples import game, mangohud, presentmon

from game_benchmark import frames, logs


def test_the_runs_folders_are_the_suites(data_dir):
    assert logs.runs_folder() == data_dir / "bc250-windows-suite" / "win-game-benchmark-runs"
    assert logs.bazzite_folder() == data_dir / "bc250-windows-suite" / "win-game-benchmark-bazzite-logs"


def test_a_games_own_logs_are_of_the_folder_they_are_in(tmp_path):
    runs, bazzite = tmp_path / "runs", tmp_path / "bazzite"
    game(runs / "SOTTR_BC-250_frametimes_2026-12-18_09.00.00.txt", [12.0] * 200)
    game(bazzite / "SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt", [10.0] * 200)
    mangohud(bazzite / "ShadowOfTheTombRaider_2026-12-16_16-21-30.csv", [10.0] * 200)
    (bazzite / "ShadowOfTheTombRaider_2026-12-16_16-21-30_summary.csv").write_text("x")
    (runs / "SOTTR_BC-250_2026-12-18_09.00.00.txt").write_text("Average FPS: 76.6")      # its results: no frames
    found = logs.read(logs.files(bazzite, runs), None, bazzite)
    assert sorted((entry.log.system, entry.game) for entry in found) == [
        ("Bazzite", "Shadow of the Tomb Raider"), ("Bazzite", "Shadow of the Tomb Raider"),
        ("Windows", "Shadow of the Tomb Raider")]


def test_add_copies_only_new_bazzite_runs(tmp_path):
    source, bazzite = tmp_path / "usb", tmp_path / "bazzite"
    game(source / "runs/SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt", [10.0] * 200)
    mangohud(source / "SOTTR_2026-12-16_16-21-30.csv", [10.0] * 200)
    (source / "SOTTR_2026-12-16_16-21-30_summary.csv").write_text("x")
    presentmon(source / "frames/one-1.csv", [10.0] * 200)            # a Windows log: not Bazzite's
    (source / "one.csv").write_text("elapsed_s,fps\n2,60\n")
    assert logs.add_bazzite(source, bazzite) == 2
    assert sorted(path.name for path in bazzite.iterdir()) == [
        "SOTTR_2026-12-16_16-21-30.csv", "SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt"]
    assert logs.add_bazzite(source, bazzite) == 0
    assert frames.read(bazzite / "SOTTR_2026-12-16_16-21-30.csv").system == "Bazzite"
