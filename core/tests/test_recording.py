# SPDX-License-Identifier: GPL-3.0-or-later
"""recording: ffmpeg found on the PATH and asked what it can read, the window's place, the sound's format, the
video's name and the ffmpeg lines, and a recording started and stopped, with fake programs (never the real ffmpeg, a
window or a sound output). Other machines' setups too: no ffmpeg, an ffmpeg without gdigrab, a window on a monitor
left of or above the main one."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import pytest

from bc250_core import recording
from bc250_core.recording import Region, SoundFormat

# ffmpeg -hide_banner -devices of a full build, and of a build without the Windows inputs
DEVICES = """Devices:
 D. = Demuxing supported
 .E = Muxing supported
 ---
  E caca            caca (color ASCII art) output device
 D  dshow           DirectShow capture
 D  gdigrab         GDI API Windows frame grabber
 D  lavfi           Libavfilter virtual input device
 DE sdl             SDL output device
"""
DEVICES_WITHOUT = """Devices:
 D. = Demuxing supported
 .E = Muxing supported
 ---
 D  lavfi           Libavfilter virtual input device
"""


def _run(stdout: str = "", code: int = 0, calls: list | None = None):
    def run(command, **kwargs):
        if calls is not None:
            calls.append(command)
        return subprocess.CompletedProcess(command, code, stdout=stdout, stderr="")
    return run


def test_ffmpeg_is_the_one_on_the_path():
    assert recording.find_ffmpeg(lambda name: "D:\\tools\\ffmpeg.exe") == "D:\\tools\\ffmpeg.exe"
    with pytest.raises(recording.RecordingError, match="ffmpeg is not installed"):
        recording.find_ffmpeg(lambda name: None)


def test_what_ffmpeg_can_read_is_asked_of_ffmpeg():
    calls: list = []
    assert recording.devices("ffmpeg", _run(DEVICES, calls=calls)) == {"dshow", "gdigrab", "lavfi", "sdl"}
    assert calls == [["ffmpeg", "-hide_banner", "-devices"]]
    assert recording.devices("ffmpeg", _run(DEVICES_WITHOUT)) == {"lavfi"}

    def missing(command, **kwargs):
        raise FileNotFoundError(command[0])
    assert recording.devices("ffmpeg", missing) == set()


def test_the_grabber_needs_gdigrab():
    which = lambda name: "ffmpeg.exe"   # noqa: E731
    assert recording.grabber(which, _run(DEVICES)) == "ffmpeg.exe"
    with pytest.raises(recording.RecordingError, match="no gdigrab"):
        recording.grabber(which, _run(DEVICES_WITHOUT))
    with pytest.raises(recording.RecordingError, match="not installed"):
        recording.grabber(lambda name: None, _run(DEVICES))


def test_the_file_name():
    when = time.strptime("01-12-2026 01:41:07", "%d-%m-%Y %H:%M:%S")
    assert recording.file_name("Halo 3", when) == "Halo 3 01-12-2026 01.41.07.mkv"
    assert recording.file_name('A: "B"/C?', when, ".png") == "A B C 01-12-2026 01.41.07.png"
    assert recording.file_name("...", when).startswith("Game ")


def test_the_lines_for_a_window_on_any_monitor():
    left_above = Region(-1920, -1080, 1280, 720)                # a monitor left of and above the main one
    line = recording.command("ffmpeg", left_above, Path("v.mkv"), SoundFormat("f32le", 48000, 2), r"\\.\pipe\s", 60)
    assert line[line.index("-offset_x") + 1] == "-1920" and line[line.index("-offset_y") + 1] == "-1080"
    assert line[line.index("-video_size") + 1] == "1280x720" and line[line.index("-framerate") + 1] == "60"
    assert line[line.index("-f") + 1] == "gdigrab" and "desktop" in line and "-draw_mouse" in line
    sound = line.index("f32le") - 1
    assert line[sound:sound + 6] == ["-f", "f32le", "-ar", "48000", "-ac", "2"]
    assert line[line.index("-i", sound) + 1] == r"\\.\pipe\s"
    assert "-c:a" in line and line[-1] == "v.mkv" and "libx264" in line
    silent = recording.command("ffmpeg", Region(0, 0, 640, 360), Path("v.mkv"))
    assert "-c:a" not in silent and silent.count("-i") == 1
    shot = recording.screenshot_command("ffmpeg", Region(10, 20, 30, 40), Path("p.png"))
    assert shot[-1] == "p.png" and "-framerate" not in shot and shot[shot.index("-frames:v") + 1] == "1"


def test_the_sound_format_windows_mixes_in():
    assert recording.sound_format(3, 32, 48000, 2) == SoundFormat("f32le", 48000, 2)
    floating = "00000003-0000-0010-8000-00aa00389b71"
    assert recording.sound_format(0xFFFE, 32, 44100, 6, floating) == SoundFormat("f32le", 44100, 6)
    assert recording.sound_format(0xFFFE, 24, 96000, 2, "00000001-0000-0010-8000-00aa00389b71") == \
        SoundFormat("s24le", 96000, 2)
    assert recording.sound_format(1, 16, 48000, 2) == SoundFormat("s16le", 48000, 2)
    assert recording.sound_format(1, 8, 48000, 2) is None
    assert SoundFormat("s24le", 48000, 2).frame_bytes == 6 and SoundFormat("f32le", 48000, 2).frame_bytes == 8


def test_the_largest_window_of_the_emulator():
    regions = {1: Region(0, 0, 200, 100), 2: Region(-1280, 0, 1280, 720), 3: None}
    assert recording.find_region(7, lambda pid: [1, 2, 3], regions.get) == Region(-1280, 0, 1280, 720)
    assert recording.find_region(7, lambda pid: [], regions.get) is None
    assert recording.find_region(7, lambda pid: [3], regions.get) is None              # minimized


def test_the_users_folders_as_windows_has_them(tmp_path, monkeypatch):
    monkeypatch.setattr(recording.Path, "home", lambda: tmp_path)
    assert recording.videos_home(lambda guid: Path("E:/Films")) == Path("E:/Films")      # moved to another drive
    assert recording.videos_home(lambda guid: None) == tmp_path / "Videos"
    assert recording.pictures_home(lambda guid: None) == tmp_path / "Pictures"


def test_a_screenshot(tmp_path):
    calls: list = []

    def run(command, **kwargs):
        calls.append(command)
        if "-devices" in command:
            return subprocess.CompletedProcess(command, 0, stdout=DEVICES, stderr="")
        Path(command[-1]).write_bytes(b"png")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")
    path = tmp_path / "Pictures" / "a.png"
    recording.screenshot(Region(0, 0, 10, 10), path, lambda name: "ffmpeg", run)
    assert path.read_bytes() == b"png" and calls[-1][-1] == str(path)

    def fails(command, **kwargs):
        if "-devices" in command:
            return subprocess.CompletedProcess(command, 0, stdout=DEVICES, stderr="")
        return subprocess.CompletedProcess(command, 1, stdout="", stderr="first\nCould not grab\n")
    with pytest.raises(recording.RecordingError, match="Could not grab"):
        recording.screenshot(Region(0, 0, 10, 10), tmp_path / "b.png", lambda name: "ffmpeg", fails)


class FakeProcess:
    def __init__(self, ends_on_q: bool = True, code: int = 0):
        self.ends_on_q, self.code = ends_on_q, code
        self.returncode = None
        self.written = b""
        self.killed = False
        self.stdin = self

    def write(self, data):
        self.written += data
        if self.ends_on_q and b"q" in data:
            self.returncode = self.code

    def flush(self):
        pass

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        if self.returncode is None:
            raise subprocess.TimeoutExpired("ffmpeg", timeout)
        return self.returncode

    def kill(self):
        self.killed = True
        self.returncode = 1


class FakeLoopback:
    def __init__(self, fails=False):
        self.fails, self.stopped, self.writer = fails, False, None

    def open(self):
        if self.fails:
            raise OSError("no output")
        return SoundFormat("f32le", 48000, 2)

    def start(self, write):
        self.writer = write

    def stop(self):
        self.stopped = True


class FakePipe:
    def __init__(self, name):
        self.name, self.closed = name, False

    def connect(self):
        return True

    def write(self, data):
        return True

    def close(self):
        self.closed = True


def _recording(tmp_path, process, loopback, devices=DEVICES):
    started = []

    def popen(line, **kwargs):
        started.append(line)
        Path(line[-1]).write_bytes(b"video")
        return process

    def run(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout=devices, stderr="")
    taken = recording.Recording(Region(0, 0, 640, 360), tmp_path / "Videos" / "a.mkv", tmp_path / "log" / "r.log",
                                "A", 30, which=lambda name: "ffmpeg", run=run, popen=popen,
                                loopback=lambda: loopback, pipe=FakePipe)
    return taken, started


def test_a_recording_with_sound_stops_on_q(tmp_path):
    process, loopback = FakeProcess(), FakeLoopback()
    taken, started = _recording(tmp_path, process, loopback)
    taken.start()
    assert taken.sound and taken.running() and started[0][-1] == str(tmp_path / "Videos" / "a.mkv")
    assert any(word.startswith("\\\\.\\pipe\\bc250-recording-") for word in started[0])
    deadline = time.monotonic() + 5
    while loopback.writer is None and time.monotonic() < deadline:        # the pipe is connected in a thread
        time.sleep(0.01)
    assert loopback.writer is not None
    assert taken.stop() == 0 and process.written == b"q" and loopback.stopped and not process.killed


def test_a_recording_without_sound_where_it_cannot_be_read(tmp_path):
    process = FakeProcess()
    taken, started = _recording(tmp_path, process, FakeLoopback(fails=True))
    taken.start()
    assert not taken.sound and "-c:a" not in started[0]
    assert taken.stop() == 0


def test_an_ffmpeg_that_does_not_close_is_ended_and_its_video_repaired(tmp_path):
    process = FakeProcess(ends_on_q=False)
    taken, _started = _recording(tmp_path, process, FakeLoopback(fails=True))
    repaired = []
    taken.start()
    taken.run = lambda command, **kwargs: (repaired.append(command), Path(command[-1]).write_bytes(b"fixed"),
                                           subprocess.CompletedProcess(command, 0, "", ""))[-1]
    assert taken.stop(wait=0) is None and process.killed
    assert repaired and repaired[0][-3:-1] == ["-f", "matroska"] and taken.path.read_bytes() == b"fixed"


@pytest.mark.parametrize("code, mended", [(0, False), (255, False), (1, True), (0xC000013A, True)])
def test_a_video_is_repaired_only_when_ffmpeg_did_not_close_it(tmp_path, code, mended):
    process = FakeProcess()
    taken, _started = _recording(tmp_path, process, FakeLoopback(fails=True))
    taken.start()
    process.returncode = code                                   # ended by itself, or from outside
    taken.run = lambda command, **kwargs: (Path(command[-1]).write_bytes(b"fixed"),
                                           subprocess.CompletedProcess(command, 0, "", ""))[-1]
    assert taken.stop() == code and taken.path.read_bytes() == (b"fixed" if mended else b"video")


def test_no_recording_without_gdigrab(tmp_path):
    taken, started = _recording(tmp_path, FakeProcess(), FakeLoopback(), devices=DEVICES_WITHOUT)
    with pytest.raises(recording.RecordingError, match="gdigrab"):
        taken.start()
    assert not started


def test_what_ffmpeg_said_last(tmp_path):
    log = tmp_path / "r.log"
    log.write_text("one\nCould not find window\n\n")
    taken = recording.Recording(Region(0, 0, 1, 1), tmp_path / "a.mkv", log)
    assert taken.said() == "Could not find window"
    assert recording.Recording(Region(0, 0, 1, 1), tmp_path / "a.mkv", tmp_path / "none.log").said() == ""


def test_a_burst_is_one_ffmpeg_for_all_its_pictures(tmp_path):
    """Ten pictures, three a second, numbered from 01; a percent sign of the game's title stays one."""
    path = tmp_path / "Pictures" / "100% Game 01-01-2027 14.00.00.png"
    pattern = recording.burst_pattern(path)
    assert pattern.endswith("100%% Game 01-01-2027 14.00.00 %02d.png")
    line = recording.burst_command("ffmpeg", recording.Region(0, 0, 1920, 1080), pattern)
    assert line[line.index("-framerate") + 1] == "3" and line[line.index("-frames:v") + 1] == "10"
    assert line[-3:] == ["-start_number", "1", pattern] and "-draw_mouse" in line and "-update" not in line
    started = []

    class Process:
        def __init__(self, command, **_options):
            started.append(command)
            self.code = None

        def poll(self):
            return self.code

        def terminate(self):
            self.code = 1

        def wait(self, _timeout):
            return self.code

    def run(command, **_options):
        return type("Done", (), {"stdout": " D  gdigrab   GDI API Windows frame grabber", "returncode": 0})()
    burst = recording.Burst(recording.Region(0, 0, 1920, 1080), path, which=lambda name: "ffmpeg", run=run, popen=Process)
    assert not burst.running() and burst.pictures() == []
    burst.start()
    assert burst.running() and started[0] == line and path.parent.is_dir()
    for number in (1, 2, 4):
        (path.parent / f"100% Game 01-01-2027 14.00.00 {number:02d}.png").write_bytes(b"png")
    burst.stop()
    assert not burst.running() and [picture.name[-6:] for picture in burst.pictures()] == ["01.png", "02.png", "04.png"]
