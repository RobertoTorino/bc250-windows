# SPDX-License-Identifier: GPL-3.0-or-later
"""What the service does with its sources, with a clock and sources of the test."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from types import SimpleNamespace

import pytest

from logwatch_manager import APP_ID, ROOT, ignored, options, store
from logwatch_manager.records import CRITICAL, ERROR, INFO, Record
from logwatch_manager.recorder import DRIVER_TEST, EVERY, Recorder

NOW = datetime(2026, 12, 27, 12).timestamp()


class Fake:
    def __init__(self, key, board):
        self.key, self.board = key, board
        board.opened.append(key)

    def poll(self, now):
        self.board.polled.append(self.key)
        found = self.board.lines.pop(self.key, [])
        if isinstance(found, Exception):
            raise found
        return found

    def close(self):
        self.board.closed.append(self.key)


@pytest.fixture
def board(tmp_path):
    made = SimpleNamespace(home=tmp_path / "home", ini=tmp_path / "app.ini", days=tmp_path / "days", state=tmp_path / "state.json",
                           lines={}, opened=[], polled=[], closed=[], told=[], versions={"Windows": "26300.1", "BIOS": "P5.00"})
    made.home.mkdir()

    def recorder():
        makers = {key: (lambda _m, _o, key=key: Fake(key, made)) for key in ("driver", "sbl", "system", "apps", "reports", "network")}
        return Recorder(made.days, made.state, made.home, made.ini, makers, lambda _home: dict(made.versions),
                        lambda: made.told.append(1))
    made.recorder = recorder
    made.texts = lambda: [r.text for r in reversed(store.last(made.days, 100))]
    return made


def line(level=INFO, source="driver", time=NOW, finding=""):
    return Record(time, level, source, "GPU driver", "a line", finding)


def test_each_source_has_its_turn(board):
    recorder = board.recorder()
    recorder.start(NOW)
    assert 0 < recorder.step(NOW) <= EVERY["system"]
    assert sorted(board.polled) == ["apps", "driver", "network", "reports", "sbl", "system"]
    board.polled.clear()
    recorder.step(NOW + 2)
    assert board.polled == ["system"]
    recorder.step(NOW + 10)
    assert "sbl" not in board.polled and {"driver", "apps", "network"} <= set(board.polled)     # the start log once


def test_the_first_lines_say_what_changed_and_what_was_cut_off(board):
    first = board.recorder()
    first.start(NOW)
    first.step(NOW + 30)
    board.versions["BIOS"] = "P5.01"
    second = board.recorder()                                           # no stop(): the board froze
    second.start(NOW + 600)
    texts = " ".join(board.texts())
    assert "Its last sign was at 27-12-2026 12:00:30" in texts and "BIOS P5.00 became P5.01" in texts
    second.stop(NOW + 700, "it was turned off")
    board.recorder().start(NOW + 800)
    assert sum("cut off" in text for text in board.texts()) == 1
    assert [r.finding for r in store.findings(board.days)] == ["The recording was cut off"]


def test_without_full_only_what_went_wrong_is_kept(board):
    board.ini.write_text("[General]\nfull=false\nnetwork=false\nweeks=2\n")
    recorder = board.recorder()
    board.lines["driver"] = [line(), line(ERROR)]
    recorder.step(NOW)
    assert store.totals(board.days).levels == [0, 0, 1, 0] and "network" not in board.opened


def test_a_changed_setting_works_at_once(board):
    recorder = board.recorder()
    recorder.step(NOW)
    board.ini.write_text("[General]\ndriver=false\n")
    recorder.changed(NOW + 1)
    board.polled.clear()
    board.lines["system"] = [line(source="driver"), line(source="system")]
    recorder.step(NOW + 2)
    assert "driver" not in board.polled and "driver" in board.closed
    assert any("6 of 7 logs" in text for text in board.texts())
    assert store.search(board.days, store.Search(sources=frozenset({"driver"}))).total == 0


def test_a_source_that_fails_says_so_once_and_the_others_go_on(board):
    recorder = board.recorder()
    for turn in range(3):
        board.lines.update(driver=OSError("gone"), apps=[line(source="apps")])
        recorder.step(NOW + 61 * turn)
    assert sum("could not be read" in text for text in board.texts()) == 1 and board.texts().count("a line") == 3


def test_a_benchmark_series_gets_the_lightest_state(board):
    recorder = board.recorder()
    recorder.step(NOW)
    mark = board.home / "bc250-windows-suite" / "win-game-benchmark" / "ready.json"
    mark.parent.mkdir(parents=True)
    mark.write_text("{}")
    import os
    os.utime(mark, (NOW, NOW))
    recorder.step(NOW + 10)
    board.polled.clear()
    for second in range(12, 60, 2):
        recorder.step(NOW + second)
    assert set(board.polled) == {"system"} and {"apps", "network"} <= set(board.closed)
    mark.unlink()
    recorder.step(NOW + 80)
    assert "network" in board.polled
    assert sum("series" in text for text in board.texts()) == 2


def test_during_a_driver_test_only_the_log_check_waits(board):
    recorder = board.recorder()
    recorder.makers = {**recorder.makers, "log check": lambda _m, _o: Fake("log check", board)}
    recorder.step(NOW)
    assert "log check" in board.polled
    mark = board.home.joinpath("bc250-windows-suite", *DRIVER_TEST)
    mark.parent.mkdir(parents=True)
    mark.write_text("")
    import os
    os.utime(mark, (NOW, NOW))
    recorder.step(NOW + 10)
    board.polled.clear()
    for second in range(12, 90, 2):
        recorder.step(NOW + second)
    assert "log check" not in board.polled and {"driver", "system", "apps", "network"} <= set(board.polled)


def test_a_message_only_for_news(board):
    recorder = board.recorder()
    board.lines["reports"] = [line(CRITICAL, "system", NOW - 6 * 86400, "Blue screen")]
    recorder.step(NOW)
    assert board.told == []
    board.lines["system"] = [line(CRITICAL, "system", NOW - 30, "The board stopped")]
    recorder.step(NOW + 2)
    assert board.told == [1]


def test_an_ignored_line_is_not_recorded_and_counted(board):
    listed, counted = ignored.beside(board.ini), board.state.with_name("skipped.json")
    entry = ignored.entry(line(ERROR), ignored.KNOWN, NOW)
    recorder = board.recorder()
    ignored.write(listed, [entry])
    recorder.changed(NOW)
    other = Record(NOW, ERROR, "driver", "GPU driver", "a line with another code")
    board.lines["driver"] = [line(ERROR, time=NOW + 1), line(CRITICAL, time=NOW + 2), other]
    recorder.step(NOW + 3)
    assert "a line" not in board.texts() and other.text in board.texts() and board.told == []
    assert any("1 line ignored" in text for text in board.texts())
    recorder.stop(NOW + 4, "it was turned off")
    assert ignored.read_skipped(counted) == {entry.key: 2}
    again = board.recorder()                                            # the count goes on after a start
    again.start(NOW + 5)
    board.lines["driver"] = [line(ERROR)]
    again.step(NOW + 20)
    assert ignored.read_skipped(counted) == {entry.key: 3}
    ignored.write(listed, [])
    again.changed(NOW + 30)
    board.lines["driver"] = [line(ERROR)]
    again.step(NOW + 31)
    assert "a line" in board.texts() and ignored.read_skipped(counted) == {}


def test_what_the_disk_does_not_take_waits(board, monkeypatch):
    recorder = board.recorder()
    recorder.step(NOW)
    board.lines["system"] = [line(CRITICAL, "system", NOW + 1, "The board stopped")]
    real = recorder.store.write

    def full(_day, _records):
        raise OSError("the disk is full")
    monkeypatch.setattr(recorder.store, "write", full)
    saved = json.loads(board.state.read_text())["alive"]
    for later in (2, 32, 62):                                           # also a look without a new line is no good one
        with pytest.raises(OSError, match="full"):
            recorder.step(NOW + later)
    assert json.loads(board.state.read_text())["alive"] == saved and board.told == []
    monkeypatch.setattr(recorder.store, "write", real)
    recorder.step(NOW + 92)
    assert board.texts().count("a line") == 1 and board.told == [1] and recorder.waiting == {}


def test_an_index_that_fails_is_made_later(board, monkeypatch):
    recorder = board.recorder()
    recorder.step(NOW)
    board.lines["system"] = [line(source="system")]
    real = recorder.store.index
    monkeypatch.setattr(recorder.store, "index", lambda _day: (_ for _ in ()).throw(OSError("busy")))
    for later in (2, 32):
        with pytest.raises(OSError, match="busy"):
            recorder.step(NOW + later)
    monkeypatch.setattr(recorder.store, "index", real)
    recorder.step(NOW + 62)
    assert board.texts().count("a line") == 1


def test_a_list_that_is_not_ours_ignores_nothing(tmp_path):
    path = tmp_path / "x-ignored.json"
    good = ignored.entry(line(), ignored.FALSE, NOW)
    for text in ("{", "{}", "[1, {}]", '[{"since": 1, "why": "x", "level": 0, "source": "driver", "name": "a", "text": "b"}]'):
        path.write_text(text)
        assert ignored.read(path) == []
    ignored.write(path, [good])
    assert ignored.read(path) == [good] and ignored.read(tmp_path / "none") == []


def test_purge_and_what_is_too_old(board):
    recorder = board.recorder()
    board.lines["reports"] = [line(time=NOW - 40 * 86400), line(source="system")]
    recorder.step(NOW)
    assert store.totals(board.days).lines == 1
    recorder.purge(NOW + 1)
    assert board.texts() == ["Logwatch | INFO | Logwatch Service | All logs were purged."]


def test_a_broken_state_is_no_reason_to_stop(board):
    board.state.write_text("{")
    recorder = board.recorder()
    recorder.start(NOW)
    assert json.loads(board.state.read_text())["alive"] == NOW


def test_the_options_take_only_what_they_know(tmp_path):
    ini = tmp_path / "x.ini"
    assert options.read(ini) == options.Options()
    ini.write_text("[General]\nweeks=900\nfull=perhaps\nhome=C:\\\\Windows\nsbl=false\nnotify=false\n")
    read = options.read(ini)
    assert read.weeks == 4 and read.full and not read.notify and "sbl" not in read.sources and len(read.sources) == 6


def test_the_service_needs_no_qt():
    """The service runs all the time: Qt would cost memory for nothing."""
    code = ("import sys; sys.modules['PyQt6'] = None; import logwatch_manager.service, logwatch_manager.recorder, "
            "bc250_core.sensors, bc250_core.processes; print('fine')")
    paths = [str(ROOT), str(ROOT.parents[1] / "core")]
    done = subprocess.run([sys.executable, "-c", f"import sys; sys.path[:0] = {paths!r}; {code}"], capture_output=True, text=True)
    assert done.stdout.strip() == "fine", done.stderr
    assert APP_ID == "win-logwatch"
