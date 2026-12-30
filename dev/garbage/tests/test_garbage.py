# SPDX-License-Identifier: GPL-3.0-or-later
"""What Nexus Garbage Remover for Windows finds, how it deletes, and that nothing goes before the keep page."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from bc250_core import keep
from nexus_garbage_remover import garbage

NOW = time.time()
OLD = NOW - 3 * 24 * 3600                       # three days before NOW: old enough to go from %TEMP%


def fill(folder: Path, size: int, name: str = "file", when: float = OLD) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(b"x" * size)
    os.utime(path, (when, when))
    os.utime(folder, (when, when))             # a folder's own time changes with what is put in it
    return path


def machine(tmp_path: Path) -> tuple[Path, Path, Path]:
    """%LOCALAPPDATA%, %TEMP% and Steam's folder of a test machine."""
    return tmp_path / "Local", tmp_path / "Local" / "Temp", tmp_path / "Steam"


def look(tmp_path: Path, steam: Path | None = None) -> list[garbage.Garbage]:
    local, temp, _steam = machine(tmp_path)
    return garbage.find(local, temp, steam, user="tester", now=NOW, steam_finder=lambda: None,
                        roaming=tmp_path / "Roaming")


def test_it_finds_the_full_places_largest_first(tmp_path):
    local, temp, steam = machine(tmp_path)
    fill(local / "CrashDumps", 3 << 20, "Game.exe.1234.dmp")
    fill(local / "pip" / "cache" / "http-v2", 2 << 20)
    fill(steam / "dumps", 1 << 10, "crash.dmp")                     # under a MB: left out
    found = look(tmp_path, steam)
    assert [place.key for place in found] == ["dumps", "pip"]
    assert found[0].size == 3 << 20 and found[0].files == 1
    assert found[0].entries == (local / "CrashDumps" / "Game.exe.1234.dmp",)
    assert found[1].entries == (local / "pip" / "cache" / "http-v2",)    # the cache folder itself stays


def test_only_dump_files_go_from_crashdumps(tmp_path):
    local, _temp, _steam = machine(tmp_path)
    fill(local / "CrashDumps", 2 << 20, "Game.exe.1.dmp")
    fill(local / "CrashDumps", 2 << 20, "notes.txt")
    [dumps] = [place for place in look(tmp_path) if place.key == "dumps"]
    assert [path.name for path in dumps.entries] == ["Game.exe.1.dmp"] and dumps.size == 2 << 20


def test_windows_error_reports_and_steams_dumps_only_where_they_are(tmp_path):
    local, temp, steam = machine(tmp_path)
    keys = [place.key for place in garbage.places(local, temp, None, "tester", NOW)]
    assert "reports" not in keys and "steam-dumps" not in keys
    wer = local / "Microsoft" / "Windows" / "WER"
    fill(wer / "ReportArchive" / "AppCrash_Game.exe_1", 2 << 20, "Report.wer")
    fill(wer / "ReportQueue" / "AppCrash_Game.exe_2", 2 << 20, "memory.hdmp")
    fill(steam / "dumps", 2 << 20, "crash_20261207.dmp")
    found = {place.key: place for place in look(tmp_path, steam)}
    assert [path.name for path in found["reports"].entries] == ["AppCrash_Game.exe_1", "AppCrash_Game.exe_2"]
    assert found["reports"].size == 4 << 20
    assert found["steam-dumps"].where == steam / "dumps" and found["steam-dumps"].size == 2 << 20


def test_the_development_caches_are_places(tmp_path, monkeypatch):
    """uv's cache, VS Code's extension installers and each local CI's cache (owner, 13-12-2026)."""
    monkeypatch.delenv("UV_CACHE_DIR", raising=False)
    local, _temp, _steam = machine(tmp_path)
    fill(local / "uv" / "cache" / "wheels", 2 << 20)
    fill(tmp_path / "Roaming" / "Code" / "CachedExtensionVSIXs", 3 << 20, "an.extension-1.0.0")
    fill(local / "bc250-windows-ci-local" / "venvs" / "one", 4 << 20)
    fill(local / "not-ci-local-at-all", 4 << 20)
    found = look(tmp_path)
    assert [place.key for place in found] == ["ci-bc250-windows-ci-local", "vscode-extensions", "uv"]
    assert found[0].what == "The local CI's cache (bc250-windows-ci-local)"
    assert found[0].entries == (local / "bc250-windows-ci-local" / "venvs",)
    assert garbage.remove(found) == []
    assert look(tmp_path) == [] and (local / "bc250-windows-ci-local").is_dir()
    assert (local / "not-ci-local-at-all" / "file").is_file()


def test_uvs_cache_is_where_its_variable_says(tmp_path, monkeypatch):
    monkeypatch.setenv("UV_CACHE_DIR", str(tmp_path / "elsewhere"))
    fill(tmp_path / "elsewhere" / "wheels", 2 << 20)
    [place] = look(tmp_path)
    assert place.key == "uv" and place.where == tmp_path / "elsewhere"


