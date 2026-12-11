# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine: the script's copy, the elevated copy's command line, the status as the script prints it and the cores
Windows runs. Nothing here runs the script or touches the EFI partition."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

from core_unlock import engine
from core_unlock.elevated import Declined

SUITE = Path(__file__).resolve().parents[3]
HASH = "068df30517e7c4dd4e36cb8a2913410faeb905613a214ed70d32d8037e707bc1"
EMPTY = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

# "install.ps1 status" on the test board, 10 December 2026: the program kept, the switch on, a cold start unlocked.
UNLOCKED = f"""board: ASRock AMD BC-250, BIOS P5.00
boot order:
  {{7db04bcc-f3c1-11f1-a6da-de87615674ab}}  \\EFI\\BC250\\BC250ACPI.EFI  BC-250 ACPI fix
  {{bootmgr}}  \\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI  Windows Boot Manager
next start only: not set
EFI partition, \\EFI\\bc250:
  bc250acpi.efi                85807  {HASH}
  cores.on                         0  {EMPTY}
this start went through: BC-250 ACPI fix
status of this start: version=0.2.1 bc250=1 already=0 pm=1 stub=1 dropped=1 pstates=8 cpus=16 c2=0x414 err=0x0 cores=already mask=0xFF>0x100 smu=0x100 guard=0 found=1
core unlock guard: not set
picture sizes the firmware offers: cur=1024x768 modes=2560x1440,640x480,800x600,1024x768
boot option highestmode: on
"""

# The same board before cores-on: the program kept, no switch.
KEPT_OFF = f"""board: ASRock AMD BC-250, BIOS P5.00
boot order:
  {{7db04bcc-f3c1-11f1-a6da-de87615674ab}}  \\EFI\\bc250\\bc250acpi.efi  BC-250 ACPI fix
  {{bootmgr}}  \\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI  Windows Boot Manager
next start only: not set
EFI partition, \\EFI\\bc250:
  bc250acpi.efi                85807  {HASH}
this start went through: BC-250 ACPI fix
status of this start: version=0.2.1 bc250=1 already=0 pm=1 stub=1 dropped=1 pstates=8 cpus=12 c2=0x414 err=0x0 cores=off mask=0x100>0x100 smu=0x100 guard=0 found=0
core unlock guard: not set
"""

# A start that restarted for the unlock and found the cores still down (identifiers made up).
GUARDED = KEPT_OFF.replace(
    f"  bc250acpi.efi                85807  {HASH}\n",
    f"  bc250acpi.efi                85807  {HASH}\n  cores.on                         0  {EMPTY}\n").replace(
    "cores=off mask=0x100>0x100", "cores=guard mask=0xFF>0x100").replace(
    "guard=0 found=0\ncore unlock guard: not set", "guard=1 found=1\ncore unlock guard: SET")

# A board without the program: the switch alone does nothing.
PLAIN = f"""board: ASRock AMD BC-250, BIOS P5.00
boot order:
  {{bootmgr}}  \\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI  Windows Boot Manager
next start only: not set
EFI partition, \\EFI\\bc250:
  cores.on                         0  {EMPTY}
this start went through: Windows Boot Manager
status of this start: none: it did not go through bc250acpi.efi
core unlock guard: not set
"""

# A start through bc250acpi.efi 0.1.0, which knows no unlock: its status line has no cores=.
OLDER = KEPT_OFF.replace(
    "version=0.2.1 bc250=1 already=0 pm=1 stub=1 dropped=1 pstates=8 cpus=12 c2=0x414 err=0x0 cores=off "
    "mask=0x100>0x100 smu=0x100 guard=0 found=0", "version=0.1.0 bc250=1 already=0 pm=1 stub=1 dropped=1 pstates=8 "
    "cpus=12 c2=0x414 err=0x0")


# --- The script ----------------------------------------------------------------------------------------------

