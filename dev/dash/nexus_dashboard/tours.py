# SPDX-License-Identifier: GPL-3.0-or-later
"""Record a suite's video tours: front ends for the suite's tools/record-tour.sh (the portal's tour) and
tools/record-app-tour.sh (one app's), which run in the background with their output shown. The scripts run in Git
Bash, as Nexus Release Tool's command line runs them; bash is found through git's own install, never by the bash on
PATH (WSL's). Each run has no console window and a process group of its own, in a job object, so Stop ends the
recording with everything it started. The videos go to your Videos folder, the one Windows knows. The dialogs take the
checkout; they were the Media Tool's until 02-11-2026."""

from __future__ import annotations

import subprocess
import threading
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QObject, QStandardPaths, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from bc250_core.platform import private

RECORD_TOUR = Path("tools") / "record-tour.sh"
RECORD_APP_TOUR = Path("tools") / "record-app-tour.sh"
WIKI_VIDEO = Path("docs") / "videos" / "portal-tour.mp4"     # the wiki's copy, the one Nexus Release Tool records
MANIFEST = Path("portal") / "apps.toml"
SECONDS = 40                                        # an app's tour, as tools/app_tour.py makes it by default
SIZES = ("1080p", "1440p", "2160p")                 # the video's size (tools/tour_frames.py); the first is the default
SIZE_HINT = "1080p is the default. 2160p (4K) is for YouTube and takes about four times as long"
NO_BASH = "The tour scripts need Git Bash. Install Git for Windows (winget install --id Git.Git)."


def size_suffix(size: str) -> str:
    """What the scripts put before .mp4 for a size other than the default."""
    return "" if size == SIZES[0] else f"-{size}"


def video_prefix(suite: Path) -> str:
    """What the suite's tour videos start with, as the tour scripts name them: its tag prefix (TAG_PREFIX: win-),
    "" without one."""
    try:
        return (suite / "TAG_PREFIX").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def size_options(size: str) -> list[str]:
    """The --size the scripts take, left out for the default so an older checkout's scripts still run."""
    return [] if size == SIZES[0] else ["--size", size]


@dataclass(frozen=True)
class TourApp:
    """One program a tour can be made of: an app, or one program of an app with two."""

    key: str
    name: str
    package: str | None = None                      # only for an app with two programs
    version: str = ""
    prefix: str = ""                                # the suite's: what its videos' names start with (video_prefix())

    @property
    def label(self) -> str:
        return f"{self.name} ({self.package})" if self.package else self.name

    @property
    def file_name(self) -> str:
        """The video's name, as tools/app_tour.py names it."""
        return self.video()

    def video(self, size: str = SIZES[0]) -> str:
        """The video's name at *size*: -2160p before .mp4 for 4K, as tools/app_tour.py names it."""
        name = self.key if self.package is None else f"{self.key}-{self.package}"
        return f"{self.prefix}{name}-tour{f'-v{self.version}' if self.version else ''}{size_suffix(size)}.mp4"


def videos_dir() -> Path:
    """Your Videos folder, the one Windows knows (also when it was moved), as the tour scripts find it."""
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MoviesLocation))


