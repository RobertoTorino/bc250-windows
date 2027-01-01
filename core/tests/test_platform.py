# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys
from pathlib import Path, PureWindowsPath

import pytest

from bc250_core import platform


def test_expand(monkeypatch):
    monkeypatch.setenv("BC250_X", "abc")
    assert platform.expand("%BC250_X%/y").as_posix().endswith("abc/y")


@pytest.fixture
def windows(monkeypatch, tmp_path):
    monkeypatch.setattr(platform, "WINDOWS", True)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    return tmp_path


def test_the_suites_folders_on_windows(windows):
    assert platform.suite_data("bc250-windows-suite") == windows / "Local" / "bc250-windows-suite"
    assert platform.suite_config("bc250-windows-suite") == windows / "Roaming" / "bc250-windows-suite"
    assert platform.start_menu() == windows / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def test_an_apps_folder_is_in_the_suites(windows):
    """Workspace rule 53: an app writes only into the suite's folders."""
    assert platform.app_data("bc250-x") == windows / "Local" / "bc250-windows-suite" / "bc250-x"


def test_a_long_user_name_stays_within_the_path_budget():
    """Windows' 260 characters (long paths are off on most machines): the suite folder under a 20-character user
    name, with a venv holding PyQt6's deepest file, stays under PATH_BUDGET."""
    import PyQt6
    package = Path(PyQt6.__file__).parent
    deepest = max((p.relative_to(package.parent) for p in package.rglob("*")), key=lambda p: len(str(p)))
    local = PureWindowsPath("C:/Users") / ("u" * 20) / "AppData" / "Local"
    path = local / "bc250-windows-suite" / "venv" / "Lib" / "site-packages" / PureWindowsPath(deepest.as_posix())
    assert len(str(path)) <= platform.PATH_BUDGET < 260, path


def test_open_path_on_windows(windows, monkeypatch):
    opened = []
    monkeypatch.setattr(platform.os, "startfile", opened.append, raising=False)
    assert platform.open_path(windows / "a file.txt") and opened == [str(windows / "a file.txt")]

    def refuse(target):
        raise OSError("no program for it")
    monkeypatch.setattr(platform.os, "startfile", refuse, raising=False)
    assert not platform.open_path("x.unknown")


def test_notify_hands_on_to_cores_notification(monkeypatch, tmp_path):
    """platform.notify is the place the Bazzite suite has it: here it shows the notification of core's notify.py."""
    from bc250_core import notify
    sent = []
    monkeypatch.setattr(notify, "notify", lambda *args: sent.append(args) or True)
    icon = tmp_path / "icon.png"
    assert platform.notify("Win PCSX2 Manager", "No controller connected", "Switch your controller on.", icon)
    assert sent == [("Win PCSX2 Manager", "No controller connected", "Switch your controller on.", icon, None)]


def test_show_in_folder(monkeypatch, tmp_path):
    """A saved screenshot shows itself (owner, 06-11-2026): Explorer with the file selected, else the folder."""
    shot = tmp_path / "it's a shot.png"
    started, opened = [], []
    monkeypatch.setattr(platform, "allow_foreground", lambda: True)
    monkeypatch.setattr(platform.subprocess, "Popen", lambda command, **kw: started.append(command))
    assert platform.show_in_folder(shot) and started == [f'explorer /select,"{shot}"']

    def no_explorer(command, **kw):
        raise OSError("no Explorer")
    monkeypatch.setattr(platform.subprocess, "Popen", no_explorer)
    monkeypatch.setattr(platform, "open_path", lambda target: opened.append(target) or True)
    assert platform.show_in_folder(shot) and opened == [shot.parent]


def test_powershell_command():
    exit_file = PureWindowsPath("C:/Users/it's me/status")
    script = platform.powershell_command("cmd.exe /c exit 3", keep_open="on_error", exit_file=exit_file)
    assert script.splitlines() == [
        "$ErrorActionPreference = 'Stop'", "$global:LASTEXITCODE = 0",
        "try { cmd.exe /c exit 3 } catch { Write-Host $_ -ForegroundColor Red; $global:LASTEXITCODE = 1 }",
        "$s = [int]$LASTEXITCODE",
        r"Set-Content -LiteralPath 'C:\Users\it''s me\status' -Value $s -Encoding Ascii",
        "if ($s -ne 0) { Write-Host; Read-Host 'Press Enter to close' | Out-Null }",
        "exit $s"]
    assert "Read-Host" in platform.powershell_command("x")                      # keep_open=True: always
    plain = platform.powershell_command("x", keep_open=False)
    assert "Read-Host" not in plain and "Set-Content" not in plain


def test_powershell_argv_carries_the_script_encoded():
    argv = platform.powershell_argv("Write-Output \"a; b & 'c'\"")
    assert argv[:-1] == ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand"]
    assert base64.b64decode(argv[-1]).decode("utf-16-le") == "Write-Output \"a; b & 'c'\""