def test_the_script_is_a_copy_of_the_pre_boot_programs():
    """board/install.ps1 is bc250-acpi-efi's, byte for byte: one script, tested once."""
    source = SUITE / "bc250-acpi-efi" / "board" / "install.ps1"
    if not source.is_file():
        pytest.skip("no bc250-acpi-efi folder beside the app (a staged release)")
    assert engine.SCRIPT.read_bytes() == source.read_bytes()


def test_the_script_knows_every_action_the_app_runs():
    script = engine.SCRIPT.read_text(encoding="utf-8")
    for action in engine.ACTIONS:
        assert f"\n'{action}' {{" in script
    assert f"$Label = '{engine.LABEL}';" in script
    assert f"\\EFI\\bc250\\{engine.SWITCH}" in script and '"core unlock guard: "' in script


def test_every_word_of_the_program_has_its_text():
    """The status line's cores= takes the words of bc250_cores.h and main.c: each one is explained."""
    source = SUITE / "bc250-acpi-efi" / "src"
    if not source.is_dir():
        pytest.skip("no bc250-acpi-efi folder beside the app (a staged release)")
    header = (source / "bc250_cores.h").read_text(encoding="utf-8")
    words = set(re.findall(r'return "(\w+)";', header)) | {"off"}
    assert words == set(engine.VERDICTS)
    assert 'r->cores = "off"' in (source / "main.c").read_text(encoding="utf-8")


# --- The elevated copy ---------------------------------------------------------------------------------------

def test_the_elevated_copy_runs_the_script_and_writes_its_output(tmp_path):
    seen = {}

    def run(argv, stdout, **kwargs):
        seen["argv"] = argv
        stdout.write(b"boot order:\r\n")
        return subprocess.CompletedProcess(argv, 3)

    output = tmp_path / engine.OUTPUT
    assert engine.run_request("cores-on", output, run) == 3
    assert seen["argv"][-3:] == ["-File", str(engine.SCRIPT), "cores-on"]
    assert seen["argv"][0].lower().endswith(r"windowspowershell\v1.0\powershell.exe")
    assert output.read_bytes() == b"boot order:\r\n"


@pytest.mark.parametrize("action, name", [("persist", engine.OUTPUT), ("remove", engine.OUTPUT),
                                          ("status; whoami", engine.OUTPUT), ("status", "other.txt"),
                                          ("", engine.OUTPUT)])
def test_the_elevated_copy_takes_only_its_own_actions_and_file(tmp_path, action, name):
    """Win Persistent ACPI's actions are not this app's: it never changes a boot entry."""
    def run(*args, **kwargs):
        raise AssertionError("the script must not run")

    assert engine.run_request(action, tmp_path / name, run) == engine.BAD_REQUEST
    assert not (tmp_path / name).exists()


def test_the_elevated_command_from_a_checkout(tmp_path):
    command = engine.elevated_command("status", tmp_path / engine.OUTPUT)
    assert Path(command[0]).parent == Path(sys.executable).parent
    assert command[1] == "-c" and "core_unlock.__main__" in command[2]
    assert command[3:] == ["--engine", "status", str(tmp_path / engine.OUTPUT)]