def find_bash(run=subprocess.run) -> str | None:
    """Git Bash, found through git's own install (<Git>\\mingw64\\libexec\\git-core is git's exec path), as Nexus
    Release Tool finds it. The bash on PATH is often WSL's launcher, which runs a script in a Linux system of its own."""
    try:
        exec_path = run(["git", "--exec-path"], capture_output=True, text=True, check=True,
                        creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    if not exec_path:
        return None
    bash = Path(exec_path).parents[2] / "bin" / "bash.exe"
    return str(bash) if bash.is_file() else None


def app_folders(checkout: Path) -> list[tuple[str, dict, Path]]:
    """The apps a tour can be made of: those of the checkout's portal manifest in its order, then the folders under
    apps/ it does not list, by name. Each as (its key, its manifest table, its folder)."""
    manifest = tomllib.loads((checkout / MANIFEST).read_text(encoding="utf-8"))
    found = [(key, entry, checkout / entry.get("folder", f"apps/{key}"))
             for table in ("apps", "checkout") for key, entry in manifest.get(table, {}).items()]
    listed = {folder.resolve() for _, _, folder in found}
    found += [(folder.name, {}, folder) for folder in sorted((checkout / "apps").glob("*"))
              if folder.is_dir() and folder.resolve() not in listed]
    return found


def tour_apps(checkout: Path) -> list[TourApp]:
    """The apps of the checkout (app_folders()), each program once."""
    prefix = video_prefix(checkout)
    apps = []
    for key, entry, folder in app_folders(checkout):
        version = (folder / "VERSION").read_text(encoding="utf-8").strip() if (folder / "VERSION").is_file() else ""
        packages = sorted(path.parent.name for path in folder.glob("*/__main__.py"))
        if not packages:
            continue
        name = entry.get("name") or app_name(folder, packages[0]) or key
        if len(packages) == 1:
            apps.append(TourApp(key, name, None, version, prefix))
        else:
            apps += [TourApp(key, name, package, version, prefix) for package in packages]
    return apps


def app_name(folder: Path, package: str) -> str:
    """APP_NAME in the package's __init__.py, "" without one."""
    init = folder / package / "__init__.py"
    if not init.is_file():
        return ""
    for line in init.read_text(encoding="utf-8").splitlines():
        if line.startswith("APP_NAME") and '"' in line:
            return line.split('"')[1]
    return ""


def portal_video(checkout: Path, size: str = SIZES[0]) -> Path:
    """Where tools/record-tour.sh writes the portal's tour (-2160p before .mp4 for 4K)."""
    version = (checkout / "portal" / "VERSION").read_text(encoding="utf-8").strip()
    return videos_dir() / f"{video_prefix(checkout)}portal-tour-v{version}{size_suffix(size)}.mp4"


def portal_videos(checkout: Path) -> list[Path]:
    """The recorded videos of the portal's tour, the newest first: those in the Videos folder and the wiki's copy in
    the checkout."""
    found = [*videos_dir().glob(f"{video_prefix(checkout)}portal-tour-v*.mp4"), checkout / WIKI_VIDEO]
    return sorted((path for path in found if path.is_file()), key=lambda path: path.stat().st_mtime, reverse=True)


def portal_command(checkout: Path, out: Path, music: bool, wiki: bool, size: str = SIZES[0],
                   voice: bool = True) -> list[str]:
    """The portal's tour with the voice unless *voice* is off (owner, 24-11-2026: --no-voice records without it).
    The paths with forward slashes, as Git Bash takes them; bash comes first when the run starts (find_bash())."""
    return [(checkout / RECORD_TOUR).as_posix(), out.as_posix(), *([] if music else ["--no-music"]),
            *([] if voice else ["--no-voice"]), *(["--wiki"] if wiki else []), *size_options(size)]


def app_command(checkout: Path, app: TourApp, out: Path, seconds: int, music: bool,
                size: str = SIZES[0]) -> list[str]:
    return [(checkout / RECORD_APP_TOUR).as_posix(), app.key, out.as_posix(),
            *(["--package", app.package] if app.package else []), "--seconds", str(seconds),
            *([] if music else ["--no-music"]), *size_options(size)]


class WindowsJob:
    """A Windows job object around a process: what the process starts joins it, also what Git Bash starts through a
    process that ends (taskkill /T does not find that one). end() ends them all. As Nexus Release Tool's."""

    PROCESS_SET_QUOTA, PROCESS_TERMINATE = 0x0100, 0x0001

    def __init__(self, pid: int):
        import ctypes
        from ctypes import wintypes
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel32.OpenProcess.restype = wintypes.HANDLE
        self.kernel32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
        self.kernel32.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
        self.kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        self.handle = self.kernel32.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError(ctypes.get_last_error(), "CreateJobObject failed")
        process = self.kernel32.OpenProcess(self.PROCESS_SET_QUOTA | self.PROCESS_TERMINATE, False, pid)
        try:
            if not process or not self.kernel32.AssignProcessToJobObject(self.handle, process):
                self.close()
                raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject failed")
        finally:
            if process:
                self.kernel32.CloseHandle(process)

    def end(self) -> None:
        if self.handle:
            self.kernel32.TerminateJobObject(self.handle, 1)

    def close(self) -> None:
        if self.handle:
            self.kernel32.CloseHandle(self.handle)
            self.handle = None


class Recording(QObject):
    """One script run: Git Bash without a console window, in a process group and a job of its own. Its output comes
    line by line (line), and its exit code when it ends (ended)."""

    line = pyqtSignal(str)
    ended = pyqtSignal(int)

    def __init__(self, bash: str, command: list[str], cwd: Path, parent: QObject | None = None):
        super().__init__(parent)
        self.process = subprocess.Popen(
            [bash, *command], cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
        try:
            self.job: WindowsJob | None = WindowsJob(self.process.pid)
        except OSError:
            self.job = None                         # Stop then ends the tree taskkill finds
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for raw in self.process.stdout:
            self.line.emit(raw.decode(errors="replace").rstrip("\r\n"))
        self.process.stdout.close()
        code = self.process.wait()
        if self.job is not None:
            self.job.close()
        self.ended.emit(code)

    def stop(self) -> None:
        """Ends the recording and everything it started: its job, else the tree taskkill finds."""
        if self.process.poll() is not None:
            return
        if self.job is not None:
            self.job.end()
        else:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.process.pid)], capture_output=True,
                           check=False, creationflags=subprocess.CREATE_NO_WINDOW)


