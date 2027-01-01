# SPDX-License-Identifier: GPL-3.0-or-later
"""recorder: the play mode's keys, a recording started and stopped by them, a screenshot, and what is said, with a
fake keyboard, window, recording and notice (never RegisterHotKey's real keys, ffmpeg or a banner on the screen)."""

from __future__ import annotations

from pathlib import Path

from bc250_core import recorder, recording
from bc250_core.recording import Region

REGION = Region(-1280, 0, 1280, 720)


class FakeKeys:
    def __init__(self, refused=()):
        self.refused = list(refused)
        self.queue: list[str] = []
        self.closed = False

    def pressed(self):
        found, self.queue = self.queue, []
        return found

    def close(self):
        self.closed = True


class FakeRecording:
    def __init__(self, region, path, log, title, fps, fails=False, dies=False, code=0):
        self.region, self.path, self.title, self.fps = region, path, title, fps
        self.fails, self.dies, self.code = fails, dies, code
        self.words = "Could not grab"
        self.sound = True
        self.on = False
        self.stopped = False

    def start(self):
        if self.fails:
            raise recording.RecordingError("ffmpeg is not installed.")
        self.on = not self.dies
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_bytes(b"video")

    def running(self):
        return self.on

    def stop(self, wait=10):
        self.on, self.stopped = False, True
        return self.code

    def said(self):
        return self.words


def _recorder(tmp_path, keys=None, region=REGION, **kwargs):
    said, lines, made = [], [], []
    keys = keys or FakeKeys()

    def record(*args):
        made.append(FakeRecording(*args, **kwargs))
        return made[-1]
    taken = recorder.Recorder("win-test", "Halo 3", log=lines.append, keys=lambda: keys,
                              say=lambda ok, title, text: said.append((ok, title, text)),
                              region=lambda pid: region, record=record,
                              shot=lambda region, path: (path.parent.mkdir(parents=True), path.write_bytes(b"png")),
                              videos=lambda: tmp_path / "Videos", pictures=lambda: tmp_path / "Pictures",
                              sleep=lambda seconds: None)
    return taken, keys, said, lines, made


def test_the_keys_and_the_lines_the_window_shows():
    assert list(recorder.KEYS) == ["Alt+F8", "Alt+F9", "Alt+F10", "Alt+F11", "Alt+F7"]
    assert list(recorder.KEYS.values()) == [0x77, 0x78, 0x79, 0x7A, 0x76]  # VK_F8 to VK_F11, then VK_F7
    assert recorder.RECORD_KEYS == "Alt+F8 = 30 fps. Alt+F9 = 60 fps. Alt+F10 = Stop."
    assert recorder.SHOT_KEYS == "Alt+F11. Alt+F7 = 10 in a row."


def test_f8_records_and_f10_saves(tmp_path):
    taken, keys, said, lines, made = _recorder(tmp_path)
    taken.begin()
    keys.queue = ["Alt+F8"]
    taken.tick(1, 0.0)
    assert made[0].fps == 30 and made[0].region == REGION and made[0].path.parent == tmp_path / "Videos"
    assert made[0].path.name.startswith("Halo 3 ") and said[-1][:2] == (True, "Recording started")
    keys.queue = ["Alt+F9"]                                                         # one at a time
    taken.tick(1, 0.1)
    assert said[-1][0] is False and "already runs" in said[-1][2] and len(made) == 1
    keys.queue = ["Alt+F10"]
    taken.tick(1, 0.2)
    assert made[0].stopped and said[-1][:2] == (True, "Recording saved")
    keys.queue = ["Alt+F10"]
    taken.tick(1, 0.3)
    assert said[-1] == (False, "Recording", "No recording is running.")
    assert all(line.startswith("Recording: ") for line in lines)