def test_powershell_gets_no_module_path_of_ours():
    env = platform.powershell_env({"PSModulePath": "C:/pwsh/Modules", "PATH": "C:/bin"})
    assert env == {"PATH": "C:/bin"}
    assert "PSMODULEPATH" not in {name.upper() for name in platform.powershell_env()}


@pytest.mark.skipif(shutil.which("powershell") is None, reason="Windows PowerShell")
def test_windows_powershell_keeps_its_own_modules(tmp_path):
    """Started from the Microsoft Store's PowerShell 7, Python had that PowerShell's modules in PSModulePath, and
    Windows PowerShell loaded its Utility: Get-FileHash was missing. A Utility that names Get-FileHash and has none
    stands in for it."""
    utility = tmp_path / "Modules" / "Microsoft.PowerShell.Utility"
    utility.mkdir(parents=True)
    (utility / "Microsoft.PowerShell.Utility.psd1").write_text(
        "@{ ModuleVersion = '9.9.9'; FunctionsToExport = @('Get-FileHash'); CmdletsToExport = @() }\n",
        encoding="ascii")
    script = "(Get-FileHash -LiteralPath $env:ComSpec -Algorithm SHA256).Hash"
    inherited = dict(platform.powershell_env(), PSModulePath=str(tmp_path / "Modules"))
    broken = subprocess.run(platform.powershell_argv(script), capture_output=True, text=True, timeout=60, env=inherited)
    assert "Get-FileHash" in broken.stderr                                        # the fault, as it was
    done = subprocess.run(platform.powershell_argv(script), capture_output=True, text=True, timeout=60,
                          env=platform.powershell_env(inherited))
    assert done.returncode == 0 and len(done.stdout.strip()) == 64


def test_launch_in_terminal_on_windows_opens_powershell(windows, monkeypatch):
    started = []
    monkeypatch.setattr(platform.subprocess, "Popen", lambda argv, **kw: started.append((argv, kw)))
    platform.launch_in_terminal("Write-Output hi", keep_open=False, exit_file=PureWindowsPath("C:/t/status"))
    argv, kw = started[0]
    assert argv == platform.powershell_argv(platform.powershell_command(
        "Write-Output hi", keep_open=False, exit_file=PureWindowsPath("C:/t/status")))
    assert kw["creationflags"] == platform.NEW_CONSOLE | platform.NEW_PROCESS_GROUP   # a window of its own
    assert "PSMODULEPATH" not in {name.upper() for name in kw["env"]}


def test_launch_hidden_shows_no_window(windows, monkeypatch, tmp_path):
    started = []
    monkeypatch.setattr(platform.subprocess, "Popen", lambda argv, **kw: started.append((argv, kw)))
    platform.launch_hidden("Write-Output hi", log=tmp_path / "log", exit_file=PureWindowsPath("C:/t/status"))
    argv, kw = started[0]
    script = base64.b64decode(argv[-1]).decode("utf-16-le")
    assert script.endswith(platform.powershell_command("Write-Output hi", keep_open=False,
                                                       exit_file=PureWindowsPath("C:/t/status")))
    assert kw["creationflags"] == platform.NO_WINDOW | platform.NEW_PROCESS_GROUP
    assert kw["stdin"] == subprocess.DEVNULL and kw["stdout"].name == str(tmp_path / "log")


@pytest.mark.skipif(shutil.which("powershell") is None, reason="Windows PowerShell")
def test_a_hidden_command_writes_its_lines_and_cannot_ask(tmp_path):
    """What an installer asks for its input, in a PowerShell of its own as the portal starts it: nobody can answer."""
    child = tmp_path / "child.ps1"
    child.write_text("Write-Host 'caf\u00e9'; Write-Host ([Console]::IsInputRedirected); exit 4\n", encoding="utf-8-sig")
    log, exit_file = tmp_path / "log", tmp_path / "status"
    process = platform.launch_hidden(f"powershell -NoProfile -ExecutionPolicy Bypass -File '{child}'", log=log,
                                     exit_file=exit_file)
    assert process.wait(60) == 4 and exit_file.read_text().strip() == "4"
    assert log.read_text(encoding="utf-8").split() == ["caf\u00e9", "True"]


def test_a_shortcut_is_windows(monkeypatch, tmp_path):
    monkeypatch.setattr(platform, "WINDOWS", False)
    with pytest.raises(RuntimeError, match="Only Windows"):
        platform.make_shortcut(tmp_path / "x.lnk", tmp_path / "x.exe")


@pytest.mark.parametrize("command, status", [("Write-Output hi", 0), ("cmd.exe /c exit 3", 3),
                                             ("Get-Item -LiteralPath 'C:/no/such/file'", 1),
                                             ("Write-Output \"it's; & fine\"", 0),
                                             ("cmd.exe /c exit 3; Write-Output after", 3)])