def test_claudes_folder_is_never_a_place(tmp_path, monkeypatch):
    """Claude Code's conversations are not garbage: no place is in its folder or holds it (owner, 19-12-2026)."""
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    local, temp, _steam = machine(tmp_path)
    for claude in (tmp_path / ".claude", tmp_path / "elsewhere"):
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude))
        fill(claude / "projects" / "one", 2 << 20, "session.jsonl")
        for place in garbage.places(local, temp, None, "tester", NOW, tmp_path / "Roaming"):
            if place.where is not None:
                assert not place.where.is_relative_to(claude) and not claude.is_relative_to(place.where), place.key
        assert look(tmp_path) == []


def test_temp_keeps_what_is_new_and_what_clean_caches_looks_after(tmp_path):
    _local, temp, _steam = machine(tmp_path)
    fill(temp / "old-setup", 2 << 20, "setup.exe")
    fill(temp, 2 << 20, "old.tmp")
    fill(temp / "running-installer", 2 << 20, "part.bin", when=NOW - 600)     # changed ten minutes ago
    fill(temp / "pytest-of-tester" / "pytest-1", 2 << 20)                     # tools/clean_caches.py's
    fill(temp / "claude" / "s" / "session", 2 << 20)
    [place] = [place for place in look(tmp_path) if place.key == "temp"]
    assert [path.name for path in place.entries] == ["old-setup", "old.tmp"] and place.size == 4 << 20


def test_a_folder_with_one_new_file_stays(tmp_path):
    _local, temp, _steam = machine(tmp_path)
    fill(temp / "app", 2 << 20, "old.bin")
    fill(temp / "app", 10, "lock", when=NOW - 60)
    assert "temp" not in [place.key for place in look(tmp_path)]


def test_no_link_or_junction_is_followed(tmp_path):
    """A link in a place is not one of its entries: deleting would reach outside it."""
    local, _temp, _steam = machine(tmp_path)
    elsewhere = fill(tmp_path / "Documents", 2 << 20, "keep.me")
    cache = local / "pip" / "cache"
    cache.mkdir(parents=True)
    try:
        (cache / "link").symlink_to(elsewhere.parent, target_is_directory=True)
    except OSError:
        pytest.skip("this account may not make links")
    assert garbage.children(cache) == []


def test_the_recycle_bin_shows_with_any_file_in_it(tmp_path, monkeypatch):
    assert "recycle" not in [place.key for place in look(tmp_path)]
    monkeypatch.setattr(garbage, "recycle_bin", lambda: (72 << 10, 2))
    [place] = look(tmp_path)
    assert (place.key, place.size, place.files, place.where) == ("recycle", 72 << 10, 2, None)


def test_the_keep_page_rows_are_marked_delete_with_their_size(tmp_path, monkeypatch):
    local, _temp, _steam = machine(tmp_path)
    fill(local / "CrashDumps", 3 << 20, "a.dmp")
    monkeypatch.setattr(garbage, "recycle_bin", lambda: (2 << 20, 4))
    rows = garbage.items(look(tmp_path))
    assert [(row.key, row.label, row.delete, row.size) for row in rows] == [
        ("dumps", "Crash dumps", True, 3 << 20), ("recycle", "Recycle Bin (2.0 MB)", True, 2 << 20)]
    assert keep.total(rows) == 5 << 20


def test_remove_empties_the_places_and_keeps_their_folders(tmp_path):
    local, temp, _steam = machine(tmp_path)
    fill(local / "CrashDumps", 2 << 20, "a.dmp")
    fill(local / "pip" / "cache" / "wheels" / "ab", 2 << 20)
    fill(temp / "old", 2 << 20)
    found = look(tmp_path)
    assert garbage.remove(found) == []
    assert (local / "CrashDumps").is_dir() and not any((local / "CrashDumps").iterdir())
    assert (local / "pip" / "cache").is_dir() and not any((local / "pip" / "cache").iterdir())
    assert look(tmp_path) == []


def test_remove_says_what_stayed(tmp_path):
    place = garbage.Garbage("temp", "Temporary files", tmp_path, "why", (tmp_path / "a", tmp_path / "b"))
    problems = garbage.remove([place], delete=lambda paths: [f"{p.name} (in use)" for p in paths])
    assert problems == ["Temporary files: a (in use) and 1 more not deleted. A program may still use it."]


def test_the_recycle_bin_is_emptied_through_the_shell():
    bin_ = garbage.Garbage("recycle", "Recycle Bin", None, "why", size=10, files=1)
    calls = []
    assert garbage.remove([bin_], empty=lambda: calls.append("empty") or 0, query=lambda: (0, 0)) == []
    assert calls == ["empty"]
    # the Shell answers an error for a bin that is empty already: only a bin that still holds files is a problem
    assert garbage.remove([bin_], empty=lambda: 0x8000FFFF, query=lambda: (0, 0)) == []
    assert garbage.remove([bin_], empty=lambda: 0x80070005, query=lambda: (10, 1)) == [
        "Recycle Bin: the Shell answered 0x80070005."]


