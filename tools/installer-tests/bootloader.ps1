# SPDX-License-Identifier: GPL-3.0-or-later
# Exercise apps/bootloader/install.ps1: install from a release folder, an update without the Desktop shortcut, the
# refusals (administrator, --purge alone, an unknown option, the checkout without a built program), uninstall
# (settings and log kept) and --purge. The user's folders are a temp folder's: LOCALAPPDATA, APPDATA and the
# Desktop (BC250_DESKTOP_DIR); BC250_ELEVATED stands in for the administrator check, since CI's runner is one. Also a
# program running from the folder, which is refused with nothing changed, and an install by hand from a download
# (the download removed on a yes). And an installed Win Persistent ACPI, the app this one replaces: uninstalled by the
# install, refused with nothing changed while it is open, its settings kept until --purge.
#
#   powershell -ExecutionPolicy Bypass -File tools\installer-tests\bootloader.ps1
#   ... bootloader.ps1 -Release dist\win-bootloader-v0.1.0.zip     # the built release instead of a stand-in program
param([string]$Release = '')
$ErrorActionPreference = 'Stop'
$Suite = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$T = Join-Path ([IO.Path]::GetTempPath()) 'win-efi-bootloader-installer'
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
$AppId = 'win-efi-bootloader'
$Exe = 'EFI-Bootloader.exe'
$AppHome = Join-Path $env:LOCALAPPDATA "bc250-windows-suite\$AppId"
$A = Join-Path $AppHome 'app'
$Ini = Join-Path $env:APPDATA "bc250-windows-suite\$AppId.ini"
$MenuDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\BC250 Windows Suite'
$Menu = Join-Path $MenuDir 'EFI Bootloader.lnk'
$Desk = Join-Path $env:BC250_DESKTOP_DIR 'EFI Bootloader.lnk'

# The release folder: the built one, or a stand-in with the same layout (a program\ with the exe and _internal\).
if ($Release) {
    Expand-Archive -LiteralPath $Release -DestinationPath (Join-Path $T 'release')
    $R = (Get-ChildItem -LiteralPath (Join-Path $T 'release') -Directory | Select-Object -First 1).FullName
} else {
    $R = Join-Path $T 'release\win-bootloader-v0.0.0'
    New-Item -ItemType Directory -Force -Path (Join-Path $R 'program\_internal') | Out-Null
    Set-Content -LiteralPath (Join-Path $R "program\$Exe") -Value 'stand-in' -Encoding ascii
    Set-Content -LiteralPath (Join-Path $R 'program\_internal\marker.txt') -Value 'marker' -Encoding ascii
    Copy-Item -LiteralPath (Join-Path $Suite 'apps\bootloader\install.ps1'), (Join-Path $Suite 'apps\bootloader\LICENSE') -Destination $R
}
$Installer = Join-Path $R 'install.ps1'

function Run($log, [string[]]$options, $installer = $Installer) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer @options *> (Join-Path $T $log)
    return $LASTEXITCODE
}
function Log($log) { Get-Content -Raw -LiteralPath (Join-Path $T $log) }
function Target($link) { (New-Object -ComObject WScript.Shell).CreateShortcut($link).TargetPath }

Write-Host '== 1. install from the release folder'
$rc = Run 'log1' @()
Check 'exit 0' { $rc -eq 0 }
Check 'program copied with its _internal folder' { (Test-Path (Join-Path $A $Exe)) -and (Test-Path (Join-Path $A '_internal')) }
Check 'LICENSE copied, install.ps1 not' { (Test-Path (Join-Path $A 'LICENSE')) -and -not (Test-Path (Join-Path $A 'install.ps1')) }
Check 'Start-menu entry starts the installed exe' { (Test-Path $Menu) -and ((Target $Menu) -eq (Join-Path $A $Exe)) }
Check 'Desktop shortcut' { (Test-Path $Desk) -and ((Target $Desk) -eq (Join-Path $A $Exe)) }
Check 'says the install changed nothing on the board' { (Log 'log1') -match 'changed nothing on the board' }

