# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows integration: the suite's folders under %LOCALAPPDATA% and %APPDATA% (suite_data(), suite_config()),
open_path() with the file's own program, a PowerShell window for launch_in_terminal(), PowerShell without one
for launch_hidden(), and Start-menu shortcuts.

Both take an optional exit file: PowerShell writes the command's exit status there when it ends, so a caller that does
not wait for it (the portal running an installer) can still tell when, and how, it finished.

Windows allows 260 characters in a path unless long paths are switched on (an administrator's registry setting,
off on most machines), so the suites keep what they create under PATH_BUDGET; tests/test_platform.py checks it
with a long user name."""

from __future__ import annotations

import base64
import os
import re
import subprocess
import sys
import threading
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePath

WINDOWS = sys.platform == "win32"
SUITE = "bc250-windows-suite"   # the suite's folders on Windows: %LOCALAPPDATA%\<SUITE> and %APPDATA%\<SUITE>
PATH_BUDGET = 240               # of Windows' 260 (MAX_PATH): room for a file name the suite did not choose
# Windows' process flags
NEW_CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x10)
NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

def _windows_folder(variable: str, fallback: str) -> Path:
    return Path(os.environ.get(variable) or Path.home() / fallback)


def local_data() -> Path:
    """Where an app keeps its data on this machine: %LOCALAPPDATA%."""
    return _windows_folder("LOCALAPPDATA", "AppData/Local")


def roaming_config() -> Path:
    """Where an app keeps its settings: %APPDATA% (it roams with the account)."""
    return _windows_folder("APPDATA", "AppData/Roaming")


def suite_data(suite: str) -> Path:
    """A suite's data folder, one for all its apps: %LOCALAPPDATA%\\<suite>."""
    return local_data() / suite


def suite_config(suite: str) -> Path:
    """A suite's settings folder: %APPDATA%\\<suite>."""
    return roaming_config() / suite


def app_data(app_id: str) -> Path:
    """An app's own data folder: %LOCALAPPDATA%\\bc250-windows-suite\\<app id>, where the suite writes only into its
    own folders (workspace rule 53)."""
    return suite_data(SUITE) / app_id


def start_menu() -> Path:
    """The user's Start-menu programs folder: where an app's shortcut goes."""
    return roaming_config() / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def private(text: str | PurePath) -> str:
    """*text* (a path, a message, a log line) with the user's folders written as Windows writes them for anyone:
    %LOCALAPPDATA%, %APPDATA% and %USERPROFILE%, so the user's name never shows on the screen or in a log (owner,
    29-10-2026: the privacy rule, "we don't do that anywhere"). Every place in the text, whatever its case."""
    text = str(text)
    folders = [(name, os.environ.get(name, "")) for name in ("LOCALAPPDATA", "APPDATA", "USERPROFILE")]
    folders.append(("USERPROFILE", str(Path.home())))
    for name, folder in sorted(((n, f.rstrip("\\/")) for n, f in folders if f), key=lambda nf: -len(nf[1])):
        if len(folder) > 3:                         # never a drive's root
            text = re.sub(re.escape(folder) + r"(?=[\\/]|\b|$)", lambda _m, n=name: f"%{n}%", text,
                          flags=re.IGNORECASE)
    return text


def expand(path: str) -> Path:
    """A path with %VARIABLE% and ~ written out, as written in a manifest."""
    return Path(os.path.expandvars(os.path.expanduser(path)))


def open_path(target: str | Path) -> bool:
    """Open a file, folder or URL with its default program (os.startfile). False when nothing could open it."""
    try:
        os.startfile(str(target))  # type: ignore[attr-defined]  # Windows only
    except OSError:
        return False
    return True


def notify(app: str, title: str, text: str, icon: Path | None = None, window=None) -> bool:
    """A desktop notification from *app*, as the Bazzite suite's platform.notify sends one. Core's notify.py shows
    it: *window*'s taskbar button asks for attention, then the message comes. The *icon* is a file, as Windows has
    no icon names. False without a notification area."""
    from . import notify as shown           # PyQt6, which this module does not need for anything else
    return shown.notify(app, title, text, icon, window)


def allow_foreground() -> bool:
    """Windows' AllowSetForegroundWindow(ASFW_ANY), from the app in front: the next app may take the front, as the one
    started again does (a process started from the background is otherwise left behind). False when Windows
    refuses (this app is not in front)."""
    import ctypes
    return bool(ctypes.windll.user32.AllowSetForegroundWindow(-1))  # type: ignore[attr-defined]


