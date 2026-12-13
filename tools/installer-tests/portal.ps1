# SPDX-License-Identifier: GPL-3.0-or-later
# Exercise portal/install.ps1 on Windows: install from a release folder, an update without the Desktop shortcut
# (build.sha256 from the zip beside the folder), an update while a window has the program folder as its working
# directory, a program running from it (refused, nothing changed), the refusals (administrator, --purge alone, an
# unknown option, the checkout without a built program), uninstall (the apps the portal installed named; settings
# and state kept), --uninstall --purge, and the required apps bundled in the release (each through its own
# installer, kept in releases\ and named in installed.json; one that fails stops the install). The user's folders are a temp folder's: LOCALAPPDATA, APPDATA and the
# Desktop (BC250_DESKTOP_DIR); BC250_ELEVATED stands in for the administrator check, since CI's runner is one.
#
#   powershell -ExecutionPolicy Bypass -File tools\installer-tests\portal.ps1
#   ... portal.ps1 -Release dist\win-portal-v0.1.0.zip   # the built release instead of a stand-in
param([string]$Release = '')
$ErrorActionPreference = 'Stop'
$Suite = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$T = Join-Path ([IO.Path]::GetTempPath()) 'bc250-windows-portal-installer'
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
$Exe = 'Windows-Suite.exe'
$SuiteHome = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite'
$PortalHome = Join-Path $SuiteHome 'portal'
$A = Join-Path $PortalHome 'app'
$Records = Join-Path $PortalHome 'installed.json'
$Ini = Join-Path $env:APPDATA 'bc250-windows-suite\bc250-windows-suite-portal.ini'
$MenuDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\BC250 Windows Suite'
$Menu = Join-Path $MenuDir 'BC250 Windows Suite.lnk'
$Desk = Join-Path $env:BC250_DESKTOP_DIR 'BC250 Windows Suite.lnk'