def test_the_elevated_command_of_the_installed_program(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert engine.elevated_command("cores-off", tmp_path / "o") == [sys.executable, "--engine", "cores-off",
                                                                    str(tmp_path / "o")]


def test_read_output_takes_utf8_and_the_consoles_code_page(tmp_path):
    path = tmp_path / "out"
    path.write_bytes("﻿boot order:\r\n  x\r\n".encode("utf-8"))
    assert engine.read_output(path) == "boot order:\n  x\n"
    path.write_bytes(b"caf\x82\r\n")                    # not UTF-8
    assert engine.read_output(path).endswith("\n")
    assert engine.read_output(tmp_path / "missing") == ""


# --- The runner ----------------------------------------------------------------------------------------------

class FakeProcess:
    def __init__(self, argv):
        self.argv = argv
        Path(argv[-1]).write_bytes(UNLOCKED.replace("\n", "\r\n").encode())

    def poll(self):
        return 0


def wait_for(qapp, done, limit_ms: int = 5000):
    from PyQt6.QtTest import QTest
    waited = 0
    while not done() and waited < limit_ms:
        QTest.qWait(20)
        waited += 20
    assert done()


def test_the_runner_gives_the_output_when_the_action_ended(qapp, tmp_path):
    runner = engine.EngineRunner(launch=FakeProcess, output=tmp_path / "data" / engine.OUTPUT)
    got = []
    runner.finished.connect(lambda action, code, text: got.append((action, code, text)))
    runner.start("status")
    assert runner.busy
    with pytest.raises(RuntimeError):
        runner.start("status")
    wait_for(qapp, lambda: got)
    assert got == [("status", 0, UNLOCKED)] and not runner.busy
    assert not (tmp_path / "data" / engine.OUTPUT).exists()         # read, then removed


def test_the_runner_says_when_the_prompt_was_declined(qapp, tmp_path):
    def launch(argv):
        raise Declined()

    runner = engine.EngineRunner(launch=launch, output=tmp_path / engine.OUTPUT)
    got = []
    runner.declined.connect(got.append)
    runner.start("cores-on")
    wait_for(qapp, lambda: got)
    assert got == ["cores-on"] and not runner.busy


def test_the_runner_says_when_windows_did_not_start_the_action(qapp, tmp_path):
    def launch(argv):
        raise OSError(5, "Access is denied")

    runner = engine.EngineRunner(launch=launch, output=tmp_path / engine.OUTPUT)
    got = []
    runner.failed.connect(lambda action, why: got.append((action, why)))
    runner.start("cores-off")
    wait_for(qapp, lambda: got)
    assert got == [("cores-off", "Windows did not start the action: Access is denied.")]


def test_the_runner_takes_only_the_apps_actions(qapp, tmp_path):
    with pytest.raises(ValueError):
        engine.EngineRunner(launch=FakeProcess, output=tmp_path / engine.OUTPUT).start("persist")


# --- The status ----------------------------------------------------------------------------------------------

def test_status_of_the_unlocked_board():
    status = engine.parse_status(UNLOCKED)
    assert status.kept and status.switch and not status.guard
    assert status.verdict == "already" and status.fields["cpus"] == "16" and status.fields["found"] == "1"
    assert status.files == {"bc250acpi.efi": HASH, "cores.on": EMPTY}
    assert status.entry == "BC-250 ACPI fix"


def test_status_before_the_switch():
    status = engine.parse_status(KEPT_OFF)
    assert status.kept and not status.switch and not status.guard and status.verdict == "off"


def test_status_with_the_guard_set():
    status = engine.parse_status(GUARDED)
    assert status.guard and status.switch and status.verdict == "guard"


def test_status_of_a_board_without_the_program():
    """The switch alone is there: nothing sends the unlock."""
    status = engine.parse_status(PLAIN)
    assert not status.kept and status.switch and status.verdict == "" and status.line == ""


def test_status_through_a_program_that_knows_no_unlock():
    status = engine.parse_status(OLDER)
    assert status.kept and status.verdict == "" and status.fields["version"] == "0.1.0"


def test_text_that_is_no_status():
    assert engine.parse_status("run this in an administrator PowerShell\n") is None
    assert engine.parse_status("") is None


def test_the_mask_the_program_read_before_it_did_anything():
    """mask=before>after: 0x100 is the program's value for not read, as the program before the mask read gives it
    while cores.on is off."""
    assert engine.parse_status(UNLOCKED).mask == "0xff"
    assert engine.parse_status(KEPT_OFF).mask == ""
    stock = KEPT_OFF.replace("mask=0x100>0x100", "mask=0x77>0x100")
    assert engine.parse_status(stock).mask == "0x77"
    assert engine.parse_status(PLAIN).mask == "" and engine.parse_status(OLDER).mask == ""


def test_the_window_says_what_the_program_did():
    assert engine.explain(engine.parse_status(GUARDED)).startswith("bc250acpi.efi: Stopped. The start before")
    assert engine.explain(engine.parse_status(PLAIN)) == "" and engine.explain(None) == ""