def show_in_folder(path: str | Path) -> bool:
    """The folder of the file at *path* in Explorer, with the file selected, else the folder opened by itself. False
    when nothing opened it. A saved screenshot shows itself so (owner, 06-11-2026)."""
    path = Path(path)
    # Explorer may take the front: without it, its window opened behind the full-screen app (owner, 07-11-2026)
    allow_foreground()
    try:
        # Explorer's own syntax: one argument, "/select," and the path; it exits with 1 even when it worked.
        subprocess.Popen(f'explorer /select,"{path}"', stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    except OSError:
        return open_path(path.parent)
    return True


# Windows' touch keyboard (owner, 31-10-2026: R3 in the portable window): its host's own interface, ITipInvocation,
# shows or hides it; the host, TabTip.exe, is started first when it does not run. No administrator, no registry.
TABTIP = r"%CommonProgramFiles%\microsoft shared\ink\TabTip.exe"
TIP_HOST = "{4CE576FA-83DC-4F88-951C-9D0782B4E376}"         # UIHostNoLaunch: the running host only
TIP_INVOCATION = "{37C994E7-432B-4834-A2F7-DCE1F13B834B}"   # ITipInvocation: Toggle(HWND), after IUnknown's three


def toggle_touch_keyboard() -> None:
    """Windows' touch keyboard shown, or hidden when it shows. OSError when its host does not run (start it with
    start_touch_keyboard() and try again) or not on Windows."""
    if not WINDOWS:
        raise OSError("Only Windows has the touch keyboard.")
    import ctypes
    from ctypes import wintypes

    class Guid(ctypes.Structure):
        _fields_ = [("data1", ctypes.c_ulong), ("data2", ctypes.c_ushort), ("data3", ctypes.c_ushort),
                    ("data4", ctypes.c_ubyte * 8)]

    ole32, user32 = ctypes.windll.ole32, ctypes.windll.user32  # type: ignore[attr-defined]
    host, invocation = Guid(), Guid()
    ole32.CLSIDFromString(TIP_HOST, ctypes.byref(host))
    ole32.CLSIDFromString(TIP_INVOCATION, ctypes.byref(invocation))
    started = ole32.CoInitialize(None) in (0, 1)              # S_OK, S_FALSE; Qt's thread has COM already
    try:
        tip = ctypes.c_void_p()
        result = ole32.CoCreateInstance(ctypes.byref(host), None, 0x1 | 0x4, ctypes.byref(invocation),
                                        ctypes.byref(tip))    # in-process or local server
        if result != 0 or not tip:
            raise OSError(f"The touch keyboard's host does not answer (0x{result & 0xFFFFFFFF:08x}).")
        table = ctypes.cast(tip, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])
        toggle = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.HWND)(table[3])
        try:
            result = toggle(tip, user32.GetDesktopWindow())
        finally:
            release(tip)
        if result != 0:
            raise OSError(f"The touch keyboard did not open (0x{result & 0xFFFFFFFF:08x}).")
    finally:
        if started:
            ole32.CoUninitialize()


def start_touch_keyboard() -> None:
    """The touch keyboard's host started (Windows' shell, as it asks for UI access); OSError when it cannot."""
    if not WINDOWS:
        raise OSError("Only Windows has the touch keyboard.")
    program = expand(TABTIP)
    if not program.is_file():
        raise OSError("This Windows has no touch keyboard.")
    os.startfile(str(program))  # type: ignore[attr-defined]  # Windows only


# A window and its monitor as Windows has them, in the screen's own pixels (Qt's apps are per-monitor DPI aware): a
# full-screen window is placed on its monitor's rectangle exactly, as WindowManager does (owner, 07-11-2026: the
# portal's bottom row was cut off again on the TV). Rectangles are (left, top, width, height).
WS_CAPTION, WS_THICKFRAME = 0x00C00000, 0x00040000
SWP_NOACTIVATE, SWP_NOOWNERZORDER, SWP_FRAMECHANGED = 0x0010, 0x0200, 0x0020


def _user32():
    import ctypes
    windll = getattr(ctypes, "windll", None)
    if not WINDOWS or windll is None:
        raise OSError("Only Windows gives a window's place on its monitor.")
    return windll.user32