def test_powershell_reports_the_status(tmp_path, command, status):
    """The last program's exit code, 1 for PowerShell's own error, in the exit file (a quote in its path too)."""
    exit_file = tmp_path / "it's" / "status"
    exit_file.parent.mkdir()
    script = platform.powershell_command(command, keep_open=False, exit_file=exit_file)
    result = subprocess.run(platform.powershell_argv(script), capture_output=True, text=True, timeout=60)
    assert result.returncode == status
    assert exit_file.read_text().strip() == str(status)


def test_make_shortcut_writes_a_link(tmp_path):
    link = tmp_path / "Start Menu" / "It's an app.lnk"
    platform.make_shortcut(link, Path(sys.executable), '-c "print(1)"', description="A test")
    assert link.is_file() and link.read_bytes()[:4] == b"L\x00\x00\x00"                # a Shell Link header


def test_private_writes_the_users_folders_by_their_variable(monkeypatch):
    """The privacy rule (owner, 29-10-2026: a folder on the screen showed the user's name): the user's folders as
    %LOCALAPPDATA%, %APPDATA% and %USERPROFILE%, wherever they are in the text."""
    monkeypatch.setenv("USERPROFILE", r"C:\Users\Someone")
    monkeypatch.setenv("LOCALAPPDATA", r"C:\Users\Someone\AppData\Local")
    monkeypatch.setenv("APPDATA", r"C:\Users\Someone\AppData\Roaming")
    monkeypatch.setattr(Path, "home", lambda: Path(r"C:\Users\Someone"))
    assert platform.private(Path(r"C:\Users\Someone\AppData\Local\bc250-windows-suite\x")) == \
        r"%LOCALAPPDATA%\bc250-windows-suite\x"
    assert platform.private(r"Added: c:\users\someone\Games (2 games); kept C:\Users\Someone2\x") == \
        r"Added: %USERPROFILE%\Games (2 games); kept C:\Users\Someone2\x"      # a longer name is someone else
    assert platform.private(r"%APPDATA% or C:\Users\Someone\AppData\Roaming\s.ini") == r"%APPDATA% or %APPDATA%\s.ini"
    assert platform.private(r"D:\PSP") == r"D:\PSP"


def test_a_program_started_outside_the_bundle_misses_its_dlls(monkeypatch, tmp_path):
    """Windows itself: a child process finds a DLL by name in its parent's DLL directory, and not when it starts
    within outside_bundle()."""
    shutil.copy(Path(sys.base_prefix) / "DLLs" / "libffi-8.dll", tmp_path / "nexus-test-only.dll")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setenv("PATH", os.environ.get("SystemRoot", r"C:\Windows") + r"\System32")
    child = [sys.executable, "-c", "import ctypes; k = ctypes.windll.kernel32; k.LoadLibraryW.restype = "
             "ctypes.c_void_p; raise SystemExit(0 if k.LoadLibraryW('nexus-test-only.dll') else 1)"]
    before = platform._get_dll_directory()
    try:
        platform._set_dll_directory(str(tmp_path))
        assert subprocess.run(child).returncode == 0            # inherited, as Steam inherited the app's
        with platform.outside_bundle():
            assert subprocess.run(child).returncode == 1
        assert platform._get_dll_directory() == str(tmp_path)       # put back for the app's own DLLs
    finally:
        platform._set_dll_directory(before or None)


def test_the_touch_keyboard_is_windows_only_and_needs_its_host(monkeypatch, tmp_path):
    """R3's touch keyboard (owner, 31-10-2026): on a Windows without TabTip.exe, an OSError that says why; the host
    is started with Windows' shell."""
    monkeypatch.setattr(platform, "WINDOWS", False)
    for call in (platform.toggle_touch_keyboard, platform.start_touch_keyboard):
        with pytest.raises(OSError, match="Only Windows"):
            call()
    monkeypatch.setattr(platform, "WINDOWS", True)
    monkeypatch.setattr(platform, "TABTIP", str(tmp_path / "TabTip.exe"))
    with pytest.raises(OSError, match="no touch keyboard"):
        platform.start_touch_keyboard()
    (tmp_path / "TabTip.exe").write_bytes(b"")
    started = []
    monkeypatch.setattr(platform.os, "startfile", started.append, raising=False)
    platform.start_touch_keyboard()
    assert started == [str(tmp_path / "TabTip.exe")]


def test_the_built_in_screens_as_windows_has_them(desktop):
    """The device's own screen by its connection (owner, 07-11-2026): Windows' own answer."""
    assert all(isinstance(x, int) and isinstance(y, int) for x, y in platform.built_in_screens())


