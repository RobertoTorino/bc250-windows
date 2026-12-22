# SPDX-License-Identifier: GPL-3.0-or-later
# Exercise dev\sounds\install.ps1, Nexus Sound Lab: the Start-menu entry and Desktop shortcut that start run.ps1 in the
# checkout (nothing copied), the icon, again without the Desktop shortcut, the refusals, uninstall (the settings and sounds it played
# kept), --purge, and an uninstall with nothing installed. The user's folders are a temp folder's, as in dash.ps1.
#
#   powershell -ExecutionPolicy Bypass -File tools\installer-tests\sounds.ps1
$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$App = Join-Path $Repo 'dev\sounds'
$T = Join-Path ([IO.Path]::GetTempPath()) 'bc250-windows-sounds-installer'
if (Test-Path -LiteralPath $T) { Remove-Item -LiteralPath $T -Recurse -Force }
New-Item -ItemType Directory -Path $T | Out-Null
$script:fail = 0
function Check($label, [scriptblock]$test) {
    if (& $test) { Write-Host "  ok   $label" } else { Write-Host "  FAIL $label"; $script:fail = 1 }
}

$env:LOCALAPPDATA = Join-Path $T 'local'
$env:APPDATA = Join-Path $T 'roaming'
$env:BC250_DESKTOP_DIR = Join-Path $T 'desktop'
$env:BC250_ELEVATED = '0'
$env:PYTHON = 'python'            # the interpreter is the test's own: tools\dev-venv.ps1 makes no venv (dash.ps1 tests it)
$Menu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Nexus Sound Lab.lnk'
$Desk = Join-Path $env:BC250_DESKTOP_DIR 'Nexus Sound Lab.lnk'
$DataDir = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\nexus-sound-lab'
$Icon = Join-Path $DataDir 'nexus-sound-lab.ico'
$Settings = Join-Path $env:APPDATA 'bc250-windows-suite\nexus-sound-lab.ini'
$Data = Join-Path $DataDir 'play\kept.txt'                   # the sounds it played
$Installer = Join-Path $App 'install.ps1'

function Run($log, [string[]]$options) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $Installer @options *> (Join-Path $T $log)
    return $LASTEXITCODE
}
function Log($log) { Get-Content -Raw -LiteralPath (Join-Path $T $log) }
function Link($path) { (New-Object -ComObject WScript.Shell).CreateShortcut($path) }

Write-Host '== 1. install'
$rc = Run 'log1' @()
Check 'exit 0' { $rc -eq 0 }
Check 'Start-menu entry starts run.ps1 of this checkout, hidden' {
    $l = Link $Menu
    (Test-Path $Menu) -and $l.TargetPath -like '*\powershell.exe' -and $l.Arguments -like "*-WindowStyle Hidden*-File `"$App\run.ps1`"" -and $l.WorkingDirectory -eq $App
}
Check 'Desktop shortcut' { (Test-Path $Desk) -and (Link $Desk).Arguments -eq (Link $Menu).Arguments }
Check 'the icon: an .ico around the 128 px PNG' {
    $b = [IO.File]::ReadAllBytes($Icon)
    $png = [IO.File]::ReadAllBytes((Join-Path $App 'images\nexus-sound-lab-128.png'))
    $b.Length -eq $png.Length + 22 -and $b[2] -eq 1 -and $b[4] -eq 1 -and $b[22] -eq 0x89 -and $b[23] -eq 0x50
}
Check 'the shortcuts use it' { (Link $Menu).IconLocation -eq "$Icon,0" }
Check 'nothing copied from the checkout' { -not (Get-ChildItem -Recurse -LiteralPath $env:LOCALAPPDATA -Filter *.py) }
Check 'nothing written but the icon and the Start-menu entry' {       # Windows keeps its own caches in a Microsoft folder
    $local = @(Get-ChildItem -Recurse -File -LiteralPath $env:LOCALAPPDATA | Where-Object { $_.FullName -notlike "$env:LOCALAPPDATA\Microsoft\*" })
    $roaming = @(Get-ChildItem -Recurse -File -LiteralPath $env:APPDATA)
    ($local.FullName -join ',') -eq $Icon -and ($roaming.FullName -join ',') -eq $Menu
}
Check 'what the Start-menu entry starts takes its arguments' {
    $script = (Link $Menu).Arguments -replace '^.*-File "([^"]+)"$', '$1'
    $help = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $script --help
    $LASTEXITCODE -eq 0 -and ($help -join "`n") -match 'run\.ps1 +# open the window'
}