def test_f9_records_at_60(tmp_path):
    taken, keys, said, _lines, made = _recorder(tmp_path)
    taken.begin()
    keys.queue = ["Alt+F9"]
    taken.tick(1, 0.0)
    assert made[0].fps == 60 and "60 frames a second" in said[-1][2]


def test_f11_saves_a_screenshot(tmp_path):
    taken, keys, said, _lines, _made = _recorder(tmp_path)
    taken.begin()
    keys.queue = ["Alt+F11"]
    taken.tick(1, 0.0)
    shots = list((tmp_path / "Pictures").glob("Halo 3 *.png"))
    assert len(shots) == 1 and said[-1][:2] == (True, "Screenshot saved")


class FakeBurst:
    def __init__(self, region, path, fails=False, saves=recording.BURST):
        self.region, self.path, self.fails, self.saves = region, path, fails, saves
        self.on = self.stopped = False

    def start(self):
        if self.fails:
            raise recording.RecordingError("ffmpeg is not installed.")
        self.on = True

    def running(self):
        return self.on

    def stop(self):
        self.on, self.stopped = False, True

    def pictures(self):
        return [self.path.with_name(f"{self.path.stem} {n:02d}.png") for n in range(1, self.saves + 1)]


def test_f7_saves_a_burst_and_says_it_when_it_is_done(tmp_path):
    """Nothing is said over the game while the burst runs: the notice would be in its pictures."""
    taken, keys, said, lines, _made = _recorder(tmp_path)
    bursts = []
    taken.burst = lambda region, path: bursts.append(FakeBurst(region, path)) or bursts[-1]
    taken.begin()
    keys.queue = ["Alt+F7"]
    taken.tick(1, 0.0)
    assert bursts[0].region == REGION and bursts[0].path.parent == tmp_path / "Pictures" and not said
    assert lines[-1] == "Recording: A burst of 10 screenshots of Halo 3 started."
    keys.queue = ["Alt+F7"]                                                         # one at a time
    taken.tick(1, 0.1)
    assert said[-1] == (False, "Screenshots", "A burst of screenshots already runs.") and len(bursts) == 1
    bursts[0].on = False
    taken.tick(1, 3.5)
    assert said[-1][:2] == (True, "Screenshots saved") and said[-1][2].startswith("10 screenshots were saved")
    assert taken.bursting is None


def test_a_burst_that_saved_nothing_and_one_the_game_ended(tmp_path):
    taken, keys, said, lines, _made = _recorder(tmp_path)
    taken.burst = lambda region, path: FakeBurst(region, path, fails=True)
    taken.begin()
    keys.queue = ["Alt+F7"]
    taken.tick(1, 0.0)
    assert said[-1][:2] == (False, "Screenshots") and "ffmpeg is not installed" in said[-1][2]
    empty = FakeBurst(REGION, tmp_path / "x.png", saves=0)
    taken.burst = lambda region, path: empty
    keys.queue = ["Alt+F7"]
    taken.tick(1, 1.0)
    empty.on = False
    taken.tick(1, 5.0)
    assert said[-1] == (False, "Screenshots", "The screenshots were not saved. ffmpeg saved no picture.")
    cut = FakeBurst(REGION, tmp_path / "y.png", saves=4)
    taken.burst = lambda region, path: cut
    keys.queue = ["Alt+F7"]
    taken.tick(1, 6.0)
    taken.close()
    assert cut.stopped and lines[-1] == "Recording: the game ended. 4 screenshots of the burst were saved."


def test_no_window_no_recording(tmp_path):
    taken, keys, said, _lines, made = _recorder(tmp_path, region=None)
    taken.begin()
    keys.queue = ["Alt+F8", "Alt+F11"]
    taken.tick(1, 0.0)
    assert not made and [s[2] for s in said] == [recorder.NO_WINDOW, recorder.NO_WINDOW]


