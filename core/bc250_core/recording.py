# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's picture and sound recorded to a video file with ffmpeg, and one picture of it saved (owner, 01-12-2026:
Start and Stop for the emulator managers, in a way that never costs the
emulator its video memory, by hotkey, so no app window has to be open while the game runs). recorder.py gives it its
keys in the play mode.

ffmpeg is the one on the PATH, whichever machine this is: none there, and the recording says so. The picture is the
emulator's window, found by the emulator's process (core's play.main_windows), never by a name. It is read with
ffmpeg's gdigrab from the screen, at the window's place in pixels, so a window on any monitor is found. gdigrab copies
the picture with the processor and libx264 (ultrafast) encodes it there. ffmpeg's ddagrab, the other way it can read
Windows' screen, keeps its frames in the graphics card's memory, so it is not used. An ffmpeg without gdigrab says so
(grabber()). The mouse pointer is left out of the video.

The sound is what the default sound output plays, read from Windows (WASAPI's loopback, Loopback below) and handed
to ffmpeg through a named pipe, so other programs' sound is in the video too. Where it cannot be read the video has
no sound. When nothing plays, Windows gives nothing, and Loopback writes silence for that time, so the sound keeps
pace with the picture.

The recording runs in the program that started it (the play mode), so it ends with the game: stop() asks ffmpeg to
close the file ("q" on its input) and ends it when that takes too long. The file is Matroska (.mkv), which stays
playable when ffmpeg is cut off. A video cut off has no length in it, so repair() copies it into a file with one.
screenshot() saves one picture of the same place with one ffmpeg frame. Burst saves several in a row with one ffmpeg
that runs beside the game (owner, 01-01-2027, as the burst of his D-Hub). Standard library only; the Windows calls
through ctypes."""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from . import applog

FPS = 30                                # frames a second in the video
FPS_HIGH = 60                           # and for a smoother video, at about twice the CPU time (owner, 01-12-2026)
THREADS = 4                             # the encoder's, so the game keeps the other CPUs
CRF = 18                                # libx264's quality: lower is sharper and larger; its own default is 23
# The picture's filters: cut to even sizes, then to the colors a player takes for a video of this size (BT.709) and
# labeled as such. Without it ffmpeg converts with BT.601 and writes no label, and the colors play back shifted.
PICTURE = ("crop=trunc(iw/2)*2:trunc(ih/2)*2,scale=out_color_matrix=bt709:out_range=tv,"
           "setparams=color_primaries=bt709:color_trc=bt709")
SOUND_BITRATE = "160k"
EXTENSION = ".mkv"
PICTURE_EXTENSION = ".png"              # a screenshot: nothing of the picture is lost
BURST = 10                              # screenshots in a burst
BURST_FPS = 3                           # and how many of them a second
GRABBER = "gdigrab"                     # ffmpeg's input that reads the screen with the processor
TIMEOUT = 10                            # s, for one ffmpeg question and for a screenshot
STOP_WAIT = 10                          # s ffmpeg gets to close the file
CLOSED = (0, 255)                       # ffmpeg's exit codes when it closed the file; after any other it has no length
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')       # not in a file's name, also not on a FAT or NTFS drive
NO_WINDOW = 0x08000000                  # CREATE_NO_WINDOW: ffmpeg without a console window over the game

Run = Callable[..., subprocess.CompletedProcess]


class RecordingError(Exception):
    pass


@dataclass(frozen=True)
class Region:
    """A window's picture on the desktop, in the screen's own pixels: left and top can be below 0 on a monitor left
    of or above the main one."""
    left: int
    top: int
    width: int
    height: int


@dataclass(frozen=True)
class SoundFormat:
    """What Loopback hands on: ffmpeg's name for the samples, the rate and the channels."""
    sample: str                         # f32le, s16le, s24le or s32le
    rate: int
    channels: int

    @property
    def frame_bytes(self) -> int:
        return self.channels * int(re.sub(r"\D", "", self.sample)) // 8


# --- ffmpeg ------------------------------------------------------------------------------------------------------

def find_ffmpeg(which: Callable[[str], str | None] = shutil.which) -> str:
    """ffmpeg on the PATH; RecordingError when there is none."""
    found = which("ffmpeg")
    if not found:
        raise RecordingError("ffmpeg is not installed. Install it, for example with winget install --id Gyan.FFmpeg, "
                             "and start the game again.")
    return found


def devices(ffmpeg: str, run: Run = subprocess.run) -> set[str]:
    """The inputs this ffmpeg can read (the D in front in ffmpeg -devices); empty when it cannot be asked."""
    try:
        done = run([ffmpeg, "-hide_banner", "-devices"], capture_output=True, text=True, timeout=TIMEOUT,
                   check=False, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return set()
    found = set()
    for line in (done.stdout or "").splitlines():
        words = line.split()
        if len(words) >= 2 and words[0].startswith("D") and set(words[0]) <= set("DE.") and words[0] != "D.":
            found.add(words[1])
    return found


def grabber(which: Callable[[str], str | None] = shutil.which, run: Run = subprocess.run) -> str:
    """The ffmpeg to record with: on the PATH and able to read the screen with gdigrab. RecordingError otherwise."""
    ffmpeg = find_ffmpeg(which)
    if GRABBER not in devices(ffmpeg, run):
        raise RecordingError(f"This ffmpeg cannot read the screen, because it has no {GRABBER}. Install a full build "
                             "of ffmpeg.")
    return ffmpeg


def file_name(title: str, when: time.struct_time | None = None, extension: str = EXTENSION) -> str:
    """A video's name: the game's title, the date and the time, as "Halo 3 01-12-2026 01.41.07.mkv" (a
    screenshot's with *extension*). What a file's name cannot hold is left out of the title."""
    clean = " ".join(UNSAFE.sub(" ", title).split()).strip(". ") or "Game"
    return f"{clean} {time.strftime('%d-%m-%Y %H.%M.%S', when or time.localtime())}{extension}"


def _grab(region: Region, fps: int | None) -> list[str]:
    line = ["-f", GRABBER]
    if fps is not None:
        line += ["-framerate", str(fps)]
    return [*line, "-draw_mouse", "0", "-offset_x", str(region.left), "-offset_y", str(region.top),
            "-video_size", f"{region.width}x{region.height}", "-thread_queue_size", "64", "-i", "desktop"]


def command(ffmpeg: str, region: Region, path: Path, sound: SoundFormat | None = None, pipe: str = "",
            fps: int = FPS) -> list[str]:
    """The ffmpeg line: *region* of the screen at *fps* frames a second, with the sound from the named pipe *pipe*
    in *sound*'s format when there is one, into *path*. The picture is cut to even sizes, which the encoder asks,
    and its colors are BT.709."""
    line = [ffmpeg, "-hide_banner", "-loglevel", "warning", "-n", *_grab(region, fps)]
    if sound is not None and pipe:
        line += ["-f", sound.sample, "-ar", str(sound.rate), "-ac", str(sound.channels),
                 "-thread_queue_size", "1024", "-i", pipe]
    line += ["-vf", PICTURE, "-c:v", "libx264", "-preset", "ultrafast", "-crf", str(CRF),
             "-pix_fmt", "yuv420p", "-threads", str(THREADS)]
    if sound is not None and pipe:
        line += ["-c:a", "aac", "-b:a", SOUND_BITRATE]
    return [*line, str(path)]


def screenshot_command(ffmpeg: str, region: Region, path: Path) -> list[str]:
    """The line for one picture of *region* into *path*: one ffmpeg frame, without the mouse pointer."""
    return [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", *_grab(region, None),
            "-frames:v", "1", "-update", "1", str(path)]


def saved(path: Path) -> bool:
    """Whether the file is there, with something in it."""
    try:
        return path.stat().st_size > 0
    except OSError:
        return False


def last_said(text: str) -> str:
    """The last line ffmpeg wrote, "" when it wrote none."""
    return next((line.strip() for line in reversed(text.splitlines()) if line.strip()), "")


def screenshot(region: Region, path: Path, which: Callable[[str], str | None] = shutil.which,
               run: Run = subprocess.run) -> None:
    """Saves one picture of *region* as *path*. RecordingError when ffmpeg is missing or cannot read the screen,
    the folder cannot be made or ffmpeg saved nothing, with what ffmpeg said."""
    ffmpeg = grabber(which, run)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        done = run(screenshot_command(ffmpeg, region, path), stdin=subprocess.DEVNULL, capture_output=True,
                   text=True, timeout=TIMEOUT, check=False, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as error:
        raise RecordingError(str(error)) from error
    if done.returncode != 0 or not saved(path):
        raise RecordingError(last_said(done.stderr or "") or "ffmpeg saved no picture.")


def burst_pattern(path: Path) -> str:
    """ffmpeg's pattern for the pictures of a burst named after *path*: "Halo 3 01-12-2026 01.41.07 %02d.png". A
    percent sign of the name stays one."""
    return str(path.with_suffix("")).replace("%", "%%") + " %02d" + path.suffix


def burst_command(ffmpeg: str, region: Region, pattern: str, count: int = BURST, fps: int = BURST_FPS) -> list[str]:
    """The line for *count* pictures of *region*, *fps* a second, numbered from 01 into *pattern*: one ffmpeg for all
    of them, without the mouse pointer."""
    return [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", *_grab(region, fps),
            "-frames:v", str(count), "-start_number", "1", pattern]


class Burst:
    """*count* pictures of *region* in a row, named as *path* with 01 to *count* after it. One ffmpeg takes them beside
    the game, so nothing waits for it. start() raises RecordingError; pictures() are those it saved."""

    def __init__(self, region: Region, path: Path, count: int = BURST, fps: int = BURST_FPS,
                 which: Callable[[str], str | None] = shutil.which, run: Run = subprocess.run,
                 popen: Callable[..., subprocess.Popen] = subprocess.Popen):
        self.region, self.path, self.count, self.fps = region, path, count, fps
        self.which, self.run, self.popen = which, run, popen
        self.process: subprocess.Popen | None = None

    def start(self) -> None:
        ffmpeg = grabber(self.which, self.run)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.process = self.popen(
                burst_command(ffmpeg, self.region, burst_pattern(self.path), self.count, self.fps),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
        except OSError as error:
            raise RecordingError(str(error)) from error

    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def stop(self) -> None:
        """Ends a burst that still runs. The pictures it took stay."""
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(TIMEOUT)
            except (OSError, subprocess.SubprocessError):
                pass

    def pictures(self) -> list[Path]:
        stem = str(self.path.with_suffix(""))
        return [picture for number in range(1, self.count + 1)
                if saved(picture := Path(f"{stem} {number:02d}{self.path.suffix}"))]


def repair(ffmpeg: str, path: Path, run: Run = subprocess.run) -> bool:
    """A video ffmpeg did not close (it was ended) copied into one with its length, in its place; whether it was."""
    part = path.with_name(path.name + ".part")
    try:
        done = run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", str(path), "-map", "0",
                    "-c", "copy", "-f", "matroska", str(part)], capture_output=True, text=True, timeout=60,
                   check=False, creationflags=NO_WINDOW)
        if done.returncode == 0 and saved(part):
            part.replace(path)
            return True
    except (OSError, subprocess.SubprocessError):
        pass
    part.unlink(missing_ok=True)
    return False


# --- What Windows reports -----------------------------------------------------------------------------------------

def _known_folder(guid: str) -> Path | None:
    """One of the user's folders as Windows has it (SHGetKnownFolderPath), None when Windows has no answer."""
    import ctypes
    import uuid
    from ctypes import wintypes

    class Guid(ctypes.Structure):
        _fields_ = [("data", ctypes.c_ubyte * 16)]

    shell32 = getattr(ctypes, "windll", None) and ctypes.windll.shell32
    if not shell32:
        return None
    known = Guid()
    ctypes.memmove(known.data, uuid.UUID(guid).bytes_le, 16)
    found = ctypes.c_wchar_p()
    if shell32.SHGetKnownFolderPath(ctypes.byref(known), 0, None, ctypes.byref(found)) != 0:
        return None
    try:
        return Path(found.value) if found.value else None
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ctypes.cast(found, wintypes.LPVOID))


def videos_home(known: Callable[[str], Path | None] = _known_folder) -> Path:
    """The user's Videos folder, where Windows keeps it (moved to another drive too), else Videos in the home
    folder."""
    return known("18989B1D-99B5-455B-841C-AB7C74E4DDFC") or Path.home() / "Videos"


def pictures_home(known: Callable[[str], Path | None] = _known_folder) -> Path:
    """The user's Pictures folder, where Windows keeps it, else Pictures in the home folder."""
    return known("33E28130-4E1E-4676-835A-98395C3BC3BB") or Path.home() / "Pictures"


def client_region(hwnd: int) -> Region | None:
    """The inside of a window (no title bar or frame) on the desktop, in the screen's own pixels, whatever the
    monitor's scale; None when Windows has no answer."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
    user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    before = user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))   # per monitor (v2): pixels, not scaled
    try:
        rect = wintypes.RECT()
        corner = wintypes.POINT(0, 0)
        if not user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
            return None
        if not user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(corner)):
            return None
    finally:
        if before:
            user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(before))
    if rect.right <= 0 or rect.bottom <= 0:
        return None                                     # minimized
    return Region(corner.x, corner.y, rect.right, rect.bottom)


def find_region(pid: int, windows: Callable[[int], list[int]] | None = None,
                region: Callable[[int], Region | None] = client_region) -> Region | None:
    """The picture of the emulator *pid*: the inside of the largest main window of it and what it started (core's
    play.main_windows), None when it has none on the screen."""
    if windows is None:
        from .play import main_windows
        windows = main_windows
    found = [r for r in (region(hwnd) for hwnd in windows(pid)) if r is not None]
    return max(found, key=lambda r: r.width * r.height, default=None)


# --- The sound ----------------------------------------------------------------------------------------------------

_KSDATAFORMAT_FLOAT = "00000003-0000-0010-8000-00aa00389b71"


def sound_format(tag: int, bits: int, rate: int, channels: int, sub_format: str = "") -> SoundFormat | None:
    """ffmpeg's format for what Windows mixes (its WAVEFORMATEX): float or whole-number samples; None for one
    ffmpeg is not given here."""
    floating = tag == 3 or (tag == 0xFFFE and sub_format.lower() == _KSDATAFORMAT_FLOAT)
    if floating and bits == 32:
        return SoundFormat("f32le", rate, channels)
    if not floating and tag in (1, 0xFFFE) and bits in (16, 24, 32):
        return SoundFormat(f"s{bits}le", rate, channels)
    return None


class Loopback:
    """What the default sound output plays, read through WASAPI's loopback (IAudioClient in shared mode with
    AUDCLNT_STREAMFLAGS_LOOPBACK), in its own thread. open() gives the format (OSError when Windows has no output or
    refuses); start(write) hands the samples to *write*, silence for a time nothing played; stop() ends it."""

    POLL = 0.01                         # s between two looks at what Windows has

    def __init__(self):
        self.format: SoundFormat | None = None
        self._client = self._capture = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def open(self) -> SoundFormat:
        import ctypes
        import uuid
        from ctypes import wintypes
        ole32 = ctypes.windll.ole32  # type: ignore[attr-defined]
        ole32.CoInitializeEx(None, 0)                   # COINIT_MULTITHREADED; already done is fine

        def guid(text: str):
            value = (ctypes.c_ubyte * 16)()
            ctypes.memmove(value, uuid.UUID(text).bytes_le, 16)
            return value

        def call(this, index: int, *args, types=()):
            function = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *types)(
                ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0][index])
            result = function(this, *args)
            if result < 0:
                raise OSError(f"Windows' sound answered {result & 0xFFFFFFFF:#010x}.")
            return result

        self._call = call
        enumerator = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(guid("BCDE0395-E52F-467C-8E3D-C4579291692E"), None, 1,      # CLSCTX_INPROC
                                    guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), ctypes.byref(enumerator))
        if hr < 0:
            raise OSError("Windows' sound devices cannot be asked.")
        device = ctypes.c_void_p()
        call(enumerator, 4, 0, 0, ctypes.byref(device),          # GetDefaultAudioEndpoint(eRender, eConsole)
             types=(ctypes.c_int, ctypes.c_int, ctypes.c_void_p))
        client = ctypes.c_void_p()
        call(device, 3, guid("1CB9AD4C-DBFA-4C32-B178-C2F568A703B2"), 1, None, ctypes.byref(client),   # Activate
             types=(ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p))
        mix = ctypes.c_void_p()
        call(client, 8, ctypes.byref(mix), types=(ctypes.c_void_p,))                    # GetMixFormat
        raw = ctypes.string_at(mix, 40)
        tag, channels = int.from_bytes(raw[0:2], "little"), int.from_bytes(raw[2:4], "little")
        rate, bits = int.from_bytes(raw[4:8], "little"), int.from_bytes(raw[14:16], "little")
        sub = str(uuid.UUID(bytes_le=raw[24:40])) if tag == 0xFFFE else ""
        found = sound_format(tag, bits, rate, channels, sub)
        if found is None:
            ole32.CoTaskMemFree(mix)
            raise OSError("Windows mixes the sound in a format the recording does not take.")
        call(client, 3, 0, 0x00020000, 10_000_000, 0, mix, None,    # Initialize: shared, loopback, a 1 s buffer
             types=(ctypes.c_int, wintypes.DWORD, ctypes.c_longlong, ctypes.c_longlong, ctypes.c_void_p,
                    ctypes.c_void_p))
        ole32.CoTaskMemFree(mix)
        capture = ctypes.c_void_p()
        call(client, 14, guid("C8ADBD64-E71E-48A0-A4DE-185C395CD317"), ctypes.byref(capture),     # GetService
             types=(ctypes.c_void_p, ctypes.c_void_p))
        self._client, self._capture, self.format = client, capture, found
        return found

    def start(self, write: Callable[[bytes], bool]) -> None:
        """Hands what plays to *write* until stop() or until *write* says False (ffmpeg went)."""
        self._call(self._client, 10, types=())                                          # Start
        self._thread = threading.Thread(target=self._read, args=(write,), daemon=True)
        self._thread.start()

    def _read(self, write: Callable[[bytes], bool]) -> None:
        import ctypes
        from ctypes import wintypes
        fmt = self.format
        assert fmt is not None
        size = fmt.frame_bytes
        begun = time.monotonic()
        frames_out = 0
        data, frames, flags = ctypes.c_void_p(), ctypes.c_uint32(), wintypes.DWORD()
        try:
            while not self._stop.is_set():
                got = 0
                while True:
                    packet = ctypes.c_uint32()
                    self._call(self._capture, 5, ctypes.byref(packet), types=(ctypes.c_void_p,))    # GetNextPacketSize
                    if not packet.value:
                        break
                    self._call(self._capture, 3, ctypes.byref(data), ctypes.byref(frames), ctypes.byref(flags),
                               None, None, types=(ctypes.c_void_p,) * 5)                             # GetBuffer
                    count = frames.value
                    chunk = (b"\0" * (count * size) if flags.value & 0x2 or not data.value   # SILENT
                             else ctypes.string_at(data, count * size))
                    self._call(self._capture, 4, count, types=(ctypes.c_uint32,))                    # ReleaseBuffer
                    if not write(chunk):
                        return
                    got += count
                frames_out += got
                due = int((time.monotonic() - begun) * fmt.rate)
                if due - frames_out > fmt.rate // 10:               # nothing played for a while: silence for it
                    gap = due - frames_out
                    if not write(b"\0" * (gap * size)):
                        return
                    frames_out += gap
                time.sleep(self.POLL)
        except OSError:
            return

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(2)
        if self._client is not None:
            try:
                self._call(self._client, 11, types=())                                      # Stop
            except OSError:
                pass
            for this in (self._capture, self._client):
                if this:
                    self._call(this, 2, types=())  # type: ignore[arg-type]  # Release
            self._client = self._capture = None


class Pipe:
    """A named pipe that ffmpeg reads the sound from, written by this program."""

    def __init__(self, name: str):
        import ctypes
        from ctypes import wintypes
        self.name = name
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.CreateNamedPipeW.restype = wintypes.HANDLE
        self.k32.CreateNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                                              wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
        self.k32.ConnectNamedPipe.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        self.k32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                       ctypes.c_void_p]
        self.k32.CloseHandle.argtypes = [wintypes.HANDLE]
        # PIPE_ACCESS_OUTBOUND, byte mode, one at a time, a 1 MB buffer
        self.handle = self.k32.CreateNamedPipeW(name, 0x2, 0, 1, 1 << 20, 0, 0, None)
        if not self.handle or self.handle == wintypes.HANDLE(-1).value:
            raise OSError("The sound's pipe could not be made.")
        self.lock = threading.Lock()

    def connect(self) -> bool:
        """Waits for ffmpeg to open the pipe; whether it did."""
        import ctypes
        return bool(self.k32.ConnectNamedPipe(self.handle, None)) or ctypes.get_last_error() == 535  # CONNECTED

    def write(self, data: bytes) -> bool:
        import ctypes
        from ctypes import wintypes
        with self.lock:
            if not self.handle:
                return False
            done = wintypes.DWORD()
            return bool(self.k32.WriteFile(self.handle, data, len(data), ctypes.byref(done), None))

    def close(self) -> None:
        with self.lock:
            if self.handle:
                self.k32.CloseHandle(self.handle)
                self.handle = None


# --- A recording --------------------------------------------------------------------------------------------------

class Recording:
    """One recording of *region* into *path* at *fps* frames a second, with the sound when it can be read; what
    ffmpeg says goes to *log*. start() raises RecordingError; stop() closes the file."""

    def __init__(self, region: Region, path: Path, log: Path, title: str = "", fps: int = FPS, sound: bool = True,
                 which: Callable[[str], str | None] = shutil.which, run: Run = subprocess.run,
                 popen: Callable[..., subprocess.Popen] = subprocess.Popen,
                 loopback: Callable[[], Loopback] = Loopback, pipe: Callable[[str], Pipe] = Pipe):
        self.region, self.path, self.log, self.title, self.fps = region, path, log, title, fps
        self.want_sound, self.which, self.run, self.popen = sound, which, run, popen
        self.make_loopback, self.make_pipe = loopback, pipe
        self.process: subprocess.Popen | None = None
        self.loopback: Loopback | None = None
        self.pipe: Pipe | None = None
        self.sound = False
        self.ffmpeg = ""

    def start(self) -> None:
        self.ffmpeg = grabber(self.which, self.run)
        fmt = None
        if self.want_sound:
            try:
                self.loopback = self.make_loopback()
                fmt = self.loopback.open()
                self.pipe = self.make_pipe(rf"\\.\pipe\bc250-recording-{id(self):x}-{int(time.time())}")
            except OSError as error:
                applog.result(f"The recording has no sound: {error}", logging.WARNING)
                self._drop_sound()
                fmt = None
        try:
            for folder in (self.path.parent, self.log.parent):
                folder.mkdir(parents=True, exist_ok=True)
            from .platform import outside_bundle
            with outside_bundle(), self.log.open("w", encoding="utf-8") as said:
                self.process = self.popen(command(self.ffmpeg, self.region, self.path, fmt,
                                                  self.pipe.name if self.pipe else "", self.fps),
                                          stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=said,
                                          creationflags=NO_WINDOW)
        except OSError as error:
            self._drop_sound()
            raise RecordingError(str(error)) from error
        if self.pipe is not None and self.loopback is not None:
            pipe, loopback = self.pipe, self.loopback

            def connect() -> None:
                if pipe.connect():
                    loopback.start(pipe.write)
            threading.Thread(target=connect, daemon=True).start()
            self.sound = True

    def _drop_sound(self) -> None:
        for end in (self.loopback and self.loopback.stop, self.pipe and self.pipe.close):
            try:
                if end:
                    end()
            except OSError:
                pass
        self.loopback = self.pipe = None

    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def stop(self, wait: float = STOP_WAIT) -> int | None:
        """ffmpeg asked to close the file ("q"), ended when it takes longer than *wait*; then the sound. Its exit
        code, None when it had to be ended. A video it did not close is repaired."""
        if self.process is None:
            return None
        code: int | None
        try:
            if self.process.poll() is None and self.process.stdin is not None:
                self.process.stdin.write(b"q")
                self.process.stdin.flush()
        except OSError:
            pass
        try:
            code = self.process.wait(wait)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
            code = None
        self._drop_sound()
        if code not in CLOSED and saved(self.path):
            repair(self.ffmpeg, self.path, self.run)
        return code

    def said(self) -> str:
        """The last line ffmpeg wrote: why a recording ended by itself."""
        try:
            return last_said(self.log.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            return ""