# The release folder: the built one, or a stand-in with the same layout: program\ with the exe and _internal\.
if ($Release) {
    Expand-Archive -LiteralPath $Release -DestinationPath (Join-Path $T 'release')
    $R = (Get-ChildItem -LiteralPath (Join-Path $T 'release') -Directory | Select-Object -First 1).FullName
    # Its required apps are checked in part 6; parts 1 to 5 test the portal alone.
    $RealBundled = Join-Path $R 'bundled'
    if (Test-Path -LiteralPath $RealBundled) { Move-Item -LiteralPath $RealBundled -Destination (Join-Path $T 'bundled-real') }
} else {
    $R = Join-Path $T 'release\win-portal-v0.0.0'
    New-Item -ItemType Directory -Force -Path (Join-Path $R 'program\_internal') | Out-Null
    Set-Content -LiteralPath (Join-Path $R "program\$Exe") -Value 'stand-in' -Encoding ascii
    Set-Content -LiteralPath (Join-Path $R 'program\_internal\marker.txt') -Value 'marker' -Encoding ascii
    Copy-Item -LiteralPath (Join-Path $Suite 'portal\install.ps1'), (Join-Path $Suite 'portal\LICENSE') -Destination $R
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
Check 'Start-menu entry in the suite''s folder starts the installed exe' { (Test-Path $Menu) -and ((Target $Menu) -eq (Join-Path $A $Exe)) }
Check 'Desktop shortcut' { (Test-Path $Desk) -and ((Target $Desk) -eq (Join-Path $A $Exe)) }
Check 'no build.sha256 without the zip it came from' { -not (Test-Path (Join-Path $A 'build.sha256')) }

Write-Host '== 2. update without the Desktop shortcut, the zip beside the release folder'
Set-Content -LiteralPath (Join-Path $A 'stale.txt') -Value 'from an older release' -Encoding ascii
$Tag = Split-Path -Leaf $R
$Zip = Join-Path (Split-Path -Parent $R) "$Tag.zip"
Set-Content -LiteralPath $Zip -Value 'the zip' -Encoding ascii
$rc = Run 'log2' @('--no-desktop-shortcut')
Check 'exit 0' { $rc -eq 0 }
$ZipSha = (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLower()
Remove-Item -LiteralPath $Zip
Check 'build.sha256: the sha256 of the zip, beside the program' { (Get-Content -Raw -LiteralPath (Join-Path $A 'build.sha256')) -eq "$ZipSha  $Tag.zip`n" }
Check 'the old program replaced, nothing left over' { -not (Test-Path (Join-Path $A 'stale.txt')) -and -not (Test-Path "$A.new") -and -not (Test-Path "$A.old") }
Check 'Desktop shortcut removed, Start-menu entry kept' { -not (Test-Path $Desk) -and (Test-Path $Menu) }

Write-Host '== 2b. update while a window has the program folder as its working directory (the portal''s own update)'
$holder = Start-Process powershell.exe -ArgumentList '-NoProfile', '-Command', 'Start-Sleep 60' -WorkingDirectory $A -WindowStyle Hidden -PassThru
Start-Sleep -Milliseconds 1500
Set-Content -LiteralPath (Join-Path $A 'stale.txt') -Value 'from an older release' -Encoding ascii
$rc = Run 'log2b' @('--no-desktop-shortcut')
Stop-Process -Id $holder.Id -Force -ErrorAction SilentlyContinue
Check 'exit 0' { $rc -eq 0 }
Check 'the new program in place, the old one and the staging folders gone' { (Test-Path (Join-Path $A $Exe)) -and (Test-Path (Join-Path $A '_internal')) -and -not (Test-Path (Join-Path $A 'stale.txt')) -and -not (Test-Path "$A.new") -and -not (Test-Path "$A.old") }

Write-Host '== 2c. a program running from the folder is not replaced'
Copy-Item -LiteralPath (Join-Path $env:WINDIR 'System32\PING.EXE') -Destination (Join-Path $A 'running.exe')
$running = Start-Process (Join-Path $A 'running.exe') -ArgumentList '-n', '60', '127.0.0.1' -WindowStyle Hidden -PassThru
Start-Sleep -Milliseconds 800
$rc = Run 'log2c' @('--no-desktop-shortcut')
Stop-Process -Id $running.Id -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 500
Check 'refused: close it first' { $rc -ne 0 -and (Log 'log2c') -match 'close .* first' }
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
$rc = Run 'log3' @() (Join-Path $Suite 'portal\install.ps1')
Check 'the checkout has no program to install' { $rc -ne 0 -and (Log 'log3') -match 'No program' }
$rc = Run 'log3' @('--help')
Check '--help shows the usage' { $rc -eq 0 -and (Log 'log3') -match '--uninstall --purge' }
Check 'the installed portal untouched' { Test-Path (Join-Path $A $Exe) }

Write-Host '== 4. uninstall names the apps the portal installed, keeps settings and state'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Ini) | Out-Null
Set-Content -LiteralPath $Ini -Value '[General]' -Encoding ascii
[IO.File]::WriteAllText($Records, '{"gpu": "win-gpu-v0.1.0"}')
$rc = Run 'log4' @('--uninstall')
Check 'exit 0' { $rc -eq 0 }
Check 'portal and shortcuts gone' { -not (Test-Path $A) -and -not (Test-Path $Menu) -and -not (Test-Path $Desk) -and -not (Test-Path $MenuDir) }
Check 'the app it installed named' { (Log 'log4') -match 'Still installed.*gpu' }
Check 'settings and state kept' { (Test-Path $Ini) -and (Test-Path $Records) }

Write-Host '== 5. --uninstall --purge: the state stays while an app is left, then goes'
$rc = Run 'log5' @()
if ($rc -eq 0) { $rc = Run 'log5b' @('--uninstall', '--purge') }
Check 'exit 0' { $rc -eq 0 }
Check 'settings removed, the state kept for the app still installed' { -not (Test-Path $Ini) -and (Test-Path $Records) }
Remove-Item -LiteralPath $Records
$rc = Run 'log5c' @()
if ($rc -eq 0) { $rc = Run 'log5d' @('--uninstall', '--purge') }
Check 'exit 0' { $rc -eq 0 }
Check 'the state and the empty suite folders removed' { -not (Test-Path $PortalHome) -and -not (Test-Path $SuiteHome) -and -not (Test-Path (Join-Path $env:APPDATA 'bc250-windows-suite')) }

Write-Host '== 6. the required apps bundled in the release'
$Bundled = Join-Path $R 'bundled'
foreach ($tag in 'win-check-v0.1.0', 'win-quickfix-v0.1.0') {
    New-Item -ItemType Directory -Force -Path (Join-Path $Bundled $tag) | Out-Null
    # A stand-in installer: it writes what it was given to ran-<tag>.txt
    Set-Content -LiteralPath (Join-Path $Bundled "$tag\install.ps1") -Encoding ascii -Value (
        'Set-Content -LiteralPath (Join-Path $env:LOCALAPPDATA (''ran-'' + (Split-Path -Leaf $PSScriptRoot) + ''.txt'')) -Value ($args -join '' '') -Encoding ascii')
    Set-Content -LiteralPath (Join-Path $Bundled "$tag\.complete") -Value 'sha' -Encoding ascii
}
$Releases = Join-Path $PortalHome 'releases'
New-Item -ItemType Directory -Force -Path (Join-Path $Releases 'win-check-v0.0.9'), (Join-Path $Releases 'win-checker-v1.0.0') | Out-Null
[IO.File]::WriteAllText($Records, '{"gpu": "win-gpu-v0.1.0"}')
$rc = Run 'log6' @()
Check 'exit 0' { $rc -eq 0 }
Check 'each installer ran, without a Desktop shortcut' { ((Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'ran-win-check-v0.1.0.txt')).Trim() -eq '--no-desktop-shortcut') -and ((Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'ran-win-quickfix-v0.1.0.txt')).Trim() -eq '--no-desktop-shortcut') }
Check 'the releases kept for their uninstallers, .complete with them' { (Test-Path (Join-Path $Releases 'win-check-v0.1.0\install.ps1')) -and (Test-Path (Join-Path $Releases 'win-quickfix-v0.1.0\.complete')) }
Check 'the older release of the app gone, another app''s kept' { -not (Test-Path (Join-Path $Releases 'win-check-v0.0.9')) -and (Test-Path (Join-Path $Releases 'win-checker-v1.0.0')) }
$recorded = Get-Content -Raw -LiteralPath $Records | ConvertFrom-Json
Check 'installed.json names both tags and keeps the other app' { $recorded.check -eq 'win-check-v0.1.0' -and $recorded.quickfix -eq 'win-quickfix-v0.1.0' -and $recorded.gpu -eq 'win-gpu-v0.1.0' }
Check 'the portal installed after them' { Test-Path (Join-Path $A $Exe) }
Check 'the portal''s program has no bundled folder' { -not (Test-Path (Join-Path $A 'bundled')) }
$rc = Run 'log6b' @('--uninstall', '--purge')
Remove-Item -LiteralPath $SuiteHome -Recurse -Force
Set-Content -LiteralPath (Join-Path $Bundled 'win-quickfix-v0.1.0\install.ps1') -Value 'exit 3' -Encoding ascii
$rc = Run 'log6c' @()
Check 'an installer that fails stops the install' { $rc -ne 0 -and (Log 'log6c') -match 'win-quickfix-v0.1.0 could not be installed' }
Check 'the portal not installed, its record not written' { -not (Test-Path $A) -and -not ((Get-Content -Raw -LiteralPath $Records) -match 'quickfix') }
$RealBundled = Join-Path $T 'bundled-real'
if (Test-Path -LiteralPath $RealBundled) {
    $real = @(Get-ChildItem -LiteralPath $RealBundled -Directory)
    Check 'the built release bundles its required apps, each with install.ps1 and .complete' { $real.Count -gt 0 -and -not ($real | Where-Object { -not (Test-Path (Join-Path $_.FullName 'install.ps1')) -or -not (Test-Path (Join-Path $_.FullName '.complete')) }) }
}

if ($script:fail -eq 0) {
    Write-Host 'ALL OK'
} else {
    Get-ChildItem -LiteralPath $T -Filter 'log*' | ForEach-Object { Write-Host "--- $($_.Name)"; Get-Content -LiteralPath $_.FullName | Write-Host }
}
exit $script:fail
