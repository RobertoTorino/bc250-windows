# SPDX-License-Identifier: GPL-3.0-or-later
"""The lines on the disk and their index: what a search finds, what a crash leaves, and what goes."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

import pytest

from logwatch_manager import store
from logwatch_manager.records import CRITICAL, ERROR, INFO, WARNING, Record, from_json, own, to_json

NOON = datetime(2026, 12, 27, 12).timestamp()
DAY = 86400


@pytest.fixture
def full(tmp_path):
    made = store.Store(tmp_path / "days")
    made.add([
        Record(NOON - DAY, INFO, "system", "User32", "User32 1074: shutdown.exe has initiated the restart of computer BC-250"),
        Record(NOON - DAY + 1, ERROR, "system", "python.exe", "Application Error 1000: python.exe", "Crashed in Qt6Gui.dll"),
        Record(NOON, INFO, "driver", "GPU driver", "dpm: 500 -> 1500 MHz"),
        Record(NOON + 1, WARNING, "driver", "GPU driver", 'he said "RESTART" twice'),
        own("Win Settings", INFO, "Restart of Windows", NOON + 2),
        Record(NOON + 3, CRITICAL, "system", "GPU driver", "BlueScreen 0x116", "Blue screen 0x116")])
    return made


def found(made, words="", **more):
    result = store.search(made.folder, store.Search(words, **more))
    return result.total, [r.text for r in result.lines]


def test_a_line_comes_back_as_it_went(tmp_path):
    record = Record(NOON + 0.125, ERROR, "sbl", "sbl", 'a "line"\nwith é and \\', "a finding")
    assert from_json(to_json(record)) == record
    assert from_json('{"time": "2026-12-2') is None and from_json("[]") is None


def test_a_search_finds_a_part_of_a_word_the_newest_first(full):
    total, texts = found(full, "estar")
    assert total == 3 and texts[0].startswith("Logwatch | INFO | Win Settings") and "1074" in texts[-1]
    assert found(full, "restart computer")[0] == 1                      # both words
    assert found(full, '"initiated the restart"')[0] == 1 and found(full, '"restart initiated"')[0] == 0
    assert found(full, "logwatch settings info")[0] == 1                # the tags
    assert found(full, "nothing like it") == (0, [])


def test_short_words_signs_and_quotes_are_looked_for_too(full):
    assert found(full, "->")[0] == 1 and found(full, "0x")[0] == 1
    assert found(full, 'said "')[0] == 1 and found(full, "AND OR * :")[0] == 0


def test_the_filters(full):
    assert found(full, "restart", case=store.UPPER)[0] == 1 and found(full, "restart", case=store.LOWER)[0] == 1
    assert found(full, levels=frozenset({ERROR, CRITICAL}))[0] == 2
    assert found(full, sources=frozenset({"driver"}))[0] == 2 and found(full, name="python.exe")[0] == 1
    assert found(full, since=NOON - 1)[0] == 4 and found(full, until=NOON - 1)[0] == 2
    assert found(full, since=NOON + 1, until=NOON + 2)[0] == 2
    assert store.search(full.folder, store.Search(), most=1).total == 6


def test_the_totals_the_findings_and_the_last_lines(full):
    totals = store.totals(full.folder)
    assert totals.levels == [3, 1, 1, 1] and totals.lines == 6 and totals.size > 0 and "Win Settings" in totals.names
    assert [r.finding for r in store.findings(full.folder)] == ["Blue screen 0x116", "Crashed in Qt6Gui.dll"]
    assert [r.time for r in store.last(full.folder, 5)] == [NOON + 3, NOON + 2, NOON + 1, NOON, NOON - DAY + 1]
    assert store.last(full.folder / "none") == [] and store.totals(full.folder / "none").lines == 0


def test_the_same_line_counts_over_the_days(full):
    text = "dpm: 500 -> 1500 MHz"
    full.add([Record(NOON - DAY, INFO, "driver", "GPU driver", text), Record(NOON + 5, INFO, "driver", "GPU driver", text),
              Record(NOON + 6, INFO, "driver", "Another", text)])
    result = store.grouped(full.folder, store.Search("dpm"))
    assert (result.total, result.different) == (4, 2) and [g.record.name for g in result.groups] == ["Another", "GPU driver"]
    group = result.groups[1]
    assert (group.times, group.first, group.record.time) == (3, NOON - DAY, NOON + 5)
    assert found(full, same=("driver", "GPU driver", text))[0] == 3
    assert store.grouped(full.folder, store.Search("dpm"), 1).different == 2


def test_a_line_that_was_cut_off_does_not_spoil_the_next(full):
    text = full.folder / "2026-12-27.jsonl"
    with text.open("ab") as out:
        out.write(b'{"time": "2026-12-27T12:0')                         # the power went
    full.add([Record(NOON + 9, INFO, "driver", "GPU driver", "after the power loss")])
    assert found(full, "power loss")[0] == 1 and found(full)[0] == 7


def test_a_write_that_fails_leaves_nothing(full, monkeypatch):
    text = full.folder / "2026-12-27.jsonl"
    before = text.read_bytes()

    def fails(_number):
        raise OSError("the disk is full")
    monkeypatch.setattr(store.os, "fsync", fails)
    with pytest.raises(OSError, match="full"):
        full.add([Record(NOON + 9, INFO, "driver", "GPU driver", "half of it")])
    assert text.read_bytes() == before


def test_the_index_catches_up_and_a_broken_one_is_made_again(full):
    text, index = full.folder / "2026-12-27.jsonl", full.folder / "2026-12-27.db"
    with text.open("a", encoding="utf-8") as out:                       # in the text and not in the index: a crash between
        out.write(to_json(Record(NOON + 9, INFO, "driver", "GPU driver", "only in the text")) + "\n")
    full.index("2026-12-27")
    assert found(full, "only in the text")[0] == 1
    index.write_bytes(b"this is no database" * 100)
    assert found(full, "only in the text")[0] == 0                      # a search never stops on it
    full.index("2026-12-27")
    assert found(full)[0] == 7 and store.totals(full.folder).lines == 7


def test_a_reader_changes_nothing(full):
    base = store._open(full.folder / "2026-12-27.db")
    with pytest.raises(sqlite3.OperationalError):
        base.execute("DELETE FROM lines")
    base.close()


def test_old_days_go_and_today_stays(full):
    full.count("2026-12-26", "time,cpu_load", "x,1")
    today = date(2026, 12, 27)
    assert full.tidy(1, today) == [] and full.tidy(4, today) == []
    assert full.tidy(1, date(2027, 1, 3)) == ["2026-12-26"]
    assert store.days(full.folder) == ["2026-12-27"] and not (full.folder / "2026-12-26.csv").exists()
    full.add([Record(NOON - DAY, INFO, "system", "User32", "again")])
    assert full.tidy(4, today, largest=1) == ["2026-12-26"] and store.days(full.folder) == ["2026-12-27"]
    full.purge()
    assert list(full.folder.iterdir()) == []
