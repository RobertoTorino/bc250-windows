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
$Cli = Join-Path $env:ProgramFiles 'amdgpu-wddm\tools\bc250kmd_cli.exe'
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
    if (-not (Test-Path $Cli)) { Write-Log "start ${started}: no $Cli, nothing done"; return }
    $driverLog = @(& $Cli log 2>&1 | ForEach-Object { [string]$_ })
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
