# SPDX-License-Identifier: GPL-3.0-or-later
# Win Board Test's engine. The counterpart of the Bazzite suite's test-board.sh, with the same line format and the
# same test numbers, so that a window made for one can read the other:
#   <date> <time> - [TEST NN] Name          opens a test
#   <date> <time> - TAG: text               TAG is SUCCESS, INFO, WARNING, ERROR, HINT or NOTE
#   <date> <time> - [SUMMARY] Test Results  then one line FAILURE, WARNING or SUCCESS
# A test's result is the worst tag it logged. Numbers 00 to 60 are the Bazzite tests; 70 and up exist on Windows only.
# Every test only reads, except tests 41 to 44 when asked (below). The window starts it with one administrator prompt
# per run (owner, 07-12-2026); without an administrator's rights some tests say what they could not read:
#   powershell -ExecutionPolicy Bypass -File board-test.ps1 [-Only 00,17] [-List] [-LogDir <folder>] [-LogFile <file>]
#              [-StopFile <file>] [-Stress [<s>]] [-Interval <s>] [-Bench [<s>] [-SaveBaseline]] [-DiskBench]
#              [-DiskWrite <GiB>] [-SpeedTest] [-NoDesktop] [-Gui]
# Tests 41 to 44 load the board, write or use the network, so they run only when asked, as on Bazzite:
#   -Stress [<seconds>] [-Interval <s>] test 41, at least 10 seconds, 120 without a value; a sample every 2 s
#   -Bench [<seconds>] [-SaveBaseline]  test 42, at least 5 seconds for each CPU measurement, 20 without a value
#   -DiskBench [-DiskWrite <GiB>]       test 43; -DiskWrite also writes a temporary file of 1 to 256 GiB
#   -SpeedTest                          test 44
# A wrong option stops the run before the first test, with exit code 1. -NoDesktop leaves out the copy of the report
# and its files in bc250-board-test on the Desktop. -Gui words the how-to-run lines for the window.
# The outside tools they use (vkpeak, memtest_vulkan, vkcube, speedtest) are found on PATH or under
# %LOCALAPPDATA%\bc250-windows-suite\tools.
# The report goes to -LogFile, else to bc250-test-results-<date>-<time>.log in -LogDir, by default
# %LOCALAPPDATA%\bc250-windows-suite\win-check\reports. A run elevated with another account's password has that
# account's %LOCALAPPDATA%, so the window gives the file. Each line goes to the report as it is written, so the window
# follows the file while the test runs. The run stops before the next test once -StopFile exists. The exit code is 0
# also when errors were found, as on Bazzite: the verdict is the summary line.
# -Stress and -Bench take a value or none, which a typed parameter cannot: they arrive in $Rest
[CmdletBinding(PositionalBinding = $false)]
param([string]$Only = '', [switch]$List,
      [string]$LogDir = (Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\win-check\reports'), [string]$LogFile = '',
      [string]$StopFile = '', [switch]$SaveBaseline, [switch]$DiskBench, [int]$DiskWrite = 0, [switch]$SpeedTest,
      [int]$Interval = 2, [switch]$NoDesktop, [switch]$Gui, [Parameter(ValueFromRemainingArguments = $true)] [string[]]$Rest)
$ErrorActionPreference = 'Stop'
$Stress = 0; $Bench = 0
for ($i = 0; $i -lt $Rest.Count; $i++) { $a = $Rest[$i]
  if ($a -notin '-Stress', '-Bench') { "Unknown option: $a"; exit 1 }
  $v = $(if ($i + 1 -lt $Rest.Count -and $Rest[$i + 1] -notlike '-*') { $Rest[++$i] } else { '' })
  if ($a -eq '-Stress') { if (-not $v) { $v = '120' }
    if ($v -notmatch '^\d+$' -or [int64]$v -lt 10) { 'The -Stress duration must be a whole number of at least 10 seconds.'; exit 1 }; $Stress = [int]$v }
  else { if (-not $v) { $v = '20' }
    if ($v -notmatch '^\d+$' -or [int64]$v -lt 5) { 'The -Bench duration must be a whole number of at least 5 seconds.'; exit 1 }; $Bench = [int]$v } }
if ($Interval -lt 1) { '-Interval must be a whole number of at least 1 second.'; exit 1 }
if ($SaveBaseline -and $Bench -le 0) { '-SaveBaseline only works together with -Bench.'; exit 1 }
if ($DiskWrite -lt 0 -or $DiskWrite -gt 256) { '-DiskWrite must be a whole number of GiB between 1 and 256.'; exit 1 }
$Guid = '{bc250acf-1f1e-4c0d-9a51-0b0c250acf01}'
$script:Err = $false; $script:Warn = $false; $script:Tests = [ordered]@{}

function Write-Line { param([string]$t) $l = "{0} - {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $t; $l; if ($script:LogFile) { Add-Content -LiteralPath $script:LogFile -Value $l -Encoding UTF8 } }
function Ok   { param([string]$t) Write-Line "SUCCESS: $t" }
function Info { param([string]$t) Write-Line "INFO: $t" }
function Hint { param([string]$t) Write-Line "HINT: $t" }
function Note { param([string]$t) Write-Line "NOTE: $t" }
function Warn { param([string]$t) $script:Warn = $true; Write-Line "WARNING: $t" }
function Fail { param([string]$t) $script:Err = $true; Write-Line "ERROR: $t" }
# A how-to-run line: the command line's words, or with -Gui the window's
function Howto { param([string]$Cli, [string]$Window) if ($Gui) { $Window } else { $Cli } }
function Test { param([string]$Id, [string]$Name, [string]$What, [scriptblock]$Do) $script:Tests[$Id] = [pscustomobject]@{ Id = $Id; Name = $Name; What = $What; Do = $Do } }
# A path with the user's folders written as Windows writes them for anyone, so no user name is in the report
function Private-Path { param([string]$p)
  foreach ($n in 'LOCALAPPDATA', 'APPDATA', 'USERPROFILE') { $f = [Environment]::GetEnvironmentVariable($n)
    if ($f -and $f.Length -gt 3 -and $p.StartsWith($f, [StringComparison]::OrdinalIgnoreCase)) { return "%$n%" + $p.Substring($f.Length) } }
  $p }
# An event's message on one line, with the user's folders written as Windows writes them for anyone
function Event-Text { param($e) $t = ("$($e.Message)" -replace '\s+', ' ').Trim()
  foreach ($n in 'LOCALAPPDATA', 'APPDATA', 'USERPROFILE') { $f = [Environment]::GetEnvironmentVariable($n); if ($f -and $f.Length -gt 3) { $t = $t.Replace($f, "%$n%") } }
  $t }
function Is-Admin { (New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }
# A program's output as lines of text. What it writes to its error stream is output too, not a failure of the test.
function Run-Tool { param([string]$Exe, [string[]]$a) $ErrorActionPreference = 'Continue'; @(& $Exe @a 2>&1 | ForEach-Object { "$_" }) }
# The CPU temperature from the driver's CPU readback (Read-Cpu), which needs an administrator. While the driver is busy
# it gives its older value, with the line "NOT read on the last message": $null then
function Read-CpuTemp { param([string[]]$Lines = @(Read-Cpu))
  if (@($Lines | Where-Object { $_ -match 'NOT read on the last message' }).Count) { return $null }
  $v = @($Lines | Where-Object { $_ -match '^cpu: \d+ mV.*, ([\d.]+) C\s*$' })[0]
  if ($v -and $v -match ', ([\d.]+) C\s*$') { [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture) } }
# Events of the System log by provider and id, newest first, from the last $Days days. Nothing found is not an error.
function Get-Events { param([string]$Provider, [int[]]$Id, [int]$Days = 14, [int]$Max = 20)
  $f = @{ LogName = 'System'; ProviderName = $Provider; StartTime = (Get-Date).AddDays(-$Days) }; if ($Id) { $f.Id = $Id }
  @(Get-WinEvent -FilterHashtable $f -MaxEvents $Max -ErrorAction SilentlyContinue)
}
# ---- the board's hardware monitor -------------------------------------------------------------------------------
# The tests read the sensors, clocks and power only through these functions. They ask the board's GPU driver itself
# (owner, 01-01-2027: no reading starts the driver's tool): one call of Windows, D3DKMTEscape, with the driver's own
# layout of each answer. The layouts are upstream's driver/kmd/bc250kmd_escape.h at the commit bc250-windows-driver pins,
# the same as core's kmd.py: $KmdDpm and $KmdHwmon hold kmd.py's fields with their offsets, and a test compares them.
# Both reads are open to every user and touch no hardware: the driver answers from a copy it keeps.
$KmdSource = @'
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
public static class Bc250Kmd {
  [StructLayout(LayoutKind.Sequential)] struct Adapter { public uint Handle; public uint LuidLow; public int LuidHigh; public uint Sources; public int Precise; }
  [StructLayout(LayoutKind.Sequential)] struct Enum2 { public uint Count; public IntPtr Adapters; }
  [StructLayout(LayoutKind.Sequential)] struct Query { public uint Handle; public int Type; public IntPtr Data; public uint Size; }
  [StructLayout(LayoutKind.Sequential)] struct Escape { public uint Adapter; public uint Device; public int Type; public uint Flags; public IntPtr Data; public uint Size; public uint Context; }
  [DllImport("gdi32.dll")] static extern int D3DKMTEnumAdapters2(ref Enum2 found);
  [DllImport("gdi32.dll")] static extern int D3DKMTQueryAdapterInfo(ref Query query);
  [DllImport("gdi32.dll")] static extern int D3DKMTEscape(ref Escape call);
  [DllImport("gdi32.dll")] static extern int D3DKMTCloseAdapter(ref uint handle);
  [DllImport("gdi32.dll")] static extern int D3DKMTQueryStatistics(IntPtr data);
  // The driver's log question (command 12), as core's kmd.Log has it: its size, where the first line wanted goes, where
  // the count of lines and the next line to ask for come back, where the lines begin, a line's size and its text
  const int LogSize = 10812, LogFirst = 24, LogReturned = 40, LogNext = 44, LogLines = 60, LogLine = 168, LogText = 8;
  // The CPU question (command 29), as core's kmd.Cpu has it: its size, where the operation goes, where the driver's
  // generation comes back and where a readback hands it in again
  const int CpuSize = 296, CpuOp = 24, CpuGeneration = 272, CpuExpected = 280;
  static uint board; static uint luidLow; static int luidHigh;
  // What Windows' graphics adapter says to a question of *type*, in *size* bytes; null when it refuses
  static byte[] Info(uint handle, int type, int size) {
    IntPtr data = Marshal.AllocHGlobal(size);
    try {
      for (int i = 0; i < size; i++) Marshal.WriteByte(data, i, 0);
      Query query = new Query(); query.Handle = handle; query.Type = type; query.Data = data; query.Size = (uint)size;
      if (D3DKMTQueryAdapterInfo(ref query) != 0) return null;
      byte[] found = new byte[size]; Marshal.Copy(data, found, 0, size); return found;
    } finally { Marshal.FreeHGlobal(data); }
  }
  // The BC-250's own GPU (PCI 1002:13FE), opened once and kept; 0 on another machine. No other driver is ever asked
  static uint Board() {
    if (board != 0) return board;
    Enum2 found = new Enum2();
    if (D3DKMTEnumAdapters2(ref found) != 0 || found.Count == 0) return 0;
    int each = Marshal.SizeOf(typeof(Adapter));
    found.Adapters = Marshal.AllocHGlobal(each * (int)found.Count);
    try {
      if (D3DKMTEnumAdapters2(ref found) != 0) return 0;
      for (int i = 0; i < found.Count; i++) {
        uint handle = (uint)Marshal.ReadInt32(found.Adapters, i * each);
        byte[] ids = Info(handle, 31, 28);      // KMTQAITYPE_PHYSICALADAPTERDEVICEIDS: the vendor at 4, the device at 8
        if (board == 0 && ids != null && BitConverter.ToUInt32(ids, 4) == 0x1002 && BitConverter.ToUInt32(ids, 8) == 0x13FE) {
          board = handle; luidLow = (uint)Marshal.ReadInt32(found.Adapters, i * each + 4); luidHigh = Marshal.ReadInt32(found.Adapters, i * each + 8);
        } else D3DKMTCloseAdapter(ref handle);
      }
    } finally { Marshal.FreeHGlobal(found.Adapters); }
    return board;
  }
  // A read sent to the driver, which fills *data* with its answer; false without the board's driver or when it refuses.
  // 0x30353242 is the driver's magic and *command* its question. Flag 8 is NoAdapterSynchronization, the flag a read
  // takes that the driver answers from a copy it keeps
  static bool Send(byte[] data, uint command) { return Send(data, command, 8); }
  static bool Send(byte[] data, uint command, uint flags) {
    uint handle = Board(); if (handle == 0) return false;
    BitConverter.GetBytes(0x30353242u).CopyTo(data, 0); BitConverter.GetBytes(command).CopyTo(data, 4);
    GCHandle pin = GCHandle.Alloc(data, GCHandleType.Pinned);
    try {
      Escape call = new Escape(); call.Adapter = handle; call.Flags = flags; call.Data = pin.AddrOfPinnedObject(); call.Size = (uint)data.Length;
      if (D3DKMTEscape(ref call) != 0) { D3DKMTCloseAdapter(ref board); board = 0; return false; }
    } finally { pin.Free(); }
    return BitConverter.ToUInt32(data, 8) == 0;
  }
  // The driver's answer to a read *command* in its layout of *abi*, *size* bytes; null without the board's driver
  public static byte[] Ask(uint command, uint abi, int size) {
    byte[] data = new byte[size]; BitConverter.GetBytes(abi).CopyTo(data, 20);
    return Send(data, command) ? data : null;
  }
  // The CPU's own readback (command 29, operation 1): the driver asks the chip for its voltage, its temperature and the
  // clock of each core, and sets nothing. It takes flag 1, HardwareAccess, and an administrator, and the generation a
  // plain read gave first. null without the board's driver or when it refuses
  public static byte[] Cpu() {
    byte[] before = Ask(29, 1, CpuSize); if (before == null) return null;
    byte[] data = new byte[CpuSize]; BitConverter.GetBytes(1u).CopyTo(data, 20); BitConverter.GetBytes(1u).CopyTo(data, CpuOp);
    Array.Copy(before, CpuGeneration, data, CpuExpected, 8);
    return Send(data, 29, 1) ? data : null;
  }
  // The driver's own log, a line each as the driver's tool printed it: the line's number, its seconds since the driver
  // was loaded, its text. The driver gives 64 lines at a time. Empty without the board's driver
  public static string[] Log() {
    List<string> found = new List<string>(); uint first = 0;
    for (int page = 0; page < 1024; page++) {
      byte[] data = new byte[LogSize]; BitConverter.GetBytes(first).CopyTo(data, LogFirst);
      if (!Send(data, 12)) break;
      int returned = (int)Math.Min(BitConverter.ToUInt32(data, LogReturned), 64u); if (returned == 0) break;
      for (int i = 0; i < returned; i++) {
        int at = LogLines + LogLine * i, text = at + LogText, end = Array.IndexOf(data, (byte)0, text, LogLine - LogText);
        if (end < 0) end = at + LogLine;
        found.Add(String.Format(CultureInfo.InvariantCulture, "{0,6} {1,10:0.000} {2}", BitConverter.ToUInt32(data, at),
                                BitConverter.ToUInt32(data, at + 4) / 1000.0, Encoding.UTF8.GetString(data, text, end - text).TrimEnd()));
      }
      first = BitConverter.ToUInt32(data, LogNext);
    }
    return found.ToArray();
  }
  // The GPU's own memory, the system's memory kept for it and the RAM it may take beside it, in bytes, as Windows has
  // them (KMTQAITYPE_GETSEGMENTSIZE); null without the board
  public static ulong[] Sizes() {
    uint handle = Board(); if (handle == 0) return null;
    byte[] found = Info(handle, 3, 24); if (found == null) return null;
    return new ulong[] { BitConverter.ToUInt64(found, 0), BitConverter.ToUInt64(found, 8), BitConverter.ToUInt64(found, 16) };
  }
  // What the GPU holds now of its own memory and of the RAM, in bytes: Windows' own statistics of each memory segment,
  // added up. D3DKMT_QUERYSTATISTICS has the type at 0 (0 the adapter, 3 a segment), the adapter's LUID at 4, the answer
  // at 24 and the segment's number at 800. A segment's answer has its resident bytes at 40 and the mark of the RAM at 64
  // (read on Windows on BC-250 beside the driver tool's own numbers, 01-01-2027)
  public static ulong[] Memory() {
    if (Board() == 0) return null;
    IntPtr data = Marshal.AllocHGlobal(1024);
    try {
      ulong[] found = new ulong[2]; int segments = 0;
      for (int segment = -1; segment < segments; segment++) {
        for (int i = 0; i < 1024; i += 4) Marshal.WriteInt32(data, i, 0);
        Marshal.WriteInt32(data, 0, segment < 0 ? 0 : 3); Marshal.WriteInt32(data, 4, (int)luidLow); Marshal.WriteInt32(data, 8, luidHigh);
        if (segment >= 0) Marshal.WriteInt32(data, 800, segment);
        if (D3DKMTQueryStatistics(data) != 0) return null;
        if (segment < 0) segments = Math.Min(Marshal.ReadInt32(data, 24), 32);
        else found[Marshal.ReadInt32(data, 64) != 0 ? 1 : 0] += (ulong)Marshal.ReadInt64(data, 40);
      }
      return found;
    } finally { Marshal.FreeHGlobal(data); }
  }
}
'@
$KmdDpm = @{ version = 12; flags = 28; max_mhz = 48; cap_mhz = 52; target_mhz = 56; current_mhz = 64; current_mv = 68; temperature_mc = 80; busy = 84; busy_avg = 88; socket_mw = 208; socket_avg_mw = 212; gfx_mw = 216; soc_mw = 220; gfx_mv = 224; soc_mv = 228; soc_temperature_cc = 240; throttler = 244 }
$KmdHwmon = @{ flags = 28; fan_mask = 48; rpm = 60; duty = 92; temperature_mc = 124; source = 140; reason = 192; rpm_valid = 200 }
$KmdCurve = @{ flags = 28; first_mhz = 56; step_mhz = 60; points = 64; active_mv = 112 }
$KmdCpu = @{ flags = 28; voltage_mv = 100; gpu_voltage_mv = 104; cap_c = 108; features = 112; core_mhz = 116; pstate_mhz = 148; temperature_mc = 212 }
$script:KmdOff = $false
# The C# above, compiled once in this run; $false where it cannot be (then no test has a reading)
function Load-Kmd { if ('Bc250Kmd' -as [type]) { return $true }; if ($script:KmdOff) { return $false }
  try { Add-Type -TypeDefinition $KmdSource -ErrorAction Stop; $true } catch { $script:KmdOff = $true; $false } }
# The driver's answer to a read, as bytes; nothing without the board's driver
function Ask-Kmd { param([int]$Command, [int]$Abi, [int]$Size) if (Load-Kmd) { $b = [Bc250Kmd]::Ask($Command, $Abi, $Size); if ($b) { , $b } } }
function Kmd-U { param([byte[]]$b, [int]$o) [int64][BitConverter]::ToUInt32($b, $o) }
# A number as the driver's tool wrote it: a point, also where Windows writes a comma
function Kmd-N { param([double]$v, [string]$f = '0.0') $v.ToString($f, [Globalization.CultureInfo]::InvariantCulture) }
# One answer of the driver's clock governor, by the names the tool's lines had; $null without the board's driver.
# Flag 128 says the temperature is this tick's, flag 8192 that the SMU's table (power, rails) is fresh
function Read-Governor {
  $b = Ask-Kmd 23 3 248; if (-not $b) { return $null }
  $f = Kmd-U $b $KmdDpm.flags
  $h = @{ version = Kmd-U $b $KmdDpm.version; gfx_mhz = "$(Kmd-U $b $KmdDpm.current_mhz)"; mv = "$(Kmd-U $b $KmdDpm.current_mv)"
          max_mhz = "$(Kmd-U $b $KmdDpm.max_mhz)"; cap_mhz = "$(Kmd-U $b $KmdDpm.cap_mhz)"; target_mhz = "$(Kmd-U $b $KmdDpm.target_mhz)"
          busy_pct = Kmd-N ((Kmd-U $b $KmdDpm.busy) / 10); avg_pct = Kmd-N ((Kmd-U $b $KmdDpm.busy_avg) / 10) }
  if ($f -band 128) { $h.temperature_c = Kmd-N ([BitConverter]::ToInt32($b, $KmdDpm.temperature_mc) / 1000) }
  if ($f -band 8192) {
    $h.power_w = Kmd-N ((Kmd-U $b $KmdDpm.socket_mw) / 1000); $h.power_avg_w = Kmd-N ((Kmd-U $b $KmdDpm.socket_avg_mw) / 1000)
    $h.gfx_w = Kmd-N ((Kmd-U $b $KmdDpm.gfx_mw) / 1000); $h.soc_w = Kmd-N ((Kmd-U $b $KmdDpm.soc_mw) / 1000)
    $h.gfx_mv = "$(Kmd-U $b $KmdDpm.gfx_mv)"; $h.soc_mv = "$(Kmd-U $b $KmdDpm.soc_mv)"
    $h.soc_c = Kmd-N ((Kmd-U $b $KmdDpm.soc_temperature_cc) / 100) '0.00'; $h.throttler = Kmd-U $b $KmdDpm.throttler }
  $h }
# The hardware monitor's answer: the fastest fan with its duty, the CPU's own sensor (source 0x46) and the warmer of
# the board's two thermistors (sources 8 and 9). Flags 1 and 4 together say the sample is valid and fresh
function Read-Fan {
  $h = @{ valid = '0'; reason = 'no answer' }; $b = Ask-Kmd 27 1 216; if (-not $b) { return $h }
  $r = Kmd-U $b $KmdHwmon.reason; $h.reason = $(if ($r) { "$r" } else { 'ok' })
  if (((Kmd-U $b $KmdHwmon.flags) -band 5) -ne 5) { return $h }
  $h.valid = '1'; $present = (Kmd-U $b $KmdHwmon.fan_mask) -band (Kmd-U $b $KmdHwmon.rpm_valid); $best = -1; $rpm = 0
  for ($i = 0; $i -lt 8; $i++) { $v = Kmd-U $b ($KmdHwmon.rpm + 4 * $i); if (($present -band (1 -shl $i)) -and $v -gt $rpm) { $best = $i; $rpm = $v } }
  $h.rpm = "$rpm"; if ($best -ge 0) { $h.fan = "$($best + 1)"; $h.duty_pct = "$([int]((Kmd-U $b ($KmdHwmon.duty + 4 * $best)) / 10))" }
  for ($i = 0; $i -lt 4; $i++) { $s = Kmd-U $b ($KmdHwmon.source + 4 * $i); $c = [BitConverter]::ToInt32($b, $KmdHwmon.temperature_mc + 4 * $i) / 1000
    if ($s -eq 0x46) { $h.tsi_c = Kmd-N $c } elseif (($s -eq 8 -or $s -eq 9) -and ($null -eq $h.board_c -or $c -gt [double]$h.board_c)) { $h.board_c = Kmd-N $c } }
  $h }
# The driver's own log, a line each as the tool printed it; nothing without the board's driver
function Read-DriverLog { if (Load-Kmd) { [Bc250Kmd]::Log() } }
# The sizes of the GPU's memory in bytes, as Windows has them: Video is its own, Shared the RAM it may take beside it
function Read-Sizes { if (Load-Kmd) { $s = [Bc250Kmd]::Sizes(); if ($s) { [pscustomobject]@{ Video = [int64]$s[0]; Shared = [int64]$s[2] } } } }
# The GPU's memory in whole MiB, by the names the tool's vram line had: in use of its own and of the RAM, and its own size
function Read-Vram {
  $h = @{}; if (-not (Load-Kmd)) { return $h }
  $u = [Bc250Kmd]::Memory(); if ($u) { $h.local_resident_mb = "$([int64][math]::Floor($u[0] / 1MB))"; $h.aperture_resident_mb = "$([int64][math]::Floor($u[1] / 1MB))" }
  $s = Read-Sizes; if ($s) { $h.local_limit_mb = "$([int64][math]::Floor($s.Video / 1MB))" }
  $h }
# One reading: Dpm (the GPU clock governor, $Count answers $Ms apart), Fan (the hardware monitor) and Vram, each a
# hashtable; $null without the board's driver
function Read-Monitor { param([int]$Count = 1, [int]$Ms = 500)
  $d = @(); for ($i = 0; $i -lt $Count; $i++) { if ($i) { Start-Sleep -Milliseconds $Ms }; $g = Read-Governor; if ($g) { $d += $g } }
  $f = Read-Fan
  if (-not $d.Count -and $f.valid -ne '1') { return $null }
  [pscustomobject]@{ Dpm = $d; Fan = $f; Vram = Read-Vram } }
# A value of the driver's state, as a number; $null when nothing says. Read from the driver's own store in the registry,
# without its tool: what somebody set or the driver wrote down, else the default of this install (core's kmd_settings.py)
$KmdState = 'HKLM:\SYSTEM\CurrentControlSet\Services\bc250kmd\SharedState\StateV2'
$KmdDefaults = 'HKLM:\SYSTEM\CurrentControlSet\Services\bc250kmd\Parameters\DefaultsV2'
function Has-State { Test-Path -LiteralPath $KmdState }
function Read-State { param([string]$Name)
  try {
    $root = Get-ItemProperty -LiteralPath $KmdState -ErrorAction Stop
    if ($root.Active -notmatch '^[0-9a-f]{32}$') { return $null }
    $v = (Get-ItemProperty -LiteralPath "$KmdState\Generations\$($root.Active)\Data" -ErrorAction Stop).$Name
    if ($null -eq $v) { $v = (Get-ItemProperty -LiteralPath $KmdDefaults -ErrorAction Stop).$Name }
    if ($null -ne $v) { ([int64]$v) -band 4294967295 } } catch { $null } }
# The governor's own reading: the clock and its voltage, the SMU's GPU and SoC rails and the power split, as numbers;
# $null without the board's driver. The rails and the power are there only while the SMU's table is fresh
function Read-Dpm {
  $g = Read-Governor; if (-not $g) { return $null }
  $r = @{ Mhz = [int]$g.gfx_mhz; Mv = [int]$g.mv }
  if ($null -ne $g.power_w) { $r.GfxMv = [int]$g.gfx_mv; $r.SocMv = [int]$g.soc_mv; $r.SocC = [double]$g.soc_c
    $r.PowerW = [double]$g.power_w; $r.PowerAvgW = [double]$g.power_avg_w; $r.GfxW = [double]$g.gfx_w; $r.SocW = [double]$g.soc_w }
  [pscustomobject]$r }
# Appends one line and flushes it to the disk, so the line survives a lockup
function Add-Synced { param([string]$Path, [string]$Line)
  $f = [IO.File]::Open($Path, 'Append', 'Write', 'Read'); try { $b = [Text.Encoding]::ASCII.GetBytes("$Line`r`n"); $f.Write($b, 0, $b.Length); $f.Flush($true) } finally { $f.Close() } }
# The governor's clock steps with the voltage it applies at each: "MHz at mV", lowest first. Asked of the driver itself
# (command 28). Flag 1 says the governor's state was read
function Read-Steps {
  $b = Ask-Kmd 28 1 360; if (-not $b -or -not ((Kmd-U $b $KmdCurve.flags) -band 1)) { return @() }
  $n = [Math]::Min((Kmd-U $b $KmdCurve.points), 11); $first = Kmd-U $b $KmdCurve.first_mhz; $step = Kmd-U $b $KmdCurve.step_mhz
  @(for ($i = 0; $i -lt $n; $i++) { "$($first + $i * $step) at $(Kmd-U $b ($KmdCurve.active_mv + 4 * $i))" }) }
# The CPU's readback, as the lines the driver's tool printed: the voltage, the firmware's cap and the temperature, then
# the clock of each core and of each P-state. Flag 4096 says the temperature was read on this message. Needs an
# administrator; empty when the driver refuses
function Read-Cpu {
  if (-not (Load-Kmd)) { return @() }; $b = [Bc250Kmd]::Cpu(); if (-not $b) { return @() }
  $t = [Math]::Truncate([BitConverter]::ToInt32($b, $KmdCpu.temperature_mc) / 100) / 10
  $l = @(("cpu: {0} mV (GPU {1} mV), firmware cap {2} C, features 0x{3:X8}, {4} C" -f (Kmd-U $b $KmdCpu.voltage_mv), (Kmd-U $b $KmdCpu.gpu_voltage_mv), (Kmd-U $b $KmdCpu.cap_c), (Kmd-U $b $KmdCpu.features), (Kmd-N $t)))
  $cores = @(0..7 | ForEach-Object { Kmd-U $b ($KmdCpu.core_mhz + 4 * $_) }); $states = @(0..7 | ForEach-Object { Kmd-U $b ($KmdCpu.pstate_mhz + 4 * $_) })
  $l += "cpu: cores $($cores -join ' ') MHz; P-states $($states -join ' ') MHz"
  if (-not ((Kmd-U $b $KmdCpu.flags) -band 4096)) { $l += 'cpu: the temperature above was NOT read on the last message, so it is older than the rest' }
  $l }
# The driver's own account of its last start and stop, as the driver's tool printed it. The driver writes it in its store
# in the registry, so it is read there. The stage names are upstream's (enum BC250_STAGE). Empty without such a store
$KmdStages = @{ 0 = 'nothing written yet'; 10 = 'DriverEntry'; 20 = 'add device'; 30 = 'start: entered'; 31 = 'start: guard passed'; 32 = 'start: device info'; 33 = 'start: post display acquired'; 34 = 'start: framebuffer mapped'; 35 = 'start: register gate handled'; 39 = 'start: done'; 50 = 'first CommitVidPn'; 60 = 'first present'; 61 = 'first present done'; 70 = 'stop: entered'; 79 = 'stop: done'; 90 = 'refused by the guard'; 91 = 'start failed' }
function Kmd-D { param($v) ([int64]$v) -band 4294967295 }
function Kmd-Text { param($v) if ($null -ne $v -and "$v" -ne '') { "$v" } else { '-' } }
function Stage-Name { param($n) $s = $KmdStages[[int](Kmd-D $n)]; if ($s) { $s } else { 'unknown stage' } }
function Read-Stages {
  try { $root = Get-ItemProperty -LiteralPath $KmdState -ErrorAction Stop; if ($root.Active -notmatch '^[0-9a-f]{32}$') { return @() }
    $at = "$KmdState\Generations\$($root.Active)\Data"; $d = Get-ItemProperty -LiteralPath $at -ErrorAction Stop } catch { return @() }
  $l = @($(if ($null -ne $d.LastStage) { "LastStage    $(Kmd-D $d.LastStage) $(Stage-Name $d.LastStage)" } else { 'LastStage    -  (the driver has not written one yet)' }))
  $l += "StageHistory $(Kmd-Text $d.StageHistory)"
  $s = Get-ItemProperty -LiteralPath "$at\StartRecord" -ErrorAction SilentlyContinue
  if ($s -and $s.Result) {
    $l += ("StartRecord  {0}, step {1} / {2}, status 0x{3:X8}{4}" -f $s.Result, (Kmd-Text $s.Step), (Kmd-Text $s.SubStep), (Kmd-D $s.Status), $(if ((Kmd-D $s.Status) -eq 0) { ' STATUS_SUCCESS' } else { '' }))
    $l += ("             stage {0} {1}, at {2}, UnconfirmedStarts {3}, written by 0x{4:X8}" -f (Kmd-D $s.Stage), (Stage-Name $s.Stage), (Kmd-Text $s.TimeUtc), (Kmd-D $s.UnconfirmedStarts), (Kmd-D $s.Version))
    if ($s.Result -eq 'failed' -or $s.Result -eq 'guard') {
      if ($s.Detail) { $l += "             detail $($s.Detail)" }
      foreach ($x in @($s.Log)) { if ($x) { $l += "  log        $x" } } }
    elseif ($s.Result -eq 'started') { $l += '             the last start reached a started device: this is not a reason for anything' }
    else { $l += '             the last start neither failed nor finished: see LastStage and StageHistory above' }
  } else { $l += 'StartRecord  -  (no start has written one)' }
  $p = Get-ItemProperty -LiteralPath "$at\StopRecord" -ErrorAction SilentlyContinue
  if ($p -and $p.Result) {
    $l += ("StopRecord   {0}, step {1} / {2}, status 0x{3:X8} (no reason: StopDevice carries none)" -f $p.Result, (Kmd-Text $p.Step), (Kmd-Text $p.SubStep), (Kmd-D $p.Status))
    $l += ("             stage {0} {1}, start stage {2} {3}, health flags {4}" -f (Kmd-D $p.Stage), (Stage-Name $p.Stage), (Kmd-D $p.StartStage), (Stage-Name $p.StartStage), (Kmd-D $p.HealthFlags))
    $l += ("             generation {0}, epoch {1}, at {2}, finished {3}, {4} log line(s), ABI 0x{5:X8}" -f (Kmd-Text $p.Generation), (Kmd-Text $p.Epoch), (Kmd-Text $p.TimeUtc), (Kmd-Text $p.StopTimeUtc), (Kmd-D $p.LogLines), (Kmd-D $p.Version))
    # This start of Windows has its number where the driver takes it: KUSER_SHARED_DATA.BootId, at 0x7FFE02C4 in every program
    $now = 0; try { $now = Kmd-D ([Runtime.InteropServices.Marshal]::ReadInt32([IntPtr]0x7FFE02C4)) } catch { }
    if ($null -ne $p.BootId -and $now) { $boot = Kmd-D $p.BootId
      $l += "             BootId $boot against this boot ${now}: " + $(if ($boot -eq $now) { 'this boot' } elseif ($boot -lt $now) { 'AN EARLIER BOOT, so this record is not about this boot''s start' } else { 'a later number than this boot''s, so the BootId cannot place this record' }) }
    elseif ($null -ne $p.BootId) { $l += "             BootId $(Kmd-D $p.BootId), and this boot's number cannot be read, so the record cannot be placed" }
    else { $l += '             no BootId in the record, so only its time can place it' }
    if ($p.Detail) { $l += "             detail $($p.Detail)" }
    foreach ($x in @($p.Log)) { if ($x) { $l += "  stop log   $x" } }
  } else { $l += 'StopRecord   -  (none: no unconfirmed start of this boot was stopped, or the last start failed and its reason is the start record above)' }
  if ($null -ne $d.UnconfirmedStarts) { $u = Kmd-D $d.UnconfirmedStarts; $l += "starts       $u unconfirmed" + $(if ($u -ge 2) { '  (the driver''s guard refuses to start)' } else { '' }) }
  else { $l += 'starts       -' }
  $l }
# An outside tool's full path: on PATH, else anywhere under the suite's tools folder
$Tools = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\tools'
function Find-Tool { param([string]$Name)
  $c = @(Get-Command "$Name.exe" -CommandType Application -ErrorAction SilentlyContinue)[0]; if ($c) { return $c.Source }
  if (Test-Path $Tools) { $f = @(Get-ChildItem $Tools -Recurse -Filter "$Name.exe" -ErrorAction SilentlyContinue)[0]; if ($f) { return $f.FullName } }
  $null }
# Windows' boot option highestmode: the boolean 0x16000054 of {globalsettings}, read through WMI's BCD classes
# because bcdedit translates its labels and values. A missing element (0xD0000225, not found) is the default, off.
# Needs an administrator; $null when the store cannot be read
function Read-HighestMode {
  try { $st = (Invoke-CimMethod -Namespace root\WMI -ClassName BcdStore -MethodName OpenStore -Arguments @{ File = '' } -ErrorAction Stop).Store
    $o = (Invoke-CimMethod -InputObject $st -MethodName OpenObject -Arguments @{ Id = '{7ea2e1ac-2e61-4728-aaa3-896d9d0a9f0e}' } -ErrorAction Stop).Object
    try { [bool](Invoke-CimMethod -InputObject $o -MethodName GetElement -Arguments @{ Type = [uint32]0x16000054 } -ErrorAction Stop).Element.Boolean }
    catch { if ("$($_.FullyQualifiedErrorId)" -match '0xd0000225') { $false } else { $null } } }
  catch { $null } }
function Get-Gpu {@(Get-CimInstance Win32_PnPEntity -Filter "DeviceID LIKE 'PCI\\VEN_1002&DEV_13FE%'" -ErrorAction SilentlyContinue)[0] }

Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class Bc250TestFw {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern uint GetFirmwareEnvironmentVariableW(string name, string guid, byte[] buf, uint size);
  [DllImport("advapi32.dll", SetLastError=true)] static extern bool OpenProcessToken(IntPtr h, uint acc, out IntPtr tok);
  [DllImport("advapi32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool LookupPrivilegeValueW(string sys, string name, out long luid);
  [StructLayout(LayoutKind.Sequential, Pack=1)] struct TP { public uint Count; public long Luid; public uint Attr; }
  [DllImport("advapi32.dll", SetLastError=true)] static extern bool AdjustTokenPrivileges(IntPtr tok, bool dis, ref TP tp, uint len, IntPtr prev, IntPtr ret);
  [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
  public static void Enable() { IntPtr t; if (!OpenProcessToken(GetCurrentProcess(), 0x28, out t)) return;
    TP tp = new TP(); tp.Count = 1; tp.Attr = 2; if (!LookupPrivilegeValueW(null, "SeSystemEnvironmentPrivilege", out tp.Luid)) return;
    AdjustTokenPrivileges(t, false, ref tp, 0, IntPtr.Zero, IntPtr.Zero); }
  public static string Text(string name, string guid) { byte[] b = new byte[4096]; uint n = GetFirmwareEnvironmentVariableW(name, guid, b, (uint)b.Length);
    return n == 0 ? null : System.Text.Encoding.ASCII.GetString(b, 0, (int)n); }
  // SYSTEM_POWER_CAPABILITIES as bytes: 3 to 6 are S1 to S4, 18 Hiberboot (Fast Startup), 20 AoAc (Modern Standby)
  [DllImport("powrprof.dll")] static extern bool GetPwrCapabilities(byte[] caps);
  public static byte[] Power() { byte[] b = new byte[76]; return GetPwrCapabilities(b) ? b : null; }
  // Keeps the display on and the system awake while a load runs: ES_CONTINUOUS with ES_SYSTEM_REQUIRED and ES_DISPLAY_REQUIRED
  [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint f);
  public static void Awake(bool on) { SetThreadExecutionState(on ? 0x80000003u : 0x80000000u); }
  // The decoder profiles of the default GPU, through ID3D11VideoDevice: slot 11 is GetVideoDecoderProfileCount,
  // slot 12 GetVideoDecoderProfile (d3d11.h)
  [DllImport("d3d11.dll")] static extern int D3D11CreateDevice(IntPtr ad, int type, IntPtr sw, uint flags, IntPtr lv, uint n, uint sdk, out IntPtr dev, out int got, out IntPtr ctx);
  [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate uint CountFn(IntPtr self);
  [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int ProfileFn(IntPtr self, uint i, out Guid g);
  public static Guid[] Decoders() { IntPtr dev, ctx, vd; int got;
    if (D3D11CreateDevice(IntPtr.Zero, 1, IntPtr.Zero, 0, IntPtr.Zero, 0, 7, out dev, out got, out ctx) < 0) return null;
    try { Guid iid = new Guid("10ec4d5b-975a-4689-b9e4-d0aac30fe333"); if (Marshal.QueryInterface(dev, ref iid, out vd) < 0) return null;
      try { IntPtr vt = Marshal.ReadIntPtr(vd);
        CountFn count = (CountFn)Marshal.GetDelegateForFunctionPointer(Marshal.ReadIntPtr(vt, 11 * IntPtr.Size), typeof(CountFn));
        ProfileFn get = (ProfileFn)Marshal.GetDelegateForFunctionPointer(Marshal.ReadIntPtr(vt, 12 * IntPtr.Size), typeof(ProfileFn));
        uint n = count(vd); Guid[] r = new Guid[n]; for (uint i = 0; i < n; i++) get(vd, i, out r[i]); return r; }
      finally { Marshal.Release(vd); } }
    finally { Marshal.Release(ctx); Marshal.Release(dev); } }
  // The display modes of the main screen as "width height hertz answer": the answer is Windows' to a test of the
  // mode (CDS_TEST, which checks and applies nothing), 0 when the mode would be taken (wingdi.h, winuser.h)
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] struct DEVMODE {
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string Name; public short Spec, Version, Size, Extra;
    public int Fields, X, Y, Orientation, Output; public short Color, Duplex, YRes, TTOption, Collate;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string Form; public short LogPixels;
    public int Bits, Width, Height, Flags, Hz, Icm1, Icm2, Media, Dither, R1, R2, PanW, PanH; }
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern bool EnumDisplaySettingsW(string dev, int i, ref DEVMODE m);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int ChangeDisplaySettingsExW(string dev, ref DEVMODE m, IntPtr wnd, int flags, IntPtr p);
  public static string[] Modes() { System.Collections.Generic.List<string> r = new System.Collections.Generic.List<string>();
    DEVMODE m = new DEVMODE(); m.Size = (short)Marshal.SizeOf(typeof(DEVMODE));
    for (int i = 0; EnumDisplaySettingsW(null, i, ref m); i++) { DEVMODE t = m; t.Fields = 0x580000;  // width, height, frequency
      r.Add(m.Width + " " + m.Height + " " + m.Hz + " " + ChangeDisplaySettingsExW(null, ref t, IntPtr.Zero, 2, IntPtr.Zero)); }
    return r.ToArray(); }
}
// The engine's own CPU and memory work, in place of stress-ng: a load at the lowest thread priority (test 41), a
// 64x64 matrix product per operation (test 42) and a copy between two buffers far larger than the caches (test 49)
public static class Bc250Load {
  static volatile bool stop; static System.Collections.Generic.List<System.Threading.Thread> load = new System.Collections.Generic.List<System.Threading.Thread>();
  static double Spin() { double x = 1.0; while (!stop) for (int i = 0; i < 1000000; i++) x = x * 1.0000001 + 1e-9; return x; }
  public static void Start(int n) { stop = false; for (int i = 0; i < n; i++) { System.Threading.Thread t = new System.Threading.Thread(() => Spin());
      t.IsBackground = true; t.Priority = System.Threading.ThreadPriority.Lowest; t.Start(); load.Add(t); } }
  public static void Stop() { stop = true; foreach (System.Threading.Thread t in load) t.Join(5000); load.Clear(); }
  // Work units per second over every thread: each thread runs unit() until secs have passed
  static double Run(int threads, int secs, Func<long> unit) { long[] n = new long[threads]; System.Threading.Thread[] ts = new System.Threading.Thread[threads];
    System.Diagnostics.Stopwatch w = System.Diagnostics.Stopwatch.StartNew(); long end = secs * 1000L;
    for (int i = 0; i < threads; i++) { int k = i; ts[i] = new System.Threading.Thread(() => { long s = 0; try { while (w.ElapsedMilliseconds < end) s += unit(); } catch (Exception) { } n[k] = s; }); ts[i].Start(); }
    foreach (System.Threading.Thread t in ts) t.Join(); double sum = 0; foreach (long v in n) sum += v; return sum / w.Elapsed.TotalSeconds; }
  const int N = 64;
  public static double Matrix(int threads, int secs) { System.Threading.ThreadLocal<double[][]> m = new System.Threading.ThreadLocal<double[][]>(() => {
      double[] a = new double[N * N], b = new double[N * N]; for (int i = 0; i < N * N; i++) { a[i] = i % 7 + 1; b[i] = i % 5 + 1; } return new double[][] { a, b, new double[N * N] }; });
    return Run(threads, secs, () => { double[][] x = m.Value; double[] a = x[0], b = x[1], c = x[2]; Array.Clear(c, 0, c.Length);
      for (int i = 0; i < N; i++) for (int k = 0; k < N; k++) { double v = a[i * N + k]; for (int j = 0; j < N; j++) c[i * N + j] += v * b[k * N + j]; }
      return c[N + 1] > 0 ? 1 : 0; }); }
  // MB/s read plus written, from 64 MiB copies
  public static double Copy(int threads, int secs) { const int S = 64 << 20; return Run(threads, secs, MakeCopy(S)) * 2.0 * S / 1e6; }
  static Func<long> MakeCopy(int s) { System.Threading.ThreadLocal<byte[][]> buf = new System.Threading.ThreadLocal<byte[][]>(() => new byte[][] { new byte[s], new byte[s] });
    return () => { byte[][] b = buf.Value; Buffer.BlockCopy(b[0], 0, b[1], 0, s); return 1; }; }
}
// Disk speed without the cache (test 43): reads from the drive itself, which needs an administrator, and writes to a
// file of the test's own. Buffers come from VirtualAlloc, aligned as unbuffered I/O requires.
public static class Bc250Disk {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern IntPtr CreateFileW(string n, uint acc, uint share, IntPtr sa, uint disp, uint flags, IntPtr t);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool ReadFile(IntPtr h, IntPtr buf, int n, out int got, IntPtr ov);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool WriteFile(IntPtr h, IntPtr buf, int n, out int done, IntPtr ov);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool SetFilePointerEx(IntPtr h, long d, out long np, uint m);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  [DllImport("kernel32.dll")] static extern IntPtr VirtualAlloc(IntPtr a, UIntPtr n, uint t, uint p);
  [DllImport("kernel32.dll")] static extern bool VirtualFree(IntPtr a, UIntPtr n, uint t);
  const int Block = 4 << 20;
  static IntPtr Open(string p, bool write) {
    // GENERIC_READ or GENERIC_WRITE, shared, OPEN_EXISTING or OPEN_ALWAYS, FILE_FLAG_NO_BUFFERING plus FILE_FLAG_WRITE_THROUGH for writes
    IntPtr h = CreateFileW(p, write ? 0x40000000u : 0x80000000u, 3, IntPtr.Zero, write ? 4u : 3u, write ? 0xA0000000u : 0x20000000u, IntPtr.Zero);
    if (h == new IntPtr(-1)) throw new System.ComponentModel.Win32Exception(); return h; }
  static IntPtr Alloc(int n) { return VirtualAlloc(IntPtr.Zero, (UIntPtr)n, 0x3000, 4); }
  static void Free(IntPtr b) { VirtualFree(b, UIntPtr.Zero, 0x8000); }
  static void Seek(IntPtr h, long at) { long np; if (!SetFilePointerEx(h, at, out np, 0)) throw new System.ComponentModel.Win32Exception(); }
  // MB/s of reading the first mib MiB in 4 MiB blocks
  public static double SeqRead(string dev, int mib) { IntPtr h = Open(dev, false), b = Alloc(Block);
    try { System.Diagnostics.Stopwatch w = System.Diagnostics.Stopwatch.StartNew(); int got;
      for (int i = 0; i < mib / 4; i++) if (!ReadFile(h, b, Block, out got, IntPtr.Zero) || got != Block) throw new System.ComponentModel.Win32Exception();
      return (mib / 4) * (double)Block / w.Elapsed.TotalSeconds / 1e6; }
    finally { Free(b); CloseHandle(h); } }
  // IOPS and the average microseconds of random 4 KiB reads within the first size bytes: threads readers with one
  // read each in flight, for secs
  public static double[] RandRead(string dev, long size, int threads, int secs) { long[] n = new long[threads]; double[] us = new double[threads];
    System.Threading.Thread[] ts = new System.Threading.Thread[threads]; System.Diagnostics.Stopwatch w = System.Diagnostics.Stopwatch.StartNew();
    // A failing reader stops with what it counted: an exception in a thread would end the whole process
    for (int i = 0; i < threads; i++) { int k = i; ts[i] = new System.Threading.Thread(() => { IntPtr h = IntPtr.Zero, b = Alloc(4096); Random r = new Random(k * 7919 + 1);
        try { h = Open(dev, false); int got; System.Diagnostics.Stopwatch t = new System.Diagnostics.Stopwatch(); while (w.ElapsedMilliseconds < secs * 1000L) {
            Seek(h, (long)(r.NextDouble() * (size / 4096)) * 4096); t.Restart(); if (!ReadFile(h, b, 4096, out got, IntPtr.Zero)) break; us[k] += t.Elapsed.TotalMilliseconds * 1000; n[k]++; } }
        catch (Exception) { } finally { Free(b); if (h != IntPtr.Zero) CloseHandle(h); } }); ts[i].Start(); }
    foreach (System.Threading.Thread t in ts) t.Join(); double all = 0, sum = 0; for (int i = 0; i < threads; i++) { all += n[i]; sum += us[i]; }
    return new double[] { all / w.Elapsed.TotalSeconds, all > 0 ? sum / all : 0 }; }
  // Seconds to write 256 MiB of random data at chunk x 256 MiB into file, through to the drive
  public static double WriteChunk(string file, int chunk) { IntPtr h = Open(file, true), b = Alloc(Block);
    try { byte[] d = new byte[Block]; new Random(chunk).NextBytes(d); Marshal.Copy(d, 0, b, Block); Seek(h, (long)chunk * 64 * Block);
      System.Diagnostics.Stopwatch w = System.Diagnostics.Stopwatch.StartNew(); int done;
      for (int i = 0; i < 64; i++) if (!WriteFile(h, b, Block, out done, IntPtr.Zero) || done != Block) throw new System.ComponentModel.Win32Exception();
      return w.Elapsed.TotalSeconds; }
    finally { Free(b); CloseHandle(h); } }
}
// The default audio output's name, through Core Audio (mmdeviceapi.h): the endpoint for eRender (0) and eConsole (0),
// its property store, PKEY_Device_FriendlyName; null when there is none
public static class Bc250Audio {
  [ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IMMDeviceEnumerator { int EnumAudioEndpoints(int flow, int mask, out IntPtr devices); [PreserveSig] int GetDefaultAudioEndpoint(int flow, int role, out IMMDevice device); }
  [ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IMMDevice { int Activate(ref Guid iid, int ctx, IntPtr p, out IntPtr o); [PreserveSig] int OpenPropertyStore(int access, out IPropertyStore store); }
  [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPropertyStore { int GetCount(out int n); int GetAt(int i, out PropertyKey k); [PreserveSig] int GetValue(ref PropertyKey k, out PropVariant v); }
  [StructLayout(LayoutKind.Sequential)] struct PropertyKey { public Guid Fmt; public int Pid; }
  [StructLayout(LayoutKind.Sequential)] struct PropVariant { public ushort Vt; ushort r1, r2, r3; public IntPtr P; IntPtr p2; }
  [ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDeviceEnumerator { }
  public static string DefaultOutput() {
    IMMDeviceEnumerator e = (IMMDeviceEnumerator)new MMDeviceEnumerator(); IMMDevice d; IPropertyStore ps; PropVariant v;
    if (e.GetDefaultAudioEndpoint(0, 0, out d) != 0 || d == null) return null;
    if (d.OpenPropertyStore(0, out ps) != 0) return null;
    PropertyKey k = new PropertyKey { Fmt = new Guid("a45c254e-df1c-4efd-8020-67d146a850e0"), Pid = 14 };
    if (ps.GetValue(ref k, out v) != 0 || v.Vt != 31) return null;     // VT_LPWSTR
    return Marshal.PtrToStringUni(v.P); }
}
// An NVMe drive's own answers without an administrator's rights, as Win SSD Check reads them: the disk opened with no
// access, then IOCTL_STORAGE_QUERY_PROPERTY with StorageDeviceProtocolSpecificProperty (50), protocol NVMe (3)
public static class Bc250Nvme {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern IntPtr CreateFileW(string n, uint a, uint s, IntPtr sa, uint c, uint f, IntPtr t);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool DeviceIoControl(IntPtr h, uint code, byte[] i, int il, byte[] o, int ol, out int got, IntPtr ov);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  // kind 1 Identify (value 1: the controller), kind 2 a log page (value 2: the health log); null when it does not answer
  public static byte[] Query(int disk, int kind, int value, int size) {
    IntPtr h = CreateFileW(@"\\.\PhysicalDrive" + disk, 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero);
    if (h == new IntPtr(-1)) return null;
    try { byte[] q = new byte[48]; int[] f = { 50, 0, 3, kind, value, 0, 40, size };
      for (int i = 0; i < f.Length; i++) BitConverter.GetBytes(f[i]).CopyTo(q, i * 4);
      byte[] o = new byte[8 + 40 + size]; int got;
      if (!DeviceIoControl(h, 0x2D1400, q, q.Length, o, o.Length, out got, IntPtr.Zero)) return null;
      int off = BitConverter.ToInt32(o, 24), len = BitConverter.ToInt32(o, 28);
      if (len <= 0 || 8 + off + len > got) return null;
      byte[] d = new byte[len]; Array.Copy(o, 8 + off, d, 0, len); return d; }
    finally { CloseHandle(h); } }
}
// Windows' speculation control state, as Microsoft's SpeculationControl module reads it: NtQuerySystemInformation
// class 201 (8 bytes: the flags, then the second flags) and class 196 (4 bytes: kernel VA shadow). Null when Windows
// does not answer.
public static class Bc250Spec {
  [DllImport("ntdll.dll")] static extern int NtQuerySystemInformation(uint c, byte[] b, uint l, out uint r);
  public static uint[] Read(uint cls, int size) { byte[] b = new byte[size]; uint r;
    if (NtQuerySystemInformation(cls, b, (uint)size, out r) != 0) return null;
    return new uint[] { BitConverter.ToUInt32(b, 0), r > 4 && size >= 8 ? BitConverter.ToUInt32(b, 4) : 0u }; }
}
'@
# System log events this suite knows to be harmless on a healthy Windows, by provider and id. Tests 15 and 16 count
# them and leave them out (owner, 09-12-2026)
$Noise = @('Microsoft-Windows-Windows Firewall With Advanced Security/2042', 'Microsoft-Windows-DistributedCOM/10001',
           'Microsoft-Windows-DistributedCOM/10010', 'Microsoft-Windows-DistributedCOM/10016')
# What an event means and what to do, by provider and id: only what Windows' own message or Microsoft's page says of it.
# An event that is not here has no known explanation, and Explain-Events says so.
$Advice = @(
  @('^Display/4101$', 'The GPU stopped answering and Windows restarted its driver. Test 35 lists these resets.'),
  @('WHEA-Logger/', 'The hardware reported an error. Test 25 lists these. Go back to the stock cores and clocks, and see whether it stays away.'),
  @('WER-SystemErrorReporting/1001$', 'Windows stopped with a blue screen. Test 36 shows its code.'),
  @('Kernel-Power/41$|^EventLog/6008$', 'Windows started without a clean shutdown before it. Test 34 shows the last events before that start.'),
  @('^(disk|stornvme|storahci)/|^(Microsoft-Windows-)?Ntfs/55$', 'A drive or its connection reported a problem. Back up your data, then check the drive with test 10.'),
  @('Resource-Exhaustion-Detector/2004$', 'Windows ran low on memory. Close programs, and see test 37.'),
  @('Kernel-Processor-Power/37$', 'The firmware limited the speed of the processor. Test 40 lists these.'),
  @('^HidBth/2$', 'A Bluetooth controller, keyboard or mouse went out of range or stopped answering.'),
  @('^BTHUSB/31$', 'The Bluetooth adapter cannot filter Bluetooth Low Energy messages by itself. Windows says this may use more power, and names no other effect.'),
  @('TPM-WMI/1801$', 'Newer Secure Boot certificates are ready and are not in the BIOS yet. Microsoft has published guidance for this update.')
)
# A HINT for each known kind of event, for each service that failed, and for the sources without an explanation
function Explain-Events { param([object[]]$Events)
  $count = { param($n) if ($n -eq 1) { '[1 event]' } else { "[$n events]" } }
  $rest = @($Events)
  foreach ($a in $Advice) {
    $hit = @($rest | Where-Object { "$($_.ProviderName)/$($_.Id)" -match $a[0] })
    if ($hit.Count) { Hint "$(& $count $hit.Count) $($a[1])"; $rest = @($rest | Where-Object { "$($_.ProviderName)/$($_.Id)" -notmatch $a[0] }) } }
  # The Service Control Manager names the service first, and after the waiting time in 7009 and 7011
  $ids = 7000, 7001, 7009, 7011, 7022, 7023, 7024, 7031, 7034, 7038
  $scm = @($rest | Where-Object { $_.ProviderName -eq 'Service Control Manager' -and $ids -contains $_.Id })
  $rest = @($rest | Where-Object { -not ($_.ProviderName -eq 'Service Control Manager' -and $ids -contains $_.Id) })
  $scm | Group-Object { "$($_.Properties[$(if (7009, 7011 -contains $_.Id) { 1 } else { 0 })].Value)" } | Sort-Object Count -Descending | Select-Object -First 5 | ForEach-Object {
    Hint "$(& $count $_.Count) The service $($_.Name) did not start, did not answer or ended by itself. The lines above say which. It matters only when something you use does not work." }
  $rest | Group-Object ProviderName, Id | Sort-Object Count -Descending | Select-Object -First 3 | ForEach-Object {
    Hint "$(& $count $_.Count) from $($_.Group[0].ProviderName) $($_.Group[0].Id), no known explanation. Search its message online if it repeats." } }
# The last events of the System log before the start at $Start, without $Noise, oldest first
function Report-Before { param([datetime]$Start, [int]$Most = 5)
  $e = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; EndTime = $Start.AddSeconds(-1) } -MaxEvents 40 -ErrorAction SilentlyContinue |
    Where-Object { $Noise -notcontains "$($_.ProviderName)/$($_.Id)" } | Select-Object -First $Most)
  if (-not $e.Count) { Info ("The System log has no events from before the start of {0:yyyy-MM-dd HH:mm}." -f $Start); return }
  Info ("The last events before the start of {0:yyyy-MM-dd HH:mm}:" -f $Start)
  [array]::Reverse($e)
  foreach ($x in $e) { Info ("  {0:yyyy-MM-dd HH:mm:ss} {1} {2}: {3}" -f $x.TimeCreated, $x.ProviderName, $x.Id, (Event-Text $x)) } }
# The System log's events of $Level since $Since, without $Noise: a WARNING with each source once, newest first
function Report-Log { param([datetime]$Since, [int[]]$Level, [string]$What)
  $all = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; Level = $Level; StartTime = $Since } -ErrorAction SilentlyContinue)
  $real = @($all | Where-Object { $Noise -notcontains "$($_.ProviderName)/$($_.Id)" })
  if ($all.Count -gt $real.Count) { Info "$($all.Count - $real.Count) known harmless event(s) left out (Windows Firewall 2042, DCOM 10001, 10010 and 10016)." }
  if (-not $real.Count) { Ok "No $What."; return }
  Warn "$($real.Count) $What, by source:"
  $real | Group-Object ProviderName, Id | Select-Object -First 50 | ForEach-Object { $e = $_.Group[0]
    Info ("{0} x {1} {2}, newest {3}: {4}" -f $_.Count, $e.ProviderName, $e.Id, $e.TimeCreated, ((Event-Text $e))) }
  Explain-Events $real
}

# ---- the tests -----------------------------------------------------------------------------------------------------
Test '00' 'Platform Identification Test' 'Verify this is a BC-250 board running Windows' {
  $bb = Get-CimInstance Win32_BaseBoard; $bios = Get-CimInstance Win32_BIOS; $os = Get-CimInstance Win32_OperatingSystem
  Info "Board: $($bb.Manufacturer) $($bb.Product)"
  if ("$($bb.Product)" -match '(?i)bc-?250') { Ok 'BC-250 board detected.' } else { Warn "Board does not identify as BC-250 (got '$($bb.Product)'). BIOS may not expose it." }
  $v = "$($bios.SMBIOSBIOSVersion)"; $date = $(if ($bios.ReleaseDate) { $bios.ReleaseDate.ToString('yyyy-MM-dd') } else { 'unknown' })
  $rel = $(if ($null -ne $bios.SystemBiosMajorVersion -and $bios.SystemBiosMajorVersion -ne 255) { "$($bios.SystemBiosMajorVersion).$($bios.SystemBiosMinorVersion)" } else { 'unknown' })
  Info "BIOS: $($bios.Manufacturer) version '$v' (date: $date, release: $rel)"
  $menu = { Note "Menu-unlock mods such as the P3.00 'Chipset Menu' BIOS keep the stock version string, so the firmware's tables cannot tell them from a factory BIOS." }
  if ($v -match '(?i)meimei|mod|unlock') { Info 'The BIOS version string suggests a modded BIOS, with a core unlock or ACPI fix built in.'; Hint 'Do not combine a modded BIOS with bc250acpi.efi before checking test 70. The tables must not be installed twice.' }
  elseif ($v -match '^[LP]?5\.00$') { Ok "Stock BIOS $v, the version the tools are tested with."; & $menu }
  elseif ($v -match '^[LP]?[1-4]\.00$') { Warn "BIOS $v is older than 5.00. The tools are tested with 5.00 only."; Hint 'Update to the stock 5.00 BIOS.'; & $menu }
  elseif (-not $v) { Warn 'The BIOS version could not be read.' } else { Info "BIOS version '$v' is not one this test knows." }
  Info "System: $($os.Caption), build $($os.BuildNumber)"
}

Test '01' 'Check All Running Services Test' 'The services that run' {
  $s = @(Get-CimInstance Win32_Service -Filter "State='Running'" | Sort-Object DisplayName)
  Info "$($s.Count) services run:"
  $s | ForEach-Object { Info "$($_.DisplayName) ($($_.Name))" }
}

Test '02' 'Failed Units Test' 'Services that failed since this start' {
  $since = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
  $f = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Service Control Manager'; Id = 7000, 7001, 7009, 7011, 7022, 7023, 7024, 7031, 7034; StartTime = $since } -ErrorAction SilentlyContinue)
  if (-not $f.Count) { Ok 'No service failed since this start.'; return }
  # A service that fails is a WARNING here, not an error: several fail on a healthy Windows (owner, 09-12-2026)
  $f | Group-Object { Event-Text $_ } | ForEach-Object { Warn ("{0} (Service Control Manager {1}, {2} time(s))" -f $_.Name, $_.Group[0].Id, $_.Count) }
}

Test '03' 'System Uptime Test' 'Time since the last start' {
  $os = Get-CimInstance Win32_OperatingSystem; $up = (Get-Date) - $os.LastBootUpTime
  Info ("Started {0}, up {1} days {2} h {3} min" -f $os.LastBootUpTime, $up.Days, $up.Hours, $up.Minutes)
  $hb = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' -Name HiberbootEnabled -ErrorAction SilentlyContinue).HiberbootEnabled
  $q = (Get-CimInstance Win32_PerfFormattedData_PerfOS_System -ErrorAction SilentlyContinue).ProcessorQueueLength
  if ($null -ne $q) { Info "Threads waiting for a processor now: $q. Windows keeps no load average." }
  if ($hb -eq 1) { Note 'Fast Startup is on. "Shut down" in the Start menu then keeps the kernel, and with it the processor tables of the start before. A restart, or shutdown /s /t 0, starts fresh.' }
}

Test '04' 'Network Connectivity Test' 'Pinging Google' {
  if (Test-Connection -ComputerName google.com -Count 4 -Quiet -ErrorAction SilentlyContinue) { Ok 'Network connectivity to the internet is working.' }
  else { Fail 'No network connectivity to the internet.' }
}

Test '05' 'DNS Resolution Test' 'Check DNS resolution for google.com' {
  $a = @(Resolve-DnsName google.com -DnsOnly -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress } | ForEach-Object IPAddress)
  if ($a.Count) { Ok 'DNS resolution is working.'; Info ($a -join ', ') } else { Fail 'DNS resolution failed.' }
}

Test '06' 'Public Internet Access Test' 'Verify Public Internet Access' {
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  try { $r = Invoke-WebRequest 'https://www.example.com' -Method Head -UseBasicParsing -TimeoutSec 20; Ok 'Internet is accessible.'; Info "HTTP $($r.StatusCode) $($r.StatusDescription)" }
  catch { Fail 'No internet available.' }
}

Test '07' 'Open Ports Test' 'Check for open ports' {
  # Who may connect, not the address itself: the report names no address of this network
  $names = @{}; Get-Process | ForEach-Object { $names[[int]$_.Id] = $_.ProcessName }
  function Scope { param([string]$a) if ($a -in '0.0.0.0', '::') { 'every network' } elseif ($a -match '^(127\.|::1$)') { 'this board only' } else { 'one network' } }
  $t = @(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | ForEach-Object { "TCP {0}, {1} ({2})" -f $_.LocalPort, (Scope $_.LocalAddress), $names[[int]$_.OwningProcess] })
  $u = @(Get-NetUDPEndpoint -ErrorAction SilentlyContinue | ForEach-Object { "UDP {0}, {1} ({2})" -f $_.LocalPort, (Scope $_.LocalAddress), $names[[int]$_.OwningProcess] })
  $all = @($t + $u | Sort-Object { [int](($_ -split ' ')[1].TrimEnd(',')) }, { $_ } -Unique)
  if (-not $all.Count) { Ok 'No open ports detected.'; return }
  Info 'Open ports detected:'; $all | ForEach-Object { Info $_ }
}

Test '08' 'System Clock NTP Synchronization Test' 'NTP synchronization Test' {
  $p = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters' -ErrorAction SilentlyContinue
  if (-not $p -or "$($p.Type)" -eq 'NoSync') { Fail 'The system clock is not synchronized with NTP. The Windows Time service is set to NoSync.' }
  else { Ok "Windows synchronizes the system clock with NTP ($($p.Type), $("$($p.NtpServer)" -replace ',0x\w+', ''))." }
  $last = @(Get-Events 'Microsoft-Windows-Time-Service' @(35, 37) 30 1)
  if ($last.Count) { Info "Last synchronization: $($last[0].TimeCreated)" } else { Info 'No synchronization in the last 30 days in the System log.' }
  # How far the clock is off now: one sample against the first server Windows is set to use. w32tm measures it
  # without the Windows Time service, which Windows starts only now and then
  $srv = (("$($p.NtpServer)" -split '[ ,]')[0]).Trim()
  if ($srv) { $o = @(w32tm /stripchart /computer:$srv /samples:1 /dataonly 2>$null | Where-Object { $_ -match ', ([+-]?[\d.]+)s\s*$' })[0]
    # More than 1 s off is a WARNING (owner, 09-12-2026)
    if ($o -and $o -match ', ([+-]?[\d.]+)s\s*$') { $off = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture)
      if ([Math]::Abs($off) -gt 1) { Warn ("The clock is {0:N2} s off from {1} now, more than 1 s." -f $off, $srv); Hint 'Choose Sync now under Settings, Time & language, Date & time.' }
      else { Ok ("The clock is {0:N2} s off from {1} now, within 1 s." -f $off, $srv) } }
    else { Info "$srv did not answer, so how far the clock is off is unknown." } }
}

Test '09' 'Disk Configuration Test' 'Drives and volumes' {
  Get-CimInstance Win32_DiskDrive | ForEach-Object { Info ("Drive: {0}, {1:N0} GB, {2}" -f $_.Model, ($_.Size / 1e9), $_.InterfaceType) }
  Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object { Info ("Volume {0} {1}: {2:N0} of {3:N0} GB free" -f $_.DeviceID, $_.FileSystem, ($_.FreeSpace / 1e9), ($_.Size / 1e9)) }
  Get-Partition -ErrorAction SilentlyContinue | Sort-Object DiskNumber, PartitionNumber | ForEach-Object {
    Info ("Partition: disk {0} #{1}, {2:N1} GB, {3}{4}" -f $_.DiskNumber, $_.PartitionNumber, ($_.Size / 1e9), $_.Type, $(if ($_.DriveLetter) { ", $($_.DriveLetter):" } else { '' })) }
}

Test '10' 'NVMe Devices Test' 'Check NVMe devices: detection, PCIe link, DRAM cache or host memory buffer, and SMART health' {
  $pd = @(Get-PhysicalDisk -ErrorAction SilentlyContinue | Where-Object { "$($_.BusType)" -eq 'NVMe' })
  if (-not $pd.Count) { Info 'No NVMe devices present. The BC-250 may be booting from USB or SATA.'; return }
  Ok "$($pd.Count) NVMe drive(s) recognized."
  $deg = [char]0xB0     # the file stays ASCII: Windows PowerShell reads a file without a byte order mark as ANSI
  foreach ($d in $pd) {
    $n = $d.FriendlyName; Info "$n, firmware $($d.FirmwareVersion)"
    # The PCIe link of the drive's controller, the PnP parent of its disk, and of the board's port above it. Windows
    # numbers the speed as the generation.
    $dd = Get-CimInstance Win32_DiskDrive -Filter "Index=$($d.DeviceId)" -ErrorAction SilentlyContinue
    $parent = { param($i) if ($i) { (Get-PnpDeviceProperty -InstanceId $i -KeyName DEVPKEY_Device_Parent -ErrorAction SilentlyContinue).Data } }
    $link = { param($i) $k = @{}; if ($i) { foreach ($p in 'CurrentLinkSpeed', 'CurrentLinkWidth', 'MaxLinkSpeed', 'MaxLinkWidth') { $k[$p] = (Get-PnpDeviceProperty -InstanceId $i -KeyName "DEVPKEY_PciDevice_$p" -ErrorAction SilentlyContinue).Data } }; $k }
    $ctl = $(if ($dd) { & $parent $dd.PNPDeviceID }); $k = & $link $ctl; $port = & $link (& $parent $ctl)
    if ($k.CurrentLinkSpeed -and $k.CurrentLinkWidth) {
      $lane = @{ 1 = 250; 2 = 500; 3 = 985; 4 = 1969; 5 = 3938 }; $cs = [int]$k.CurrentLinkSpeed; $cw = [int]$k.CurrentLinkWidth
      $ds = $(if ($k.MaxLinkSpeed) { [int]$k.MaxLinkSpeed } else { $cs }); $dw = $(if ($k.MaxLinkWidth) { [int]$k.MaxLinkWidth } else { $cw })
      $ss = [int]$port.MaxLinkSpeed; $sw = [int]$port.MaxLinkWidth
      $txt = "PCIe Gen$cs x$cw (ceiling ~$($lane[$cs] * $cw) MB/s); drive supports Gen$ds x$dw" + $(if ($ss) { ", slot supports Gen$ss x$sw" } else { '. Windows does not show what the slot supports' })
      $ls = $(if ($ss -and $ss -lt $ds) { $ss } else { $ds }); $lw = $(if ($sw -and $sw -lt $dw) { $sw } else { $dw })
      # As on Bazzite: with the slot unknown, a link below what the drive supports is a WARNING (owner, 09-12-2026)
      if ($cs -lt $ls -or $cw -lt $lw) { Warn ("Link: $txt. It trained below what " + $(if ($ss) { 'both the drive and the slot support.' } else { 'the drive supports.' })); Hint 'Reseat the drive, and check any M.2 adapter or riser. A poor contact makes the link fall back to a lower speed or width.' }
      elseif ($cs -lt $ds -or $cw -lt $dw) { Info "Link: $txt. The slot, not the drive, sets the speed limit." }
      else { Ok "Link: $txt." }
    } else { Info 'Windows does not show the PCIe link speed of this drive.' }
    if ("$($d.HealthStatus)" -eq 'Unhealthy') { Fail "Windows reports $n as unhealthy. Back up your data." }
    elseif ("$($d.HealthStatus)" -eq 'Warning') { Warn "Windows reports a warning for the health of $n." }
    # Identify Controller: HMPRE and HMMIN (4 KiB units) at 272 and 276, WCTEMP and CCTEMP (Kelvin) at 266 and 268
    $id = [Bc250Nvme]::Query([int]$d.DeviceId, 1, 1, 4096); $wc = 0; $cc = 0
    if ($id -and $id.Length -ge 280) {
      $pre = [BitConverter]::ToUInt32($id, 272) * 4 / 1024; $min = [BitConverter]::ToUInt32($id, 276) * 4 / 1024
      $wk = [BitConverter]::ToUInt16($id, 266); $ck = [BitConverter]::ToUInt16($id, 268); if ($wk) { $wc = $wk - 273 }; if ($ck) { $cc = $ck - 273 }
      if ($pre -gt 0) { Info "DRAM cache: none. $n is DRAM-less and uses a Host Memory Buffer. It wants $pre MiB of system RAM, at least $min MiB."
        Hint 'Fine for game loading. Expect slower sustained and random writes than a drive with DRAM. The buffer comes out of the RAM the BC-250 shares with the GPU.' }
      else { Ok "DRAM cache: $n does not ask for a host memory buffer, so it has its own DRAM cache. DRAM-less NVMe drives without HMB are rare." } }
    # The health log (02h): critical warning 0, temperature 1 (Kelvin), spare 3, its threshold 4, used 5, then 16-byte
    # counters: data units written 48 (512 000 bytes each), power-on hours 128, unsafe shutdowns 144, media errors 160,
    # error log entries 176; minutes above the warning and the critical temperature at 192 and 196
    $h = [Bc250Nvme]::Query([int]$d.DeviceId, 2, 2, 512)
    if (-not $h -or $h.Length -lt 200) {
      if (-not (Is-Admin)) { Info 'The drive gave no health log, and without an administrator''s rights Windows gives no wear or temperature.'; continue }
      $r = $d | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue
      if (-not $r) { Info 'The drive reports no wear or temperature to Windows.'; continue }
      if ($null -ne $r.Wear) { if ($r.Wear -ge 100) { Fail "Wear: $($r.Wear)% of the rated endurance used." } elseif ($r.Wear -ge 80) { Warn "Wear: $($r.Wear)% of the rated endurance used." } else { Info "Wear: $($r.Wear)% of the rated endurance used." } }
      if ($r.Temperature) { if ($r.Temperature -ge 70) { Warn "$n is at $($r.Temperature) $($deg)C."; Hint 'Fit an M.2 heatsink or add airflow over the drive. Hot NVMe drives throttle hard.' } else { Info "Temperature: $($r.Temperature) $($deg)C." } }
      continue }
    $c = { param($at) [BitConverter]::ToUInt64($h, $at) }
    $w = $h[0]; $temp = [BitConverter]::ToUInt16($h, 1) - 273; $spare = $h[3]; $th = $h[4]; $used = $h[5]
    $gb = [math]::Round((& $c 48) * 512000 / 1e9); $hours = & $c 128; $unsafe = & $c 144; $media = & $c 160; $errlog = & $c 176
    $wt = [BitConverter]::ToUInt32($h, 192); $ct = [BitConverter]::ToUInt32($h, 196); $ok = $true
    if ($w) { $why = @(); foreach ($b in @(@(1, 'spare-below-threshold'), @(2, 'temperature'), @(4, 'reliability-degraded'), @(8, 'read-only'), @(16, 'backup-failed'))) { if ($w -band $b[0]) { $why += $b[1] } }
      Fail ("{0} reports a critical warning (0x{1:x2}: {2}). Back up your data." -f $n, $w, $(if ($why) { $why -join ' ' } else { 'unknown' })); $ok = $false }
    if ($media -gt 0) { Fail "$n has $media media/data integrity errors. Back up your data and consider replacing it."; $ok = $false }
    if ($spare -lt $th) { Fail "Spare blocks at $spare%, below the $th% threshold."; $ok = $false }
    if ($used -ge 100) { Fail "Wear: $used% of the rated endurance used."; $ok = $false } elseif ($used -ge 80) { Warn "Wear: $used% of the rated endurance used."; $ok = $false }
    else { Info "Wear: $used% of the rated endurance used, $gb GB written, $hours power-on hours." }
    $tw = $(if ($wc -gt 0) { $wc } else { 70 })
    if ($temp -ge $tw) { Warn "$n is at $temp $($deg)C. Its warning threshold is $tw $($deg)C."; Hint 'Fit an M.2 heatsink or add airflow over the drive. Hot NVMe drives throttle hard.'; $ok = $false }
    else { Info ("Temperature: $temp $($deg)C. The warning threshold is $tw $($deg)C" + $(if ($cc -gt 0) { ", the critical one $cc $($deg)C." } else { '.' })) }
    if ($wt -gt 0 -or $ct -gt 0) { Warn "$n has spent $wt min above its warning and $ct min above its critical temperature (it throttles there)."; Hint 'Fit an M.2 heatsink or add airflow over the drive.'; $ok = $false }
    Info "$unsafe unsafe shutdowns recorded. Every hard lockup or power cut counts, see test 34."
    if ($errlog -gt 0) { Info "$errlog entries in the drive's error log. These are usually harmless command errors, not data loss." }
    if ($ok -and "$($d.HealthStatus)" -ne 'Unhealthy') { Ok "SMART health of $n is good (source: the drive's health log)." }
  }
  Info 'Win SSD Check shows the health of the drives in more detail.'
}

Test '11' 'Resource Consumption Test' 'Check resource usage' {
  $os = Get-CimInstance Win32_OperatingSystem
  Info ("Memory: {0:N1} of {1:N1} GB in use" -f (($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) / 1MB), ($os.TotalVisibleMemorySize / 1MB))
  $sy = Get-CimInstance Win32_PerfFormattedData_PerfOS_System -ErrorAction SilentlyContinue
  if ($sy) { Info "$($sy.Processes) processes, $($sy.Threads) threads, $($sy.ProcessorQueueLength) threads waiting for a processor" }
  $a = @{}; Get-Process | ForEach-Object { if ($null -ne $_.CPU) { $a[$_.Id] = $_.CPU } }
  Start-Sleep -Seconds 2
  $p = @(Get-Process | Where-Object { $a.ContainsKey($_.Id) -and $null -ne $_.CPU } | ForEach-Object { [pscustomobject]@{ N = $_.ProcessName; C = ($_.CPU - $a[$_.Id]) / 2 * 100; M = $_.WorkingSet64 } })
  Info 'Most processor time (2 seconds):'; $p | Sort-Object C -Descending | Select-Object -First 5 | ForEach-Object { Info ("{0}: {1:N0} % of one thread" -f $_.N, $_.C) }
  Info 'Most memory:'; $p | Sort-Object M -Descending | Select-Object -First 5 | ForEach-Object { Info ("{0}: {1:N0} MB" -f $_.N, ($_.M / 1MB)) }
}

Test '12' 'Boot Time Test' 'Analyzing boot time' {
  try { $b = @(Get-WinEvent -LogName 'Microsoft-Windows-Diagnostics-Performance/Operational' -FilterXPath '*[System[EventID=100]]' -MaxEvents 1 -ErrorAction Stop) }
  catch { if (-not (Is-Admin)) { Warn 'Not run as administrator, so the boot performance log cannot be read.' } else { Info 'Windows has recorded no boot time yet.' }; return }
  if (-not $b.Count) { Info 'Windows has recorded no boot time yet.'; return }
  $d = @{}; ([xml]$b[0].ToXml()).Event.EventData.Data | ForEach-Object { $d[$_.Name] = $_.'#text' }
  Info ("Start of {0}: {1:N1} s in all, {2:N1} s to the desktop, {3:N1} s after it" -f $b[0].TimeCreated, ([int]$d.BootTime / 1000), ([int]$d.MainPathBootTime / 1000), ([int]$d.BootPostBootTime / 1000))
  # Events 101 to 110 name what slowed that start: a program, a driver, a service and more
  $slow = @(Get-WinEvent -LogName 'Microsoft-Windows-Diagnostics-Performance/Operational' -FilterXPath '*[System[EventID>=101 and EventID<=110]]' -MaxEvents 50 -ErrorAction SilentlyContinue | Where-Object { $_.TimeCreated -ge $b[0].TimeCreated.AddMinutes(-15) -and $_.TimeCreated -le $b[0].TimeCreated })
  if ($slow.Count) { Warn 'What slowed this start:'; $slow | ForEach-Object { Info (Event-Text $_) } } else { Ok 'Windows recorded nothing that slowed this start.' }
}

Test '13' 'Security Configuration Test' 'Check the firewall and the virus protection' {
  $fw = @(Get-NetFirewallProfile -ErrorAction SilentlyContinue)
  if (-not $fw.Count) { Info 'The firewall profiles cannot be read.' }
  elseif (@($fw | Where-Object { -not $_.Enabled }).Count) { Warn ("The firewall is off for: " + (@($fw | Where-Object { -not $_.Enabled } | ForEach-Object Name) -join ', ') + '.') }
  else { Ok 'The Windows firewall is on for every profile.' }
  try { $m = Get-MpComputerStatus -ErrorAction Stop; Info ("Microsoft Defender: virus protection {0}, real-time protection {1}" -f $(if ($m.AntivirusEnabled) { 'on' } else { 'off' }), $(if ($m.RealTimeProtectionEnabled) { 'on' } else { 'off' })) }
  catch { Info 'Microsoft Defender does not report its state.' }
}

Test '14' 'Memory and Swap Test' 'Check memory and the page file' {
  $os = Get-CimInstance Win32_OperatingSystem
  Info ("Memory: {0:N1} GB, {1:N1} GB free" -f ($os.TotalVisibleMemorySize / 1MB), ($os.FreePhysicalMemory / 1MB))
  $pf = @(Get-CimInstance Win32_PageFileUsage -ErrorAction SilentlyContinue)
  if (-not $pf.Count) { Warn 'No page file is active at all.'; Hint 'On this board running out of memory can present as a hard freeze. Let Windows manage the page file size.' }
  else { $pf | ForEach-Object { Info ("Page file {0}: {1:N0} MB, {2:N0} MB in use, peak {3:N0} MB" -f $_.Name, $_.AllocatedBaseSize, $_.CurrentUsage, $_.PeakUsage) }
         Ok ("A page file is active" + $(if ((Get-CimInstance Win32_ComputerSystem).AutomaticManagedPagefile) { ', its size managed by Windows.' } else { '.' })) }
  if (Is-Admin) { try { Info ("Memory compression: " + $(if ((Get-MMAgent -ErrorAction Stop).MemoryCompression) { 'on' } else { 'off' })) } catch { } }
}

Test '15' 'Boot Logs Test' 'Errors in the System log since this start' {
  Report-Log (Get-CimInstance Win32_OperatingSystem).LastBootUpTime @(1, 2) 'errors in the System log since this start'
}

Test '16' 'System Journal Test' 'Errors and warnings in the System log of the last 7 days' {
  Report-Log (Get-Date).AddDays(-7) @(1, 2, 3) 'errors or warnings in the System log of the last 7 days'
}

Test '17' 'GPU Driver Test' 'The graphics driver of the BC-250 (on Bazzite: amdgpu)' {
  $gpu = Get-Gpu
  if (-not $gpu) { Warn 'No GPU with the BC-250 identity (PCI 1002:13FE) was found.' }
  else {
    Info "GPU device: $($gpu.Name), service '$($gpu.Service)', problem code $($gpu.ConfigManagerErrorCode)"
    if ("$($gpu.Service)" -match '(?i)^BasicDisplay$' -or -not $gpu.Service) { Fail 'The GPU runs on the Microsoft Basic Display Adapter. No GPU driver is active.' }
    elseif ($gpu.ConfigManagerErrorCode -ne 0) { Fail "The GPU driver reports problem code $($gpu.ConfigManagerErrorCode)." }
    else { Ok "A GPU driver is active ($($gpu.Service))." }
  }
  Get-CimInstance Win32_VideoController | ForEach-Object { Info "Display adapter: $($_.Name), driver $($_.DriverVersion), status $($_.Status)" }
  # Errors and warnings of the graphics stack in the System log: the GPU's own driver service, the display class and
  # the graphics kernel
  $prov = @('Display', 'Microsoft-Windows-DxgKrnl'); if ($gpu -and $gpu.Service) { $prov += "$($gpu.Service)" }
  $ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = $prov; Level = 1, 2, 3; StartTime = (Get-Date).AddDays(-14) } -MaxEvents 20 -ErrorAction SilentlyContinue)
  if ($ev.Count) { Warn "$($ev.Count) error or warning event(s) of the graphics driver in the System log of the last 14 days (newest 20):"
    $ev | ForEach-Object { Info ("{0:yyyy-MM-dd HH:mm} {1} {2}: {3}" -f $_.TimeCreated, $_.ProviderName, $_.Id, (Event-Text $_)) } }
  else { Ok 'No errors or warnings of the graphics driver in the System log of the last 14 days.' }
  $stages = @(Read-Stages)
  if ($stages.Count) { $stages | ForEach-Object { Info "stages: $_" } }
  else { Info 'The board''s GPU driver has no settings in the registry, so there is no account of the driver itself.' }
}

Test '18' 'GPU Governor Test (SMU / Oberon)' 'The driver''s own clock governor (DPM). Without it the GPU runs at a fixed clock' {
  if (-not (Has-State)) { Fail 'The board''s GPU driver has no settings in the registry, so the clock governor cannot be read.'; return }
  # As the driver's own installer checks it: DpmMode 1 asks for the governor, DpmLastMode 1 says this start ran it
  $mode = Read-State 'DpmMode'; $last = Read-State 'DpmLastMode'; $why = Read-State 'DpmLastReason'
  Info ("DpmMode {0}, DpmLastMode {1}, DpmLastReason {2}" -f $mode, $last, $why)
  if ($mode -eq 1 -and $last -eq 1) { Ok 'The driver''s clock governor (DPM) runs this start.' }
  elseif ($mode -eq 1) { Fail "The clock governor is on, but this start runs the GPU at a fixed clock (reason $why)." }
  else { Fail "The clock governor is off (DpmMode $mode). The GPU runs at a fixed clock." }
  $g = Read-Governor
  if ($g) { Info ("dpm: driver 0x{0:X8}, {1} MHz at {2} mV now, target {3} MHz, thermal cap {4} MHz, highest {5} MHz" -f $g.version, $g.gfx_mhz, $g.mv, $g.target_mhz, $g.cap_mhz, $g.max_mhz) }
}

Test '19' 'GPU Frequency Scaling Test' 'Check that the GPU clock follows the load' {
  $m = Read-Monitor 5 400
  if (-not $m -or -not $m.Dpm.Count) { Fail 'The GPU clock cannot be read. The board''s GPU driver did not answer.'; return }
  $c = @($m.Dpm | ForEach-Object { [int]$_.gfx_mhz }); $max = Read-State 'DpmMaxMHz'
  Info ("GPU clock in 5 readings: {0} MHz, the governor's ceiling {1} MHz" -f (($c | Sort-Object -Unique) -join ', '), $(if ($max) { $max } else { '?' }))
  $steps = @(Read-Steps); if ($steps.Count) { Info ("Clock steps (MHz at mV): " + ($steps -join ', ')) }
  if ((Read-State 'DpmLastMode') -eq 1) { Ok "The governor sets the clock: $($c[-1]) MHz now." }
  else { Warn "The GPU clock is fixed at $($c[-1]) MHz this start (see test 18)." }
}

Test '20' 'Vulkan Test' 'The Vulkan device programs get' {
  # The OpenGL driver the GPU's driver registers in its device class key (OpenGLDriverName), with its file version.
  # Opening an OpenGL context to read the renderer can hang in this driver, so the engine does not.
  $gpu = Get-Gpu; $key = $(if ($gpu) { (Get-PnpDeviceProperty -InstanceId $gpu.DeviceID -KeyName DEVPKEY_Device_Driver -ErrorAction SilentlyContinue).Data })
  $gl = $(if ($key) { @((Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\Class\$key" -Name OpenGLDriverName -ErrorAction SilentlyContinue).OpenGLDriverName)[0] })
  if ($gl -and (Test-Path $gl)) { Info ("OpenGL driver: {0}, version {1}" -f (Split-Path $gl -Leaf), (Get-Item $gl).VersionInfo.FileVersion) }
  else { Info 'The GPU driver registers no OpenGL driver. OpenGL programs run on Microsoft''s software renderer.' }
  # vulkaninfo on the PATH or under the tools folder: it comes with the Vulkan Runtime, and Win Quickfix installs it
  $vi = Find-Tool vulkaninfo
  if (-not $vi) { Info 'vulkaninfo is not installed, so the Vulkan devices are not listed.'; Hint 'Win Quickfix installs it.'; return }
  $names = @(Run-Tool $vi @('--summary') | Where-Object { $_ -match '^\s*deviceName\s*=\s*(.+)$' } | ForEach-Object { ($_ -split '=', 2)[1].Trim() })
  if (-not $names.Count) { Warn 'vulkaninfo reported no Vulkan device.'; return }
  $names | ForEach-Object { Info "Vulkan device: $_" }
  if ($names -match 'GFX1013') { Ok 'The BC-250 GPU is a Vulkan device (GFX1013).' }
  elseif (@($names | Where-Object { $_ -notmatch '(?i)llvmpipe|swiftshader|Basic Render' }).Count -eq 0) { Fail 'Only a software renderer is available. Vulkan does not reach the GPU.' }
  else { Warn 'A Vulkan device exists, but it is not the BC-250 GPU (GFX1013).' }
}

Test '21' 'Compute Unit (CU) Count Test' 'The BC-250 ships with 24 of 40 RDNA2 CUs active. The 40CU unlock re-enables the rest' {
  if (-not (Has-State)) { Warn 'The board''s GPU driver has no settings in the registry, so the CU count cannot be read.'; return }
  # notes/cu-unlock.md: CuModeLastApplied is the CU mode this start applied; the driver's log has the CUs it counted
  # and the WGP mask (SPI) of each shader array. The log needs an administrator's rights.
  $cu = Read-State 'CuModeLastApplied'; $src = 'the CU mode the driver applied (CuModeLastApplied)'
  if (Is-Admin) {
    $log = @(Read-DriverLog | Where-Object { $_ -match 'cumode: ' })
    $a = @($log | Where-Object { $_ -match 'applied (\d+) CUs \((\d+) counted\)' })[-1]
    if ($a -and $a -match 'applied (\d+) CUs \((\d+) counted\)') { $mode = $cu; $cu = [int]$Matches[2]; $src = 'the CUs the driver counted at its start'
      if ($null -ne $mode -and $mode -ne $cu) { Info "The driver counted $cu CUs at its start, while the CU mode it applied is $mode (CuModeLastApplied)." } }
    $spi = @($log | Where-Object { $_ -match ' SPI ((0x[0-9A-Fa-f]+\s*){4})' })[-1]
    if ($spi -and $spi -match ' SPI ((0x[0-9A-Fa-f]+\s*){4})') {
      $arr = @(($Matches[1].Trim() -split '\s+') | ForEach-Object { $v = [Convert]::ToInt32($_, 16); $n = 0; while ($v) { $n += $v -band 1; $v = $v -shr 1 }; 2 * $n })
      Info ("CUs per shader array (WGP masks): " + ($arr -join ', '))
      if (($arr | Measure-Object -Minimum -Maximum | ForEach-Object { $_.Maximum - $_.Minimum }) -gt 0) {
        Warn "CUs are not evenly distributed over the shader arrays ($($arr -join ' ') CUs per array)."
        Hint "The slowest shader array sets the pace, so this behaves like $((($arr | Measure-Object -Minimum).Minimum) * 4) CUs. Redo the CU unlock, so every array has the same count." }
    }
  } else { Info 'Not run as administrator, so the driver''s log with the live WGP masks cannot be read.' }
  if ($null -eq $cu) { Warn 'Could not determine the active CU count.'; return }
  Info "Active Compute Units: $cu of 40, read from $src."
  if ($cu -eq 40) { Ok 'All 40 CUs are unlocked.'; Note '40 CU at 2GHz throttles on stock cooling. Cap the governor at 1500MHz.' }
  elseif ($cu -eq 24) { Ok '24 CUs active. This is the stock BC-250 configuration, not unlocked.' }
  elseif ($cu -gt 24 -and $cu -lt 40) { Ok "$cu CUs active, a partial CU unlock."; Info 'Partial unlocks are normal. WGPs that fail routing or stability are left masked, and fewer CUs also means less heat on stock cooling.' }
  elseif ($cu -lt 24) { Fail "Only $cu CUs active, below the stock 24. CUs may be masked or failing." }
  else { Warn "Unexpected CU count $cu (expected 24-40)." }
}

Test '22' 'Hardware Sensors Test' 'The board''s hardware monitor: fans and temperatures' {
  $m = Read-Monitor
  if (-not $m) { Warn 'The board''s GPU driver did not answer, so the board sensors cannot be read.'; return }
  $f = $m.Fan
  if ($f.valid -eq '1') { Ok 'The board''s hardware monitor answers.' } else { Warn "The board's hardware monitor gives no valid reading (reason $($f.reason))." }
  Info ("Hardware monitor: fan {0} rpm at {1} %, TSI {2} C, board {3} C" -f $f.rpm, $f.duty_pct, $f.tsi_c, $f.board_c)
  $d = Read-Dpm
  if ($d -and $null -ne $d.PowerW) { Info ("Power, as the clock governor reads it: {0} W now, {1} W on average (graphics {2} W, SoC {3} W)" -f $d.PowerW, $d.PowerAvgW, $d.GfxW, $d.SocW) }
  if ($d -and $null -ne $d.GfxMv) { Info ("GPU voltage: {0} mV, SoC voltage {1} mV, SoC temperature {2} C" -f $d.GfxMv, $d.SocMv, $d.SocC) }
  $g = $(if ($m.Dpm.Count -and $null -ne $m.Dpm[-1].temperature_c) { [double]$m.Dpm[-1].temperature_c } else { $null })
  if ($null -ne $g) { Info "GPU temperature: $g C"
    if ($g -ge 95) { Fail "GPU is at $g C. Check cooling and lower the governor ceiling." } elseif ($g -ge 85) { Warn "GPU is at $g C, at or above the governor throttle point." } }
  if ([int]$f.rpm -gt 0) { Ok "Highest fan reading is $($f.rpm) RPM." } else { Fail 'No fan is reporting any RPM. Verify cooling before applying load.' }
  Info 'Test 46 reads the CPU''s own temperature.'
}

Test '23' 'IOMMU Disabled Test' 'IOMMU is broken on the BC-250 and MUST be disabled in the BIOS' {
  # Win32_DeviceGuard's AvailableSecurityProperties holds 3 when DMA protection is available, which needs an active IOMMU
  $g = Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard Win32_DeviceGuard -ErrorAction SilentlyContinue
  if (-not $g) { Info 'Windows does not report its security properties, so the IOMMU cannot be read.'; return }
  Info ("Security properties Windows reports: " + ((@($g.AvailableSecurityProperties) | ForEach-Object { "$_" }) -join ', '))
  if (@($g.AvailableSecurityProperties) -contains 3) { Fail 'IOMMU is ENABLED. Windows reports DMA protection, which needs it. Turn it off in the BIOS.' }
  else { Ok 'IOMMU is not active. Windows reports no DMA protection, which needs it.' }
}

Test '24' 'CPU Mitigations Test' 'Mitigations must be OFF on the BC-250 gaming box' {
  # Microsoft's registry values for the CPU mitigations; bits 1 and 2 of the override with both bits in the mask turn
  # off the ones the override covers. An ERROR while they are on, as on Bazzite (owner, 09-12-2026)
  $m = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management' -ErrorAction SilentlyContinue
  $o = $m.FeatureSettingsOverride; $k = $m.FeatureSettingsOverrideMask
  Info ("FeatureSettingsOverride: {0}, FeatureSettingsOverrideMask: {1}" -f $(if ($null -eq $o) { 'not set' } else { $o }), $(if ($null -eq $k) { 'not set' } else { $k }))
  if ($null -ne $o -and $null -ne $k -and ($o -band 3) -eq 3 -and ($k -band 3) -eq 3) { Ok 'The registry values that turn off the CPU mitigations are set.' }
  else { Fail 'The CPU mitigations are on: the registry values that turn them off are not set.'; Hint 'Microsoft documents FeatureSettingsOverride and FeatureSettingsOverrideMask under HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management. Win Board Test only reads them.' }
  # The state Windows runs with now, per vulnerability, with the flags and the AMD rules of Microsoft's SpeculationControl
  Write-Line "Cross-check Windows' speculation control state"
  $sc = [Bc250Spec]::Read(201, 8); $kv = [Bc250Spec]::Read(196, 4)
  if (-not $sc) { Info 'Windows did not report its speculation control state.'; return }
  $f = $sc[0]; $f2 = $sc[1]; $amd = "$(@(Get-CimInstance Win32_Processor)[0].Manufacturer)" -eq 'AuthenticAMD'
  $st = { param([string]$Name, [bool]$Mitigated, [string]$Text) Info "${Name}: $Text"; if ($Mitigated) { $script:SpecOn += $Name } }
  $script:SpecOn = @()
  & $st 'Branch target injection (CVE-2017-5715)' (($f -band 0x01) -ne 0) $(if ($f -band 0x01) { 'mitigation on' } elseif ($f -band 0x02) { 'off by system policy' } elseif ($f -band 0x04) { 'off, no hardware support' } else { 'off' })
  if ($kv) { $req = $(if ($kv[0] -band 0x20) { ($kv[0] -band 0x10) -ne 0 } elseif ($amd) { $false } else { $null })
    & $st 'Rogue data cache load (CVE-2017-5754)' (($kv[0] -band 0x01) -ne 0) ("kernel VA shadow {0}{1}" -f $(if ($kv[0] -band 0x01) { 'on' } else { 'off' }), $(if ($req -eq $false) { ', not needed on this processor' } else { '' })) }
  if ($f -band 0x100) { & $st 'Speculative store bypass (CVE-2018-3639)' (($f -band 0x400) -ne 0) $(if ($f -band 0x400) { 'mitigation on for the whole system' } else { 'not on for the whole system' }) }
  if (-not $amd -and ($f -band 0x4000000)) { & $st 'Microarchitectural data sampling' (($f -band 0x2000000) -ne 0) $(if ($f -band 0x2000000) { 'buffer clearing on' } else { 'buffer clearing off' }) }
  & $st 'Branch history injection' (($f2 -band 0x20) -ne 0) $(if ($f2 -band 0x20) { 'mitigation on' } elseif ($f2 -band 0x40) { 'off by system policy' } elseif ($f2 -band 0x80) { 'off, no hardware support' } else { 'off' })
  $names = @('unsupported', 'mitigation off', 'not affected', 'mitigation on', 'mitigation on and locked')
  if ($amd -and ($f2 -band 0x400)) { $v = ($f2 -band 0x300) -shr 8; & $st 'Branch type confusion (CVE-2022-23825)' ($v -eq 3) $names[$v] }
  if ($f2 -band 0x2000) { $v = ($f2 -band 0x1C000) -shr 14; & $st 'Gather data sampling (CVE-2022-40982)' ($v -ge 3) $(if ($v -lt $names.Count) { $names[$v] } else { "state $v" }) }
  if ($f2 -band 0x20000) { $v = ($f2 -band 0xC0000) -shr 18; Info "Speculative return stack overflow (CVE-2023-20569): state $v as Windows reports it" }
  if ($f2 -band 0x100000) { $v = ($f2 -band 0x200000) -shr 21; & $st 'Divide by zero (CVE-2023-20588)' ($v -eq 1) $(if ($v) { 'mitigation on' } else { 'not affected' }) }
  if ($script:SpecOn.Count) { Warn "Active mitigations remain for: $($script:SpecOn -join ', ')." }
  else { Ok 'Windows reports no active CPU mitigations.' }
}

Test '25' 'CPU Core and Thread Count Test' 'Six cores are stock, eight are unlocked' {
  $p = @(Get-CimInstance Win32_Processor); $cores = ($p | Measure-Object NumberOfCores -Sum).Sum; $threads = ($p | Measure-Object NumberOfLogicalProcessors -Sum).Sum
  Info "$($p[0].Name.Trim()): $cores cores, $threads threads"
  if ($cores -eq 8) { Ok '8 cores. The core unlock is active.' } elseif ($cores -eq 6) { Ok '6 cores. This is the stock state of the board.' }
  elseif ($cores -eq 7) { Info '7 cores. One of the two extra cores is off.' } elseif ($cores -lt 6) { Fail "Only $cores cores are on." } else { Warn "$cores cores is not a count this board has." }
  $on = ($p | Measure-Object NumberOfEnabledCore -Sum).Sum
  if ($on -and $on -lt $cores) { Warn "Only $on of $cores cores are on." }
  if ($threads -ne 2 * $cores) { Warn "$threads threads for $cores cores is not two threads per core. SMT may be off." }
  else { Ok "SMT is on, with $threads threads for $cores cores." }
  $whea = @(Get-Events 'Microsoft-Windows-WHEA-Logger' @() 14 50); $hard = @($whea | Where-Object { $_.Level -le 2 }); $soft = @($whea | Where-Object { $_.Level -eq 3 })
  if ($hard.Count) { Fail "$($hard.Count) hardware error event(s) (WHEA) in the last 14 days, newest $($hard[0].TimeCreated), id $($hard[0].Id)." }
  if ($soft.Count) { Warn "$($soft.Count) corrected hardware error event(s) (WHEA) in the last 14 days, newest $($soft[0].TimeCreated), id $($soft[0].Id)." }
  if (-not $hard.Count -and -not $soft.Count) { Ok 'No hardware error events (WHEA) in the last 14 days.' }
}

Test '26' 'CPU Power Management Test' 'Frequency steps and idle states. Both need the ACPI fix (bc250acpi.efi)' {
  $s = @(1..5 | ForEach-Object { Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -Filter "Name='_Total'"; Start-Sleep -Milliseconds 800 })
  if (-not $s.Count) { Warn 'The processor counters could not be read.'; return }
  $fmin = ($s | Measure-Object PercentofMaximumFrequency -Minimum).Minimum; $c2 = ($s | Measure-Object PercentC2Time -Maximum).Maximum
  $load = ($s | Measure-Object PercentProcessorUtility -Average).Average
  Info "CPU model: $((@(Get-CimInstance Win32_Processor)[0].Name).Trim())"
  $plan = @(powercfg /getactivescheme 2>$null) -join ' '; if ($plan -match '\((.+)\)') { Info "Power plan: $($Matches[1])" }
  Info ("5 samples: lowest frequency {0} % of maximum, most time in C2 {1} %, load {2:N0} %" -f $fmin, $c2, $load)
  Info ("Time per idle state, on average: C1 {0:N0} %, C2 {1:N0} %, C3 {2:N0} %" -f ($s | Measure-Object PercentC1Time -Average).Average, ($s | Measure-Object PercentC2Time -Average).Average, ($s | Measure-Object PercentC3Time -Average).Average)
  if ($fmin -lt 100) { Ok 'The processor changes its frequency.' } else { Warn 'The frequency stayed at 100 % in every sample. There are no frequency steps, or the board was busy.' }
  if ($c2 -gt 0) { Ok 'The processor uses the idle state C2.' } else { Warn 'No time in C2 in any sample. There is no deeper idle state, or the board was busy.' }
  if ($fmin -ge 100 -or $c2 -le 0) { Hint 'Test 70 says whether this start went through bc250acpi.efi.' }
}

Test '46' 'CPU Voltage Test' 'The CPU voltage, temperature and the clock of each core, as the driver reads them' {
  # The SoC's other rails, as the SMU reports them; the same limit as the Bazzite engine's hwmon rails
  $d = Read-Dpm
  if ($d -and $null -ne $d.GfxMv) {
    foreach ($r in @(@('GPU (vddgfx)', $d.GfxMv), @('SoC (vddnb)', $d.SocMv))) {
      if ($r[1] -gt 1450) { Warn "The $($r[0]) rail reads $($r[1]) mV, above 1.45 V." } else { Info "The $($r[0]) rail reads $($r[1]) mV." } } }
  if (-not (Is-Admin)) { Warn 'Not run as administrator, so the CPU voltage cannot be read.'; return }
  $l = @(Read-Cpu)
  $v = @($l | Where-Object { $_ -match '^cpu: (\d+) mV' })[0]
  if (-not $v) { Warn 'The driver did not report the CPU voltage.'; return }
  $l | Where-Object { $_ -match ' mV|cores |P-states' } | ForEach-Object { Info $_ }
  $mv = [int]([regex]::Match($v, '^cpu: (\d+) mV').Groups[1].Value)
  if ($mv -gt 1450) { Warn "The CPU voltage reads $mv mV, above 1.45 V, which is unusually high for this APU." } else { Ok "The CPU voltage is $mv mV, within the usual Zen 2 range." }
  $t = Read-CpuTemp $l
  if ($null -eq $t) { Info 'The driver was busy and did not read the CPU temperature this time.' }
  else { Info "CPU temperature: $t C"
    if ($t -ge 95) { Fail "CPU is at $t C, at or near TJmax." } elseif ($t -ge 85) { Warn "CPU is at $t C." } }
}

Test '28' 'Suspend Targets Test' 'Which sleep the board offers' {
  $c = [Bc250TestFw]::Power()
  if (-not $c) { Info 'Windows does not report the sleep states.'; return }
  $on = @(); if ($c[3]) { $on += 'standby S1' }; if ($c[4]) { $on += 'standby S2' }; if ($c[5]) { $on += 'standby S3' }; if ($c[20]) { $on += 'Modern Standby' }
  if ($c[6]) { $on += 'hibernate' }; if ($c[18]) { $on += 'Fast Startup' }
  Info ("Sleep states: " + $(if ($on.Count) { $on -join ', ' } else { 'none' }))
  if (-not ($c[3] -or $c[4] -or $c[5] -or $c[20])) { Note 'The firmware offers no standby, so Sleep is not in the power menu.' + $(if ($c[6]) { ' Hibernate saves the memory to the disk and powers the board off.' } else { '' }) }
  # Since this start: Kernel-Power 42 is a sleep, 107 a resume from it
  $boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
  $sl = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-Kernel-Power'; Id = 42, 107; StartTime = $boot } -ErrorAction SilentlyContinue)
  Info ("Since this start: {0} sleep(s), {1} resume(s)" -f @($sl | Where-Object Id -eq 42).Count, @($sl | Where-Object Id -eq 107).Count)
  $wake = @(powercfg /devicequery wake_armed 2>$null | Where-Object { $_ -and $_ -notmatch '^NONE$' })
  Info ("Devices that may wake the board: " + $(if ($wake.Count) { $wake -join ', ' } else { 'none' }))
}

Test '29' 'Display Session, DisplayPort and HDMI Test' 'The screens and how they are connected' {
  $tech = @{ 0 = 'VGA'; 4 = 'DVI'; 5 = 'HDMI'; 10 = 'DisplayPort'; 11 = 'DisplayPort (built in)'; 15 = 'Miracast' }
  $ids = @{}; Get-CimInstance -Namespace root\wmi WmiMonitorID -ErrorAction SilentlyContinue | ForEach-Object { $ids[$_.InstanceName] = (@($_.UserFriendlyName | Where-Object { $_ } | ForEach-Object { [char]$_ }) -join '') }
  $m = @(Get-CimInstance -Namespace root\wmi WmiMonitorConnectionParams -ErrorAction SilentlyContinue)
  if (-not $m.Count) { Info 'No screen is connected.'; return }
  foreach ($s in $m) { $t = [int64]$s.VideoOutputTechnology; $n = $(if ($ids[$s.InstanceName]) { $ids[$s.InstanceName] } else { 'A screen' })
    Info ("{0}: {1}, {2}" -f $n, $(if ($tech.ContainsKey([int]$t)) { $tech[[int]$t] } else { "connection type $t" }), $(if ($s.Active) { 'active' } else { 'not active' })) }
  if (Get-Process explorer -ErrorAction SilentlyContinue) { Info 'The desktop (Explorer) runs.' } else { Info 'The desktop (Explorer) does not run.' }
}

Test '30' 'SSH Service Test' 'The OpenSSH server of Windows' {
  $s = Get-Service sshd -ErrorAction SilentlyContinue
  if (-not $s) { Info 'The OpenSSH server is not installed. This is the Windows default. Install it only if you need remote access.' }
  elseif ($s.Status -eq 'Running') { Ok "The OpenSSH server (sshd) runs, start type $($s.StartType)."
    # What "ssh localhost" would meet first: a server sends its greeting line before any login
    $sp = (Get-CimInstance Win32_Service -Filter "Name='sshd'").ProcessId
    $ls = @(Get-NetTCPConnection -State Listen -OwningProcess $sp -ErrorAction SilentlyContinue)
    if (-not $ls.Count) { Warn 'sshd runs and listens on no TCP port.'; return }
    foreach ($port in @($ls | ForEach-Object LocalPort | Sort-Object -Unique)) {
      $v6 = -not @($ls | Where-Object { $_.LocalPort -eq $port -and $_.LocalAddress -notmatch ':' }).Count
      $c = New-Object Net.Sockets.TcpClient($(if ($v6) { 'InterNetworkV6' } else { 'InterNetwork' })); $hello = $null
      try { if ($c.ConnectAsync($(if ($v6) { '::1' } else { '127.0.0.1' }), $port).Wait(3000)) { $st = $c.GetStream(); $st.ReadTimeout = 3000
          $b = New-Object byte[] 256; $n = $st.Read($b, 0, 256); $hello = ([Text.Encoding]::ASCII.GetString($b, 0, $n) -split "`r?`n")[0] } }
      catch { } finally { $c.Close() }
      if ($hello -match '^SSH-') { Ok "Port $port answers on this board with the greeting $hello." }
      else { Warn "sshd listens on port $port, and the port sends no SSH greeting." } } }
  else { Info "The OpenSSH server is installed and does not run, start type $($s.StartType)." }
}

Test '31' 'File and Directory Integrity Test' 'The event logs and the health of the Windows system files' {
  $logs = Join-Path $env:SystemRoot 'System32\winevt\Logs'
  if (Test-Path $logs) { Ok "$(Private-Path $logs) exists." } else { Fail "$logs does not exist." }
  if (-not (Is-Admin)) { Warn 'Not run as administrator, so the health of the system files cannot be read.'; return }
  # DISM's CheckHealth only reads whether Windows has marked its component store as damaged; it repairs nothing
  try { $h = Repair-WindowsImage -Online -CheckHealth -ErrorAction Stop
        switch ("$($h.ImageHealthState)") { 'Healthy' { Ok 'Windows reports its system files as healthy.' }
          'Repairable' { Warn 'Windows reports damaged system files that it can repair.'; Hint 'DISM /Online /Cleanup-Image /RestoreHealth repairs them. Win Board Test only reads.' }
          default { Fail "Windows reports its system files as $($h.ImageHealthState)." } } }
  catch { Info "The health of the system files could not be read: $($_.Exception.Message)" }
}

Test '32' 'OSTree Deployment Test' 'A staged change of Windows that waits for a restart' {
  # Windows' counterpart of a staged OSTree deployment: Component Based Servicing marks a change that needs a restart
  if (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending') { Warn 'A staged change of Windows waits for a restart (Component Based Servicing).'; Hint 'Restart the board.' }
  else { Ok 'No staged change of Windows waits for a restart.' }
}

Test '33' 'Update and Patch Test' 'Check for available updates (read-only, nothing is installed)' {
  if (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') { Warn 'Windows has installed updates that wait for a restart.'; Hint 'Restart the board.' }
  $h = @(Get-HotFix -ErrorAction SilentlyContinue | Where-Object InstalledOn | Sort-Object InstalledOn -Descending)
  if ($h.Count) { Info "Newest installed update: $($h[0].HotFixID), $($h[0].InstalledOn.ToString('yyyy-MM-dd'))" }
  # Asks Windows Update, which asks Microsoft's servers: it takes about half a minute
  try { $r = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().Search("IsInstalled=0 and IsHidden=0")
        if ($r.Updates.Count) { Info "$($r.Updates.Count) update(s) available. Install them in Settings, Windows Update:"; foreach ($u in $r.Updates) { Info $u.Title } }
        else { Ok 'System is up to date.' } }
  catch { Info "The update check did not finish, so it is not known whether an update is available: $($_.Exception.Message)" }
}

# The folder for a test's own files: beside the report
function Out-Dir { if ($script:LogFile) { Split-Path $script:LogFile } else { $env:TEMP } }
# The driver's DPM ceiling in MHz, from the "cap ... max ..." of its dpm line
function Dpm-Max { $g = Read-Governor; if ($g -and [int]$g.max_mhz) { [int]$g.max_mhz } }

Test '41' 'Combined CPU + GPU Stress and Telemetry Test' 'Loads CPU and GPU while it samples clocks, temperatures, power and fans' {
  if ($Stress -le 0) { Info (Howto 'Skipped. Run again with -Stress (or -Stress <seconds>) to load the board and sample clocks, temperatures, power and fans while it is under load.' 'Skipped. Start test 41 (Stability and thermals category) to load the board and sample clocks, temperatures, power and fans while it is under load.'); return }
  if (-not (Read-Governor)) { Warn 'The board''s GPU driver did not answer, so the board cannot be sampled under load.'; return }
  Info "Loading CPU and GPU for $Stress s while sampling telemetry every $Interval s"
  Note 'This is a deliberate attempt to reproduce an under-load lockup.'
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'; $csv = Join-Path (Out-Dir) "bc250-stress-$stamp.csv"; $glog = Join-Path (Out-Dir) "bc250-gpuload-$stamp.log"
  $m0 = Read-Monitor; $vtot = [int]$m0.Vram.local_limit_mb
  $sh = Read-Sizes; $stot = $(if ($sh) { [int]($sh.Shared / 1MB) } else { 0 })
  $n = [Environment]::ProcessorCount; $gw = 'none'; $p = $null; $again = $null; $wd = $null; $rows = @(); $abort = ''; $start = Get-Date
  $empty = Join-Path $env:TEMP "bc250-empty-$PID.txt"; Set-Content $empty '' -Encoding ascii
  # A GPU tool, as on Bazzite: the compute tools first, because they keep the GPU busy back to back
  function Start-Gpu { param([string]$Exe, [string[]]$A, [string]$Dir = $env:TEMP)
    $sp = @{ FilePath = $Exe; WorkingDirectory = $Dir; RedirectStandardOutput = $glog; RedirectStandardError = "$glog.err"; RedirectStandardInput = $empty; NoNewWindow = $true; PassThru = $true }
    if ($A) { $sp.ArgumentList = $A }; Start-Process @sp }
  try {
    [Bc250TestFw]::Awake($true); Info 'The display stays on and the system awake for the run.'
    [Bc250Load]::Start($n); Info "CPU load: the engine's own loop across $n threads at the lowest thread priority, so the GPU load is not starved."
    if ($t = Find-Tool memtest_vulkan) { $gw = 'memtest_vulkan'
      # Limited to 3/4 of the VRAM and at most half of the RAM available now. Arguments: device (0 picks), most bytes
      $avail = [int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024); $mib = [int]($vtot * 3 / 4); if ($mib -le 0 -or $mib -gt $avail / 2) { $mib = [int]($avail / 2) }
      Info "memtest_vulkan limited to $mib MiB (RAM available: $avail MiB)."
      $wd = Join-Path $env:TEMP "bc250-memtest-$stamp"; New-Item -ItemType Directory $wd -Force | Out-Null
      $p = Start-Gpu $t @('0', "$([int64]$mib * 1MB)") $wd }
    elseif ($t = Find-Tool vkpeak) { $gw = 'vkpeak'; $again = $t; $p = Start-Gpu $t @('0') }
    elseif ($t = Find-Tool vkcube) { $gw = 'vkcube (light load)'; $p = Start-Gpu $t @() }
    else { Warn 'No GPU load tool found, so only the CPU will be stressed.'; Hint "Put memtest_vulkan.exe or vkpeak.exe on PATH or under $(Private-Path $Tools)." }
    if ($p) { Start-Sleep -Seconds 5
      if (-not $p.HasExited) { Info "GPU load: $gw running." }
      else { Fail "The GPU load tool ($gw) exited immediately, so this run is CPU-only."
        $l = @(Get-Content $glog, "$glog.err" -ErrorAction SilentlyContinue); if ($l.Count) { Info 'Its output was:'; $l | Select-Object -First 20 | ForEach-Object { Write-Line $_ } }
        $p = $null; $again = $null; $gw = 'none (failed to start)' } }
    Info "Memory budget: $vtot MiB VRAM + $stot MiB shared"
    Info 'GPU busy is read from the driver''s telemetry (busy_pct).'
    $guard = [Math]::Max(512, [int]((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1MB / 20))
    'elapsed_s,gfx_mhz,gpu_busy_pct,vram_used_mib,shared_used_mib,gpu_temp_c,gpu_power_w,gfx_mv,tsi_c,board_c,fan_rpm,cpu_load_pct,cpu_mhz_avg,cpu_temp_c,cpu_queue' | Set-Content $csv -Encoding ascii
    # The CPU temperature comes from the driver's cpu readback, which needs an administrator
    $adm = Is-Admin; if (-not $adm) { Info 'Not run as administrator, so the CPU temperature is not recorded.' }
    $start = Get-Date
    while (((Get-Date) - $start).TotalSeconds -lt $Stress) {
      if ($StopFile -and (Test-Path $StopFile)) { $abort = 'stop request'; break }
      $e = [int]((Get-Date) - $start).TotalSeconds; $m = Read-Monitor 1 100; $d = $(if ($m.Dpm.Count) { $m.Dpm[-1] } else { @{} })
      $os = Get-CimInstance Win32_OperatingSystem; $cpu = (Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime
      # The CPU's effective clock: its base clock times the performance the Processor Information counters report
      $pi = Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -Filter "Name='_Total'"; $q = (Get-CimInstance Win32_PerfFormattedData_PerfOS_System).ProcessorQueueLength; $dp = Read-Dpm
      $cc = $null; if ($adm) { $cc = Read-CpuTemp }
      $r = [pscustomobject]@{ T = $e; Mhz = [int]$d.gfx_mhz; Busy = [int][double]$d.busy_pct; Vram = [int]$m.Vram.local_resident_mb; Shared = [int]$m.Vram.aperture_resident_mb
                              GpuC = [double]$d.temperature_c; W = [double]$d.power_w; Tsi = [double]$m.Fan.tsi_c; Board = [double]$m.Fan.board_c; Fan = [int]$m.Fan.rpm; Cpu = [int]$cpu
                              Mv = [int]$dp.GfxMv; CpuMhz = [int]($pi.ProcessorFrequency * $pi.PercentProcessorPerformance / 100); Queue = [int]$q; CpuC = $cc; Read = [bool]$m.Dpm.Count }
      $rows += $r; Add-Synced $csv (($r.T, $r.Mhz, $r.Busy, $r.Vram, $r.Shared, $r.GpuC, $r.W, $r.Mv, $r.Tsi, $r.Board, $r.Fan, $r.Cpu, $r.CpuMhz, $r.CpuC, $r.Queue) -join ',')
      if ($e % 10 -lt $Interval) { Info ("t={0}s gfx={1}MHz {2}mV busy={3}% vram={4}M shared={5}M gpu={6}C {7}W tsi={8}C fan={9}rpm cpu={10}% {11}MHz queue={12}" -f $r.T, $r.Mhz, $r.Mv, $r.Busy, $r.Vram, $r.Shared, $r.GpuC, $r.W, $r.Tsi, $r.Fan, $r.Cpu, $r.CpuMhz, $r.Queue) }
      if ($r.GpuC -ge 95 -or $r.Tsi -ge 95 -or $r.CpuC -ge 95) { Fail "Thermal abort at $e s, with the GPU at $($r.GpuC) C, TSI at $($r.Tsi) C$(if ($null -ne $r.CpuC) { " and the CPU at $($r.CpuC) C" }). Stopping the load."; $abort = 'thermal guard'; break }
      $free = [int]($os.FreePhysicalMemory / 1024)
      if ($free -lt $guard) { Warn "Memory guard at $e s. Only $free MiB RAM left (shared=$($r.Shared)M). Stopping the load before Windows runs out of memory."; $abort = 'memory guard'; break }
      if ($again -and $p.HasExited) { $p = Start-Gpu $again @('0') }
      # The next sample on the next tick of the interval: reading one takes time too. A slow read is followed at once
      $wait = ([Math]::Floor($e / $Interval) + 1) * $Interval - ((Get-Date) - $start).TotalSeconds
      if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) } }
  } finally {
    [Bc250Load]::Stop(); if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; $p.WaitForExit(10000) | Out-Null }
    [Bc250TestFw]::Awake($false); Remove-Item $empty -ErrorAction SilentlyContinue }
  Start-Sleep -Seconds 3
  Info "Stress run finished, $($rows.Count) samples written to $(Private-Path $csv)"
  if (-not $rows.Count) { Fail 'No telemetry samples were collected.' }
  else {
    $mz = @($rows | Where-Object { $_.Mhz -gt 0 }); $min = $(if ($mz.Count) { ($mz | Measure-Object Mhz -Minimum).Minimum } else { 0 })
    $max = ($rows | Measure-Object Mhz -Maximum).Maximum; $avg = [int](($rows | Measure-Object Mhz -Average).Average)
    $bavg = [int](($rows | Measure-Object Busy -Average).Average); $bmax = ($rows | Measure-Object Busy -Maximum).Maximum
    $gmax = ($rows | Measure-Object GpuC -Maximum).Maximum; $tmax = ($rows | Measure-Object Tsi -Maximum).Maximum; $fmax = ($rows | Measure-Object Fan -Maximum).Maximum
    $wavg = [int](($rows | Measure-Object W -Average).Average); $wmax = ($rows | Measure-Object W -Maximum).Maximum
    $vmax = ($rows | Measure-Object Vram -Maximum).Maximum; $smax = ($rows | Measure-Object Shared -Maximum).Maximum
    Info "gfx clock min $min / avg $avg / max $max MHz"; Info "GPU busy  avg $bavg / max $bmax %"; Info "GPU temp  max $gmax C"
    Info "GPU power avg $wavg / max $wmax W"; Info "TSI temp  max $tmax C"; Info "Fan       max $fmax RPM"
    $mv = @($rows | Where-Object { $_.Mv -gt 0 }); if ($mv.Count) { Info "GPU voltage max $(($mv | Measure-Object Mv -Maximum).Maximum) mV" }
    $ct = @($rows | Where-Object { $null -ne $_.CpuC }); if ($ct.Count) { $cmax = ($ct | Measure-Object CpuC -Maximum).Maximum; Info "CPU temp  max $cmax C, read in $($ct.Count) of $($rows.Count) samples"; if ($cmax -ge 85) { Warn "The CPU reached $cmax C under load. Check airflow and the heatsink mount." } }
    elseif ($adm) { Info 'The driver was busy and read no CPU temperature during the run. The TSI temperature above is the hardware monitor''s.' }
    $cm = @($rows | Where-Object { $_.CpuMhz -gt 0 }); if ($cm.Count) { Info "CPU clock min $(($cm | Measure-Object CpuMhz -Minimum).Minimum) / avg $([int](($cm | Measure-Object CpuMhz -Average).Average)) MHz" }
    if ($vtot -gt 0) { $vp = [int]($vmax * 100 / $vtot); Info "VRAM peak $vmax MiB of $vtot MiB ($vp%)"
      if ($vp -ge 90) { Warn 'The VRAM carveout was saturated, so allocations are spilling into shared memory.'; Hint 'Test 37 shows the memory split.' } }
    if ($stot -gt 0) { $sp = [int]($smax * 100 / $stot); Info "Shared peak $smax MiB of $stot MiB ($sp%)"
      if ($sp -ge 85) { Warn "Shared memory peaked at $sp% of its limit. The GPU is close to running out of memory."; Hint 'Lower texture or resolution settings, or close other programs.' } }
    if ($gmax -ge 85) { Warn "The GPU reached $gmax C under load. Check airflow and the heatsink mount." }
    if ($fmax -eq 0) { Fail 'No fan reported any RPM during the whole run.' }
    $top = Dpm-Max
    if (-not @($rows | Where-Object { $_.Read }).Count) { Warn 'The GPU driver gave no GPU readings during the run, so the GPU''s load could not be measured.'; Hint 'Run test 22 to see what the driver reports.' }
    elseif ($bavg -lt 50) { Warn "The GPU averaged only $bavg% busy, so it was never meaningfully loaded."
      if ($gw -notlike 'none*') { Hint "Check that $gw was working (output in $(Private-Path $glog))." }
      if ($gw -notin 'memtest_vulkan', 'vkpeak') { Hint "Put memtest_vulkan.exe (github.com/GpuZelenograd/memtest_vulkan) on PATH or under $(Private-Path $Tools), and the test prefers it automatically. It also checks the VRAM for errors." }
      Hint 'The CPU results above are still valid. The GPU verdict is not.' }
    elseif ($max -le $min + 100 -and $top -and $max -ge $top - 100) { Ok "The GPU was $bavg% busy and held the DPM maximum (~$max of $top MHz) throughout." }
    elseif ($max -le $min + 100) { Warn "The GPU was $bavg% busy, but the clock stayed at ~$max MHz."; Hint 'The driver''s clock control is not reacting to load. Test 18 shows its state.' }
    else { Ok "The GPU was loaded to $bmax% and the clock responded ($min -> $max MHz)." }
    # Sustained performance: the average clock over the first loaded minute against the last 50 s
    $last = $rows[-1].T
    if ($last -ge 120 -and $bavg -ge 50) {
      $early = @($rows | Where-Object { $_.Mhz -gt 0 -and $_.T -ge 10 -and $_.T -lt 60 }); $late = @($rows | Where-Object { $_.Mhz -gt 0 -and $_.T -ge $last - 50 })
      if ($early.Count -and $late.Count) { $se = [int](($early | Measure-Object Mhz -Average).Average); $sl = [int](($late | Measure-Object Mhz -Average).Average); $pc = [int]($sl * 100 / $se)
        if ($pc -ge 97) { Ok "Sustained performance: the clock held $pc% of its first-minute average ($se -> $sl MHz), with no thermal sag." }
        elseif ($pc -ge 90) { Note "Sustained performance: the clock sagged to $pc% of its first-minute average ($se -> $sl MHz) as heat built up." }
        else { Warn "Sustained performance: the clock dropped to $pc% of its first-minute average ($se -> $sl MHz)."
          Hint 'That is thermal or power throttling under sustained load, so long game sessions will run slower than benchmarks suggest. Check airflow, the heatsink mount and the fan curve (tests 22, 40).' } } }
    # Stalls: the GPU under 10% busy for 3 or more samples in a row, after the first 10 s
    if ($bavg -ge 50) { $st = @(); $s0 = $null; $cnt = 0; $e0 = 0
      foreach ($r in @($rows | Where-Object { $_.T -ge 10 })) { if ($r.Busy -lt 10) { if (-not $cnt) { $s0 = $r.T }; $cnt++; $e0 = $r.T } else { if ($cnt -ge 3) { $st += , @($s0, $e0) }; $cnt = 0 } }
      if ($cnt -ge 3) { $st += , @($s0, $e0) }; $real = $false
      foreach ($s in $st) {
        # memtest_vulkan pauses when its standard 5-minute test passes and it re-allocates for the endless test
        if ($gw -eq 'memtest_vulkan' -and $s[0] -ge 250 -and $s[0] -le 320 -and $s[1] - $s[0] -le 30) { Info "The GPU load paused from t=$($s[0])s to t=$($s[1])s. memtest_vulkan was switching from its standard 5-minute test to its extended test. This is expected, not a fault."; continue }
        $real = $true; Warn ("The GPU load stopped from t={0}s to t={1}s ({2:HH:mm:ss}-{3:HH:mm:ss}). The GPU went idle and the clock dropped, but nothing hung." -f $s[0], $s[1], $start.AddSeconds($s[0]), $start.AddSeconds($s[1]))
        $ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; StartTime = $start.AddSeconds($s[0] - 10); EndTime = $start.AddSeconds($s[1] + 5) } -ErrorAction SilentlyContinue | Select-Object -First 15)
        if ($ev.Count) { Info 'System log around the stall:'; $ev | ForEach-Object { Info ("{0:HH:mm:ss} {1} {2}: {3}" -f $_.TimeCreated, $_.ProviderName, $_.Id, (Event-Text $_)) } } }
      if ($real) { Hint "Common causes are the screen locking or blanking, the GPU load tool pausing, or a GPU stall that recovered. Check $(Private-Path $glog) and the log lines above." } }
    if ($top -and $max -gt $top) { Warn "The GPU hit $max MHz, above the driver's maximum of $top MHz."; Hint 'Check what set the clock, and retest.' }
  }
  if ($gw -eq 'memtest_vulkan') {
    $err = @(Select-String -Path $glog -Pattern 'Error found' -Context 0, 1 -ErrorAction SilentlyContinue)
    if ($err.Count) { Fail 'memtest_vulkan found VRAM errors under load:'; $err | Select-Object -First 5 | ForEach-Object { Write-Line $_.Line; $_.Context.PostContext | ForEach-Object { Write-Line $_ } }
      Hint "Lower the GPU maximum clock and any CU unlock, then test again. See $(Private-Path $glog)." }
    else { Ok 'memtest_vulkan found no VRAM errors during the run.' }
    $ml = Join-Path $wd 'memtest_vulkan.log'
    if ($wd -and (Test-Path $ml)) { $keep = Join-Path (Out-Dir) "bc250-memtest-$stamp.log"; Copy-Item $ml $keep; Info "memtest_vulkan's own log saved to $(Private-Path $keep)" }
    if ($wd) { Remove-Item $wd -Recurse -Force -ErrorAction SilentlyContinue } }
  Info 'Check for faults logged during the stress run'
  # Errors, display driver resets (Display 4101) and low memory (Resource-Exhaustion-Detector 2004) since the start
  $ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; StartTime = $start } -ErrorAction SilentlyContinue | Where-Object {
      ($_.Level -in 1, 2 -or "$($_.ProviderName)/$($_.Id)" -in 'Display/4101', 'Microsoft-Windows-Resource-Exhaustion-Detector/2004') -and $Noise -notcontains "$($_.ProviderName)/$($_.Id)" })
  # Recovered GPU hangs: Windows Error Reporting files them as LiveKernelEvent
  $lk = @(Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'Windows Error Reporting'; Id = 1001; StartTime = $start } -ErrorAction SilentlyContinue | Where-Object { "$($_.Properties[2].Value)" -eq 'LiveKernelEvent' })
  if ($ev.Count -or $lk.Count) { Fail 'Faults were logged while the board was under load:'; @($ev + $lk) | Sort-Object TimeCreated | Select-Object -First 40 | ForEach-Object { Info ("{0:HH:mm:ss} {1} {2}: {3}" -f $_.TimeCreated, $_.ProviderName, $_.Id, (Event-Text $_)) } }
  else { Ok 'No display driver resets, recovered GPU hangs, errors or low-memory events during the stress run.' }
  # The firmware limiting the CPU's speed (Kernel-Processor-Power 37)
  $th = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-Kernel-Processor-Power'; Id = 37; StartTime = $start } -ErrorAction SilentlyContinue)
  if ($th.Count) { Warn "The firmware limited the CPU's speed $($th.Count) time(s) during the run (Kernel-Processor-Power 37)."; Hint 'That is thermal or power throttling. Check airflow and the heatsink mount.' }
  else { Ok 'The firmware did not limit the CPU''s speed during the run.' }
  if ($abort) { Warn "The run was cut short by the $abort." }
}

Test '42' 'Performance Benchmark (CPU and GPU score)' 'Fixed CPU and GPU workloads, scored against a stock BC-250' {
  if ($Bench -le 0) { Info (Howto 'Skipped. Run again with -Bench to measure CPU and GPU performance and score it against a stock BC-250 (6C/12T, 24 CUs).' 'Skipped. Start test 42 (Performance category) to measure CPU and GPU performance and score it against a stock BC-250 (6C/12T, 24 CUs).'); return }
  Info 'Measuring fixed CPU and GPU workloads. Compare runs before and after a CU or core unlock.'
  Note 'Close games and other heavy apps first. Background load lowers the scores.'
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'; $dir = Out-Dir
  $json = Join-Path $dir "bc250-bench-$stamp.json"; $hist = Join-Path $dir 'bc250-bench-history.csv'; $vlog = Join-Path $dir "bc250-bench-vkpeak-$stamp.log"
  # The baseline has one fixed place, whatever folder the report goes to, as on Bazzite
  $bdir = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\win-check\reports'; New-Item -ItemType Directory -Force $bdir | Out-Null; $base = Join-Path $bdir 'bench-baseline.json'
  $cp = @(Get-CimInstance Win32_Processor); $cores = ($cp | Measure-Object NumberOfCores -Sum).Sum; $threads = ($cp | Measure-Object NumberOfLogicalProcessors -Sum).Sum; $model = $cp[0].Name.Trim()
  $cus = Read-State 'CuModeLastApplied'; if (-not $cus) { $cus = $null }; $top = Dpm-Max
  $mm = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management' -ErrorAction SilentlyContinue
  $mit = $(if ($null -ne $mm.FeatureSettingsOverride -and ($mm.FeatureSettingsOverride -band 3) -eq 3 -and ($mm.FeatureSettingsOverrideMask -band 3) -eq 3) { 'off' } else { 'on' })
  $build = [Environment]::OSVersion.Version.Build
  Info ("Configuration: {0}, {1}C/{2}T, {3} CUs, DPM max {4} MHz, mitigations {5}, Windows build {6}" -f $model, $cores, $threads, $(if ($cus) { $cus } else { 'unknown' }), $(if ($top) { $top } else { 'unknown' }), $mit, $build)
  $busy = ((1..3 | ForEach-Object { (Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime; Start-Sleep -Milliseconds 500 }) | Measure-Object -Average).Average
  if ($busy -gt 150 / $threads) { Warn ("The system is not idle ({0:N0}% CPU), so scores will be lower than they should be." -f $busy) }
  # CPU: the engine's own 64x64 matrix product in place of stress-ng's matrixprod (owner, 09-12-2026)
  Write-Line "CPU: matrix product on 1 thread for ${Bench}s"; $c1 = [Math]::Round([Bc250Load]::Matrix(1, $Bench), 1)
  Write-Line "CPU: matrix product on $threads threads for ${Bench}s"; $cn = [Math]::Round([Bc250Load]::Matrix($threads, $Bench), 1)
  if ($c1 -gt 0 -and $cn -gt 0) { Info ("CPU single-thread: {0} ops/s | multi-thread: {1} ops/s ({2:N1}x)" -f $c1, $cn, ($cn / $c1)) } else { Warn 'The matrix product reported no result, so there is no CPU score.'; $c1 = $null; $cn = $null }
  # GPU: vkpeak FP32 compute and device-to-device copy, with the clock sampled while it runs
  $fp = $null; $bw = $null; $gm = $null; $vk = Find-Tool vkpeak
  if ($vk) { Info 'GPU: vkpeak fp32-scalar, fp32-vec4 and copy-d2d'
    $runVk = { param([string[]]$A, [int]$Limit) $mhz = @(); $q = Start-Process $vk -ArgumentList $A -RedirectStandardOutput $vlog -RedirectStandardError "$vlog.err" -NoNewWindow -PassThru; $w = Get-Date
      while (-not $q.HasExited -and ((Get-Date) - $w).TotalSeconds -lt $Limit) { $d = (Read-Monitor 1 100).Dpm; if ($d.Count) { $mhz += [int]$d[-1].gfx_mhz }; Start-Sleep -Seconds 1 }
      if (-not $q.HasExited) { Stop-Process -Id $q.Id -Force -ErrorAction SilentlyContinue }; $mhz }
    $mhz = & $runVk @('0', 'fp32-scalar,fp32-vec4,copy-d2d') 300
    # Older vkpeak builds take no scenario list: then all of them
    if (-not (Select-String -Path $vlog -Pattern '^fp32-(scalar|vec4) *= *[0-9.]+' -Quiet)) { $mhz = & $runVk @('0') 600 }
    $o = @(Get-Content $vlog -ErrorAction SilentlyContinue)
    $f = @($o | Where-Object { $_ -match '^fp32-(scalar|vec4)\s*=\s*([0-9.]+)' } | ForEach-Object { [double]([regex]::Match($_, '=\s*([0-9.]+)').Groups[1].Value) })
    if ($f.Count) { $fp = [Math]::Round(($f | Measure-Object -Maximum).Maximum, 1) }
    $c = @($o | Where-Object { $_ -match '^copy-d2d\s*=\s*([0-9.]+)' })[0]; if ($c) { $bw = [Math]::Round([double]([regex]::Match($c, '=\s*([0-9.]+)').Groups[1].Value), 1) }
    # The average of the samples while vkpeak worked: those at 80% of the highest or more
    if ($mhz.Count) { $hi = ($mhz | Measure-Object -Maximum).Maximum; $gm = [int](($mhz | Where-Object { $_ -ge $hi * 0.8 } | Measure-Object -Average).Average) }
    if ($fp) { Info ("GPU FP32: $fp GFLOPS" + $(if ($bw) { " | VRAM copy: $bw GB/s" } else { '' }) + $(if ($gm) { " | clock under load: ~$gm MHz" } else { '' }))
      if ($cus -and $gm) { # RDNA: 64 lanes x 2 FLOP (FMA) per CU per clock
        $peak = [int]($cus * 128 * $gm / 1000); $eff = [int](100 * $fp / $peak)
        Info "Theoretical FP32 for $cus CUs at $gm MHz is $peak GFLOPS. The board measured $eff% of it."
        if ($eff -lt 75) { Note 'This is well below the theoretical peak. Unlocked CUs that are not routed do no work, and a clock that drops during the run lowers the result too.' } }
      # Where this board sits next to known gaming systems: published THEORETICAL FP32 peaks, as on Bazzite. vkpeak
      # measures achievable FP32, so the percentages are approximate positioning, not FPS predictions. The stock rung
      # is 24 CUs at the driver's own maximum clock.
      Info ("GPU compute ladder. This board measured {0} GFLOPS ({1:N2} TFLOPS) FP32." -f $fp, ($fp / 1000))
      $rungs = @(@('Steam Deck (RDNA2, 8 CU)', 1600), @('XBOX Series S (RDNA2, 20 CU)', 4000))
      if ($top) { $rungs += , @("stock BC-250 ceiling (24 CU at $top MHz)", [int](24 * 128 * $top / 1000)) }
      $rungs += @(@('Steam Machine (announced, RDNA3 semi-custom, 28 CU)', 8600), @('PS5 (RDNA2, 36 CU)', 10300), @('GeForce RTX 4060 (desktop)', 15100), @('GeForce RTX 4090 (desktop)', 82600))
      foreach ($r in $rungs) { Info ("  ~{0:N0}% of a {1} ({2:N1} TFLOPS theoretical)" -f (100 * $fp / $r[1]), $r[0], ($r[1] / 1000)) }
      Note 'FP32 ranks raw shader compute only. The BC-250 is a cut-down PS5 SoC with console-class GDDR6 bandwidth. The Vulkan feature matrix (test 47) and the memory split set the real game limit. RDNA3 dual-issue peaks overstate per-CU game performance. That holds for the Steam Machine and RTX-class marketing numbers, so treat those rungs as optimistic for the reference system.' }
    else { Warn "vkpeak ran but reported no FP32 result, so there is no GPU score. See $(Private-Path $vlog)."; $o | Select-Object -First 10 | ForEach-Object { Write-Line $_ } } }
  else { Warn 'vkpeak is not installed, so there is no GPU score.'; Hint "Download the Windows build from https://github.com/nihui/vkpeak/releases, unzip it and put vkpeak.exe on PATH or under $(Private-Path $Tools)." }
  # Scores against the baseline: 100 x result / baseline
  $ratio = { param($a, $b) if ($a -and $b -and [double]$b -gt 0) { [int](100 * [double]$a / [double]$b) } }
  $s1 = $null; $sn = $null; $sg = $null
  if (-not $SaveBaseline -and (Test-Path $base)) { try { $b = Get-Content $base -Raw | ConvertFrom-Json } catch { $b = $null }
    if ($b) { $s1 = & $ratio $c1 $b.cpu_single; $sn = & $ratio $cn $b.cpu_multi; $sg = & $ratio $fp $b.gpu_fp32
      Info "Baseline: $($b.cores)C/$($b.threads)T, $($b.cus) CUs, $($b.gpu_mhz) MHz ($(Private-Path $base) = 100)"
      if ($sn) { Ok ("CPU score: $sn for multi-thread, {0} for single-thread." -f $(if ($s1) { $s1 } else { 'n/a' })) }
      if ($sg) { Ok "GPU score: $sg (FP32 compute)" } }
    else { Warn "$(Private-Path $base) is not a valid benchmark baseline, so it is ignored." } }
  elseif (-not $SaveBaseline) { Info "No baseline yet ($(Private-Path $base)), so there are no scores. The raw results are saved."
    Note (Howto 'Run the benchmark once with -SaveBaseline on a stock board (24 CUs, 6C/12T). Every later run is then scored against it (stock = 100).' 'Check ''Save as baseline (stock board only)'' and run the benchmark once on a stock board (24 CUs, 6C/12T). Every later run is then scored against it (stock = 100).') }
  $date = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
  $r = [ordered]@{ date = $date; cpu_model = $model; cores = $cores; threads = $threads; cus = $(if ($cus) { $cus } else { 0 }); gpu_max_mhz = $(if ($top) { $top } else { 0 })
                   gpu_mhz = $(if ($gm) { $gm } else { 0 }); mitigations = $mit; windows_build = $build; bench_seconds = $Bench
                   cpu_single = $(if ($c1) { $c1 } else { 0 }); cpu_multi = $(if ($cn) { $cn } else { 0 }); gpu_fp32 = $(if ($fp) { $fp } else { 0 }); gpu_copy_gbps = $(if ($bw) { $bw } else { 0 }) }
  ([pscustomobject]$r | ConvertTo-Json) | Set-Content $json -Encoding ascii
  if (-not (Test-Path $hist)) { 'date,cores,threads,cus,gpu_max_mhz,gpu_mhz,mitigations,cpu_single,cpu_multi,gpu_fp32,gpu_copy_gbps,cpu_score,gpu_score,windows_build' | Set-Content $hist -Encoding ascii }
  Add-Content $hist (($date, $cores, $threads, $cus, $top, $gm, $mit, $c1, $cn, $fp, $bw, $sn, $sg, $build) -join ',') -Encoding ascii
  Info "Result saved to $(Private-Path $json). All runs are listed in $(Private-Path $hist)."
  # One machine-readable line for a window
  Write-Line "BENCH: cpu_single=$c1 cpu_multi=$cn gpu_fp32=$fp gpu_copy=$bw cpu_score=$sn cpu1_score=$s1 gpu_score=$sg cores=$cores threads=$threads cus=$cus gpu_mhz=$gm"
  if ($SaveBaseline) {
    if (-not $cn -or -not $fp) { Fail 'Baseline NOT saved. It needs both a CPU and a GPU result.' }
    else { if ($cus -ne 24 -or $threads -ne 12) { Warn "This board is not in the stock configuration ($(if ($cus) { $cus } else { '?' }) CUs, $threads threads). The baseline is saved anyway, but scores will be relative to this setup." }
      Copy-Item $json $base -Force; Ok "Saved as the baseline: $(Private-Path $base). Scores of later runs are relative to this, which counts as 100." } }
}

Test '43' 'Disk Speed Test (read, write, SLC cache)' 'Read speed of the drive that holds the temporary folder, and on request its write speed and SLC cache' {
  if (-not $DiskBench -and $DiskWrite -le 0) { Info (Howto 'Skipped. Run again with -DiskBench to measure read speed (nothing is written), or add -DiskWrite <GiB> to also write a temporary file and measure write speed and the SLC cache.' 'Skipped. Start test 43 (Storage and memory category) to measure read speed. Nothing is written. Check ''Also test writes'' to also write a temporary file and measure write speed and the SLC cache.'); return }
  $tmp = [IO.Path]::GetTempPath(); $part = Get-Partition -DriveLetter $tmp[0] -ErrorAction SilentlyContinue
  $disk = $(if ($part) { $part | Get-Disk -ErrorAction SilentlyContinue })
  if (-not $disk) { Fail "Could not find the disk that holds the temporary folder ($(Private-Path $tmp))."; return }
  $pd = @(Get-PhysicalDisk -ErrorAction SilentlyContinue | Where-Object { $_.DeviceId -eq "$($disk.Number)" })[0]
  $nvme = "$($disk.BusType)" -eq 'NVMe'
  $vol = "\\.\$($tmp[0]):"; $psize = [int64]$part.Size
  Info "Testing disk $($disk.Number) ($($disk.FriendlyName)), the disk that holds the temporary folder. Reading from its partition $($part.PartitionNumber) ($($tmp[0]):)."
  # The drive temperature from its NVMe health log, which needs no administrator, else Windows' reliability counter
  # (administrator). The warning and critical limits are the drive's own (Identify Controller, Kelvin at 266 and
  # 268), else Bazzite's defaults.
  $temp = { if ($nvme) { $h = [Bc250Nvme]::Query([int]$disk.Number, 2, 2, 512); if ($h -and $h.Length -ge 3) { return [int]([BitConverter]::ToUInt16($h, 1)) - 273 } }
    if ((Is-Admin) -and $pd) { $c = $pd | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue; if ($c -and $c.Temperature) { [int]$c.Temperature } } }
  $warnT = 70; $critT = 80
  if ($nvme) { $id = [Bc250Nvme]::Query([int]$disk.Number, 1, 1, 4096)
    if ($id -and $id.Length -ge 270) { $wk = [BitConverter]::ToUInt16($id, 266); $ck = [BitConverter]::ToUInt16($id, 268); if ($wk) { $warnT = $wk - 273 }; if ($ck) { $critT = $ck - 273 } } }
  # The PCIe link ceiling, as test 10 reads it
  $ceil = $null; $dd = Get-CimInstance Win32_DiskDrive -Filter "Index=$($disk.Number)" -ErrorAction SilentlyContinue
  $ctl = $(if ($dd) { (Get-PnpDeviceProperty -InstanceId $dd.PNPDeviceID -KeyName DEVPKEY_Device_Parent -ErrorAction SilentlyContinue).Data })
  if ($ctl) { $cs = (Get-PnpDeviceProperty -InstanceId $ctl -KeyName DEVPKEY_PciDevice_CurrentLinkSpeed -ErrorAction SilentlyContinue).Data; $cw = (Get-PnpDeviceProperty -InstanceId $ctl -KeyName DEVPKEY_PciDevice_CurrentLinkWidth -ErrorAction SilentlyContinue).Data
    $lane = @{ 1 = 250; 2 = 500; 3 = 985; 4 = 1969; 5 = 3938 }; if ($cs -and $cw -and $lane[[int]$cs]) { $ceil = $lane[[int]$cs] * [int]$cw } }
  $t0 = & $temp; if ($null -ne $t0) { Info "Drive temperature before the test: $t0 C (warning $warnT C)." }
  if (-not (Is-Admin)) { Info 'Not run as administrator, so the read tests are skipped. Reading the partition directly needs an administrator.' }
  else {
    # Sequential read: the first 4 GiB of the partition, unbuffered, nothing is written
    $mib = [int][Math]::Min(4096, [Math]::Floor(($psize / 1MB - 32) / 4) * 4)
    try { $rd = [int][Bc250Disk]::SeqRead($vol, $mib); Ok "Sequential read: $rd MB/s ($mib MiB, 4 MiB blocks, unbuffered)."
      if ($ceil) { Info "That is $([int]($rd * 100 / $ceil))% of the PCIe link ceiling (~$ceil MB/s)." }
      if ($nvme -and $rd -lt 300) { Warn 'Very slow for an NVMe drive. Check the PCIe link in test 10 and the drive temperature.' } }
    catch { Fail "Reading the partition failed: $($_.Exception.InnerException.Message)" }
    # Random 4K read across the whole partition: 1 reader, then 32 readers with one read each in flight, 10 s each
    $lat1 = $null
    foreach ($qd in 1, 32) { $x = [Bc250Disk]::RandRead($vol, $psize, $qd, 10)
      if ($x[0] -gt 0) { $io = [int]$x[0]; Ok ("Random 4K read, queue depth {0}: {1} IOPS ({2} MB/s, {3} us average latency)." -f $qd, $io, [int]($io * 4096 / 1e6), [int]$x[1]); if ($qd -eq 1) { $lat1 = [int]$x[1] } }
      else { Warn "Random read (queue depth $qd) failed." } }
    if ($lat1 -gt 150) { Note "Random reads across the whole partition average $lat1 us. DRAM-less drives without a host memory buffer are typically this slow. Drives with DRAM or HMB take about 50-100 us." } }
  if ($DiskWrite -le 0) { Info (Howto 'Write test not requested (-DiskWrite <GiB>), so nothing was written.' 'Write test not requested, because ''Also test writes'' is not checked. Nothing was written.'); return }
  $free = (Get-Volume -DriveLetter $tmp[0]).SizeRemaining
  if ($free -lt ($DiskWrite + 5) * 1GB) { Warn ("Write test skipped. It needs $DiskWrite GiB plus 5 GiB spare, and only {0} GiB is free." -f [int]($free / 1GB)); return }
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'; $file = Join-Path $tmp "bc250-disk-bench-$stamp.bin"; $csv = Join-Path (Out-Dir) "bc250-disk-$stamp.csv"
  Info "Writing $DiskWrite GiB to $(Private-Path $file) in 256 MiB chunks (unbuffered, written through). The telemetry goes to $(Private-Path $csv)"
  'elapsed_s,written_gib,write_mbps,drive_temp_c' | Set-Content $csv -Encoding ascii
  $chunks = $DiskWrite * 4; $step = $(if ($chunks -gt 64) { 16 } else { 4 }); $stop = ''; $rows = @(); $w0 = Get-Date
  try {
    for ($i = 0; $i -lt $chunks; $i++) {
      if ($StopFile -and (Test-Path $StopFile)) { $stop = 'a stop request'; break }
      try { $s = [Bc250Disk]::WriteChunk($file, $i) } catch { $stop = "the write failed ($($_.Exception.InnerException.Message))"; break }
      $t = & $temp; $mbps = [int](268435456 / $s / 1e6); $rows += [pscustomobject]@{ G = ($i + 1) / 4; M = $mbps; T = $t }
      Add-Content $csv ([string]::Format([Globalization.CultureInfo]::InvariantCulture, '{0:F1},{1:F2},{2},{3}', ((Get-Date) - $w0).TotalSeconds, (($i + 1) / 4), $mbps, $t)) -Encoding ascii
      if (($i + 1) % $step -eq 0) { Write-Line ("Written {0} GiB: {1} MB/s, drive {2} C" -f (($i + 1) / 4), $mbps, $(if ($null -ne $t) { $t } else { '?' })) }
      if ($null -ne $t -and $t -ge $critT) { $stop = "the drive reached $t C (critical $critT C)"; break } }
  } finally { Remove-Item $file -Force -ErrorAction SilentlyContinue }
  if ($stop) { Warn "Write test stopped early: $stop." }
  if (-not $rows.Count) { return }
  # Burst = chunks 2 to n/4 (the first includes the file's allocation); sustained = the last quarter. The cache ends at
  # the first pair of chunks averaging below 60% of the burst speed.
  $n = $rows.Count; $w = [Math]::Max(1, [int][Math]::Floor($n / 4)); $a = $(if ($n -gt 1) { 1 } else { 0 })
  $burst = [int](($rows[$a..([Math]::Min($n, $a + $w) - 1)] | Measure-Object M -Average).Average); $sus = [int](($rows[($n - $w)..($n - 1)] | Measure-Object M -Average).Average)
  $avg = [int](($rows | Measure-Object M -Average).Average); $tm = @($rows | Where-Object { $null -ne $_.T }); $maxT = $(if ($tm.Count) { ($tm | Measure-Object T -Maximum).Maximum } else { '?' })
  $slc = $null; $dropT = $null; for ($i = 1; $i -lt $n - 1; $i++) { if (($rows[$i].M + $rows[$i + 1].M) / 2 -lt 0.6 * $burst) { $slc = $rows[$i - 1].G; $dropT = $rows[$i].T; break } }
  Ok "Sequential write: $burst MB/s at the start, $sus MB/s at the end, $avg MB/s average (peak drive temperature $maxT C)."
  if ($null -ne $slc -and $sus * 10 -lt $burst * 6) {
    if ($null -ne $dropT -and $dropT -ge $warnT) { Warn "Write speed fell after ~$slc GiB while the drive was at $dropT C. That is thermal throttling, not the end of the SLC cache."; Hint 'Fit an M.2 heatsink or add airflow over the drive, then run the test again.' }
    else { Info "SLC cache: about $slc GiB. Writes run at ~$burst MB/s until it is full and at ~$sus MB/s after that."
      if ($sus -lt 500) { Note "$sus MB/s after the cache is typical of QLC or DRAM-less TLC drives. Game installs and updates larger than ~$slc GiB slow down to this speed." } } }
  else { Info "No slowdown within $DiskWrite GiB. The SLC cache is larger than that, or the drive writes at full speed without one. Use a larger $(Howto '-DiskWrite' 'write size') to find its end." }
  if ($burst -lt 200) { Warn 'Write speed is very low from the start. Check the PCIe link in test 10, the drive temperature and free space.' }
}

Test '44' 'Internet Speed Test (download, upload, latency under load)' 'Download and upload speed, and how much the latency rises while the line is busy' {
  if (-not $SpeedTest) { Info (Howto 'Skipped. Run again with -SpeedTest to measure download and upload speed and latency. It uses about 1 GB of data on a fast connection.' 'Skipped. Start test 44 (Network category) to measure download and upload speed and latency. It uses about 1 GB of data on a fast connection.'); return }
  $bin = Find-Tool speedtest; if (-not $bin) { $bin = Find-Tool speedtest-cli }
  if (-not $bin) { Warn 'No speed test tool found (Ookla speedtest or speedtest-cli).'; Hint "Get Ookla's CLI from https://www.speedtest.net/apps/cli (Windows) and put speedtest.exe on PATH or under $(Private-Path $Tools)."; return }
  # Which adapter carries the traffic: Wi-Fi and the port's link speed both cap the result
  $rt = @(Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | Sort-Object { $_.RouteMetric + $_.InterfaceMetric })[0]
  $ad = $(if ($rt) { Get-NetAdapter -InterfaceIndex $rt.InterfaceIndex -ErrorAction SilentlyContinue }); $link = $null; $kind = 'wired'
  if ($ad) { if ($ad.NdisPhysicalMedium -eq 9) { $kind = 'Wi-Fi' }; if ($ad.ReceiveLinkSpeed -gt 0) { $link = [int]($ad.ReceiveLinkSpeed / 1e6) }
    Info ("Traffic goes through {0} ({1}{2})." -f $ad.Name, $kind, $(if ($link) { ", link $link Mbit/s" } else { '' })) }
  if ((Run-Tool $bin @('--version')) -match '(?i)ookla') { $ookla = $true; Write-Line "Running Ookla speedtest, about 30 s. By running it you accept Ookla's license and GDPR terms."; $out = Run-Tool $bin @('--accept-license', '--accept-gdpr', '-f', 'json') }
  else { $ookla = $false; Write-Line 'Running speedtest-cli (about 30 s)'; $out = Run-Tool $bin @('--json', '--secure') }
  # Ookla may print progress lines before the JSON result: the last JSON object counts
  $js = @($out | Where-Object { $_ -match '^\{' })[-1]; $d = $null; try { $d = $js | ConvertFrom-Json } catch { }
  $s = @{}
  if ($d -and $ookla) { $s = @{ ping = $d.ping.latency; jitter = $d.ping.jitter; down = $d.download.bandwidth * 8 / 1e6; up = $d.upload.bandwidth * 8 / 1e6
      down_lat = $d.download.latency.iqm; up_lat = $d.upload.latency.iqm; down_mb = $d.download.bytes / 1e6; up_mb = $d.upload.bytes / 1e6; loss = $d.packetLoss; isp = $d.isp
      server = (@($d.server.name, $d.server.location) | Where-Object { $_ }) -join ' - '; url = $d.result.url; vpn = $d.interface.isVpn } }
  elseif ($d) { $s = @{ ping = $d.ping; down = $d.download / 1e6; up = $d.upload / 1e6; down_mb = $d.bytes_received / 1e6; up_mb = $d.bytes_sent / 1e6; isp = $d.client.isp
      server = (@($d.server.sponsor, $d.server.name) | Where-Object { $_ }) -join ' - '; url = $d.share } }
  if (-not $s.down -or -not $s.up) { Fail 'The speed test did not produce a result. There is no connection, or the servers are unreachable.'; return }
  $f = { param($v) if ($null -eq $v -or "$v" -eq '') { $null } else { [string]::Format([Globalization.CultureInfo]::InvariantCulture, '{0:F2}', [double]$v) } }
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'; $jf = Join-Path (Out-Dir) "bc250-speedtest-$stamp.json"; $hist = Join-Path (Out-Dir) 'bc250-speedtest-history.csv'
  Set-Content $jf $js -Encoding UTF8
  Info ("Server: {0}; ISP: {1}" -f $(if ($s.server) { $s.server } else { 'unknown' }), $(if ($s.isp) { $s.isp } else { 'unknown' }))
  Ok ("Download: {0} Mbps ({1} MB used){2}" -f (& $f $s.down), (& $f $s.down_mb), $(if ($s.down_lat) { ", latency while downloading $(& $f $s.down_lat) ms" } else { '' }))
  Ok ("Upload: {0} Mbps ({1} MB used){2}" -f (& $f $s.up), (& $f $s.up_mb), $(if ($s.up_lat) { ", latency while uploading $(& $f $s.up_lat) ms" } else { '' }))
  Info ("Idle latency: {0} ms{1}" -f $(if ($null -ne $s.ping) { & $f $s.ping } else { '?' }), $(if ($null -ne $s.jitter) { " (jitter $(& $f $s.jitter) ms)" } else { '' }))
  if ($s.vpn -eq $true) { Note 'The test ran through a VPN. The results reflect the VPN, not the line itself.' }
  # Latency under load against idle ("bufferbloat") is what makes online games lag while something downloads
  $ml = [Math]::Max([double]$s.down_lat, [double]$s.up_lat)
  if ([double]$s.ping -gt 0 -and $ml -gt 0) { $bl = [int]($ml - [double]$s.ping)
    if ($bl -gt 100) { Warn "Latency rises by $bl ms while the line is busy (bufferbloat). Online games lag whenever something else downloads or uploads."; Hint 'Turn on SQM / Smart Queue Management (fq_codel or CAKE) in your router, set to ~90% of these speeds.' }
    elseif ($bl -gt 30) { Info "Latency rises by $bl ms under load, which is mild bufferbloat. SQM in the router would reduce it." }
    else { Ok "Latency stays low under load (+$bl ms)." } }
  if ($null -ne $s.loss) { if ([double]$s.loss -gt 1) { Warn "Packet loss: $(& $f $s.loss)%. Expect rubber-banding in online games. Check the cable, Wi-Fi signal or router." } else { Ok "Packet loss: $(& $f $s.loss)%" } }
  if ($link -and [double]$s.down -gt 0.85 * $link) { Note "The download is close to the $link Mbit/s link speed of $($ad.Name). The port, not the internet connection, is the limit." }
  elseif ($link -eq 100 -or $link -eq 10) { Warn "$($ad.Name) is linked at only $link Mbit/s. A damaged cable or a 2-pair cable limits gigabit ports to 100 Mbit/s." }
  if ($kind -eq 'Wi-Fi') { Hint 'Wi-Fi adds latency and jitter. A cable gives more stable online gaming and faster Steam downloads.' }
  if ($s.url) { Info "Result URL: $($s.url)" }
  if (-not (Test-Path $hist)) { 'date,adapter,link_mbps,server,isp,ping_ms,jitter_ms,down_mbps,up_mbps,down_latency_ms,up_latency_ms,packet_loss_pct' | Set-Content $hist -Encoding UTF8 }
  Add-Content $hist ((@((Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $(if ($ad) { $ad.Name }), $link, $s.server, $s.isp, (& $f $s.ping), (& $f $s.jitter), (& $f $s.down), (& $f $s.up), (& $f $s.down_lat), (& $f $s.up_lat), (& $f $s.loss)) | ForEach-Object { "$_".Replace(',', ' ') }) -join ',') -Encoding UTF8
  Info "Result saved to $(Private-Path $jf). All runs are listed in $(Private-Path $hist)."
}

Test '45' 'Installed Packages Test' 'Count installed software per source. Only names and versions, nothing personal' {
  $keys = @(@('HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'Programs for every user'), @('HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall', 'Programs for every user, 32-bit'),
            @('HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'Programs for this user'))
  $total = 0; $src = 0
  foreach ($k in $keys) {
    $p = @(Get-ChildItem $k[0] -ErrorAction SilentlyContinue | Get-ItemProperty -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -and $_.SystemComponent -ne 1 } | Sort-Object DisplayName)
    if (-not $p.Count) { continue }
    Info "$($k[1]): $($p.Count)"; $total += $p.Count; $src++
    $p | ForEach-Object { Write-Line "    $($_.DisplayName) $($_.DisplayVersion)" }
  }
  $x = @(Get-AppxPackage -ErrorAction SilentlyContinue | Where-Object { -not $_.IsFramework -and $_.SignatureKind -eq 'Store' })
  if ($x.Count) { Info "Microsoft Store apps for this user: $($x.Count)"; $total += $x.Count; $src++ }
  Ok "$total programs and apps installed, from $src source(s)."
}

Test '34' 'Previous Boot Shutdown Integrity Test' 'Starts that followed a loss of power or a hang' {
  $k = Get-Events 'Microsoft-Windows-Kernel-Power' @(41) 30; $e = Get-Events 'EventLog' @(6008) 30
  if ($k) { Fail "$(@($k).Count) start(s) without a clean shutdown before them in the last 30 days (Kernel-Power 41), newest $($k[0].TimeCreated)." }
  if ($e) { Fail "$(@($e).Count) unexpected shutdown(s) recorded in the last 30 days (EventLog 6008), newest $($e[0].TimeCreated)." }
  if (-not $k -and -not $e) { Ok 'Every start of the last 30 days followed a clean shutdown.' }
  else { Hint 'A power cut, the power switch held down and a full power off for a test count here too.' }
  # Each of the last 10 starts (Kernel-General 12): unclean when Windows logged an unexpected shutdown during it
  # (Kernel-Power 41, EventLog 6008), clean after a shutdown record (Kernel-General 13), else nothing to judge, as in
  # the restarts of Windows' own setup
  $ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-Kernel-General'; Id = 12, 13; StartTime = (Get-Date).AddDays(-30) } -ErrorAction SilentlyContinue) + @($k) + @($e) | Where-Object { $_ } | Sort-Object TimeCreated
  $starts = @(); $prev = $null
  foreach ($x in $ev) {
    if ($x.ProviderName -eq 'Microsoft-Windows-Kernel-General' -and $x.Id -eq 12) { $starts += [pscustomobject]@{ T = $x.TimeCreated; Before = $prev; Unclean = $false }; $prev = $null }
    elseif ($x.ProviderName -eq 'Microsoft-Windows-Kernel-General') { $prev = 13 }
    elseif ($starts.Count) { $starts[-1].Unclean = $true } }
  $last = @($starts | Select-Object -Skip 1 | Select-Object -Last 10)
  if ($last.Count) { Info "The last $($last.Count) start(s), newest last:"
    foreach ($x in $last) {
      if ($x.Unclean) { Warn ("{0:yyyy-MM-dd HH:mm}: without a clean shutdown before it" -f $x.T) }
      elseif ($x.Before -eq 13) { Info ("{0:yyyy-MM-dd HH:mm}: after a clean shutdown" -f $x.T) }
      else { Info ("{0:yyyy-MM-dd HH:mm}: no shutdown recorded before it" -f $x.T) } } }
  $bad = @($last | Where-Object Unclean | Select-Object -Last 3)
  foreach ($x in $bad) { Report-Before $x.T }
  if ($bad.Count) { Hint 'When those events show nothing, the board stopped before Windows could write a line. With Logwatch Service on, Search in Logwatch Manager shows more.' }
}

Test '35' 'GPU Hang and Reset History Test' 'Times Windows had to reset the graphics driver' {
  $d = Get-Events 'Display' @(4101) 14
  if ($d) { Fail "$(@($d).Count) reset(s) of the display driver in the last 14 days (Display 4101), newest $($d[0].TimeCreated)."
    Hint 'On the BC-250 this is almost always the clock governor pushing an unstable clock and voltage pair. Lower its ceiling (DpmMaxMHz, test 40).' } else { Ok 'No reset of the display driver in the last 14 days.' }
  $tdr = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -Name TdrDelay -ErrorAction SilentlyContinue).TdrDelay
  Info ("Time Windows waits before a reset (TdrDelay): " + $(if ($null -eq $tdr) { 'the default of 2 s' } else { "$tdr s" }))
}

Test '36' 'Kernel Panic, Lockup and Crash Dump Test' 'Stop errors (blue screens) and their dumps' {
  $b = Get-Events 'Microsoft-Windows-WER-SystemErrorReporting' @(1001) 30
  if ($b) { Fail "$(@($b).Count) stop error(s) in the last 30 days, newest $($b[0].TimeCreated)."; Info (("$($b[0].Message)" -split "`r?`n")[0]) } else { Ok 'No stop error in the last 30 days.' }
  $mini = @(Get-ChildItem (Join-Path $env:SystemRoot 'Minidump') -Filter *.dmp -ErrorAction SilentlyContinue)
  if ($mini.Count) { Info "$($mini.Count) dump file(s) in $env:SystemRoot\Minidump, newest $(($mini | Sort-Object LastWriteTime)[-1].LastWriteTime)." }
  # Hangs Windows recovered from: Windows Error Reporting files them as LiveKernelEvent, with a code
  $wer = @(Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'Windows Error Reporting'; Id = 1001; StartTime = (Get-Date).AddDays(-14) } -ErrorAction SilentlyContinue)
  $live = @($wer | Where-Object { "$($_.Properties[2].Value)" -eq 'LiveKernelEvent' })
  if ($live.Count) { Warn ("{0} hang(s) Windows recovered from in the last 14 days (LiveKernelEvent), codes {1}." -f $live.Count, ((@($live | ForEach-Object { "$($_.Properties[5].Value)" }) | Sort-Object -Unique) -join ', ')) }
  else { Ok 'No hangs Windows recovered from in the last 14 days (LiveKernelEvent).' }
  Info 'Check recent program crashes. Crashed games leave records here.'
  $app = @(Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'Application Error'; Id = 1000; StartTime = (Get-Date).AddDays(-14) } -MaxEvents 20 -ErrorAction SilentlyContinue)
  if ($app.Count) { Info "Program crashes in the last 14 days (newest 20):"; $app | ForEach-Object { Info ("{0:yyyy-MM-dd HH:mm} {1}" -f $_.TimeCreated, $_.Properties[0].Value) } }
  else { Ok 'No program crashes recorded in the last 14 days.' }
}

Test '37' 'Unified Memory and VRAM Pressure Test' 'The BC-250 shares one 16GB GDDR6 pool between CPU and GPU, so exhaustion freezes the box' {
  $m = Read-Monitor
  if ($m -and $m.Vram.local_limit_mb) { Info ("VRAM {0} MiB used of {1} MiB" -f $m.Vram.local_resident_mb, $m.Vram.local_limit_mb) }
  $sz = Read-Sizes; $sh = $null
  # The aperture is the system RAM the GPU maps, Windows' counterpart of GTT
  if ($sz) { $split = $sz.Video / 1MB; $sh = $sz.Shared / 1MB
    if ($m -and $null -ne $m.Vram.aperture_resident_mb) { Info ("Shared {0:N0} MiB used of {1:N0} MiB" -f ([int64]$m.Vram.aperture_resident_mb), $sh) }
    Info ("VRAM split is {0:N0} MiB. The GPU can borrow up to {1:N0} MiB of system RAM on top (shared)." -f $split, $sh)
    if ($split -le 1024) { Info 'This is a small (dynamic-friendly) split, which maximizes regular RAM.' } }
  elseif (-not $m) { Info 'The board''s GPU driver did not answer, so the VRAM cannot be read.' }
  # Windows' counterpart of an out-of-memory kill: the Resource Exhaustion Detector closes programs when memory runs out
  $oom = Get-Events 'Microsoft-Windows-Resource-Exhaustion-Detector' @(2004) 30
  if ($oom) { Fail "Windows ran out of memory $(@($oom).Count) time(s) in the last 30 days (Resource-Exhaustion-Detector 2004), newest $($oom[0].TimeCreated)."; Hint 'Cap in-game texture and resolution settings.' }
  else { Ok 'Windows did not run out of memory in the last 30 days.' }
}

Test '38' 'Steam and Gaming Stack Test' 'Verify Steam, its libraries, the overlay and the helper tools are present' {
  $sp = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -Name SteamPath -ErrorAction SilentlyContinue).SteamPath
  if (-not $sp -or -not (Test-Path (Join-Path $sp 'steam.exe'))) { Warn 'Steam was not found.'; return }
  Ok "Steam is installed ($(Private-Path ($sp -replace '/', '\')))."
  $svc = Get-Service 'Steam Client Service' -ErrorAction SilentlyContinue; if ($svc) { Info "Steam Client Service: $($svc.Status), start type $($svc.StartType)" }
  $vdf = Join-Path $sp 'steamapps\libraryfolders.vdf'
  $libs = @(Get-Content -LiteralPath $vdf -ErrorAction SilentlyContinue | Where-Object { $_ -match '"path"\s+"(.+)"' } | ForEach-Object { ([regex]::Match($_, '"path"\s+"(.+)"').Groups[1].Value) -replace '\\\\', '\' })
  foreach ($l in $libs) { $v = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($l.Substring(0, 2))'" -ErrorAction SilentlyContinue
    Info ("Library {0}: {1}" -f (Private-Path $l), $(if ($v) { "{0:N0} of {1:N0} GB free ({2:N0}% used)" -f ($v.FreeSpace / 1e9), ($v.Size / 1e9), (100 - $v.FreeSpace * 100 / $v.Size) } else { 'its drive is not connected' })) }
  # The overlay: the suite's Win System Overlay, where its installer puts it
  $ov = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\win-system-overlay\app\Win-System-Overlay.exe'
  if (-not (Test-Path $ov)) { Info 'Win System Overlay is not installed.' }
  elseif (@(Get-Process Win-System-Overlay -ErrorAction SilentlyContinue).Count) { Info 'Win System Overlay is installed and runs.' }
  else { Info 'Win System Overlay is installed.' }
  # The helper tools of tests 41 to 44 and 60
  $miss = @(); foreach ($t in 'memtest_vulkan', 'vkpeak', 'vkcube', 'speedtest') { if (Find-Tool $t) { Info "$t is available." } else { Info "$t is not installed."; $miss += $t } }
  if (@($miss | Where-Object { $_ -ne 'vkcube' }).Count) { Hint "Win Quickfix's Quickfix window installs memtest_vulkan, vkpeak and speedtest into $(Private-Path $Tools)." }
  if ($miss -contains 'vkcube') { Hint 'vkcube comes with LunarG''s Vulkan SDK. Win Quickfix''s Quickfix window links to it.' }
}

Test '39' 'Audio Stack Test' 'The audio services of Windows and the sound devices' {
  foreach ($n in 'Audiosrv', 'AudioEndpointBuilder') { $s = Get-Service $n -ErrorAction SilentlyContinue
    if ($s -and $s.Status -eq 'Running') { Ok "$($s.DisplayName) runs." } else { Warn "$n is '$(if ($s) { $s.Status } else { 'not installed' })'." } }
  Get-CimInstance Win32_SoundDevice -ErrorAction SilentlyContinue | ForEach-Object { Info "Sound device: $($_.Name), status $($_.Status)" }
  $def = $null; try { $def = [Bc250Audio]::DefaultOutput() } catch { }
  if ($def) { Info "Default audio output: $def" } else { Warn 'Windows has no default audio output.' }
}

Test '40' 'Power Delivery and Throttling Test' 'Brownouts and an over-aggressive governor ceiling are the top BC-250 lockup causes' {
  $m = Read-Monitor
  if ($m -and $m.Dpm.Count) { Info ("Power, as the clock governor reads it: {0} W now, {1} W on average" -f $m.Dpm[-1].power_w, $m.Dpm[-1].power_avg_w) }
  $max = Read-State 'DpmMaxMHz'
  if ($max) {
    Info "The governor's ceiling: $max MHz (DpmMaxMHz)"
    $top = Dpm-Max
    if ($top -and $max -gt $top) { Warn "The governor's ceiling of $max MHz is above the driver's maximum of $top MHz." }
    elseif ($top) { Ok "The governor's ceiling ($max MHz) is within the driver's maximum of $top MHz." }
  } elseif (Has-State) { Info 'The governor''s ceiling is not set.' }
  $g = Read-Governor
  if ($g -and $null -ne $g.throttler) { if ($g.throttler) { Warn ("The SMU reports throttling now (throttler 0x{0:X4})." -f $g.throttler) } else { Info 'The SMU reports no throttling now.' } }
  # Windows logs a firmware limit on the processor's speed as Kernel-Processor-Power 37
  $t = Get-Events 'Microsoft-Windows-Kernel-Processor-Power' @(37) 7
  if ($t) { Warn "The firmware limited the processor's speed $(@($t).Count) time(s) in the last 7 days, newest $($t[0].TimeCreated):"
    @($t)[0..([math]::Min(4, @($t).Count - 1))] | ForEach-Object { Info ("{0:yyyy-MM-dd HH:mm} {1}" -f $_.TimeCreated, (Event-Text $_)) } } else { Ok 'No throttling or power-limit messages recorded.' }
}

Test '47' 'Vulkan Futureproof Matrix Test' 'Hard evidence of what this GPU can and cannot run: API level, ray tracing, mesh shaders, VRAM' {
  # The VRAM is judged at the end, also when vulkaninfo or a hardware device is missing
  $vram = {
    $sz = Read-Sizes
    # The size is shown to one decimal and judged rounded: this board reports 7.7 GiB of dedicated video memory
    if ($sz) { $gb = $sz.Video / 1GB; $g = [Math]::Round($gb); Info ("VRAM carveout: {0:N1} GiB, plus shared system memory." -f $gb)
      if ($g -lt 8) { Note 'Modern AAA titles recommend 8 GiB+ of VRAM. On this unified-memory board the carveout is adjustable.' } else { Ok "The $g GiB carveout meets the common 8 GiB recommendation of current AAA titles." } } }
  $vi = Find-Tool vulkaninfo
  if (-not $vi) { Warn 'vulkaninfo is not installed, and the feature matrix needs it.'; Hint 'Win Quickfix installs it.'; & $vram; return }
  # The block of the first GPU that is not a software renderer
  $all = @(Run-Tool $vi @()); $blk = @(); $cur = @()
  foreach ($l in $all) { if ($l -match '^GPU\d+:') { if ($cur.Count) { $blk += , $cur }; $cur = @() }; if ($l -match '^GPU\d+:' -or $cur.Count) { $cur += $l } }
  if ($cur.Count) { $blk += , $cur }
  $hw = @($blk | Where-Object { ($_ -join "`n") -match 'deviceName' -and ($_ -join "`n") -notmatch '(?i)llvmpipe|swiftshader' })[0]
  if (-not $hw) { Warn 'No hardware Vulkan device, only a software renderer or no output. Fix test 20 first.'; & $vram; return }
  $t = $hw -join "`n"
  Info ("Judging the hardware device: " + ([regex]::Match($t, 'deviceName\s*=\s*(.+)').Groups[1].Value.Trim()))
  $api = [regex]::Match($t, 'apiVersion\s*=\s*(\d+\.\d+\.\d+)').Groups[1].Value; Info "Vulkan API version: $(if ($api) { $api } else { 'unknown' })"
  if ($api -and [version]$api -ge [version]'1.3.0') { Ok "Vulkan $(([version]$api).ToString(2)) meets the 1.3 that DXVK 2.x needs." }
  else { Warn "Vulkan $api is below the 1.3 that DXVK 2.x needs. Update the GPU driver." }
  Info 'Feature matrix, where yes means the driver exposes it on this GPU:'
  foreach ($e in 'VK_KHR_acceleration_structure', 'VK_KHR_ray_query', 'VK_KHR_ray_tracing_pipeline', 'VK_EXT_mesh_shader', 'VK_KHR_fragment_shading_rate', 'VK_EXT_graphics_pipeline_library') {
    Write-Line ("{0,-4} {1}" -f $(if ($t -match "\b$e\b") { 'yes' } else { 'no' }), $e) }
  if ($t -match '\bVK_KHR_ray_query\b|\bVK_KHR_ray_tracing_pipeline\b') { Ok 'Hardware ray tracing is exposed. RT-required titles (Indiana Jones: The Great Circle, Doom: The Dark Ages) can start. Whether they are playable is a performance question (test 48).' }
  else { Note 'No ray tracing extensions. Games that REQUIRE hardware RT will refuse to run on this system no matter how it is tuned. That is a hard limit of the silicon or the driver. Examples: Indiana Jones: The Great Circle, Doom: The Dark Ages, and future idTech/UE5-Lumen-HW titles.' }
  if ($t -notmatch '\bVK_EXT_mesh_shader\b') { Note 'No mesh shaders. Current engines such as UE5 Nanite and Alan Wake 2 carry a slower fallback path, and titles that drop the fallback in the future will not run.' }
  if ($t -notmatch '\bVK_EXT_graphics_pipeline_library\b') { Note 'No VK_EXT_graphics_pipeline_library. DXVK falls back to full pipeline compilation, so expect more stutter from shader compilation on the first run.' }
  & $vram
}

Test '48' 'Real-Game Frametime Analysis Test (PresentMon logs)' 'Synthetic scores (test 42) rank compute. This reads real play sessions for FPS, 1%/0.1% lows and stutter' {
  # PresentMon's capture application writes pmcap-<program>-<date>-<time>.csv here, with a FrameTime column in ms;
  # its console program writes MsBetweenPresents
  $dir = Join-Path $env:LOCALAPPDATA 'Intel\PresentMon\Capture'
  $files = @(Get-ChildItem $dir -Filter 'pmcap-*.csv' -ErrorAction SilentlyContinue | Where-Object { $_.Name -notmatch '-stats\.csv$' } | Sort-Object LastWriteTime -Descending | Select-Object -First 5)
  if (-not $files.Count) { Info "No PresentMon captures found in $(Private-Path $dir)."; Info 'To collect real-game evidence, record a capture with PresentMon''s capture application while you play, then run this test again.'; return }
  $done = 0
  foreach ($f in $files) {
    $r = New-Object IO.StreamReader($f.FullName); $col = -1; $ft = New-Object 'System.Collections.Generic.List[double]'
    try { $h = $r.ReadLine() -split ','; for ($i = 0; $i -lt $h.Count; $i++) { if ($h[$i].Trim('"') -in 'FrameTime', 'MsBetweenPresents') { $col = $i; break } }
          if ($col -ge 0) { while (($l = $r.ReadLine()) -ne $null -and $ft.Count -lt 2000000) { $c = $l -split ','; $v = 0.0; if ($c.Count -gt $col -and [double]::TryParse($c[$col], [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$v) -and $v -gt 0) { $ft.Add($v) } } } }
    finally { $r.Close() }
    if ($col -lt 0) { Info "$($f.Name): skipped, no frametime column found."; continue }
    $n = $ft.Count; if ($n -lt 100) { Info "$($f.Name): skipped, too short to judge ($n frames)."; continue }
    $ft.Sort(); $sum = 0.0; foreach ($v in $ft) { $sum += $v }
    $med = $ft[[int]($n / 2)]; $st = 0; foreach ($v in $ft) { if ($v -gt 2 * $med) { $st++ } }
    $k1 = [Math]::Max(1, [int][Math]::Floor($n / 100)); $k2 = [Math]::Max(1, [int][Math]::Floor($n / 1000)); $s1 = 0.0; $s2 = 0.0
    for ($i = $n - $k1; $i -lt $n; $i++) { $s1 += $ft[$i] }; for ($i = $n - $k2; $i -lt $n; $i++) { $s2 += $ft[$i] }
    $avg = 1000 * $n / $sum; $p1 = 1000 * $k1 / $s1; $p01 = 1000 * $k2 / $s2; $done++
    Info ("{0}: {1:N0}s, {2} frames" -f $f.Name, ($sum / 1000), $n)
    Info ("  avg {0:N1} FPS | 1% low {1:N1} FPS | 0.1% low {2:N1} FPS | {3:N2}% frames over 2x median" -f $avg, $p1, $p01, (100 * $st / $n))
    $ratio = [Math]::Round(100 * $p1 / $avg)
    if ($ratio -lt 50) { Warn "  The 1% low is only $ratio% of the average, which is noticeable stutter in this session."
      Hint '  Common causes here are first-run shader compilation or the VRAM filling up (test 37). A second session of the same game that keeps this ratio points at memory pressure rather than shader compilation.' }
    else { Ok "  Frametimes are consistent. The 1% low is $ratio% of the average." }
    if ($done -ge 3) { break }
  }
  if ($done) { Info "Analyzed the $done most recent session(s). Delete old captures to focus the verdict." }
}

Test '49' 'CPU Memory Bandwidth Test' 'The GDDR6 gives the GPU console-class bandwidth, but the CPU pays latency for it. This measures the CPU side' {
  # The engine's own copy between two 64 MiB buffers per thread, in place of stress-ng's stream (owner, 09-12-2026)
  $n = [Environment]::ProcessorCount
  Info "Memory copy bandwidth, read plus written, on 1 thread and then on $n threads (8 s each)"
  $one = [Bc250Load]::Copy(1, 8); $all = [Bc250Load]::Copy($n, 8)
  if ($one -le 0 -or $all -le 0) { Warn 'The copy reported no bandwidth figure, so there is no result.'; return }
  Info ("CPU memory bandwidth: single-thread {0:N1} GB/s | all threads {1:N1} GB/s" -f ($one / 1000), ($all / 1000))
  Note 'For context, a desktop with dual-channel DDR4-3200 reaches roughly 20-40 GB/s here.'
  Note 'A low single-thread figure next to a healthy all-thread figure is the GDDR6 latency at work. It explains why single-thread-bound games lose more on this board than compute benchmarks (test 42) suggest.'
  if ($all -lt $one * 1.5) { Warn 'All-thread bandwidth barely scales over one thread, so memory is the bottleneck under load.' }
  else { Ok ("Bandwidth scales with threads ({0:N1}x)." -f ($all / $one)) }
}

Test '50' 'Video Decode and Encode Matrix Test (VCN)' 'What the media block accelerates. It matters for streaming, recording (OBS) and video playback while gaming' {
  # Decoding: the D3D11 decoder profiles the GPU driver offers (DXVA), as dxva.h and d3d11.h name them
  $prof = @{ H264 = '1b81be68-a0c7-11d3-b984-00c04f2e73c5'; HEVC = '5b11d51b-2f4c-4452-bcc3-09f2a1160cc0'
             VP90 = '463707f8-a1d0-4585-876d-83aa6d60b89e'; AV01 = 'b8be4ccb-cf53-46ba-8d59-d6b8a6da5d2a' }
  $g = $null; try { $g = [Bc250TestFw]::Decoders() } catch { }
  if ($null -eq $g) { Warn 'Direct3D 11 does not open on the GPU, so its decoder profiles are unknown.'; $g = @() }
  else { Info "Decoder profiles the GPU driver offers: $(@($g).Count)" }
  $vc = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | Where-Object { $_.PNPDeviceID -match 'VEN_1002&DEV_13FE' })[0]; if ($vc) { Info "GPU driver: $($vc.Name), version $($vc.DriverVersion)" }
  $dec = @{}; foreach ($k in $prof.Keys) { if (@($g | ForEach-Object { "$_" }) -contains $prof[$k]) { $dec[$k] = 1 } }
  # Encoding: Media Foundation files each transform under its category, with its flags and its output types as pairs
  # of GUIDs. The category is MFT_CATEGORY_VIDEO_ENCODER, flag 4 is MFT_ENUM_FLAG_HARDWARE, and a video subtype GUID
  # starts with its FOURCC.
  $b = 'HKLM:\SOFTWARE\Classes\MediaFoundation\Transforms'; $enc = @{}
  foreach ($c in @(Get-ChildItem "$b\Categories\f79eac7d-e545-4387-bdee-d647d7bde42a" -ErrorAction SilentlyContinue)) { $k = Get-ItemProperty "$b\$($c.PSChildName)" -ErrorAction SilentlyContinue
    if (-not $k -or -not ([int]$k.MFTFlags -band 4)) { continue }; $v = [byte[]]$k.OutputTypes; if (-not $v) { continue }
    Info "Hardware encoder: $($k.'(default)')"
    for ($i = 16; $i + 4 -le $v.Count; $i += 32) { $enc[[Text.Encoding]::ASCII.GetString($v, $i, 4)] = 1 } }
  if (-not $dec.Count -and $enc.Count) { Warn 'The media block encodes in hardware, but the GPU driver offers no decoder profiles. Video decodes on the CPU.' }
  if (-not $dec.Count -and -not $enc.Count) { Note 'No hardware video decoding or encoding is offered. Video plays fine but decodes on the CPU, and recording encodes on the CPU.' }
  foreach ($c in @(@('H264', 'H.264/AVC'), @('HEVC', 'HEVC/H.265'), @('VP90', 'VP9'), @('AV01', 'AV1'))) {
    Info ("{0}: decode {1} | encode {2}" -f $c[1], $(if ($dec.ContainsKey($c[0])) { 'yes' } else { 'no' }), $(if ($enc.ContainsKey($c[0])) { 'yes' } else { 'no' })) }
  if (-not $dec.ContainsKey('AV01')) { Note 'No AV1 decode, so AV1 streams fall back to the CPU. YouTube serves more and more of them. They play, but they cost CPU headroom while gaming. Forcing H.264/VP9 in the browser avoids it.' }
  if ($enc.ContainsKey('H264') -or $enc.ContainsKey('HEVC')) { Ok 'Hardware encoding is available. Recording and streaming can use it (H.264/HEVC) at near-zero CPU cost.' }
  else { Note 'No hardware encoder exposed, so recording and streaming will encode on the CPU.' }
}

Test '60' 'VKCube Test (Vulkan on the screen)' 'Draws the Vulkan tools'' spinning cube in a window for a few seconds. That proves Vulkan reaches the display' {
  $t = Find-Tool vkcube
  if (-not $t) { Info 'vkcube is not installed, so nothing was drawn.'; Hint "It comes with the Vulkan SDK. Put vkcube.exe on PATH or under $(Private-Path $Tools)."; return }
  if (-not [Environment]::UserInteractive) { Info 'Skipped. This run has no desktop to draw on.'; return }
  $out = Join-Path $env:TEMP "bc250-vkcube-$PID.log"
  $p = Start-Process $t -RedirectStandardOutput $out -RedirectStandardError "$out.err" -NoNewWindow -PassThru
  Info 'vkcube started. The cube shows for 5 s.'
  Start-Sleep -Seconds 5
  $log = @(Get-Content $out, "$out.err" -ErrorAction SilentlyContinue)
  $gpu = @($log | Where-Object { $_ -match 'Selected GPU \d+: ' } | ForEach-Object { ($_ -replace '^.*(Selected GPU \d+: .*)$', '$1') -replace ', type:.*', '' })[0]
  if (-not $p.HasExited) { if ($gpu) { Info $gpu }; Ok 'vkcube drew for 5 s without an error. Vulkan presents to the screen.' }
  else { Fail 'vkcube ended by itself within 5 s, so no cube was shown.'
    if ($log.Count) { Info 'Its output was:'; $log | Select-Object -First 20 | ForEach-Object { Write-Line $_ } }
    Hint 'Run vkcube by hand from the desktop to see the message.' }
  if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; $p.WaitForExit(5000) | Out-Null }
  Remove-Item $out, "$out.err" -ErrorAction SilentlyContinue
}

Test '70' 'Pre-boot Program Test (bc250acpi.efi)' 'Whether this start went through bc250acpi.efi, and what it did' {
  if (-not (Is-Admin)) { Warn 'Not run as administrator, so the firmware variables cannot be read.'; return }
  [Bc250TestFw]::Enable(); $line = [Bc250TestFw]::Text('Bc250AcpiFix', $Guid)
  if (-not $line) { Warn 'This start did not go through bc250acpi.efi. It has 6 cores and no processor power tables.'; Hint 'bc250-acpi-efi\board\install.ps1 status shows the boot entries.'; return }
  Info "Status: $line"
  if ($line -notmatch 'bc250=1( |$)') { Warn 'bc250acpi.efi did not take this machine for a BC-250 and changed nothing.' }
  elseif ($line -notmatch 'err=0x0( |$)') { Fail 'bc250acpi.efi reported an error for this start.' }
  elseif ($line -match 'pm=1 ' -or $line -match 'already=1 ') { Ok 'The processor power tables of bc250acpi.efi are installed for this start.' }
  else { Warn 'bc250acpi.efi ran but did not install its tables.' }
  if ($line -match 'cores=(\S+)') {
    switch -Regex ($Matches[1]) {
      '^off$' { Info 'Core unlock: switched off (no cores.on).' } '^already$' { Ok 'Core unlock: all cores are up.' }
      '^guard$' { Warn 'Core unlock: stopped by its guard. An earlier start restarted for the unlock and the cores did not come up.'; Hint 'To try again: install.ps1 cores-off, restart, install.ps1 cores-on.' }
      default { Warn "Core unlock: $($Matches[1])." }
    }
  }
  if ([Bc250TestFw]::Text('Bc250CoresGuard', $Guid)) { Warn 'The guard variable of the core unlock is set.' }
  $gop = [Bc250TestFw]::Text('Bc250Gop', $Guid); if ($gop) { Info "Picture sizes the firmware offers: $gop" }
}

Test '72' 'Desktop Size Test' 'The size of the desktop, the sizes the driver offers and the boot option highestmode' {
  if (-not (Is-Admin)) { Info 'Not run as administrator, so the boot option highestmode cannot be read.' }
  else { $hm = Read-HighestMode
    if ($null -eq $hm) { Warn 'The boot configuration cannot be read.' }
    # Microsoft's BCDEdit /set: highestmode "enables boot applications to use the highest graphical mode exposed by the firmware"
    elseif ($hm) { Ok 'The boot option highestmode is on. Windows'' boot programs use the largest picture mode the firmware offers.' }
    else { Warn 'The boot option highestmode is off. Windows'' boot programs do not ask for the largest picture mode the firmware offers.'
      Hint 'As administrator: bcdedit /set "{globalsettings}" highestmode on, then restart.' } }
  $v = @(Get-CimInstance Win32_VideoController | Where-Object { $_.CurrentHorizontalResolution })
  if (-not $v.Count) { Info 'No active display.'; return }
  foreach ($c in $v) { Info "$($c.Name): $($c.CurrentHorizontalResolution)x$($c.CurrentVerticalResolution), $($c.CurrentRefreshRate) Hz"
    if ([int]$c.CurrentHorizontalResolution -le 1024) { Warn "The desktop is $($c.CurrentHorizontalResolution)x$($c.CurrentVerticalResolution). On HDMI the driver keeps the picture the BIOS started."; Hint 'Test 70 lists the picture sizes the firmware offers.' }
    else { Ok 'The desktop is larger than 1024x768.' } }
  $modes = @([Bc250TestFw]::Modes() | ForEach-Object { $p = $_ -split ' '; [pscustomobject]@{ W = [int]$p[0]; H = [int]$p[1]; Taken = $p[3] -eq '0' } })
  $sizes = @($modes | Sort-Object { $_.W * $_.H } -Descending | ForEach-Object { "$($_.W)x$($_.H)" } | Select-Object -Unique)
  if (-not $modes.Count) { Warn 'Windows lists no display modes for the main screen.' }
  # The owner, 9 December 2026: on the BC-250 the size and refresh rate cannot be changed until highestmode is on
  elseif ($sizes.Count -eq 1) { Warn "The desktop size is fixed. The driver offers one size, $($sizes[0])."
    Hint 'On the BC-250 the size can be changed once the boot option highestmode is on. As administrator: bcdedit /set "{globalsettings}" highestmode on, then restart.' }
  else { Info "The driver offers $($sizes.Count) sizes in $($modes.Count) modes: $($sizes -join ', ')."
    $no = @($modes | Where-Object { -not $_.Taken }).Count
    if ($no) { Warn "Windows refuses $no of the $($modes.Count) modes in a test that applies nothing." }
    else { Ok "The desktop size can be changed. Windows takes each of the $($modes.Count) modes in a test that applies nothing." } }
}

Test '73' 'Background Load Test' 'A program that keeps a processor thread busy while the board should idle' {
  $a = @{}; Get-Process | ForEach-Object { if ($null -ne $_.CPU) { $a[$_.Id] = $_.CPU } }
  Start-Sleep -Seconds 5; $busy = @()
  Get-Process | ForEach-Object { if ($a.ContainsKey($_.Id) -and $null -ne $_.CPU) { $d = $_.CPU - $a[$_.Id]; if ($d -ge 3.5 -and $_.Id -ne $PID) { $busy += [pscustomobject]@{ P = $_; S = $d } } } }
  if (-not $busy.Count) { Ok 'No program used most of a processor thread during 5 seconds.'; return }
  foreach ($b in $busy) { $svc = @(Get-CimInstance Win32_Service -Filter "ProcessId=$($b.P.Id)" -ErrorAction SilentlyContinue | ForEach-Object Name) -join ', '
    Warn ("{0} (process {1}{2}) used {3:N1} processor-seconds in 5 seconds. Power and idle readings are not idle readings while it runs." -f $b.P.ProcessName, $b.P.Id, $(if ($svc) { ", services: $svc" }), $b.S) }
}

Test '74' 'Device Problems Test' 'Devices Windows could not start' {
  $bad = @(Get-CimInstance Win32_PnPEntity -Filter 'ConfigManagerErrorCode<>0' -ErrorAction SilentlyContinue)
  if (-not $bad.Count) { Ok 'Every device started.'; return }
  foreach ($d in $bad) {
    if ("$($d.DeviceID)" -match 'VEN_1022&DEV_143E') { Info "No driver for the AMD secure processor ($($d.DeviceID -replace '&SUBSYS.*', '')). This is known on this board, and nothing depends on it." }
    # Code 24: the firmware's ACPI tables declare a PS/2 keyboard or mouse (PNP03xx, PNP0Fxx) and none is connected
    elseif ($d.ConfigManagerErrorCode -eq 24 -and "$($d.DeviceID)" -match '^ACPI\\PNP0(3|F)') { Info "The firmware declares a $(if ($d.Name) { $d.Name } else { 'PS/2 device' }), and none is connected (problem code 24)." }
    else { Warn "Problem code $($d.ConfigManagerErrorCode): $(if ($d.Name) { $d.Name } else { $d.DeviceID })" }
  }
}

Test '75' 'AMD Software Test' 'What AMD''s installers put on the board, and the AMD drivers its devices use' {
  $keys = 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*'
  $apps = @(Get-ItemProperty $keys -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -and "$($_.Publisher)" -match '^Advanced Micro Devices' } | Sort-Object DisplayName -Unique)
  if (-not $apps.Count) { Ok 'No AMD software is installed.' }
  foreach ($a in $apps) { Info "Installed: $($a.DisplayName) $($a.DisplayVersion)" }
  # Read on the board on 9 December 2026: AMD Software Adrenalin Edition's setup stops with its error 182 ("Unable to
  # find drivers for your system") and installs AMD Chipset Software, whose one driver here is the SMBus driver
  if (@($apps | Where-Object { $_.DisplayName -match 'Chipset' }).Count) { Note 'On the BC-250 the setup of AMD Software Adrenalin Edition finds no graphics driver. It installs AMD Chipset Software instead.' }
  # A device whose driver adds no service runs without a driver of its own: the driver gives it a name only
  foreach ($d in @(Get-CimInstance Win32_PnPSignedDriver -ErrorAction SilentlyContinue | Where-Object { "$($_.DriverProviderName)" -match '^(AMD\b|Advanced Micro Devices)' })) {
    $svc = $null; try { $svc = (Get-PnpDeviceProperty -InstanceId $d.DeviceID -KeyName DEVPKEY_Device_Service -ErrorAction Stop).Data } catch { }
    $what = "$($d.DeviceName) uses AMD's driver $($d.DriverVersion) ($($d.InfName))."
    if ($svc) { Info "$what It runs the service $svc." } else { Info "$what It names the device and loads no driver file." } }
  if (Is-Admin) {
    $pk = @(Get-WindowsDriver -Online -ErrorAction SilentlyContinue | Where-Object { "$($_.ProviderName)" -match '^(AMD\b|Advanced Micro Devices)' })
    foreach ($p in $pk) { Info "Driver package in Windows' store: $(Split-Path $p.OriginalFileName -Leaf) $($p.Version) ($($p.Driver))" } }
  else { Info 'Not run as administrator, so the driver packages in Windows'' store cannot be listed.' }
  if (Test-Path 'C:\AMD') { $mb = (Get-ChildItem 'C:\AMD' -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1MB
    Info ("C:\AMD holds {0:N0} MB of files from AMD's setup." -f $mb) }
}

# ---- the run -------------------------------------------------------------------------------------------------------
if ($List) { $script:Tests.Values | ForEach-Object { "{0}  {1}: {2}" -f $_.Id, $_.Name, $_.What }; exit 0 }
$want = @()
if ($Only) {
  if ($Only -notmatch '^\d{1,2}(,\d{1,2})*$') { 'The -Only value must be a comma-separated list of test numbers, for example -Only 04,17.'; exit 1 }
  $want = @($Only -split ',' | ForEach-Object { '{0:d2}' -f [int]$_ })
}
# $LogFile, the parameter, is $script:LogFile, which Write-Line appends to: empty until the report is made
$report = $(if ($LogFile) { $LogFile } else { Join-Path $LogDir ("bc250-test-results-{0}.log" -f (Get-Date -Format 'yyyyMMdd-HHmmss')) })
try { New-Item -ItemType Directory -Force (Split-Path -Parent $report) | Out-Null
      Set-Content -LiteralPath $report -Value ("Starting Win Board Test - {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -Encoding UTF8
      $script:LogFile = $report }
catch { $script:LogFile = $null; "Cannot write the report $(Private-Path $report), so the results are only shown here. Give -LogDir or -LogFile to write it elsewhere." }
$runStart = Get-Date
if (-not (Is-Admin)) { Write-Line 'NOTE: Not run as administrator. Some tests can read less and say so.' }
foreach ($t in $script:Tests.Values) {
  if ($want.Count -and $want -notcontains $t.Id) { continue }
  # The window asks for a stop by making -StopFile: an elevated run takes no signal from it
  if ($StopFile -and (Test-Path -LiteralPath $StopFile)) { break }
  Write-Line "[TEST $($t.Id)] $($t.Name)"; Write-Line $t.What
  try { & $t.Do } catch { Warn "The test could not finish: $($_.Exception.Message)" }
  ''
}
Write-Line $(if ($script:LogFile) { "All tests completed. Review results in $(Private-Path $script:LogFile)." } else { 'All tests completed.' })
''
Write-Line '[SUMMARY] Test Results'
if ($script:Err) { Write-Line 'FAILURE: Errors were found. Please review the report for more details.' }
elseif ($script:Warn) { Write-Line 'WARNING: No hard errors, but warnings were raised. Review the report.' }
else { Write-Line 'SUCCESS: No errors detected during the tests.' }
''
# A copy of the report and the files this run wrote, on the Desktop of the account the run belongs to
if (-not $NoDesktop -and $script:LogFile) {
  $desk = [Environment]::GetFolderPath('Desktop')
  if (-not $desk) { Info "No Desktop folder found, so the report stays in $(Private-Path $script:LogFile)." }
  else { $dir = Join-Path $desk 'bc250-board-test'
    try { New-Item -ItemType Directory -Force $dir | Out-Null
      $files = @(Get-ChildItem -LiteralPath (Split-Path $script:LogFile) -File | Where-Object { $_.LastWriteTime -ge $runStart -and $_.FullName -ne $script:LogFile -and $_.Name -ne 'bench-baseline.json' })
      Copy-Item -LiteralPath $script:LogFile $dir; Ok "Report copied to $(Private-Path (Join-Path $dir (Split-Path -Leaf $script:LogFile)))"
      foreach ($f in $files) { Copy-Item -LiteralPath $f.FullName $dir; Ok "Copied to $(Private-Path (Join-Path $dir $f.Name))" } }
    catch { Warn "Could not copy the report to $(Private-Path $dir): $($_.Exception.Message)" } } }
exit 0
