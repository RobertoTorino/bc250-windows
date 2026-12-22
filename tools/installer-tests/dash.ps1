# SPDX-License-Identifier: GPL-3.0-or-later
# Exercise dev\dash\install.ps1, Nexus Dashboard for Windows: the Start-menu entry and Desktop shortcut that start
# run.ps1 in the checkout (nothing copied), the icon, again without the Desktop shortcut, the refusals, uninstall
# (the settings and the logs kept), --purge and an uninstall with nothing installed. The user's folders are a temp folder's, as in portal.ps1.
# The install makes the dev venv the app runs with (tools\dev-venv.ps1), once, and stops without a shortcut when that
# fails. The venv is a stand-in in the temp folder (BC250_DEV_VENV_DIR), never the checkout's own: a py on PATH makes
# it with a pip and a PyQt6 that only answer.
#
#   powershell -ExecutionPolicy Bypass -File tools\installer-tests\dash.ps1
$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$App = Join-Path $Repo 'dev\dash'
$T = Join-Path ([IO.Path]::GetTempPath()) 'bc250-windows-dashboard-installer'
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
$Menu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Nexus Dashboard for Windows.lnk'
$Desk = Join-Path $env:BC250_DESKTOP_DIR 'Nexus Dashboard for Windows.lnk'
$DataDir = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\nexus-dashboard-windows'
$Icon = Join-Path $DataDir 'nexus-dashboard-windows.ico'
$Settings = Join-Path $env:APPDATA 'bc250-windows-suite\nexus-dashboard-windows.ini'
$Log = Join-Path $DataDir 'apps\nrt.log'
$Installer = Join-Path $App 'install.ps1'
$Venv = Join-Path $T 'dev-venv'
$env:BC250_DEV_VENV_DIR = $Venv

# A py that makes a stand-in venv: a real one without pip, with a pip that writes what it was asked and exits with
# $code, and a PyQt6 that imports. Everything else goes to the real Python.
$RealPython = (Get-Command py.exe -ErrorAction SilentlyContinue).Source
if (-not $RealPython) { $RealPython = (Get-Command python.exe).Source }
function New-Py($folder, $code) {
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    Set-Content -LiteralPath (Join-Path $folder 'py.cmd') -Encoding ascii -Value @(
        '@echo off', "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"%~dp0py.ps1`" %*", 'exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $folder 'py.ps1') -Encoding ascii -Value @"
if (`$args.Count -eq 3 -and `$args[0] -eq '-m' -and `$args[1] -eq 'venv') {
    & '$RealPython' -m venv --without-pip `$args[2]
    if (`$LASTEXITCODE -ne 0) { exit `$LASTEXITCODE }
    `$site = Join-Path `$args[2] 'Lib\site-packages'
    New-Item -ItemType Directory -Force -Path (Join-Path `$site 'pip'), (Join-Path `$site 'PyQt6') | Out-Null
    foreach (`$name in 'pip\__init__.py', 'PyQt6\__init__.py', 'PyQt6\QtWidgets.py') { Set-Content -LiteralPath (Join-Path `$site `$name) -Value '' }
    Set-Content -LiteralPath (Join-Path `$site 'pip\__main__.py') -Value @(
        'import sys', "open(r'$T\pip.log', 'a').write(' '.join(sys.argv[1:]) + '\n')", 'raise SystemExit($code)')
    exit 0
}
& '$RealPython' @args
exit `$LASTEXITCODE
"@
}
New-Py (Join-Path $T 'py') 0
New-Py (Join-Path $T 'broken') 1
$Path = $env:PATH
$env:PATH = "$(Join-Path $T 'py');$Path"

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
    $png = [IO.File]::ReadAllBytes((Join-Path $App 'images\nexus-dashboard-128.png'))
    $b.Length -eq $png.Length + 22 -and $b[2] -eq 1 -and $b[4] -eq 1 -and $b[22] -eq 0x89 -and $b[23] -eq 0x50
}
Check 'the shortcuts use it' { (Link $Menu).IconLocation -eq "$Icon,0" }
Check 'nothing copied from the checkout' { -not (Get-ChildItem -Recurse -LiteralPath $env:LOCALAPPDATA -Filter *.py) }
Check "the dev venv is made, with the checkout's requirements" {
    (Test-Path (Join-Path $Venv 'Scripts\python.exe')) -and (Log 'log1') -match [regex]::Escape("Creating the dev venv in $Venv") -and
    (Log 'log1') -match 'The dev venv is ready' -and (Get-Content -Raw (Join-Path $T 'pip.log')) -match [regex]::Escape("-r $Repo\requirements-dev.txt")
}
Check 'what the Start-menu entry starts takes its arguments' {
    $script = (Link $Menu).Arguments -replace '^.*-File "([^"]+)"$', '$1'
    $help = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $script --help
    $LASTEXITCODE -eq 0 -and ($help -join "`n") -match 'run\.ps1 +# open the window'
}

Write-Host '== 1b. again: the venv stays'
$rc = Run 'log1b' @()
Check 'exit 0' { $rc -eq 0 }
Check 'a dev venv that works is left alone' { (Log 'log1b') -notmatch 'Creating the dev venv' }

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
Check '--help shows the usage' { $rc -eq 0 -and (Log 'log3') -match '(?m)^Installs Nexus Dashboard for Windows' -and (Log 'log3') -match '--uninstall --purge' }

Write-Host '== 3c. a dev venv that cannot be filled: nothing of it stays and nothing is installed'
Run 'log3c0' @('--uninstall') | Out-Null
Remove-Item -LiteralPath $Venv -Recurse -Force
$env:PATH = "$(Join-Path $T 'broken');$Path"
$rc = Run 'log3c' @()
$env:PATH = "$(Join-Path $T 'py');$Path"
Check 'the install stops' { $rc -ne 0 -and (Log 'log3c') -match 'could not be filled' }
Check 'no half venv and no shortcut' { -not (Test-Path $Venv) -and -not (Test-Path $Menu) -and -not (Test-Path $Desk) }
$rc = Run 'log3d' @()
Check 'the next install makes it' { $rc -eq 0 -and (Test-Path (Join-Path $Venv 'Scripts\python.exe')) -and (Test-Path $Menu) }

Write-Host '== 4. uninstall keeps the settings and the logs'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Settings), (Split-Path -Parent $Log) | Out-Null
Set-Content -LiteralPath $Settings -Value '[General]' -Encoding ascii
Set-Content -LiteralPath $Log -Value 'a log' -Encoding ascii
$rc = Run 'log4' @('--uninstall')
Check 'exit 0' { $rc -eq 0 }
Check 'shortcuts and icon gone' { -not (Test-Path $Menu) -and -not (Test-Path $Desk) -and -not (Test-Path $Icon) }
Check 'settings and logs kept, the checkout untouched' { (Test-Path $Settings) -and (Test-Path $Log) -and (Test-Path (Join-Path $App 'run.ps1')) }

Write-Host '== 5. reinstall, then uninstall --purge'
$rc = Run 'log5' @()
if ($rc -eq 0) { $rc = Run 'log5b' @('--uninstall', '--purge') }
Check 'exit 0' { $rc -eq 0 }
Check 'settings and logs removed, the empty suite folders too' { -not (Test-Path $Settings) -and -not (Test-Path $DataDir) -and -not (Test-Path (Join-Path $env:LOCALAPPDATA 'bc250-windows-suite')) -and -not (Test-Path (Join-Path $env:APPDATA 'bc250-windows-suite')) }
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