Write-Host '== 2. again without the Desktop shortcut'
$rc = Run 'log2' @('--no-desktop-shortcut')
Check 'exit 0' { $rc -eq 0 }
Check 'Desktop shortcut removed, Start-menu entry kept' { -not (Test-Path $Desk) -and (Test-Path $Menu) }

Write-Host '== 3. refusals'
$env:BC250_ELEVATED = '1'
$rc = Run 'log3' @()
$env:BC250_ELEVATED = '0'
Check 'administrator refused' { $rc -ne 0 -and (Log 'log3') -match 'not as administrator' }
$rc = Run 'log3' @('--purge')
Check '--purge alone refused' { $rc -ne 0 -and (Log 'log3') -match 'only goes with --uninstall' }
$rc = Run 'log3' @('--bogus')
Check 'unknown option refused' { $rc -ne 0 -and (Log 'log3') -match 'Unknown option: --bogus' }
$rc = Run 'log3' @('--help')
Check '--help shows the usage' { $rc -eq 0 -and (Log 'log3') -match '(?m)^Installs Nexus Sound Lab ' -and (Log 'log3') -match '--uninstall --purge' }

Write-Host '== 4. uninstall keeps the settings and sounds it played'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Settings), (Split-Path -Parent $Data) | Out-Null
Set-Content -LiteralPath $Settings -Value '[General]' -Encoding ascii
Set-Content -LiteralPath $Data -Value 'kept' -Encoding ascii
$rc = Run 'log4' @('--uninstall')
Check 'exit 0' { $rc -eq 0 }
Check 'shortcuts and icon gone' { -not (Test-Path $Menu) -and -not (Test-Path $Desk) -and -not (Test-Path $Icon) }
Check 'the settings and sounds it played kept, the checkout untouched' { (Test-Path $Settings) -and (Test-Path $Data) -and (Test-Path (Join-Path $App 'run.ps1')) }

Write-Host '== 5. reinstall, then uninstall --purge'
$rc = Run 'log5' @()
if ($rc -eq 0) { $rc = Run 'log5b' @('--uninstall', '--purge') }
Check 'exit 0' { $rc -eq 0 }
Check 'the settings and sounds it played removed, the empty folders too' { -not (Test-Path $Settings) -and -not (Test-Path $DataDir) -and -not (Test-Path (Join-Path $env:LOCALAPPDATA 'bc250-windows-suite')) -and -not (Test-Path (Join-Path $env:APPDATA 'bc250-windows-suite')) }
Check 'the checkout untouched' { Test-Path (Join-Path $App 'install.ps1') }

Write-Host '== 6. uninstall with nothing installed'
$rc = Run 'log6' @('--uninstall', '--purge')
Check 'exit 0, one line: not installed' { $rc -eq 0 -and @(Get-Content -LiteralPath (Join-Path $T 'log6')).Count -eq 1 -and (Log 'log6') -match 'is not installed: nothing to remove\.' }

if ($script:fail -eq 0) {
    Write-Host 'ALL OK'
} else {
    Get-ChildItem -LiteralPath $T -Filter 'log*' | ForEach-Object { Write-Host "--- $($_.Name)"; Get-Content -LiteralPath $_.FullName | Write-Host }
}
exit $script:fail