def window_rect(hwnd: int) -> tuple[int, int, int, int]:
    """The window's rectangle on the desktop (GetWindowRect); OSError off Windows or when Windows has no answer."""
    import ctypes
    from ctypes import wintypes
    rect = wintypes.RECT()
    if not _user32().GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
        raise OSError("Windows did not give the window's rectangle.")
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def monitor_rect(hwnd: int) -> tuple[int, int, int, int]:
    """The whole rectangle of the monitor the window is on (most of it, else the nearest): MonitorFromWindow and
    GetMonitorInfo's rcMonitor, the taskbar included."""
    import ctypes
    from ctypes import wintypes

    class MonitorInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD)]

    user32 = _user32()
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    monitor = user32.MonitorFromWindow(wintypes.HWND(hwnd), 2)     # MONITOR_DEFAULTTONEAREST
    info = MonitorInfo()
    info.cbSize = ctypes.sizeof(MonitorInfo)
    if not monitor or not user32.GetMonitorInfoW(wintypes.HMONITOR(monitor), ctypes.byref(info)):
        raise OSError("Windows did not give the window's monitor.")
    rect = info.rcMonitor
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def fill_monitor(hwnd: int, rect: tuple[int, int, int, int]) -> None:
    """The window on *rect* exactly (its monitor's), without a title bar or a sizing frame: they are taken away
    when Windows gave it one, as a full-screen window has none."""
    from ctypes import wintypes
    user32 = _user32()
    style = user32.GetWindowLongW(wintypes.HWND(hwnd), -16)        # GWL_STYLE
    if style & (WS_CAPTION | WS_THICKFRAME):
        user32.SetWindowLongW(wintypes.HWND(hwnd), -16, style & ~(WS_CAPTION | WS_THICKFRAME))
    left, top, width, height = rect
    if not user32.SetWindowPos(wintypes.HWND(hwnd), None, left, top, width, height,
                               SWP_NOACTIVATE | SWP_NOOWNERZORDER | SWP_FRAMECHANGED):
        raise OSError("Windows did not move the window onto its monitor.")


# The device's own screen, as Windows reports its connection (owner, 07-11-2026: no screen found by its name, hardware
# changes): QueryDisplayConfig's output technology of each active screen, the built-in ones' top-left corners.
BUILT_IN = (0x80000000, 6, 11, 13)      # DISPLAYCONFIG_OUTPUT_TECHNOLOGY_ INTERNAL, LVDS, DISPLAYPORT_ and UDI_EMBEDDED


def _active_paths(user32):
    """(Windows' path of each active screen, what gives such a path's name, \\\\.\\DISPLAY1), from QueryDisplayConfig."""
    import ctypes

    class Luid(ctypes.Structure):                       # two DWORDs, aligned as one
        _fields_ = [("low", ctypes.c_uint32), ("high", ctypes.c_int32)]

    class Path(ctypes.Structure):                       # DISPLAYCONFIG_PATH_INFO, 72 bytes
        _fields_ = [("source_adapter", Luid), ("source_id", ctypes.c_uint32), ("source_rest", ctypes.c_uint32 * 2),
                    ("target_adapter", Luid), ("target_id", ctypes.c_uint32), ("target_mode", ctypes.c_uint32),
                    ("output", ctypes.c_uint32), ("target_rest", ctypes.c_uint32 * 7), ("flags", ctypes.c_uint32)]

    class SourceName(ctypes.Structure):                 # DISPLAYCONFIG_SOURCE_DEVICE_NAME
        _fields_ = [("type", ctypes.c_uint32), ("size", ctypes.c_uint32), ("adapter", Luid),
                    ("id", ctypes.c_uint32), ("gdi", ctypes.c_wchar * 32)]

    paths, modes = ctypes.c_uint32(), ctypes.c_uint32()
    if user32.GetDisplayConfigBufferSizes(2, ctypes.byref(paths), ctypes.byref(modes)):     # QDC_ONLY_ACTIVE_PATHS
        raise OSError("Windows did not give its screens.")
    path_info, mode_info = (Path * paths.value)(), (ctypes.c_byte * (64 * max(modes.value, 1)))()
    if user32.QueryDisplayConfig(2, ctypes.byref(paths), path_info, ctypes.byref(modes), mode_info, None):
        raise OSError("Windows did not give its screens.")

    def gdi_name(path) -> str:
        name = SourceName(type=1, size=ctypes.sizeof(SourceName), adapter=path.source_adapter, id=path.source_id)
        # DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME
        return "" if user32.DisplayConfigGetDeviceInfo(ctypes.byref(name)) else name.gdi
    return path_info[:paths.value], gdi_name