def test_the_reminder_gives_the_total_and_a_line():
    found = [garbage.Garbage("dumps", "Crash dumps", None, "", size=2 << 30),
             garbage.Garbage("pip", "pip's download cache", None, "", size=512 << 20)]
    total, text = garbage.reminder(found)
    assert total == (2 << 30) + (512 << 20) and total >= garbage.NOTIFY_FROM
    assert text == "2.5 GB of garbage can be removed: Crash dumps 2.0 GB, pip's download cache 512.0 MB."
    assert garbage.reminder([]) == (0, "")


# --- other machines: nothing of one machine is written in the code (owner, 07-12-2026) ---------------------------
def test_a_machine_without_any_of_the_places(tmp_path):
    """No CrashDumps, no WER folder, no pip, no Steam, an empty Recycle Bin: nothing to show, and no error."""
    assert look(tmp_path) == []
    assert garbage.reminder([]) == (0, "")


def test_a_place_that_cannot_be_read_counts_as_nothing(tmp_path, monkeypatch):
    local, _temp, _steam = machine(tmp_path)
    fill(local / "CrashDumps", 2 << 20, "a.dmp")

    def refused(_self):
        raise PermissionError("refused")
    monkeypatch.setattr(Path, "iterdir", refused)
    assert garbage.children(local / "CrashDumps") == [] and look(tmp_path) == []


def test_without_steams_key_steam_is_not_looked_for(monkeypatch):
    import winreg

    def no_key(*_args):
        raise FileNotFoundError("no key")
    monkeypatch.setattr(winreg, "OpenKey", no_key)
    assert garbage.steam_folder() is None


def test_steam_where_its_key_says(tmp_path, monkeypatch):
    """Steam in another folder or on another drive: the key names it, read only."""
    import contextlib
    import winreg
    folder = tmp_path / "Games" / "Steam"
    fill(folder / "dumps", 2 << 20, "crash.dmp")
    monkeypatch.setattr(winreg, "OpenKey", lambda *_args: contextlib.nullcontext("key"))
    monkeypatch.setattr(winreg, "QueryValueEx", lambda _key, name: (str(folder).replace("\\", "/").lower(), 1))
    steam = garbage.steam_folder()
    assert steam is not None and steam.resolve() == folder.resolve()
    local, temp, _steam = machine(tmp_path)
    found = garbage.find(local, temp, None, user="tester", now=NOW, steam_finder=garbage.steam_folder,
                         roaming=tmp_path / "Roaming")
    assert [place.key for place in found] == ["steam-dumps"]


def test_pips_cache_where_pip_cache_dir_says(tmp_path, monkeypatch):
    elsewhere = tmp_path / "D" / "pip-cache"
    fill(elsewhere / "http-v2", 2 << 20)
    monkeypatch.setenv("PIP_CACHE_DIR", str(elsewhere))
    [place] = look(tmp_path)
    assert (place.key, place.where) == ("pip", elsewhere)
    monkeypatch.delenv("PIP_CACHE_DIR")
    assert garbage.pip_cache(tmp_path / "Local") == tmp_path / "Local" / "pip" / "cache"


def test_it_tells_from_a_gigabyte_once_a_day():
    gb = garbage.NOTIFY_FROM
    assert not garbage.should_notify(gb - 1, 1000.0, {})
    assert garbage.should_notify(gb, NOW, {})
    assert not garbage.should_notify(gb, 1000.0 + 3600, {"time": 1000.0, "size": gb})
    assert garbage.should_notify(2 * gb, 1000.0 + 3600, {"time": 1000.0, "size": gb})       # it grew by a GB
    assert garbage.should_notify(gb, 1000.0 + garbage.NOTIFY_AGAIN, {"time": 1000.0, "size": gb})


def test_the_hourly_check_speaks_from_a_gigabyte_on_and_not_every_hour(monkeypatch):
    """The background check (core's hourly.py) says nothing below NOTIFY_FROM; from there on, how much and where, once
    a day or sooner when it grew by another GB."""
    from bc250_core.hourly import Note
    from nexus_garbage_remover import __main__ as entry
    gb = garbage.NOTIFY_FROM
    monkeypatch.setattr(garbage, "reminder", lambda: (gb - 1, "Almost 1 GB."))
    assert entry.check() == Note() and not garbage.state_file().exists()
    monkeypatch.setattr(garbage, "reminder", lambda: (gb, "1.0 GB of garbage can be removed."))
    told = Note("1.0 GB of garbage can be removed. Click to open Nexus Garbage Remover for Windows.")
    assert entry.check() == told
    assert entry.check() == Note()                          # an hour later: told already
    garbage.write_state(gb, time.time() - garbage.NOTIFY_AGAIN)
    assert entry.check() == told                            # a day later
    monkeypatch.setattr(garbage, "reminder", lambda: (2 * gb, "2.0 GB of garbage can be removed."))
    assert entry.check().text.startswith("2.0 GB")          # it grew by a GB
    garbage.state_file().write_text("[]", encoding="utf-8")
    assert garbage.read_state() == {}