Write-Host '== 2. update without the Desktop shortcut'
Set-Content -LiteralPath (Join-Path $A 'stale.txt') -Value 'from an older release' -Encoding ascii
$rc = Run 'log2' @('--no-desktop-shortcut')
Check 'exit 0' { $rc -eq 0 }
Check 'the old program replaced, nothing left over' { -not (Test-Path (Join-Path $A 'stale.txt')) -and -not (Test-Path "$A.new") }
Check 'Desktop shortcut removed, Start-menu entry kept' { -not (Test-Path $Desk) -and (Test-Path $Menu) }

Write-Host '== 2b. a program running from the folder is not replaced'
Copy-Item -LiteralPath (Join-Path $env:WINDIR 'System32\PING.EXE') -Destination (Join-Path $A 'running.exe')
$running = Start-Process (Join-Path $A 'running.exe') -ArgumentList '-n', '60', '127.0.0.1' -WindowStyle Hidden -PassThru
Start-Sleep -Milliseconds 800
$rc = Run 'log2b' @('--no-desktop-shortcut')
Stop-Process -Id $running.Id -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 500
Check 'refused: close it first' { $rc -ne 0 -and (Log 'log2b') -match 'close .* first' }
Check 'the installed program untouched' { (Test-Path (Join-Path $A $Exe)) -and (Test-Path (Join-Path $A 'running.exe')) -and -not (Test-Path "$A.new") }
Remove-Item -LiteralPath (Join-Path $A 'running.exe') -Force

Write-Host '== 3. refusals'
$env:BC250_ELEVATED = '1'
$rc = Run 'log3' @()
$env:BC250_ELEVATED = '0'
Check 'administrator refused' { $rc -ne 0 -and (Log 'log3') -match 'not as administrator' }
$rc = Run 'log3' @('--purge')
Check '--purge alone refused' { $rc -ne 0 -and (Log 'log3') -match 'only goes with --uninstall' }
$rc = Run 'log3' @('--bogus')
Check 'unknown option refused' { $rc -ne 0 -and (Log 'log3') -match 'Unknown option: --bogus' }
$rc = Run 'log3' @() (Join-Path $Suite 'apps\bootloader\install.ps1')
Check 'the checkout has no program to install' { $rc -ne 0 -and (Log 'log3') -match 'No program' }
$rc = Run 'log3' @('--help')
Check '--help shows the usage' { $rc -eq 0 -and (Log 'log3') -match '(?m)^Installs EFI Bootloader' -and (Log 'log3') -match '--uninstall --purge' }
Check 'the installed app untouched' { Test-Path (Join-Path $A $Exe) }

Write-Host '== 4. uninstall keeps the settings and the log'
New-Item -ItemType Directory -Force -Path $AppHome, (Split-Path -Parent $Ini) | Out-Null
Set-Content -LiteralPath $Ini, (Join-Path $AppHome "$AppId.log") -Value 'x' -Encoding ascii
$rc = Run 'log4' @('--uninstall')
Check 'exit 0' { $rc -eq 0 }
Check 'app gone' { -not (Test-Path $A) }
Check 'Start-menu entry and its folder gone' { -not (Test-Path $Menu) -and -not (Test-Path $MenuDir) }
Check 'settings and log kept' { (Test-Path $Ini) -and (Test-Path (Join-Path $AppHome "$AppId.log")) }

Write-Host '== 5. reinstall, then uninstall --purge'
$rc = Run 'log5' @()
if ($rc -eq 0) { $rc = Run 'log5b' @('--uninstall', '--purge') }
Check 'exit 0' { $rc -eq 0 }
Check 'Desktop shortcut removed' { -not (Test-Path $Desk) }
Check 'settings and log removed' { -not (Test-Path $Ini) -and -not (Test-Path $AppHome) }
Check 'the empty suite folders removed' { -not (Test-Path (Join-Path $env:LOCALAPPDATA 'bc250-windows-suite')) -and -not (Test-Path (Join-Path $env:APPDATA 'bc250-windows-suite')) }