def built_in_screens() -> list[tuple[int, int]]:
    """The top-left corners, on the desktop, of the screens built into the device (a handheld's own panel): Windows'
    QueryDisplayConfig for each active screen's connection, its source's monitor from EnumDisplayMonitors. Empty
    without one (a desktop PC, only a TV); OSError off Windows or when Windows has no answer."""
    import ctypes
    from ctypes import wintypes
    user32 = _user32()
    paths, gdi_name = _active_paths(user32)

    class MonitorInfo(ctypes.Structure):                # MONITORINFOEXW
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD), ("device", ctypes.c_wchar * 32)]

    built_in = set()
    for path in paths:
        if path.output not in BUILT_IN:
            continue
        if name := gdi_name(path):
            built_in.add(name)
    corners: list[tuple[int, int]] = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT),
                                  wintypes.LPARAM)

    def each(monitor, _hdc, _rect, _data):
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(MonitorInfo)
        if user32.GetMonitorInfoW(monitor, ctypes.byref(info)) and info.device in built_in:
            corners.append((info.rcMonitor.left, info.rcMonitor.top))
        return True

    user32.EnumDisplayMonitors(None, None, callback(each), 0)
    return corners


@dataclass(frozen=True)
class Screen:
    """An active screen as Windows reports it. A value it does not give is "" or 0."""
    device: str                         # \\.\DISPLAY1
    name: str                           # from its EDID
    maker: str                          # the EDID's three letters
    width: int                          # its preferred mode, as its EDID states it
    height: int
    hz: float


def maker_code(number: int) -> str:
    """The three letters of an EDID's maker, from the number Windows gives: five bits each, with the bytes swapped."""
    code = (number & 0xFF) << 8 | number >> 8
    letters = [code >> 10 & 31, code >> 5 & 31, code & 31]
    return "".join(chr(64 + letter) for letter in letters) if all(1 <= letter <= 26 for letter in letters) else ""


def edid_mode(edid: bytes) -> tuple[int, int, float]:
    """The preferred mode an EDID states, as (width, height, Hz): its first detailed timing. (0, 0, 0.0) where it has
    none."""
    timing = edid[54:72]
    clock = int.from_bytes(timing[:2], "little") * 10_000 if len(timing) == 18 else 0
    if not clock:
        return 0, 0, 0.0
    width, h_blank = timing[2] | (timing[4] & 0xF0) << 4, timing[3] | (timing[4] & 0x0F) << 8
    height, v_blank = timing[5] | (timing[7] & 0xF0) << 4, timing[6] | (timing[7] & 0x0F) << 8
    return (width, height, clock / ((width + h_blank) * (height + v_blank))) if width and height else (0, 0, 0.0)


def _edid(path: str) -> bytes:
    """The EDID Windows keeps of the monitor with the device path *path*, as \\\\?\\DISPLAY#XMD0030#5&41a81d0&0&UID1#{...};
    empty where it has none."""
    parts = path.removeprefix("\\\\?\\").split("#")
    if len(parts) < 3:
        return b""
    try:
        import winreg
        place = "SYSTEM\\CurrentControlSet\\Enum\\" + "\\".join(parts[:3]) + "\\Device Parameters"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, place) as key:
            found = winreg.QueryValueEx(key, "EDID")[0]
    except (ImportError, OSError):
        return b""
    return found if isinstance(found, bytes) else b""