def test_without_ffmpeg_it_says_so(tmp_path):
    taken, keys, said, _lines, _made = _recorder(tmp_path, fails=True)
    taken.begin()
    keys.queue = ["Alt+F8"]
    taken.tick(1, 0.0)
    assert said[-1] == (False, "Recording", "The recording was not started. ffmpeg is not installed.")


def test_a_recording_that_stops_at_once_says_what_ffmpeg_said(tmp_path):
    taken, keys, said, _lines, _made = _recorder(tmp_path, dies=True)
    taken.begin()
    keys.queue = ["Alt+F8"]
    taken.tick(1, 0.0)
    assert said[-1][2] == "The recording stopped at once. ffmpeg said: Could not grab"


def _ended_from_outside(tmp_path, code, words=""):
    taken, keys, said, lines, made = _recorder(tmp_path, code=code)
    taken.begin()
    keys.queue = ["Alt+F8"]
    taken.tick(1, 0.0)
    made[0].on, made[0].words = False, words
    return taken, said, lines, made[0]


def test_a_recording_cut_off_from_outside_names_its_video(tmp_path):
    taken, said, lines, made = _ended_from_outside(tmp_path, 1)
    taken.tick(1, 0.1)
    assert said[-1] == (False, "Recording cut off", "The recording was cut off. The video up to that moment was saved "
                                                    f"as {made.path.name}.")
    assert "Recording: ffmpeg ended with exit code 1." in lines
    taken.tick(1, 0.2)
    assert len(said) == 2                                       # said once


def test_a_recording_that_closed_its_video_by_itself(tmp_path):
    for code in recording.CLOSED:
        taken, said, _lines, made = _ended_from_outside(tmp_path, code)
        taken.tick(1, 0.1)
        assert said[-1][1:] == ("Recording", "The recording ended by itself. The video was saved as "
                                             f"{made.path.name}.")


def test_a_recording_that_ended_without_a_video(tmp_path):
    taken, said, _lines, made = _ended_from_outside(tmp_path, 1, "No space left")
    made.path.unlink()
    taken.tick(1, 0.1)
    assert said[-1][1:] == ("Recording", "The recording ended by itself. ffmpeg said: No space left")


def test_the_game_ending_saves_the_recording_and_lets_go_of_the_keys(tmp_path):
    keys = FakeKeys(refused=["Alt+F11"])
    taken, keys, _said, lines, made = _recorder(tmp_path, keys=keys)
    taken.begin()
    assert lines == ["Recording: Alt+F11 is held by another program, so it does nothing here."]
    keys.queue = ["Alt+F8"]
    taken.tick(1, 0.0)
    taken.close()
    assert made[0].stopped and keys.closed and lines[-1].startswith("Recording: the game ended. The recording was "
                                                                    "saved as")


def test_keys_another_program_holds_are_refused():
    class User32:
        def __init__(self):
            self.registered, self.unregistered = [], []

        def RegisterHotKey(self, hwnd, number, modifiers, code):  # noqa: N802 (Windows' name)
            self.registered.append((number, modifiers, code))
            return code != 0x7A                                 # Alt+F11 is someone else's

        def UnregisterHotKey(self, hwnd, number):  # noqa: N802
            self.unregistered.append(number)
    user32 = User32()
    keys = recorder.Keys(user32)
    assert [r[2] for r in user32.registered] == [0x77, 0x78, 0x79, 0x7A, 0x76]
    assert all(r[1] == recorder.MOD_ALT | recorder.MOD_NOREPEAT for r in user32.registered)   # always with Alt
    assert keys.refused == ["Alt+F11"] and sorted(keys.held.values()) == ["Alt+F10", "Alt+F7", "Alt+F8", "Alt+F9"]
    keys.close()
    assert sorted(user32.unregistered) == [1, 2, 3, 5] and not keys.held


def test_the_recording_log_sits_beside_the_apps_log(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    taken = recorder.Recorder("win-test", "A")
    assert taken.log_file() == Path(tmp_path) / "bc250-windows-suite" / "win-test" / "recording.log"
