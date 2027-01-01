# SPDX-License-Identifier: GPL-3.0-or-later
# Restarts the board when a start gives the TV no picture. After a power cut some starts get no
# display from the firmware. Then the GPU driver never reads the TV's EDID, Windows offers only 640x480 and the TV gets
# no signal. A refresh rate switch and a restart of the GPU device do not help, a restart of Windows does.
# A scheduled task, "bc250 picture check", runs as SYSTEM 45 seconds after each start and reads the driver's log:
#   - "post display: none" and no "EDID ok": no picture, so it restarts Windows, at most twice in a row
#   - "EDID ok": the driver reads the TV, the count of restarts in a row goes back to 0
#   - anything else (no driver log, the driver not loaded yet): it does nothing
# After two restarts in a row without a picture it stops trying, for a board without a TV or with the TV off. The
# count goes back to 0 at the next start with a picture, or with "picture-check.ps1 reset".
# Each start adds a line to C:\ProgramData\bc250-windows\picture-check\picture-check.log. Before a restart the
# driver's log is saved beside it as <time>-no-picture.txt. Run in an administrator PowerShell:
#
#   powershell -ExecutionPolicy Bypass -File picture-check.ps1 install    the task and its worker script
#   powershell -ExecutionPolicy Bypass -File picture-check.ps1 status     the task, the count and the last lines
#   powershell -ExecutionPolicy Bypass -File picture-check.ps1 reset      the count of restarts in a row back to 0
#   powershell -ExecutionPolicy Bypass -File picture-check.ps1 remove     the task and the worker script; the log stays
#
# The task's own run is "picture-check.ps1 check", from the copy in the folder above. "check -DryRun" reads the
# driver's log and says what it would do. Windows PowerShell 5.1.
param([Parameter(Position=0)][ValidateSet('install', 'status', 'reset', 'remove', 'check')][string]$Action = 'status',
      [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$TaskName = 'bc250 picture check'
$Folder = Join-Path $env:ProgramData 'bc250-windows\picture-check'
$Worker = Join-Path $Folder 'picture-check.ps1'
$Count = Join-Path $Folder 'restarts-in-a-row.txt'
$Log = Join-Path $Folder 'picture-check.log'
# The driver's log is asked of the GPU driver itself, without its tool bc250kmd_cli.exe (owner, 01-01-2027). The C#
# below is the same, to the letter, as in Win Board Test's board-test.ps1: a test compares the two, and that script's
# own test keeps it equal to core's kmd.py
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
$MaxRestarts = 2

function Assert-Admin {
  $me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'run this in an administrator PowerShell' }
}

function Write-Log([string]$text) {
  if (-not (Test-Path $Folder)) { New-Item -ItemType Directory -Force $Folder | Out-Null }
  $line = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $text
  Add-Content -Path $Log -Value $line -Encoding UTF8
  $line
}

function Get-RestartCount { if (Test-Path $Count) { [int](Get-Content $Count -TotalCount 1) } else { 0 } }
function Set-RestartCount([int]$n) {
  if (-not (Test-Path $Folder)) { New-Item -ItemType Directory -Force $Folder | Out-Null }
  [IO.File]::WriteAllText($Count, "$n")
}

function Get-TaskXml {
  $run = "-NoProfile -ExecutionPolicy Bypass -File &quot;$Worker&quot; check"
  @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Restarts Windows when a start gives the TV no picture, at most twice in a row (bc250-windows, gpu-driver\picture-check.ps1)</Description></RegistrationInfo>
  <Triggers>
    <BootTrigger><Delay>PT45S</Delay></BootTrigger>
  </Triggers>
  <Principals><Principal id="system"><UserId>S-1-5-18</UserId><RunLevel>HighestAvailable</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT2M</ExecutionTimeLimit>
    <Priority>4</Priority>
  </Settings>
  <Actions Context="system">
    <Exec><Command>powershell.exe</Command><Arguments>$run</Arguments></Exec>
  </Actions>
</Task>
"@
}

switch ($Action) {
  'check' {
    $started = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToString('yyyy-MM-dd HH:mm:ss')
    try { Add-Type -TypeDefinition $KmdSource; $driverLog = @([Bc250Kmd]::Log()) }
    catch { Write-Log "start ${started}: the driver's log could not be read ($($_.Exception.Message)), nothing done"; return }
    if (-not $driverLog.Count) { Write-Log "start ${started}: the GPU driver gave no log, nothing done"; return }
    $none = @($driverLog | Where-Object { $_ -match 'post display: none' }).Count
    $edid = @($driverLog | Where-Object { $_ -match 'EDID ok' }).Count
    $n = Get-RestartCount
    if ($edid) {
      if ($DryRun) { "picture: the driver read the TV's EDID; the count ($n) would go back to 0"; return }
      Set-RestartCount 0
      Write-Log "start ${started}: picture, the driver read the TV's EDID"
    } elseif ($none) {
      if ($n -ge $MaxRestarts) {
        if ($DryRun) { "no picture, but already $n restarts in a row: it would do nothing"; return }
        Write-Log "start ${started}: no picture, but $n restarts in a row already: nothing done"
        return
      }
      if ($DryRun) { "no picture: it would restart Windows (restart $($n + 1) of $MaxRestarts in a row)"; return }
      Set-RestartCount ($n + 1)
      [IO.File]::WriteAllLines((Join-Path $Folder ('{0}-no-picture.txt' -f (Get-Date -Format 'yyyyMMdd-HHmmss'))), [string[]]$driverLog)
      Write-Log "start ${started}: no picture, no display from the firmware: restart $($n + 1) of $MaxRestarts"
      & shutdown.exe /r /t 5 /c 'bc250 picture check: no picture, restarting' | Out-Null
    } else {
      $first = if ($driverLog.Count) { $driverLog[0] } else { 'empty' }
      if ($DryRun) { "unclear: the driver's log has neither line, it would do nothing. Its first line: $first"; return }
      Write-Log "start ${started}: the driver's log has neither line, nothing done. Its first line: $first"
    }
  }
  'install' {
    Assert-Admin
    New-Item -ItemType Directory -Force $Folder | Out-Null
    Copy-Item -LiteralPath $PSCommandPath -Destination $Worker -Force
    $xml = Join-Path $env:TEMP 'bc250-picture-check.xml'
    [IO.File]::WriteAllText($xml, (Get-TaskXml), [Text.Encoding]::Unicode)
    try { & schtasks.exe /Create /TN $TaskName /XML $xml /F | Out-Host; if ($LASTEXITCODE) { throw "schtasks /Create failed with $LASTEXITCODE" } }
    finally { Remove-Item -LiteralPath $xml -Force -ErrorAction SilentlyContinue }
    & $Worker check -DryRun
    "installed. The task checks the picture 45 seconds after the next start: $Folder"
  }
  'status' {
    $t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if (-not $t) { "task '$TaskName': absent" } else {
      $i = $t | Get-ScheduledTaskInfo
      "task '$TaskName': $($t.State), last run $($i.LastRunTime), result $($i.LastTaskResult)"
    }
    "worker: $(if (Test-Path $Worker) { $Worker } else { 'absent' })"
    "restarts in a row: $(Get-RestartCount) of $MaxRestarts"
    if (Test-Path $Log) { 'last lines of the log:'; Get-Content $Log -Tail 10 | ForEach-Object { "  $_" } }
  }
  'reset' {
    Assert-Admin
    Set-RestartCount 0
    'restarts in a row: 0'
  }
  'remove' {
    Assert-Admin
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false; 'task removed' } else { 'no task' }
    if (Test-Path $Worker) { Remove-Item -LiteralPath $Worker -Force; 'worker script removed' }
    if (Test-Path $Count) { Remove-Item -LiteralPath $Count -Force }
    "the log stays in $Folder"
  }
}
