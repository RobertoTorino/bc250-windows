# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine: the script's copy and its program, the elevated copy's command line, the status as the script prints
it and what the app reads without an administrator. Nothing here runs the script or touches a boot entry."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

from efi_bootloader import engine
from efi_bootloader.elevated import Declined

SUITE = Path(__file__).resolve().parents[3]
HASH = "e8b7e3b2ae4f046d7c65d38d3183a8d06c2a31db22274f8ac6f1ba80927719f6"
OTHER = "c29172f2" + "0" * 56

# The shape of "install.ps1 status" (identifiers made up): the fix kept, this start through it.
KEPT = f"""board: ASRock BC-250, BIOS P5.00
boot order:
  {{11111111-0000-0000-0000-000000000001}}  \\EFI\\bc250\\bc250acpi.efi  BC-250 ACPI fix
  {{bootmgr}}  \\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI  Windows Boot Manager
next start only: not set
EFI partition, \\EFI\\bc250:
  bc250acpi.efi                87194  {HASH}
this start went through: BC-250 ACPI fix
status of this start: version=0.2.1 bc250=1 already=0 pm=1 stub=1 dropped=1 pstates=8 cpus=12 c2=0x414 err=0x0
core unlock guard: not set
start log, oldest first (the time is the BIOS clock's):
  #1     2026-12-11 01:20:00  started Windows                      cores=off mask=0x77>0x100 smu=0x100 threads=0 found=0 guard=0
picture sizes the firmware offers: not recorded (bc250acpi.efi 0.2.1 and later)
"""

# The same board with more in its start log: a start that got stuck, one the program restarted itself, and a restart that
# hung before the program.
HUNG = KEPT[:KEPT.index("start log, ")] + """start log, oldest first (the time is the BIOS clock's):
  #1     2026-12-11 01:20:00  started Windows                      cores=off mask=0x77>0x100 smu=0x100 threads=0 found=0 guard=0
  #2     2026-12-11 02:00:00  began, went no further               cores=off mask=0x77>0x100 smu=0x100 threads=0 found=0 guard=0
  #3     2026-12-12 09:09:40  restarted the board itself (core unlock) cores=applied mask=0x77>0xFF smu=0x1 threads=12 found=1 guard=1
  #4     2026-12-12 09:10:05  started Windows                      cores=already mask=0xFF>0x100 smu=0x100 threads=16 found=1 guard=0
restarts that hung before the program, or waited in the BIOS:
  Windows closed at 2026-12-12 09:00:00, the next start was #3 at 2026-12-12 09:09:40
picture sizes the firmware offers: not recorded (bc250acpi.efi 0.2.1 and later)
"""

# After "test" and a restart: the test entry last in the order, this start through it.
TESTED = f"""board: ASRock BC-250, BIOS P5.00
boot order:
  {{bootmgr}}  \\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI  Windows Boot Manager
  {{11111111-0000-0000-0000-000000000003}}  \\EFI\\bc250\\bc250acpi-test.efi  BC-250 ACPI fix (test)
next start only: not set
EFI partition, \\EFI\\bc250:
  bc250acpi-test.efi           85807  {OTHER}
this start went through: BC-250 ACPI fix (test)
status of this start: version=0.2.1 bc250=1 already=0 pm=1 stub=1 dropped=1 pstates=8 cpus=12 c2=0x414 err=0x0
core unlock guard: not set
"""

# A board without the fix.
PLAIN = """board: ASRock BC-250, BIOS P5.00
boot order:
  {bootmgr}  \\EFI\\MICROSOFT\\BOOT\\BOOTMGFW.EFI  Windows Boot Manager
next start only: not set
EFI partition, \\EFI\\bc250:
  (no such folder)
this start went through: Windows Boot Manager
status of this start: none: it did not go through bc250acpi.efi
core unlock guard: not set
"""


# --- The script and its program ------------------------------------------------------------------------------

def test_the_script_is_a_copy_of_the_pre_boot_programs():
    """board/install.ps1 is bc250-acpi-efi's, byte for byte: one script, tested once."""
    source = SUITE / "bc250-acpi-efi" / "board" / "install.ps1"
    if not source.is_file():
        pytest.skip("no bc250-acpi-efi folder beside the app (a staged release)")
    assert engine.SCRIPT.read_bytes() == source.read_bytes()


def test_the_program_is_the_one_its_checksum_names():
    assert engine.PROGRAM.is_file()
    assert hashlib.sha256(engine.PROGRAM.read_bytes()).hexdigest() == engine.program_hash() == HASH


