# SPDX-License-Identifier: GPL-3.0-or-later
"""The recording keys of a game, in an emulator manager's play mode and in Win Game Loader's session (owner, 01-12-2026: hotkeys, because an open window takes
memory the game needs; 02-12-2026: every emulator manager, with one set of keys for all of them; 07-12-2026: with
Alt, so a game keeps its own F-keys):

    Alt+F8   record the game at 30 frames a second
    Alt+F9   the same at 60 frames a second, for about twice the CPU time
    Alt+F10  stop and save the video
    Alt+F11  save a picture of the game
    Alt+F7   save ten pictures of the game in a row, three a second (owner, 01-01-2027)

The play mode (core's play.run) starts every game of the app: its Steam shortcut and Start game. While the game runs
it holds the keys through Windows' RegisterHotKey, which needs no administrator, and lets them go when the game ends.
A key another program holds is left to it, and the log says so. The picture is the emulator's window (recording.py),
found by the emulator's process. The video goes to the Videos folder, named after the game's title, the date and the
time, and stops with Alt+F10 or when the game ends. A screenshot goes to the Pictures folder, named the same way, with or
without a recording. A burst says nothing over the game until it is done, so no notice is in its pictures. What
happened is said in a notice over the game (core's notice.Banner) and in the app's log."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from . import applog, recording
from .platform import private

START_WAIT = 1.5                        # s after the start before it is said: an ffmpeg that fails does so at once
NO_WINDOW = "The game's window was not found on the screen. It may be minimized."
# The keys, as Windows numbers them (VK_F8 to VK_F11, each with Alt), and the two lines an app's window shows for them
# under Installed version (owner, 02-12-2026)
KEY_START, KEY_START_HIGH, KEY_STOP, KEY_SHOT, KEY_BURST = "Alt+F8", "Alt+F9", "Alt+F10", "Alt+F11", "Alt+F7"
KEYS = {KEY_START: 0x77, KEY_START_HIGH: 0x78, KEY_STOP: 0x79, KEY_SHOT: 0x7A, KEY_BURST: 0x76}
RECORD_KEYS = (f"{KEY_START} = {recording.FPS} fps. {KEY_START_HIGH} = {recording.FPS_HIGH} fps. "
               f"{KEY_STOP} = Stop.")
SHOT_KEYS = f"{KEY_SHOT}. {KEY_BURST} = {recording.BURST} in a row."
KEYS_TIP = ("The keys work in a game that you start from the app, Win Game Loader or Steam. They record it to a video "
            "in your Videos folder, with its sound. A screenshot goes to your Pictures folder. ffmpeg must be "
            "installed")
WM_HOTKEY = 0x0312
MOD_ALT = 0x0001                        # with Alt held: F8 to F11 alone stay the game's (owner, 07-12-2026)
MOD_NOREPEAT = 0x4000                   # a key held down counts once

Say = Callable[[bool, str, str], None]     # (it went well, the notice's title, what to say)


class Keys:
    """The recording keys held by this thread while it runs (RegisterHotKey without a window): pressed() gives
    the keys pressed since the last look. A key another program holds is in refused."""

    def __init__(self, user32=None):
        if user32 is None:
            import ctypes
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        self.user32 = user32
        self.held: dict[int, str] = {}
        self.refused: list[str] = []
        for number, (name, code) in enumerate(KEYS.items(), start=1):
            if user32.RegisterHotKey(None, number, MOD_ALT | MOD_NOREPEAT, code):
                self.held[number] = name
            else:
                self.refused.append(name)

    def pressed(self) -> list[str]:
        import ctypes
        from ctypes import wintypes
        message = wintypes.MSG()
        found = []
        while self.user32.PeekMessageW(ctypes.byref(message), None, WM_HOTKEY, WM_HOTKEY, 1):     # PM_REMOVE
            name = self.held.get(int(message.wParam))
            if name:
                found.append(name)
        return found

    def close(self) -> None:
        for number in self.held:
            self.user32.UnregisterHotKey(None, number)
        self.held.clear()


class Recorder:
    """The play mode's recording of one game: *title* names its files, *app_id* the app whose log tells of it.
    tick() is called with the emulator's process while the game runs, close() when it ends."""

    def __init__(self, app_id: str, title: str, log: Callable[[str], None] = lambda line: None,
                 keys: Callable[[], Keys] = Keys, say: Say | None = None,
                 region: Callable[[int], recording.Region | None] = recording.find_region,
                 record: Callable[..., recording.Recording] = recording.Recording,
                 shot: Callable[[recording.Region, Path], None] = recording.screenshot,
                 videos: Callable[[], Path] = recording.videos_home,
                 pictures: Callable[[], Path] = recording.pictures_home,
                 sleep: Callable[[float], None] = time.sleep,
                 burst: Callable[[recording.Region, Path], recording.Burst] = recording.Burst):
        self.app_id, self.title, self.log = app_id, title, log
        self.make_keys, self.say_to = keys, say
        self.region, self.record, self.shot = region, record, shot
        self.videos, self.pictures, self.sleep, self.burst = videos, pictures, sleep, burst
        self.keys: Keys | None = None
        self.taken: recording.Recording | None = None
        self.bursting: recording.Burst | None = None
        self.banner = None

    def log_file(self) -> Path:
        """What ffmpeg said during the last recording, beside the app's log."""
        return applog.log_file(self.app_id).parent / "recording.log"

    def begin(self) -> None:
        try:
            self.keys = self.make_keys()
        except Exception as error:  # noqa: BLE001  (no keys: the game runs without them)
            self.log(f"Recording: the keys could not be held ({error}).")
            return
        for name in self.keys.refused:
            self.log(f"Recording: {name} is held by another program, so it does nothing here.")

    def tick(self, pid: int, now: float) -> None:
        """The keys pressed since the last look, done; a recording that ended by itself said."""
        if self.taken is not None and not self.taken.running():
            self._ended_by_itself()
        if self.bursting is not None and not self.bursting.running():
            self._burst_done()
        for key in (self.keys.pressed() if self.keys is not None else []):
            if key in (KEY_START, KEY_START_HIGH):
                self.tell(*self.start(pid, recording.FPS_HIGH if key == KEY_START_HIGH else recording.FPS),
                          "Recording started", "Recording")
            elif key == KEY_STOP:
                self.tell(*self.stop(), "Recording saved", "Recording")
            elif key == KEY_SHOT:
                self.tell(*self.screenshot(pid), "Screenshot saved", "Screenshot")
            elif key == KEY_BURST:
                ok, text = self.start_burst(pid)
                if ok:
                    self.log(f"Recording: {text}")      # no notice yet: it would be in the pictures
                else:
                    self.tell(False, text, "", "Screenshots")
        if self.banner is not None:
            try:
                self.banner.tick(now)
            except Exception as error:  # noqa: BLE001  (a notice never stops the game)
                applog.once(f"The recorder's notice stopped. {type(error).__name__}: {error}")
                self.banner = None

    def tell(self, ok: bool, text: str, title_ok: str, title_failed: str) -> None:
        self.log(f"Recording: {text}")
        if self.say_to is not None:
            self.say_to(ok, title_ok if ok else title_failed, text)
            return
        try:
            if self.banner is None:
                from .notice import Banner
                self.banner = Banner()
            self.banner.show(time.monotonic(), title_ok if ok else title_failed, text)
        except Exception as error:  # noqa: BLE001
            self.log(f"Recording: the notice cannot show ({error}).")
            self.banner = None

    def start(self, pid: int, fps: int = recording.FPS) -> tuple[bool, str]:
        """Records the game at *fps* frames a second: (whether it does, what to say)."""
        if self.taken is not None and self.taken.running():
            return False, f"A recording already runs, to {private(self.taken.path)}."
        region = self.region(pid)
        if region is None:
            return False, NO_WINDOW
        path = self.videos() / recording.file_name(self.title)
        taken = self.record(region, path, self.log_file(), self.title, fps)
        try:
            taken.start()
        except recording.RecordingError as error:
            return False, f"The recording was not started. {private(str(error))}"
        self.sleep(START_WAIT)
        if not taken.running():
            taken.stop()
            return False, f"The recording stopped at once. ffmpeg said: {private(taken.said() or 'nothing')}"
        self.taken = taken
        return True, (f"Recording {self.title} at {fps} frames a second to {private(path)}."
                      + ("" if taken.sound else " Without sound, because the sound output could not be read."))

    def stop(self) -> tuple[bool, str]:
        """Stops the recording: (whether a video was saved, what to say)."""
        taken, self.taken = self.taken, None
        if taken is None:
            return False, "No recording is running."
        code = taken.stop()
        if recording.saved(taken.path):
            return True, (f"The recording was saved as {private(taken.path)}."
                          + ("" if code in recording.CLOSED else " The app had to end ffmpeg, so it repaired the video."
                             if code is None else " The video was cut off before its end."))
        return False, f"The recording was not saved. ffmpeg said: {private(taken.said() or 'nothing')}"

    def _ended_by_itself(self) -> None:
        taken, self.taken = self.taken, None
        assert taken is not None
        code, said = taken.stop(), taken.said()
        self.log(f"Recording: ffmpeg ended with exit code {code}.")
        if not recording.saved(taken.path):
            self.tell(False, f"The recording ended by itself. ffmpeg said: {private(said or 'nothing')}", "", "Recording")
        elif code in recording.CLOSED:
            self.tell(False, f"The recording ended by itself. The video was saved as {taken.path.name}.", "", "Recording")
        else:
            self.tell(False, f"The recording was cut off. The video up to that moment was saved as {taken.path.name}."
                      + (f" ffmpeg said: {private(said)}" if said else ""), "", "Recording cut off")

    def screenshot(self, pid: int) -> tuple[bool, str]:
        """Saves a picture of the game: (whether it was saved, what to say)."""
        region = self.region(pid)
        if region is None:
            return False, NO_WINDOW
        path = self.pictures() / recording.file_name(self.title, extension=recording.PICTURE_EXTENSION)
        try:
            self.shot(region, path)
        except recording.RecordingError as error:
            return False, f"The screenshot was not saved. {private(str(error))}"
        return True, f"The screenshot was saved as {private(path)}."

    def start_burst(self, pid: int) -> tuple[bool, str]:
        """Starts a burst of pictures of the game: (whether it runs, what to say)."""
        if self.bursting is not None and self.bursting.running():
            return False, "A burst of screenshots already runs."
        region = self.region(pid)
        if region is None:
            return False, NO_WINDOW
        taken = self.burst(region, self.pictures() / recording.file_name(self.title,
                                                                         extension=recording.PICTURE_EXTENSION))
        try:
            taken.start()
        except recording.RecordingError as error:
            return False, f"The screenshots were not saved. {private(str(error))}"
        self.bursting = taken
        return True, f"A burst of {recording.BURST} screenshots of {self.title} started."

    def _burst_done(self) -> None:
        taken, self.bursting = self.bursting, None
        assert taken is not None
        found = taken.pictures()
        if found:
            self.tell(True, f"{len(found)} screenshots were saved, the first as {private(found[0])}.",
                      "Screenshots saved", "")
        else:
            self.tell(False, "The screenshots were not saved. ffmpeg saved no picture.", "", "Screenshots")

    def close(self) -> None:
        """The game ended: the recording saved and the keys let go."""
        if self.bursting is not None:
            taken, self.bursting = self.bursting, None
            taken.stop()
            self.log(f"Recording: the game ended. {len(taken.pictures())} screenshots of the burst were saved.")
        if self.taken is not None:
            ok, text = self.stop()
            self.log(f"Recording: the game ended. {text}")
        if self.keys is not None:
            self.keys.close()
            self.keys = None
        if self.banner is not None:
            try:
                self.banner.hide()
            except Exception as error:  # noqa: BLE001  (closing never fails the recorder)
                applog.once(f"The recorder's notice did not close. {type(error).__name__}: {error}")
            self.banner = None