def test_the_screens_names_as_windows_has_them(desktop):
    found = platform.screens()
    assert found and all(screen.device.startswith("\\\\.\\DISPLAY") and screen.width > 0 for screen in found)


MI_TV = bytes(54) + bytes.fromhex("08e80030f2705a80b0588a00baa84200001e") + bytes(56)   # an EDID with its first timing alone


def test_a_screens_name_maker_and_preferred_mode(monkeypatch):
    """Windows' answers with the test's own values: one screen that has them, and one that gives no name or mode.
    The mode is the EDID's, here the Mi TV's of Windows on BC-250 (its timing alone, no serial number)."""
    import ctypes

    class User32:
        def GetDisplayConfigBufferSizes(self, _flags, paths, modes):  # noqa: N802 (Windows' name)
            paths._obj.value, modes._obj.value = 3, 1
            return 0

        def QueryDisplayConfig(self, _flags, paths, info, _modes, _mode_info, _topology):  # noqa: N802
            assert ctypes.sizeof(info[0]) == 72
            paths._obj.value = 2                                # fewer than there was room for
            info[0].target_id, info[1].target_id, info[1].source_id = 7, 8, 1
            return 0

        def DisplayConfigGetDeviceInfo(self, asked):  # noqa: N802
            found = asked._obj
            assert found.size == ctypes.sizeof(found) == {1: 84, 2: 420}[found.type]
            if found.type == 1:
                found.gdi = f"\\\\.\\DISPLAY{found.id + 1}"
            elif found.id == 8:
                return 31                                       # ERROR_GEN_FAILURE
            else:
                found.flags, found.maker, found.name = 5, 0xD94D, "BRAVIA"
                found.path = "\\\\?\\DISPLAY#SNY0001#5&1&0&UID7#{e6f07b5f-ee97-4a90-b076-33f57bf4eaa7}"
            return 0
    asked = []
    monkeypatch.setattr(platform, "_user32", User32)
    monkeypatch.setattr(platform, "_edid", lambda path: asked.append(path) or (MI_TV if "SNY0001" in path else b""))
    assert platform.screens() == [platform.Screen("\\\\.\\DISPLAY1", "BRAVIA", "SNY", 3840, 2160, 60.0),
                                  platform.Screen("\\\\.\\DISPLAY2", "", "", 0, 0, 0.0)]
    assert platform.maker_code(0) == "" and asked[0].startswith("\\\\?\\DISPLAY#SNY0001#")


def test_the_preferred_mode_is_the_edids_first_timing():
    """Windows said 640x480 at 59.94 Hz for this TV, whose EDID says 3840x2160 at 60 Hz (owner's board, 01-01-2027)."""
    assert platform.edid_mode(MI_TV) == (3840, 2160, 60.0)
    assert platform.edid_mode(b"") == platform.edid_mode(bytes(128)) == platform.edid_mode(MI_TV[:60]) == (0, 0, 0.0)
    assert platform._edid("") == platform._edid("\\\\?\\DISPLAY#NONE0000#no-such-monitor#{0}") == b""


def test_a_window_and_its_monitor_as_windows_has_them(monkeypatch):
    """window_rect, monitor_rect and fill_monitor, as WindowManager places a window: Windows' own answers."""
    import ctypes
    desktop = ctypes.windll.user32.GetDesktopWindow()
    left, top, width, height = platform.monitor_rect(desktop)
    assert width > 0 and height > 0
    assert platform.window_rect(desktop)[2] > 0
    monkeypatch.setattr(platform, "WINDOWS", False)
    for call in (lambda: platform.window_rect(1), lambda: platform.monitor_rect(1),
                 lambda: platform.fill_monitor(1, (0, 0, 1280, 720)), platform.built_in_screens):
        with pytest.raises(OSError, match="Only Windows"):
            call()


@pytest.mark.parametrize("reader", ["gamepad import PygameSource", "exit_keys import PadReader"])
def test_a_program_started_beside_a_controller_reader_gets_none_of_its_variables(reader):
    """Each reader has SDL's dummy drivers in the environment only while SDL starts. What the app starts after it never
    sees them, so outside_bundle() need not take them out."""
    pytest.importorskip("pygame")
    look = "import os; print(sorted(n for n in os.environ if n.startswith('SDL_') or n.startswith('PYGAME_')))"
    code = (f"import subprocess, sys\nfrom bc250_core.{reader} as Reader\nReader()\n"
            f"print('started', flush=True)\nsubprocess.run([sys.executable, '-c', {look!r}], check=True)")
    clean = {name: value for name, value in os.environ.items() if not name.startswith(("SDL_", "PYGAME_"))}
    ran = subprocess.run([sys.executable, "-c", code], env=clean, cwd=Path(platform.__file__).parents[1],
                         capture_output=True, text=True)
    assert ran.stdout.split() == ["started", "[]"], ran.stderr
