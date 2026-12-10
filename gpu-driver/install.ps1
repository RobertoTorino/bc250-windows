# SPDX-License-Identifier: GPL-3.0-or-later
# A clean install of the GPU driver on a BC-250 under Windows 11, without Nagi Control App. The driver is upstream's
# (D-Ogi/amdgpu-wddm), installed unchanged by upstream's own installer; this script only calls it with fixed
# switches and then makes the settings a board of ours should have. Nothing of upstream is in this repository.
# Run in an administrator PowerShell:
#   powershell -ExecutionPolicy Bypass -File install.ps1 status
#       what is there now: the display adapter, the control application, the tasks, the driver's state. Changes nothing.
#       It also compares upstream's parts with reviewed.txt beside this script: the installer's parameters, the files
#       in its folder and its scheduled tasks. A part that is not in the list is new since the last review: read what
#       it does, and leave it out when the installer has a switch for it. As an administrator it also looks for
#       upstream's pre-boot stage on the EFI partition.
#   powershell -ExecutionPolicy Bypass -File install.ps1 review
#       writes what is there now into reviewed.txt. Run it after an install through this script, and read the
#       difference in git before keeping it.
#   powershell -ExecutionPolicy Bypass -File install.ps1 remove
#       upstream's uninstaller. Test signing stays on, so that the install after it needs one restart less. Restart
#       the board when it has ended.
#   powershell -ExecutionPolicy Bypass -File install.ps1 install -Package <folder> [-DryRun] [-Repair]
#       upstream's installer from the unpacked release (<folder> holds the folder "files"), without the control
#       application, the wallpaper, the start picture, the language-model extras and the pre-boot stage
#       bc250-stage.efi on the EFI partition. It refuses while an install is present: run "remove" first. The
#       installer restarts the board and goes on by itself at the next logon. -Repair passes upstream's -Repair: it
#       installs again when upstream's record says this version is installed, though the driver is gone.
#   powershell -ExecutionPolicy Bypass -File install.ps1 finish
#       after upstream's installer said "verified": the fan back on the board's own curve, the list of programs that
#       used the GPU switched off for the person who runs this, upstream's pre-boot stage deleted from the EFI
#       partition, and the checks of "status". Upstream's installer drops -SkipEfiStage across its restarts, so before
#       tester.39v3 the stage comes back with every install. Only bc250-stage.efi and bc250-stage.json are deleted
#       there, and the installer's copy efi\bc250-stage.efi in upstream's folder.
param([Parameter(Position=0)][string]$Action = '', [string]$Package = '', [switch]$DryRun, [switch]$Repair)
$ErrorActionPreference = 'Stop'
$Root = Join-Path $env:ProgramFiles 'amdgpu-wddm'
$Cli = Join-Path $Root 'tools\bc250kmd_cli.exe'
$ControlKey = 'HKCU:\Software\amdgpu-wddm\Control'
$Reviewed = Join-Path $PSScriptRoot 'reviewed.txt'
$Kinds = @('parameter', 'file', 'task')