def test_the_script_knows_every_action_the_app_runs():
    script = engine.SCRIPT.read_text(encoding="utf-8")
    for action in engine.ACTIONS:
        assert f"\n'{action}' {{" in script
    assert f"$Label = '{engine.LABEL}'; $TestLabel = '{engine.TEST_LABEL}'" in script


# --- The elevated copy ---------------------------------------------------------------------------------------

def test_the_elevated_copy_runs_the_script_and_writes_its_output(tmp_path):
    seen = {}

    def run(argv, stdout, **kwargs):
        seen["argv"] = argv
        stdout.write(b"boot order:\r\n")
        return subprocess.CompletedProcess(argv, 3)

    output = tmp_path / engine.OUTPUT
    assert engine.run_request("status", output, run) == 3
    assert seen["argv"][-3:] == ["-File", str(engine.SCRIPT), "status"]
    assert seen["argv"][0].lower().endswith(r"windowspowershell\v1.0\powershell.exe")
    assert output.read_bytes() == b"boot order:\r\n"


@pytest.mark.parametrize("action, name", [("cores-on", engine.OUTPUT), ("status; whoami", engine.OUTPUT),
                                          ("status", "other.txt"), ("", engine.OUTPUT)])
def test_the_elevated_copy_takes_only_its_own_actions_and_file(tmp_path, action, name):
    def run(*args, **kwargs):
        raise AssertionError("the script must not run")

    assert engine.run_request(action, tmp_path / name, run) == engine.BAD_REQUEST
    assert not (tmp_path / name).exists()


def test_the_elevated_command_from_a_checkout(tmp_path):
    command = engine.elevated_command("test", tmp_path / engine.OUTPUT)
    assert Path(command[0]).parent == Path(sys.executable).parent
    assert command[1] == "-c" and "efi_bootloader.__main__" in command[2]
    assert command[3:] == ["--engine", "test", str(tmp_path / engine.OUTPUT)]