def screens() -> list[Screen]:
    """The active screens with their name, maker and preferred mode. No serial number is read. OSError as
    built_in_screens() has it. The preferred mode is the EDID's own, from the copy Windows keeps: Windows' own answer
    (DisplayConfig's preferred mode) was 640x480 at 59.94 Hz for a TV whose EDID says 3840x2160 at 60 Hz, with the
    board's GPU driver (Windows on BC-250, 01-01-2027)."""
    import ctypes
    user32 = _user32()
    paths, gdi_name = _active_paths(user32)

    class TargetName(ctypes.Structure):                 # DISPLAYCONFIG_TARGET_DEVICE_NAME, 420 bytes
        _fields_ = [("type", ctypes.c_uint32), ("size", ctypes.c_uint32), ("adapter", ctypes.c_uint32 * 2),
                    ("id", ctypes.c_uint32), ("flags", ctypes.c_uint32), ("output", ctypes.c_uint32),
                    ("maker", ctypes.c_uint16), ("product", ctypes.c_uint16), ("connector", ctypes.c_uint32),
                    ("name", ctypes.c_wchar * 64), ("path", ctypes.c_wchar * 128)]

    def ask(kind: int, made, path):
        found = made(type=kind, size=ctypes.sizeof(made), id=path.target_id)
        found.adapter[:] = path.target_adapter.low, path.target_adapter.high & 0xFFFFFFFF
        return made() if user32.DisplayConfigGetDeviceInfo(ctypes.byref(found)) else found
    listed = []
    for path in paths:
        name = ask(2, TargetName, path)
        maker = maker_code(name.maker) if name.flags & 4 else ""                  # edidIdsValid
        listed.append(Screen(gdi_name(path), name.name.strip(), maker, *edid_mode(_edid(name.path))))
    return listed


_OUTSIDE = threading.Lock()
BUNDLE_VARIABLES = ("QT_PLUGIN_PATH", "QML2_IMPORT_PATH")     # what PyInstaller's PyQt6 hook sets for the app itself


def _get_dll_directory() -> str:
    import ctypes
    buffer = ctypes.create_unicode_buffer(32768)
    ctypes.windll.kernel32.GetDllDirectoryW(len(buffer), buffer)  # type: ignore[attr-defined]
    return buffer.value


def _set_dll_directory(folder: str | None) -> None:
    import ctypes
    ctypes.windll.kernel32.SetDllDirectoryW(folder)  # type: ignore[attr-defined]


def without_folder(path: str, folder: str) -> str:
    """PATH *path* without its entries that are *folder*."""
    gone = os.path.normcase(os.path.normpath(folder))
    return os.pathsep.join(p for p in path.split(os.pathsep) if p and os.path.normcase(os.path.normpath(p)) != gone)


@contextmanager
def outside_bundle() -> Iterator[None]:
    """A program started within it does not see what PyInstaller set up for the app itself.

    In an app built with PyInstaller, the bootloader sets the DLL directory to the app's _internal folder and the PyQt6
    hook puts that folder first on PATH (and sets BUNDLE_VARIABLES), and a program the app starts inherits them: Windows
    searches the DLL directory before System32, and Steam's folder has no VCRUNTIME140.dll, ucrtbase.dll or OpenSSL of
    its own. From the checkout nothing changes.

    The controller readers (gamepad.py, exit_keys.py) put SDL's variables back themselves, so a started program never
    gets SDL's dummy drivers. A test starts a program beside each reader.

    steam.py starts Steam within it, start_program() and play.py any other program. All of it is put back after."""
    bundle = getattr(sys, "_MEIPASS", None) if getattr(sys, "frozen", False) else None
    names = ("PATH", *BUNDLE_VARIABLES) if bundle else ()
    with _OUTSIDE:
        folder = _get_dll_directory() if bundle else ""
        saved = {name: os.environ.get(name) for name in names}
        try:
            if bundle:
                _set_dll_directory(None)
                os.environ["PATH"] = without_folder(saved["PATH"] or "", bundle)
            for name in names:
                if name != "PATH":
                    os.environ.pop(name, None)
            yield
        finally:
            if bundle:
                _set_dll_directory(folder or None)
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value


def start_program(argv: Sequence[str], cwd: Path | None = None) -> None:
    """*argv* started on its own, outside the app's bundle, in folder *cwd* (a game manager's emulator with a game,
    without Steam: owner, 30-10-2026); a thread collects it when it ends. OSError when it cannot start."""
    with outside_bundle():
        process = subprocess.Popen(list(argv), cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, start_new_session=True)
    threading.Thread(target=process.wait, name="program", daemon=True).start()


def _ps_quote(text: str | PurePath) -> str:
    """*text* as a PowerShell string literal: single quotes, a quote inside doubled."""
    return "'" + str(text).replace("'", "''") + "'"


def powershell_argv(script: str) -> list[str]:
    """powershell.exe running *script*, passed encoded (UTF-16LE, base64), so no quote, semicolon or ampersand in it
    reaches a command line parser."""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded]