function Assert-Admin {
  $me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'run this in an administrator PowerShell' }
}
function Invoke-Cli { param([string[]]$a) if (Test-Path $Cli) { (& $Cli @a 2>&1 | ForEach-Object { "$_" }) } else { 'bc250kmd_cli.exe is not installed' } }
# Upstream's parts as lines "<kind> <name>": the parameters of its installer (read from the installed copy, never
# run), every file in its folder, its scheduled tasks.
function Get-UpstreamParts {
  $out = @()
  $f = Join-Path $Root 'installer\install.ps1'
  if (Test-Path $f) { $e = $null; $ast = [System.Management.Automation.Language.Parser]::ParseFile($f, [ref]$null, [ref]$e)
    if ($ast.ParamBlock) { $out += @($ast.ParamBlock.Parameters | ForEach-Object { "parameter $($_.Name.VariablePath.UserPath)" }) } }
  if (Test-Path $Root) { $out += @(Get-ChildItem $Root -Recurse -File | ForEach-Object { 'file ' + $_.FullName.Substring($Root.Length + 1).Replace('\', '/') }) }
  $out += @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $_.TaskName -like 'amdgpu-wddm*' } | ForEach-Object { "task $($_.TaskName)" })
  @($out | Sort-Object -Unique)
}
function Read-Reviewed { if (Test-Path $Reviewed) { @(Get-Content $Reviewed | Where-Object { $_ -and $_ -notmatch '^#' }) } else { @() } }
# Mounts the EFI partition on a free letter, runs $Do with that letter and unmounts it. Returns $Do's output, or a
# line that says why it could not.
function Invoke-Esp { param([scriptblock]$Do)
  $letter = @('S', 'T', 'U', 'V', 'W', 'R', 'Q') | Where-Object { -not (Test-Path "${_}:\") } | Select-Object -First 1
  if (-not $letter) { '  not done: no free drive letter'; return }
  $o = & mountvol "${letter}:" /s 2>&1; if ($LASTEXITCODE -ne 0) { "  not done: mounting the EFI partition failed: $o"; return }
  try { & $Do $letter } finally { & mountvol "${letter}:" /d | Out-Null }
}
# Returns the number of parts that are new since the review, and of upstream's pre-boot stage files.
function Show-Review {
  $bad = 0; $have = Get-UpstreamParts; $known = Read-Reviewed
  "== upstream's parts against reviewed.txt"
  foreach ($k in $Kinds) {
    $h = @($have | Where-Object { $_ -like "$k *" }); $r = @($known | Where-Object { $_ -like "$k *" })
    if (-not $r.Count) { "  ${k}s: none reviewed yet, $($h.Count) there now"; continue }
    $new = @($h | Where-Object { $r -notcontains $_ }); $gone = @($r | Where-Object { $h -notcontains $_ })
    "  ${k}s: $($h.Count) there, $($new.Count) new, $($gone.Count) gone since the review"
    foreach ($n in $new) { "  NEW, not reviewed: $($n.Substring($k.Length + 1))" }; $bad += $new.Count
    foreach ($g in $gone) { "  gone: $($g.Substring($k.Length + 1))" }
  }
  "== upstream's pre-boot stage on the EFI partition"
  $me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { '  not checked: that needs an administrator'; return $bad }
  $lines = @(Invoke-Esp {
    param($l)
    $stage = @(Get-ChildItem "${l}:\EFI\bc250" -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'bc250-stage*' -or $_.Name -eq 'tpm' })
    if ($stage.Count) { foreach ($s in $stage) { "  PRESENT: \EFI\bc250\$($s.Name)" } } else { '  none' }
  })
  $lines; $bad += @($lines | Where-Object { $_ -like '  PRESENT:*' }).Count
  $bad
}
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
  "== list of programs that used the GPU, for the user who runs this"
  $v = (Get-ItemProperty $ControlKey -Name RecordRecentLaunches -ErrorAction SilentlyContinue).RecordRecentLaunches
  "  RecordRecentLaunches: " + $(if ($null -eq $v) { 'not set (the drivers then keep the list)' } else { $v })
  $f = Join-Path $env:LOCALAPPDATA 'amdgpu-wddm\recent-launches.txt'; "  %LOCALAPPDATA%\amdgpu-wddm\recent-launches.txt: " + $(if (Test-Path $f) { 'present' } else { 'absent' })
  $review = @(Show-Review); $review | Select-Object -SkipLast 1; $bad += [int]$review[-1]
  "== not as it should be: $bad"
}

switch ($Action) {
'status' { Show-Status }
'review' {
  if (-not (Test-Path (Join-Path $Root 'installer\install.ps1'))) { throw "upstream is not installed, so there is nothing to review. reviewed.txt is unchanged." }
  $lines = @('# SPDX-License-Identifier: GPL-3.0-or-later',
             "# Upstream's parts as reviewed, written by install.ps1 review. One part a line: parameter, file or task.",
             "# install.ps1 status names every part that is not in this list.") + @(Get-UpstreamParts)
  [IO.File]::WriteAllText($Reviewed, ($lines -join "`n") + "`n")
  "wrote $($lines.Count - 3) parts to reviewed.txt. Read the difference in git before keeping it."
}
'remove' {
  Assert-Admin
  $un = Join-Path $Root 'uninstall.cmd'; if (-not (Test-Path $un)) { throw "$un is missing: nothing of upstream's is installed here" }
  "running upstream's uninstaller. Test signing stays on."
  & cmd /c "`"$un`" -KeepTestSigning"; $code = $LASTEXITCODE; "uninstaller ended with code $code"
  if ($code -ne 0) {
    "Upstream's uninstaller reported an error, so the removal is not finished. Read its error above before you restart."
    "Its pre-boot stage may still be on the EFI partition: status as an administrator lists it."
  } else { "Restart the board now. Then: install.ps1 install -Package <folder>" }
}
'install' {
  Assert-Admin
  $cmd = Join-Path $Package 'files\install.cmd'; if (-not $Package -or -not (Test-Path $cmd)) { throw "-Package must name the unpacked release: '$cmd' is missing" }
  if ((Test-Path $Root) -and -not $DryRun) { throw "$Root exists. A clean install starts with 'install.ps1 remove' and the restart after it." }
  # -SkipEfiStage only where the release's installer knows it: tester.38 has no pre-boot stage and refuses the switch.
  # -NoEfiStage likewise: from tester.39v3 on, the installer sets up its pre-boot stage and Custom Kernel Signers by
  # default. It keeps -NoEfiStage across its restarts and drops -SkipEfiStage (common.ps1, InstallSwitches).
  $e = $null; $ast = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $Package 'files\installer\install.ps1'), [ref]$null, [ref]$e)
  $known = @(if ($ast.ParamBlock) { $ast.ParamBlock.Parameters | ForEach-Object { $_.Name.VariablePath.UserPath } })
  $sw = '-Console -NoControlApp -NoWallpaper -NoBootLogo -NoComponents -NoModels' + $(if ($known -contains 'SkipEfiStage') { ' -SkipEfiStage' } else { '' }) + $(if ($known -contains 'NoEfiStage') { ' -NoEfiStage' } else { '' }) + $(if ($Repair) { ' -Repair' } else { '' }) + $(if ($DryRun) { ' -DryRun' } else { '' })
  "running upstream's installer: install.cmd $sw"
  "It restarts the board and goes on by itself at the next logon at the board. When it says 'verified': install.ps1 finish"
  & cmd /c "`"$cmd`" $sw"; "installer ended with code $LASTEXITCODE"
}
'finish' {
  Assert-Admin
  if (-not (Test-Path $Cli)) { throw "$Cli is missing: the driver is not installed" }
  "fan: back to the board's own curve, and stored (the driver's own fan control off)"
  Invoke-Cli @('fan', 'auto', 'store') | ForEach-Object { "  $_" }
  "list of programs that used the GPU: off for the user who runs this, and the list so far deleted"
  New-Item -Path $ControlKey -Force | Out-Null
  Set-ItemProperty -Path $ControlKey -Name RecordRecentLaunches -Value 0 -Type DWord
  $f = Join-Path $env:LOCALAPPDATA 'amdgpu-wddm\recent-launches.txt'; if (Test-Path $f) { Remove-Item $f -Force }
  "upstream's pre-boot stage: deleted from the EFI partition (the installer drops -SkipEfiStage across its restarts)"
  Invoke-Esp {
    param($l)
    foreach ($n in 'bc250-stage.efi', 'bc250-stage.json') {
      $p = "${l}:\EFI\bc250\$n"
      if (Test-Path $p) { Remove-Item $p -Force; "  deleted: \EFI\bc250\$n" } else { "  not there: \EFI\bc250\$n" }
    }
  }
  $copy = Join-Path $Root 'efi\bc250-stage.efi'
  if (Test-Path $copy) { Remove-Item $copy -Force; "  deleted: $copy" } else { "  not there: $copy" }
  $dir = Join-Path $Root 'efi'; if ((Test-Path $dir) -and -not @(Get-ChildItem $dir -Force).Count) { Remove-Item $dir -Force; "  deleted the empty folder $dir" }
  Show-Status
}
default { Get-Content $MyInvocation.MyCommand.Path -TotalCount 29 | Select-Object -Skip 1; exit 1 }
}