def test_the_elevated_command_of_the_installed_program(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert engine.elevated_command("remove", tmp_path / "o") == [sys.executable, "--engine", "remove",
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
        Path(argv[-1]).write_bytes(KEPT.replace("\n", "\r\n").encode())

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
    assert got == [("status", 0, KEPT)] and not runner.busy
    assert not (tmp_path / "data" / engine.OUTPUT).exists()         # read, then removed


def test_the_runner_says_when_the_prompt_was_declined(qapp, tmp_path):
    def launch(argv):
        raise Declined()

    runner = engine.EngineRunner(launch=launch, output=tmp_path / engine.OUTPUT)
    got = []
    runner.declined.connect(got.append)
    runner.start("test")
    wait_for(qapp, lambda: got)
    assert got == ["test"] and not runner.busy


def test_the_runner_says_when_windows_did_not_start_the_action(qapp, tmp_path):
    def launch(argv):
        raise OSError(5, "Access is denied")

    runner = engine.EngineRunner(launch=launch, output=tmp_path / engine.OUTPUT)
    got = []
    runner.failed.connect(lambda action, why: got.append((action, why)))
    runner.start("remove")
    wait_for(qapp, lambda: got)
    assert got == [("remove", "Windows did not start the action: Access is denied.")]


def test_the_runner_takes_only_the_scripts_actions(qapp, tmp_path):
    with pytest.raises(ValueError):
        engine.EngineRunner(launch=FakeProcess, output=tmp_path / engine.OUTPUT).start("cores-on")


# --- The status ----------------------------------------------------------------------------------------------

def test_status_of_a_board_that_keeps_the_fix():
    status = engine.parse_status(KEPT)
    assert status.kept and status.installed and not status.test_set and not status.through_test
    assert status.entry == "BC-250 ACPI fix" and status.next_only == ""
    assert status.files == {"bc250acpi.efi": HASH}
    assert status.steps == "8" and status.fields["cpus"] == "12" and status.fields["err"] == "0x0"
    assert status.same_program("bc250acpi.efi") is True and status.same_program("bc250acpi-test.efi") is None


def test_status_after_a_start_through_the_test_entry():
    status = engine.parse_status(TESTED)
    assert status.through_test and status.test_set and status.installed and not status.kept
    assert status.same_program("bc250acpi-test.efi") is False


def test_status_of_a_board_without_the_fix():
    status = engine.parse_status(PLAIN)
    assert not status.installed and not status.kept and not status.through_test
    assert status.files == {} and status.line == "" and status.steps == ""
    assert status.entry == "Windows Boot Manager"


def test_the_entry_for_the_next_start_only():
    text = PLAIN.replace("next start only: not set", "next start only: {11111111-0000-0000-0000-000000000003}")
    assert engine.parse_status(text).next_only == "{11111111-0000-0000-0000-000000000003}"


def test_text_that_is_no_status():
    assert engine.parse_status("run this in an administrator PowerShell\n") is None
    assert engine.parse_status("") is None


def test_the_test_entry_is_not_taken_for_the_kept_one():
    """Its name starts with the kept entry's: first in the order, it does not count as kept."""
    first = TESTED.splitlines()
    first[2], first[3] = first[3], first[2]
    status = engine.parse_status("\n".join(first) + "\n")
    assert not status.kept and status.installed


# --- Without an administrator --------------------------------------------------------------------------------

def test_the_fixs_tables_among_the_ones_windows_loaded():
    with_fix = ["SSD1\\BC250_\\BC250PM_", "SSD2\\BC250_\\BC250STB", "SSDT\\AMD\\AmdTable"]
    assert engine.fix_tables(lambda: with_fix) == with_fix[:2]
    assert engine.fix_tables(lambda: ["SSD1\\AMD\\AmdTable", "SSDT\\AMD\\AMD_CPU"]) == []
    assert engine.fix_tables(lambda: []) == []


def test_the_boards_gpu_among_windows_devices():
    assert engine.has_bc250_gpu(lambda: ["VEN_1022&DEV_1480&SUBSYS_14801022&REV_00",
                                         "VEN_1002&DEV_13FE&SUBSYS_13FE1002&REV_00"])
    assert not engine.has_bc250_gpu(lambda: ["VEN_10DE&DEV_2684&SUBSYS_00000000&REV_A1"])


@pytest.mark.parametrize("version, modded", [("P5.00", False), ("P3.00", False), ("", False), ("P3.00_MOD", True),
                                             ("P3.00 MeiMeiDXE v3", True), ("P2.00 Unlocked", True)])
def test_a_bios_version_that_looks_modded(version, modded):
    assert engine.modded_bios(lambda: version) == (version if modded else "")


def test_the_registry_reads_work_on_this_machine():
    """Read only, whatever the machine is: lists of names, no error."""
    assert isinstance(engine.fix_tables(), list) and isinstance(engine.has_bc250_gpu(), bool)
    assert isinstance(engine._bios_version(), str)


# --- The start log and the idle states -----------------------------------------------------------------------

def test_the_start_log_is_read_with_what_each_start_reached():
    status = engine.parse_status(HUNG)
    assert [(start.number, start.windows, start.stuck, start.cores) for start in status.starts] == [
        ("1", True, False, "off"), ("2", False, True, "off"), ("3", False, False, "applied"), ("4", True, False, "already")]
    assert status.starts[2].reached == "restarted the board itself (core unlock)"
    assert status.hung == ["Windows closed at 2026-12-12 09:00:00, the next start was #3 at 2026-12-12 09:09:40"]
    assert status.kept and status.entry == engine.LABEL


def test_the_hung_restarts_are_none_or_unknown():
    line = "restarts that hung before the program: "
    assert engine.parse_status(KEPT + line + "none since #1\n").hung == []
    assert engine.parse_status(KEPT + line + "unknown, this start is not in the start log\n").hung is None
    assert engine.parse_status(KEPT).hung is None and engine.parse_status(PLAIN).starts == []


def test_the_app_reads_the_lines_the_script_writes():
    """The words parse_status looks for are the script's own."""
    script = engine.SCRIPT.read_text(encoding="utf-8")
    for words in ("start log, oldest first", "restarts that hung before the program, or waited in the BIOS:",
                  "restarts that hung before the program: none", "'started Windows'", "'restarted the board itself'"):
        assert words in script, words


def test_the_idle_states_follow_the_port_of_c2():
    assert engine.parse_status(KEPT).idle_states == "2"
    assert engine.parse_status(KEPT.replace("c2=0x414", "c2=0x0")).idle_states == "1"
    assert engine.parse_status(KEPT.replace("c2=0x414", "c2=?")).idle_states == ""
    assert engine.parse_status(PLAIN).idle_states == ""


def test_the_installer_says_that_the_board_is_unchanged():
    script = (Path(engine.__file__).resolve().parents[1] / "install.ps1").read_text(encoding="utf-8")
    assert "Installing the app changed nothing on the board. Put the fix on it from the app's window." in script