Write-Host '== 6. installed by hand from a download: the download removed on a yes, kept on a no'
$Dl = Join-Path $T 'downloads'
$Tag = Split-Path -Leaf $R
New-Item -ItemType Directory -Force -Path $Dl | Out-Null
Copy-Item -LiteralPath $R -Destination $Dl -Recurse
Set-Content -LiteralPath (Join-Path $Dl "$Tag.zip") -Value 'the zip' -Encoding ascii
Set-Content -LiteralPath (Join-Path $Dl 'SHA256SUMS') -Value "abc  $Tag.zip" -Encoding ascii
$env:BC250_REMOVE_DOWNLOAD = 'n'
$rc = Run 'log6' @() (Join-Path $Dl "$Tag\install.ps1")
Check 'exit 0, the download kept on a no' { $rc -eq 0 -and (Test-Path (Join-Path $Dl "$Tag.zip")) -and (Test-Path (Join-Path $Dl $Tag)) }
$env:BC250_REMOVE_DOWNLOAD = 'y'
$rc = Run 'log6b' @() (Join-Path $Dl "$Tag\install.ps1")
$env:BC250_REMOVE_DOWNLOAD = ''
Check 'exit 0, installed' { $rc -eq 0 -and (Test-Path (Join-Path $A $Exe)) }
Check 'the zip, its SHA256SUMS and the unpacked folder removed' { -not (Test-Path (Join-Path $Dl "$Tag.zip")) -and -not (Test-Path (Join-Path $Dl 'SHA256SUMS')) -and -not (Test-Path (Join-Path $Dl $Tag)) }

Write-Host '== 7. an installed Win Persistent ACPI is uninstalled'
$OldHome = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\win-persistent-acpi'
$OldApp = Join-Path $OldHome 'app'
$OldIni = Join-Path $env:APPDATA 'bc250-windows-suite\win-persistent-acpi.ini'
$OldMenu = Join-Path $MenuDir 'Win Persistent ACPI.lnk'
$OldDesk = Join-Path $env:BC250_DESKTOP_DIR 'Win Persistent ACPI.lnk'
$rc = Run 'log7' @('--uninstall')
New-Item -ItemType Directory -Force -Path $OldApp, $MenuDir, $env:BC250_DESKTOP_DIR, (Split-Path -Parent $OldIni) | Out-Null
Copy-Item -LiteralPath (Join-Path $env:WINDIR 'System32\PING.EXE') -Destination (Join-Path $OldApp 'Win-Persistent-ACPI.exe')
Set-Content -LiteralPath $OldIni, $OldMenu, $OldDesk -Value 'x' -Encoding ascii
$running = Start-Process (Join-Path $OldApp 'Win-Persistent-ACPI.exe') -ArgumentList '-n', '60', '127.0.0.1' -WindowStyle Hidden -PassThru
Start-Sleep -Milliseconds 800
$rc = Run 'log7' @()
Stop-Process -Id $running.Id -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 500
Check 'refused while the old app is open' { $rc -ne 0 -and (Log 'log7') -match 'Close Win Persistent ACPI first' }
Check 'nothing changed by the refusal' { (Test-Path $OldApp) -and (Test-Path $OldMenu) -and (Test-Path $OldDesk) -and -not (Test-Path $A) }
$rc = Run 'log7b' @()
Check 'exit 0, the new app installed' { $rc -eq 0 -and (Test-Path (Join-Path $A $Exe)) -and (Test-Path $Menu) }
Check 'the old program and its shortcuts gone' { -not (Test-Path $OldHome) -and -not (Test-Path $OldMenu) -and -not (Test-Path $OldDesk) }
Check 'the old settings kept' { Test-Path $OldIni }
$rc = Run 'log7c' @()
Check 'an update says nothing of the old app' { $rc -eq 0 -and (Log 'log7c') -notmatch 'Persistent' }
$rc = Run 'log7d' @('--uninstall', '--purge')
Check '--purge removes the old settings too' { $rc -eq 0 -and -not (Test-Path $OldIni) }

if ($script:fail -eq 0) {
    Write-Host 'ALL OK'
} else {
    Get-ChildItem -LiteralPath $T -Filter 'log*' | ForEach-Object { Write-Host "--- $($_.Name)"; Get-Content -LiteralPath $_.FullName | Write-Host }
}
exit $script:fail