def powershell_env(env: Mapping[str, str] | None = None) -> dict[str, str]:
    """*env* (this process's environment when not given) for a Windows PowerShell it starts: without PSModulePath,
    so Windows PowerShell makes its own. A Python started from the Microsoft Store's PowerShell 7 has that
    PowerShell's modules in it, and Windows PowerShell keeps a Store path: it loaded PowerShell 7's Utility and
    Archive, so Get-FileHash was missing and Expand-Archive failed."""
    found = dict(os.environ if env is None else env)
    for name in [name for name in found if name.upper() == "PSMODULEPATH"]:
        del found[name]
    return found


def powershell_command(command: str, *, keep_open: bool | str = True, exit_file: PurePath | None = None) -> str:
    """The PowerShell script launch_in_terminal() runs: the command, its status written to *exit_file*, and a "Press
    Enter" pause (always, only after a failure with keep_open="on_error", or none). The status is the last program's
    exit code, or 1 for an error PowerShell raised (errors stop the command, as bash's set -e would)."""
    lines = ["$ErrorActionPreference = 'Stop'", "$global:LASTEXITCODE = 0",
             f"try {{ {command} }} catch {{ Write-Host $_ -ForegroundColor Red; $global:LASTEXITCODE = 1 }}",
             "$s = [int]$LASTEXITCODE"]
    if exit_file is not None:
        lines.append(f"Set-Content -LiteralPath {_ps_quote(exit_file)} -Value $s -Encoding Ascii")
    pause = "Write-Host; Read-Host 'Press Enter to close' | Out-Null"
    if keep_open == "on_error":
        lines.append(f"if ($s -ne 0) {{ {pause} }}")
    elif keep_open:
        lines.append(pause)
    lines.append("exit $s")
    return "\n".join(lines)


def make_shortcut(link: Path, target: Path, arguments: str = "", *, workdir: Path | None = None,
                  icon: Path | None = None, description: str = "") -> None:
    """A Windows shortcut (.lnk) at *link* that starts *target* with *arguments*: the Start-menu or Desktop entry of
    an app. Written by Windows itself (WScript.Shell), so Explorer and the Start menu read it as their own.
    Raises RuntimeError when it could not be written."""
    if not WINDOWS:
        raise RuntimeError("Only Windows has shortcuts (.lnk).")
    link.parent.mkdir(parents=True, exist_ok=True)
    script = [f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut({_ps_quote(link)})",
              f"$s.TargetPath = {_ps_quote(target)}", f"$s.Arguments = {_ps_quote(arguments)}",
              f"$s.WorkingDirectory = {_ps_quote(workdir or target.parent)}",
              f"$s.Description = {_ps_quote(description)}"]
    if icon is not None:
        script.append(f"$s.IconLocation = {_ps_quote(icon)}")
    script.append("$s.Save()")
    result = subprocess.run(powershell_argv("\n".join(script)), capture_output=True, text=True,
                            creationflags=NO_WINDOW, env=powershell_env())
    if result.returncode != 0 or not link.is_file():
        raise RuntimeError(f"Could not write the shortcut {link}: {result.stderr.strip() or result.stdout.strip()}")


def launch_in_terminal(command: str, *, keep_open: bool | str = True, exit_file: PurePath | None = None) -> None:
    """Runs the PowerShell *command* in a window of its own (Windows' default terminal: Windows Terminal on Windows
    11), detached from this process so closing the GUI doesn't touch it. powershell_command() gives the script."""
    subprocess.Popen(powershell_argv(powershell_command(command, keep_open=keep_open, exit_file=exit_file)),
                     creationflags=NEW_CONSOLE | NEW_PROCESS_GROUP, env=powershell_env(),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def launch_hidden(command: str, *, log: Path, exit_file: PurePath | None = None) -> subprocess.Popen:
    """Runs the PowerShell *command* without a window (owner, 31-12-2026: no terminal when an app is installed or
    updated), on its own as launch_in_terminal() does. What it prints goes to the file *log*. Nobody can answer it: its
    input is empty, so an installer that asks something only in a terminal does not ask."""
    # Without $ProgressPreference first, PowerShell writes its own progress to the file, as XML
    script = ("$ProgressPreference = 'SilentlyContinue'\n[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n"
              + powershell_command(command, keep_open=False, exit_file=exit_file))
    with open(log, "wb") as out:
        return subprocess.Popen(powershell_argv(script), creationflags=NO_WINDOW | NEW_PROCESS_GROUP,
                                env=powershell_env(), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
