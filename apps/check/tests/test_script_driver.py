# SPDX-License-Identifier: GPL-3.0-or-later
"""board-test.ps1 asks the board's GPU driver itself for every reading (issue 313): its offsets are those of core's
kmd, its questions carry kmd's command, layout number and size, and no reading starts the driver's tool."""

from __future__ import annotations

import ctypes
import re
from pathlib import Path

from bc250_core import kmd

SCRIPT = (Path(__file__).resolve().parents[1] / "board-test.ps1").read_text(encoding="utf-8")


def table(name: str) -> dict[str, int]:
    found = re.search(rf"^\${name} = @\{{(.*)\}}$", SCRIPT, re.MULTILINE)
    return {field: int(offset) for field, offset in re.findall(r"(\w+) = (\d+)", found[1])} if found else {}


def test_the_scripts_offsets_are_those_of_cores_layouts():
    for name, layout in (("KmdDpm", kmd.Dpm), ("KmdHwmon", kmd.Hwmon), ("KmdCurve", kmd.Curve), ("KmdCpu", kmd.Cpu)):
        found = table(name)
        assert len(found) >= 5, name
        assert found == {field: getattr(layout, field).offset for field in found}, name
        used = set(re.findall(rf"\${name}\.(\w+)", SCRIPT))
        assert used and used <= set(found), name            # every offset the script reads is in its table


def test_the_scripts_questions_are_cores():
    assert f"Ask-Kmd {kmd.RUN_DPM} {kmd.DPM_ABI} {ctypes.sizeof(kmd.Dpm)}" in SCRIPT
    assert f"Ask-Kmd {kmd.RUN_HWMON} {kmd.HWMON_ABI} {ctypes.sizeof(kmd.Hwmon)}" in SCRIPT
    assert f"Ask-Kmd {kmd.RUN_DPM_CURVE} {kmd.CURVE_ABI} {ctypes.sizeof(kmd.Curve)}" in SCRIPT
    assert f"-band {kmd.CURVE_VALID})" in SCRIPT and f"[Math]::Min((Kmd-U $b $KmdCurve.points), {kmd.CURVE_POINTS})" in SCRIPT
    assert f"{kmd.MAGIC:#x}u" in SCRIPT.lower() and f"return Send(data, command, {kmd.NO_SYNC});" in SCRIPT
    assert "== 0x1002" in SCRIPT and "== 0x13FE" in SCRIPT      # only the BC-250's own GPU is asked


def test_no_reading_starts_the_drivers_tool():
    """Nothing starts it anymore: the stages, the clock steps and the CPU's voltage were the last three."""
    assert "Run-Cli" not in SCRIPT and "$Cli)" not in SCRIPT and "$Cli =" not in SCRIPT and "bc250kmd_cli" not in SCRIPT
    assert "'telemetry'" not in SCRIPT and "@('vram')" not in SCRIPT and "Get-Kv" not in SCRIPT


def test_the_scripts_log_question_is_cores():
    """The C# names each place in the driver's log answer; core's kmd.Log has the same."""
    found = re.search(r"const int (LogSize = .*);", SCRIPT)
    numbers = {name: int(value) for name, value in re.findall(r"(\w+) = (\d+)", found[1])}
    assert numbers == {"LogSize": ctypes.sizeof(kmd.Log), "LogFirst": kmd.Log.first.offset,
                       "LogReturned": kmd.Log.returned.offset, "LogNext": kmd.Log.next.offset,
                       "LogLines": kmd.Log.lines.offset, "LogLine": ctypes.sizeof(kmd._LogLine),
                       "LogText": kmd._LogLine.text.offset}
    assert f"Send(data, {kmd.GET_LOG})" in SCRIPT and f"Math.Min(BitConverter.ToUInt32(data, LogReturned), {kmd.LOG_LINES}u)" in SCRIPT


def test_the_scripts_state_is_read_where_core_reads_it():
    """The driver's settings and records come from its own store in the registry, and the default from this install."""
    from bc250_core import kmd_settings
    assert f"$KmdState = 'HKLM:\\{kmd_settings.STATE}'" in SCRIPT and f"$KmdDefaults = 'HKLM:\\{kmd_settings.DEFAULTS}'" in SCRIPT
    names = set(re.findall(r"Read-State '(\w+)'", SCRIPT))
    assert names == {"DpmMode", "DpmLastMode", "DpmLastReason", "DpmMaxMHz", "CuModeLastApplied"}
    # None of them needs the default in the driver's code, which the script does not know
    assert all(name in kmd_settings.RECORDS or kmd_settings.SETTINGS[name].code is not None for name in names)
    assert "'state'" not in SCRIPT
    assert SCRIPT.count("(Has-State)") == 3                # what reads the store stops only when there is none


def test_the_scripts_cpu_question_is_cores():
    """The readback is the one question with HardwareAccess: the driver asks the chip, and sets nothing."""
    found = re.search(r"const int (CpuSize = .*);", SCRIPT)
    numbers = {name: int(value) for name, value in re.findall(r"(\w+) = (\d+)", found[1])}
    assert numbers == {"CpuSize": ctypes.sizeof(kmd.Cpu), "CpuOp": kmd.Cpu.op.offset,
                       "CpuGeneration": kmd.Cpu.generation.offset, "CpuExpected": kmd.Cpu.expected_generation.offset}
    assert f"Ask({kmd.RUN_CPU}, {kmd.CPU_ABI}, CpuSize)" in SCRIPT and f"Send(data, {kmd.RUN_CPU}, {kmd.HARDWARE})" in SCRIPT
    assert f"BitConverter.GetBytes({kmd.CPU_READBACK}u).CopyTo(data, CpuOp)" in SCRIPT
    assert f"$KmdCpu.flags) -band {kmd.CPU_TEMPERATURE})" in SCRIPT
    assert sorted(re.findall(r"Send\(data, \w+, (\w+)\)", SCRIPT)) == ["1", "8"]    # no other question takes that flag


def test_the_stages_are_read_from_the_drivers_store():
    names = dict(re.findall(r"(\d+) = '([^']+)'", re.search(r"^\$KmdStages = @\{(.*)\}$", SCRIPT, re.MULTILINE)[1]))
    assert len(names) == 17 and names["39"] == "start: done" and names["91"] == "start failed"
    for record in ("StartRecord", "StopRecord"):
        assert f'"$at\\{record}"' in SCRIPT
    assert "0x7FFE02C4" in SCRIPT                           # this start's number, where the driver takes it

