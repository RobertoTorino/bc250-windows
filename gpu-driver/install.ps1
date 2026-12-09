# SPDX-License-Identifier: GPL-3.0-or-later
# A clean install of the GPU driver on a BC-250 under Windows 11, without Nagi Control App. The driver is upstream's
# (D-Ogi/amdgpu-wddm), installed unchanged by upstream's own installer; this script only calls it with fixed
# switches and then makes the settings a board of ours should have. Nothing of upstream is in this repository.
# Run in an administrator PowerShell:
#   powershell -ExecutionPolicy Bypass -File install.ps1 status
#       what is there now: the display adapter, the control application, the tasks, the driver's state. Changes nothing.
#   powershell -ExecutionPolicy Bypass -File install.ps1 remove
#       upstream's uninstaller. Test signing stays on, so that the install after it needs one restart less. The
#       board restarts by itself.
#   powershell -ExecutionPolicy Bypass -File install.ps1 install -Package <folder> [-DryRun]
#       upstream's installer from the unpacked release (<folder> holds the folder "files"), without the control
#       application, the wallpaper, the start picture, the language-model extras and the pre-boot stage
#       bc250-stage.efi on the EFI partition. It refuses while an install is
#       present: run "remove" first. The installer restarts the board and goes on by itself at the next logon.
#   powershell -ExecutionPolicy Bypass -File install.ps1 finish
#       after upstream's installer said "verified": the fan back on the board's own curve, the list of programs that
#       used the GPU switched off for the person who runs this, and the checks of "status".
param([Parameter(Position=0)][string]$Action = '', [string]$Package = '', [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$Root = Join-Path $env:ProgramFiles 'amdgpu-wddm'
$Cli = Join-Path $Root 'tools\bc250kmd_cli.exe'
$ControlKey = 'HKCU:\Software\amdgpu-wddm\Control'

function Assert-Admin {
  $me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'run this in an administrator PowerShell' }
}
function Invoke-Cli { param([string[]]$a) if (Test-Path $Cli) { (& $Cli @a 2>&1 | ForEach-Object { "$_" }) } else { 'bc250kmd_cli.exe is not installed' } }
# Returns the number of things that are not as a board of ours should have them.
function Show-Status {
  $bad = 0
  "== display adapter"
  Get-CimInstance Win32_VideoController | ForEach-Object { "  $($_.Name), driver $($_.DriverVersion), status $($_.Status), $($_.CurrentHorizontalResolution)x$($_.CurrentVerticalResolution)" }
  "== upstream's install"
  $installed = Test-Path $Root; "  ${Root}: " + $(if ($installed) { 'present' } else { 'absent' })
  $app = Test-Path (Join-Path $Root 'control'); "  control application: " + $(if ($app) { 'PRESENT' } else { 'absent' }); if ($app) { $bad++ }
  $ts = "$(& bcdedit /enum '{current}' 2>&1)" -match '(?i)testsigning\s+Yes'; "  test signing: " + $(if ($ts) { 'on' } else { 'off' })
  "== scheduled tasks (two must confirm the driver's starts)"
  $tasks = @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $_.TaskName -like 'amdgpu-wddm*' })
  foreach ($t in $tasks) { $i = $t | Get-ScheduledTaskInfo; "  {0}: {1}, last run {2} (result {3}), runs {4}" -f $t.TaskName, $t.State, $i.LastRunTime, $i.LastTaskResult, $t.Actions[0].Execute }
  if ($installed -and @($tasks | Where-Object { $_.TaskName -match 'confirm' }).Count -lt 2) { "  MISSING: fewer than two confirmation tasks"; $bad++ }
  if ($installed) {
    "== the driver's own account (bc250kmd_cli)"
    "  -- stages";      Invoke-Cli @('stages') | ForEach-Object { "  $_" }
    "  -- health read"; Invoke-Cli @('health', 'read') | ForEach-Object { "  $_" }
    "  -- fan";         Invoke-Cli @('fan', '1') | ForEach-Object { "  $_" }
    foreach ($n in 'CuMode', 'CuDisableWgp', 'FanMode', 'DpmMode', 'UnconfirmedStarts') { "  -- state $n"; Invoke-Cli @('state', 'get', $n) | ForEach-Object { "  $_" } }
  }
  "== list of programs that used the GPU, for $env:USERNAME"
  $v = (Get-ItemProperty $ControlKey -Name RecordRecentLaunches -ErrorAction SilentlyContinue).RecordRecentLaunches
  "  RecordRecentLaunches: " + $(if ($null -eq $v) { 'not set (the drivers then keep the list)' } else { $v })
  $f = Join-Path $env:LOCALAPPDATA 'amdgpu-wddm\recent-launches.txt'; "  ${f}: " + $(if (Test-Path $f) { 'present' } else { 'absent' })
  "== not as it should be: $bad"
}

switch ($Action) {
'status' { Show-Status }
'remove' {
  Assert-Admin
  $un = Join-Path $Root 'uninstall.cmd'; if (-not (Test-Path $un)) { throw "$un is missing: nothing of upstream's is installed here" }
  "running upstream's uninstaller; test signing stays on. The board restarts by itself."
  & cmd /c "`"$un`" -KeepTestSigning"; "uninstaller ended with code $LASTEXITCODE"
}
'install' {
  Assert-Admin
  $cmd = Join-Path $Package 'files\install.cmd'; if (-not $Package -or -not (Test-Path $cmd)) { throw "-Package must name the unpacked release: '$cmd' is missing" }
  if ((Test-Path $Root) -and -not $DryRun) { throw "$Root exists. A clean install starts with 'install.ps1 remove' and the restart after it." }
  $sw = '-Console -NoControlApp -NoWallpaper -NoBootLogo -NoComponents -NoModels -SkipEfiStage' + $(if ($DryRun) { ' -DryRun' } else { '' })
  "running upstream's installer: install.cmd $sw"
  "It restarts the board and goes on by itself at the next logon at the board. When it says 'verified': install.ps1 finish"
  & cmd /c "`"$cmd`" $sw"; "installer ended with code $LASTEXITCODE"
}
'finish' {
  Assert-Admin
  if (-not (Test-Path $Cli)) { throw "$Cli is missing: the driver is not installed" }
  "fan: back to the board's own curve, and stored (the driver's own fan control off)"
  Invoke-Cli @('fan', 'auto', 'store') | ForEach-Object { "  $_" }
  "list of programs that used the GPU: off for $env:USERNAME, and the list so far deleted"
  New-Item -Path $ControlKey -Force | Out-Null
  Set-ItemProperty -Path $ControlKey -Name RecordRecentLaunches -Value 0 -Type DWord
  $f = Join-Path $env:LOCALAPPDATA 'amdgpu-wddm\recent-launches.txt'; if (Test-Path $f) { Remove-Item $f -Force }
  Show-Status
}
default { Get-Content $MyInvocation.MyCommand.Path -TotalCount 17 | Select-Object -Skip 1; exit 1 }
}