class TourDialog(QDialog):
    """A tour dialog: the checkout, the dialog's own options, the output of the runs, and Record and Stop.
    The runs go one after another, each in a job of its own so Stop ends the recording and what it started."""

    SCRIPT = RECORD_TOUR

    def __init__(self, title: str, intro: str, checkout: Path, play: Callable[[Path], object] | None,
                 parent: QWidget | None = None, bash: Callable[[], str | None] = find_bash) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(680, 560)
        self.checkout: Path | None = checkout
        self.play = play
        self.find_bash = bash
        self.queue: list[tuple[list[str], Path]] = []
        self.process: Recording | None = None
        self.current: Path | None = None
        self.made: list[Path] = []
        self.failed: list[Path] = []
        layout = QVBoxLayout(self)
        text = QLabel(intro)
        text.setWordWrap(True)
        layout.addWidget(text)
        checkout_row = QHBoxLayout()
        checkout_row.addWidget(QLabel("Checkout:"))
        self.checkout_label = QLabel(str(checkout))
        self.checkout_label.setToolTip("The checkout this dialog records the tour from")
        checkout_row.addWidget(self.checkout_label, 1)
        layout.addLayout(checkout_row)

        self.options = QVBoxLayout()
        layout.addLayout(self.options)
        self.music = QCheckBox("Music under the video, faded out over the last two seconds")
        self.music.setChecked(True)
        self.size = QComboBox()                     # the video's size; the dialogs put it in their options
        self.size.addItems(SIZES)                   # before the signal is connected: the dialog is not built yet
        self.size.setToolTip(SIZE_HINT)
        self.size.currentTextChanged.connect(lambda _size: self.size_changed())

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(5000)
        layout.addWidget(self.output, 1)
        buttons = QHBoxLayout()
        self.folder_button = QPushButton("Open folder")
        self.folder_button.clicked.connect(self._open_folder)
        buttons.addWidget(self.folder_button)
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self._play_last)
        self.play_button.setEnabled(False)
        buttons.addWidget(self.play_button)
        buttons.addStretch(1)
        self.record_button = QPushButton("Record")
        self.record_button.clicked.connect(self.record)
        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setEnabled(False)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)
        for button in (self.record_button, self.stop_button, close_button):
            buttons.addWidget(button)
        layout.addLayout(buttons)

    def size_row(self) -> QHBoxLayout:
        """Size: with the box and its hint, for the dialog's options."""
        row = QHBoxLayout()
        row.addWidget(QLabel("Size:"))
        row.addWidget(self.size)
        hint = QLabel(SIZE_HINT)
        hint.setStyleSheet("font-size:12px;")
        row.addWidget(hint)
        row.addStretch(1)
        return row

    # --- the checkout ---------------------------------------------------------------------------------------
    def set_checkout(self, checkout: Path) -> None:
        """The checkout; one without the script gets the dialog grayed out."""
        self.checkout = checkout
        if not (checkout / self.SCRIPT).is_file():
            self.output.setPlainText(f"This checkout has no {self.SCRIPT.as_posix()}. This dialog cannot record its "
                                     "tours.")
            self.checkout = None
        else:
            self.output.clear()
        self.checkout_changed()
        self.update_buttons()

    def checkout_changed(self) -> None:
        """A dialog's own options that come from the checkout."""

    def size_changed(self) -> None:
        """What a dialog shows for the size: the names of the videos."""

    # --- the runs -------------------------------------------------------------------------------------------
    def runs(self) -> list[tuple[list[str], Path]]:
        """The commands to run, each with the video it makes."""
        return []

    def running(self) -> bool:
        return self.process is not None

    def update_buttons(self) -> None:
        self.record_button.setEnabled(self.checkout is not None and not self.running() and bool(self.runs()))
        self.stop_button.setEnabled(self.running())
        video = self.last_video()
        self.play_button.setEnabled(video is not None and self.play is not None and not self.running())
        self.play_button.setToolTip(f"Open {self.shown(video)}" if video is not None else "")
        self.folder_button.setToolTip(f"Open {self.shown(self.folder())}")

    def record(self) -> None:
        if self.checkout is None or self.running():
            return
        self.queue = self.runs()
        self.made, self.failed = [], []
        self.output.clear()
        self.bash = self.find_bash()
        if self.bash is None:
            self.output.appendPlainText(NO_BASH)
            self.queue = []
            return
        self._next()

    def _next(self) -> None:
        if not self.queue:
            self.process = None
            self.current = None
            done = f"Done: {len(self.made)} video(s) in {videos_dir()}." if self.made else "The run made no video."
            if self.failed:
                done += " Failed: " + ", ".join(path.name for path in self.failed) + "."
            self.output.appendPlainText(done)
            self.finished_all()
            self.update_buttons()
            return
        command, self.current = self.queue.pop(0)
        self.current.parent.mkdir(parents=True, exist_ok=True)
        try:
            process = self.process = Recording(self.bash, command, self.checkout, self)
        except OSError as error:
            self.output.appendPlainText(f"Could not start {self.SCRIPT.as_posix()}: {error}")
            self.failed.append(self.current)
            self.queue = []
            self._next()
            return
        process.line.connect(self._read, Qt.ConnectionType.QueuedConnection)
        process.ended.connect(self._ended, Qt.ConnectionType.QueuedConnection)
        self.update_buttons()

    def _read(self, line: str) -> None:
        if line.strip() and "does not support" not in line and "multimedia" not in line:
            self.output.appendPlainText(line)

    def _ended(self, code: int) -> None:
        if self.current is not None:
            if code == 0 and self.current.is_file():
                self.made.append(self.current)
            else:
                self.failed.append(self.current)
                self.output.appendPlainText(f"{self.current.name}: stopped with status {code}.")
        self._next()

    def stop(self) -> None:
        """End the recording that runs, and leave the rest out."""
        self.queue = []
        if self.process is not None:
            self.process.stop()

    def finished_all(self) -> None:
        """After the last run."""

    def last_video(self) -> Path | None:
        """The video Play opens: the last one made here."""
        return self.made[-1] if self.made else None

    def folder(self) -> Path:
        """The folder Open folder opens: the one of Play's video, else the Videos folder."""
        video = self.last_video()
        return video.parent if video is not None else videos_dir()

    def shown(self, path: Path) -> str:
        """*path* for a tooltip, without the user's name: from the checkout's folder on, else from %USERPROFILE% on."""
        if self.checkout is not None and path.is_relative_to(self.checkout):
            return str(path.relative_to(self.checkout.parent))
        return private(path)

    def _play_last(self) -> None:
        video = self.last_video()
        if video is not None and self.play is not None:
            self.play(video)

    def _open_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder())))

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.running():
            answer = QMessageBox.question(self, self.windowTitle(), "A recording is running. Stop it and close?",
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                          QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.stop()
        event.accept()


class PortalTourDialog(TourDialog):
    SCRIPT = RECORD_TOUR

    def __init__(self, checkout: Path, play: Callable[[Path], object] | None = None,
                 parent: QWidget | None = None, bash: Callable[[], str | None] = find_bash) -> None:
        super().__init__(
            "Portal video tour",
            "Record the portal's video tour from the checkout as it is now. With the voice, the tour runs about six "
            "minutes. It shows the real portal window, recorded offscreen, so nothing shows on the screen. Recording "
            "takes a few minutes. The video goes to your Videos folder.", checkout, play, parent, bash)
        self.voice = QCheckBox("A voice reads the captions out, with Nexus TTS's speech engine")
        self.voice.setChecked(True)
        self.voice.setToolTip("Set up the speech engine once in Nexus TTS. Without the voice, the tour is shorter and "
                              "the music plays at full volume.")
        self.wiki = QCheckBox("Also write the copy on the wiki's Portal Tour page (docs/videos/portal-tour.mp4)")
        self.wiki.setChecked(True)                      # the release's check looks at that copy (owner, 27-12-2026)
        self.options.addWidget(self.music)
        self.options.addWidget(self.voice)
        self.options.addWidget(self.wiki)
        self.options.addLayout(self.size_row())
        self.set_checkout(checkout)

    def runs(self) -> list[tuple[list[str], Path]]:
        if self.checkout is None:
            return []
        size = self.size.currentText()
        out = portal_video(self.checkout, size)
        return [(portal_command(self.checkout, out, self.music.isChecked(), self.wiki.isChecked(), size,
                                self.voice.isChecked()), out)]

    def last_video(self) -> Path | None:
        """The last one made here, else the newest there is, also one that Nexus Release Tool recorded (owner,
        16-12-2026)."""
        if self.made or self.checkout is None:
            return super().last_video()
        return next(iter(portal_videos(self.checkout)), None)

    def finished_all(self) -> None:
        if not self.made:
            return
        if self.wiki.isChecked():
            self.output.appendPlainText("The wiki's copy changed in the checkout. Review and commit it there.")
        else:
            self.output.appendPlainText("The wiki still has its old copy. If the portal has changed, the release's "
                                        "check asks for a new one. To make it, record again with the wiki's copy "
                                        "checked.")


class AppsTourDialog(TourDialog):
    SCRIPT = RECORD_APP_TOUR

    def __init__(self, checkout: Path, play: Callable[[Path], object] | None = None,
                 parent: QWidget | None = None, bash: Callable[[], str | None] = find_bash) -> None:
        super().__init__(
            "Apps video tour",
            "Record a short video tour of each app you check, from the checkout as it is now. Each tour shows the "
            "app's real window, recorded offscreen, with its own tooltips as the captions. Each takes a few seconds "
            "to record and goes to your Videos folder. What an app reads from this computer is real, so watch a "
            "video before you publish it.", checkout, play, parent, bash)
        self.apps = QListWidget()
        self.apps.itemChanged.connect(lambda _item: self.update_buttons())
        self.apps.itemDoubleClicked.connect(self._play_item)
        self.options.addWidget(self.apps, 2)
        row = QHBoxLayout()
        all_button = QPushButton("All")
        all_button.clicked.connect(lambda: self._tick(True))
        none_button = QPushButton("None")
        none_button.clicked.connect(lambda: self._tick(False))
        row.addWidget(all_button)
        row.addWidget(none_button)
        row.addStretch(1)
        row.addWidget(QLabel("Length:"))
        self.seconds = QSpinBox()
        self.seconds.setRange(20, 120)
        self.seconds.setValue(SECONDS)
        self.seconds.setSuffix(" s")
        row.addWidget(self.seconds)
        row.addSpacing(12)
        row.addWidget(QLabel("Size:"))
        row.addWidget(self.size)
        self.options.addLayout(row)
        self.options.addWidget(self.music)
        self.set_checkout(checkout)

    def checkout_changed(self) -> None:
        self.apps.clear()
        if self.checkout is None:
            return
        for app in tour_apps(self.checkout):
            item = QListWidgetItem(app.label)
            item.setData(Qt.ItemDataRole.UserRole, app)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.apps.addItem(item)
        self.size_changed()

    def size_changed(self) -> None:
        for row in range(self.apps.count()):
            item = self.apps.item(row)
            item.setToolTip(str(videos_dir() / item.data(Qt.ItemDataRole.UserRole).video(self.size.currentText())))

    def _tick(self, on: bool) -> None:
        for row in range(self.apps.count()):
            self.apps.item(row).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)

    def ticked(self) -> list[TourApp]:
        return [self.apps.item(row).data(Qt.ItemDataRole.UserRole) for row in range(self.apps.count())
                if self.apps.item(row).checkState() == Qt.CheckState.Checked]

    def runs(self) -> list[tuple[list[str], Path]]:
        if self.checkout is None:
            return []
        size = self.size.currentText()
        return [(app_command(self.checkout, app, videos_dir() / app.video(size), self.seconds.value(),
                             self.music.isChecked(), size), videos_dir() / app.video(size)) for app in self.ticked()]

    def _play_item(self, item: QListWidgetItem) -> None:
        video = videos_dir() / item.data(Qt.ItemDataRole.UserRole).video(self.size.currentText())
        if video.is_file() and self.play is not None and not self.running():
            self.play(video)
