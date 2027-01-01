# SPDX-License-Identifier: GPL-3.0-or-later
# Exercise portal/install.ps1 on Windows: install from a release folder, an update without the Desktop shortcut
# (build.sha256 from the zip beside the folder), an update while a window has the program folder as its working
# directory, a program running from it (refused, nothing changed), the refusals (administrator, --purge alone, an
# unknown option, the checkout without a built program), uninstall (Board Test and Quickfix with the portal, the
# other apps kept and named without a terminal, the state of apps that are gone dropped), the questions per app
# (cancel, skip, uninstall, an app an earlier portal installed, a Nexus app from the checkout never asked about)
# with --purge, --uninstall --all, and the required apps bundled in the release (each through its own installer,
# kept in releases\ and named in installed.json; one that fails, or that is not in the release, stops the install).
# The user's folders are a temp folder's: LOCALAPPDATA, APPDATA and the Desktop (BC250_DESKTOP_DIR); BC250_ELEVATED stands in for the
# administrator check, since CI's runner is one, and BC250_INTERACTIVE for a terminal, with the answers piped in.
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
$env:BC250_STARTUP_DIR = Join-Path $T 'startup'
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
$Startup = Join-Path $env:BC250_STARTUP_DIR 'BC250 Windows Suite.lnk'     # what Start at login writes

# The release folder: the built one, or a stand-in with the same layout: program\ with the exe and _internal\.
if ($Release) {
    Expand-Archive -LiteralPath $Release -DestinationPath (Join-Path $T 'release')
    $R = (Get-ChildItem -LiteralPath (Join-Path $T 'release') -Directory | Select-Object -First 1).FullName
    # Its required apps are checked in part 7. Every install needs both, so stand-ins take their place.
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

# The release's required apps, as stand-ins: an installer that writes what it was given to ran-<tag>.txt.
New-Item -ItemType Directory -Force -Path $env:LOCALAPPDATA | Out-Null
$Bundled = Join-Path $R 'bundled'
function Set-Bundled {
    foreach ($tag in 'win-check-v0.1.0', 'win-quickfix-v0.1.0') {
        New-Item -ItemType Directory -Force -Path (Join-Path $Bundled $tag) | Out-Null
        Set-Content -LiteralPath (Join-Path $Bundled "$tag\install.ps1") -Encoding ascii -Value (
            'Set-Content -LiteralPath (Join-Path $env:LOCALAPPDATA (''ran-'' + (Split-Path -Leaf $PSScriptRoot) + ''.txt'')) -Value ($args -join '' '') -Encoding ascii')
        Set-Content -LiteralPath (Join-Path $Bundled "$tag\.complete") -Value 'sha' -Encoding ascii
    }
}
Set-Bundled

function Run($log, [string[]]$options, $installer = $Installer) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer @options *> (Join-Path $T $log)
    return $LASTEXITCODE
}
function Answer($log, [string]$answers, [string[]]$options) {
    # The uninstall in a terminal: *answers* one per line, as typed
    $env:BC250_INTERACTIVE = '1'
    $answers | & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $Installer @options *> (Join-Path $T $log)
    $rc = $LASTEXITCODE
    Remove-Item Env:BC250_INTERACTIVE
    return $rc
}
function Log($log) { Get-Content -Raw -LiteralPath (Join-Path $T $log) }
function Target($link) { (New-Object -ComObject WScript.Shell).CreateShortcut($link).TargetPath }

# Stand-in apps for the uninstall: each installed as its program, with the release the portal kept for it. Its
# installer writes what it was given to uninstalled.txt and removes the app's folder.
$Releases = Join-Path $PortalHome 'releases'
$Uninstalled = Join-Path $env:LOCALAPPDATA 'uninstalled.txt'
$StandIns = @{ check = @('win-board-test', 'Win Board Test'); quickfix = @('win-quickfix', 'Win Quickfix')
               overlay = @('win-system-overlay', 'Win System Overlay'); bios = @('win-bios-reader', 'Win BIOS Reader')
               datstation = @('win-datstation', 'Win DatStation') }
function Install-StandIn($key) {
    $id, $name = $StandIns[$key]
    $folder = Join-Path $Releases "win-$key-v0.1.0"
    New-Item -ItemType Directory -Force -Path $folder, (Join-Path $SuiteHome "$id\app") | Out-Null
    Set-Content -LiteralPath (Join-Path $SuiteHome "$id\app\$id.exe") -Value 'stand-in' -Encoding ascii
    Set-Content -LiteralPath (Join-Path $folder 'install.ps1') -Encoding ascii -Value @(
        "`$AppId = '$id'", "`$AppName = '$name'",
        "Add-Content -LiteralPath (Join-Path `$env:LOCALAPPDATA 'uninstalled.txt') -Value ('$key ' + (`$args -join ' '))",
        "Remove-Item -LiteralPath (Join-Path `$env:LOCALAPPDATA 'bc250-windows-suite\$id') -Recurse -Force")
    $data = @{}
    if (Test-Path -LiteralPath $Records) {
        (Get-Content -Raw -LiteralPath $Records | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $data[$_.Name] = $_.Value }
    }
    $data[$key] = "win-$key-v0.1.0"
    New-Item -ItemType Directory -Force -Path $PortalHome | Out-Null
    [IO.File]::WriteAllText($Records, (ConvertTo-Json $data))
}
function Test-Installed($key) { Test-Path -LiteralPath (Join-Path $SuiteHome "$($StandIns[$key][0])\app") }
function Ran($line) { (Test-Path -LiteralPath $Uninstalled) -and ((Get-Content -LiteralPath $Uninstalled) -contains $line) }
# The installed portal's apps.toml (in _internal) as tools/check_manifest.py keeps it: the required apps and two
# others, a quickfix's table with a multi-line text, and no datstation (an app an earlier portal installed).
$ManifestLines = @()
foreach ($key in 'check', 'quickfix', 'overlay', 'bios') {
    $id, $name = $StandIns[$key]
    $ManifestLines += @("[apps.$key]", "name = `"$name`"", "tag = `"win-$key-v0.1.0`"",
                        "required = $(([string]($key -in 'check', 'quickfix')).ToLower())",
                        'uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]',
                        "detect = [`"%LOCALAPPDATA%\\bc250-windows-suite\\$id\\app\\$id.exe`"]", '')
    if ($key -eq 'quickfix') {
        $ManifestLines += @('[[apps.quickfix.quickfixes]]', 'key = "perflog"', 'name = "Logging"',
                            'board_change = """', 'name = "not an app"', '"""', '')
    }
}
function Set-Manifest { [IO.File]::WriteAllLines((Join-Path $A '_internal\apps.toml'), [string[]]$ManifestLines) }
$Shared = Join-Path $SuiteHome 'upstream'
function Add-Shared {
    New-Item -ItemType Directory -Force -Path $Shared | Out-Null
    Set-Content -LiteralPath (Join-Path $Shared 'pcsx2.json') -Value '{}' -Encoding ascii
}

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
$ZipSha = (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLower()
$Sums = Join-Path (Split-Path -Parent $R) 'SHA256SUMS'
Set-Content -LiteralPath $Sums -Value "$ZipSha  $Tag.zip" -Encoding ascii
$rc = Run 'log2' @('--no-desktop-shortcut')
Check 'exit 0' { $rc -eq 0 }
Check 'build.sha256: the sha256 of the zip, beside the program and in the release folder' { (Get-Content -Raw -LiteralPath (Join-Path $A 'build.sha256')) -eq "$ZipSha  $Tag.zip`n" -and (Get-Content -Raw -LiteralPath (Join-Path $R 'build.sha256')) -eq "$ZipSha  $Tag.zip`n" }
Check 'the download removed: the zip and the SHA256SUMS that lists it, the unpacked folder kept' { -not (Test-Path $Zip) -and -not (Test-Path $Sums) -and (Test-Path $Installer) -and (Log 'log2') -match "Removed the download: $Tag\.zip and SHA256SUMS" }
Remove-Item -LiteralPath (Join-Path $A 'build.sha256')
Set-Content -LiteralPath $Sums -Value 'another download' -Encoding ascii
$rc = Run 'log2a' @('--no-desktop-shortcut')
Check 'run again without the zip: the build still recorded, another SHA256SUMS left alone' { $rc -eq 0 -and (Get-Content -Raw -LiteralPath (Join-Path $A 'build.sha256')) -eq "$ZipSha  $Tag.zip`n" -and (Test-Path $Sums) -and -not ((Log 'log2a') -match 'Removed the download') }
Remove-Item -LiteralPath $Sums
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

Write-Host '== 4. uninstall without a terminal: Board Test and Quickfix go, the other apps stay and are named'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Ini) | Out-Null
Set-Content -LiteralPath $Ini -Value '[General]' -Encoding ascii
Set-Manifest
foreach ($key in 'check', 'quickfix', 'overlay') { Install-StandIn $key }
New-Item -ItemType Directory -Force -Path (Join-Path $Releases 'win-overlay-v0.0.9'), (Join-Path $Releases 'win-gpu-v0.1.0'), (Join-Path $PortalHome 'portal-update') | Out-Null
Set-Content -LiteralPath (Join-Path $PortalHome 'wallpaper.webp') -Value 'picture' -Encoding ascii
Add-Shared
New-Item -ItemType Directory -Force -Path $env:BC250_STARTUP_DIR | Out-Null
Copy-Item -LiteralPath $Menu -Destination $Startup
Set-Content -LiteralPath (Join-Path $env:BC250_STARTUP_DIR 'Another app.lnk') -Value 'not ours' -Encoding ascii
$rc = Run 'log4' @('--uninstall')
Check 'exit 0' { $rc -eq 0 }
Check 'portal and shortcuts gone' { -not (Test-Path $A) -and -not (Test-Path $Menu) -and -not (Test-Path $Desk) -and -not (Test-Path $MenuDir) }
Check "the portal's Startup shortcut gone, another app's kept" { -not (Test-Path $Startup) -and (Test-Path (Join-Path $env:BC250_STARTUP_DIR 'Another app.lnk')) }
Check 'Board Test and Quickfix uninstalled with their own installers, from their kept releases' { -not (Test-Installed 'check') -and -not (Test-Installed 'quickfix') -and (Ran 'check --uninstall') -and (Ran 'quickfix --uninstall') }
Check 'nothing asked, the other app kept and named' { (Test-Installed 'overlay') -and -not ((Log 'log4') -match 'Uninstall Win System Overlay\?') -and (Log 'log4') -match 'Still installed: Win System Overlay\.' }
Check 'its record and release kept, the others dropped' { $r = Get-Content -Raw $Records | ConvertFrom-Json; $r.overlay -eq 'win-overlay-v0.1.0' -and -not $r.check -and -not $r.quickfix -and (Test-Path (Join-Path $Releases 'win-overlay-v0.1.0')) -and -not (Test-Path (Join-Path $Releases 'win-check-v0.1.0')) -and -not (Test-Path (Join-Path $Releases 'win-overlay-v0.0.9')) -and -not (Test-Path (Join-Path $Releases 'win-gpu-v0.1.0')) }
Check 'the update download gone, the wallpaper and the settings kept' { -not (Test-Path (Join-Path $PortalHome 'portal-update')) -and (Test-Path (Join-Path $PortalHome 'wallpaper.webp')) -and (Test-Path $Ini) }
Check 'a suite app stays: the shared cache stays' { Test-Path (Join-Path $Shared 'pcsx2.json') }

Write-Host '== 5. the questions per app: cancel, then an unknown answer, skip one and uninstall the others, with --purge'
Remove-Item -LiteralPath $Uninstalled
$rc = Run 'log5' @()
Set-Manifest
foreach ($key in 'check', 'quickfix', 'bios', 'datstation') { Install-StandIn $key }
# Nexus Installer Tests (dev\itests, a Nexus app), installed from the checkout, is not the portal's: the portal's
# uninstall leaves it.
$ITests = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Nexus Installer Tests.lnk'
$env:PYTHON = 'python'            # the interpreter is the test's own: tools\dev-venv.ps1 makes no venv
$rc = Run 'log5i' @('--no-desktop-shortcut') (Join-Path $Suite 'dev\itests\install.ps1')
Remove-Item Env:PYTHON
Check 'Installer Tests is installed from the checkout' { $rc -eq 0 -and (Test-Path $ITests) }
$rc = Answer 'log5a' "y`nc" @('--uninstall')
Check 'cancel: exit 1, says so, nothing removed' { $rc -eq 1 -and (Log 'log5a') -match 'Canceled\. Nothing was uninstalled\.' -and -not (Test-Path $Uninstalled) -and (Test-Path (Join-Path $A $Exe)) }
$PortalLog = Join-Path $SuiteHome 'bc250-windows-suite'
New-Item -ItemType Directory -Force -Path $PortalLog | Out-Null
Set-Content -LiteralPath (Join-Path $PortalLog 'bc250-windows-suite.log') -Value 'a line' -Encoding ascii
$rc = Answer 'log5b' "x`ns`ny`ny" @('--uninstall', '--purge')
Check 'exit 0' { $rc -eq 0 }
Check 'asked about overlay twice (an unknown answer), BIOS Reader and the dropped DatStation once each' { ([regex]::Matches((Log 'log5b'), 'Uninstall Win System Overlay\?')).Count -eq 2 -and ([regex]::Matches((Log 'log5b'), 'Uninstall Win BIOS Reader\?')).Count -eq 1 -and ([regex]::Matches((Log 'log5b'), 'Uninstall Win DatStation\?')).Count -eq 1 }
Check 'Installer Tests never asked about' {
    -not ((Log 'log5a') -match 'Uninstall Nexus Installer Tests') -and
    -not ((Log 'log5b') -match 'Uninstall Nexus Installer Tests')
}
Check 'the skipped app stays' { Test-Installed 'overlay' }
Check 'Installer Tests stays: the checkout''s, not the portal''s' { Test-Path $ITests }
Check 'the chosen app and the one an earlier portal installed gone, without their own --purge' { -not (Test-Installed 'bios') -and -not (Test-Installed 'datstation') -and (Ran 'bios --uninstall') -and (Ran 'datstation --uninstall') }
Check '--purge goes to Board Test and Quickfix' { (Ran 'check --uninstall --purge') -and (Ran 'quickfix --uninstall --purge') }
Check 'says the chosen apps keep their settings' { (Log 'log5b') -match 'Their own settings stay' }
Check 'settings and state removed, the shared cache kept for the app that stays' { -not (Test-Path $Ini) -and -not (Test-Path $PortalHome) -and (Test-Path (Join-Path $Shared 'pcsx2.json')) }
Check 'the log of the portal removed with --purge' { -not (Test-Path $PortalLog) }
Remove-Item -LiteralPath (Join-Path $SuiteHome 'win-system-overlay') -Recurse -Force
Run 'log5j' @('--uninstall') (Join-Path $Suite 'dev\itests\install.ps1') | Out-Null

Write-Host '== 6. --uninstall --all: one question for the whole suite, and with --purge the apps'' settings too'
Remove-Item -LiteralPath $Uninstalled
$rc = Run 'log6a' @('--all')
Check '--all without --uninstall refused' { $rc -ne 0 -and (Log 'log6a') -match 'only goes with --uninstall' }
$rc = Run 'log6' @()
Set-Manifest
foreach ($key in 'check', 'quickfix', 'overlay', 'bios') { Install-StandIn $key }
Add-Shared
$rc = Run 'log6b' @('--uninstall', '--all')
Check 'without a terminal: refused, nothing removed' { $rc -ne 0 -and (Log 'log6b') -match 'needs a terminal' -and (Test-Installed 'overlay') -and (Test-Path (Join-Path $A $Exe)) }
$rc = Answer 'log6c' 'n' @('--uninstall', '--all')
Check 'no: canceled, nothing removed' { $rc -eq 1 -and (Log 'log6c') -match 'Canceled\. Nothing was uninstalled\.' -and (Test-Installed 'overlay') -and (Test-Installed 'bios') -and (Test-Path (Join-Path $A $Exe)) }
Check 'the warning names every app, asked once' { (Log 'log6c') -match 'WARNING: --all removes the whole suite from this computer: Win System Overlay, Win BIOS Reader, with the portal, Board Test and Quickfix\.' -and (Log 'log6c') -match 'Are you sure' -and -not ((Log 'log6c') -match 'Uninstall Win System Overlay\?') }
$rc = Answer 'log6d' 'y' @('--uninstall', '--all', '--purge')
Check 'yes: exit 0, the warning says the settings go too' { $rc -eq 0 -and (Log 'log6d') -match 'WARNING: --purge removes their settings' }
Check 'every app gone with its own --purge' { -not (Test-Installed 'overlay') -and -not (Test-Installed 'bios') -and (Ran 'overlay --uninstall --purge') -and (Ran 'bios --uninstall --purge') -and (Ran 'check --uninstall --purge') }
Check 'nothing left to name; the shared cache and the suite folders gone' { -not ((Log 'log6d') -match 'Still installed') -and -not (Test-Path $SuiteHome) -and -not (Test-Path (Join-Path $env:APPDATA 'bc250-windows-suite')) }
Remove-Item -LiteralPath $Uninstalled
$rc = Run 'log6e' @('--uninstall')
Check 'nothing installed: says so' { $rc -eq 0 -and (Log 'log6e') -match 'is not installed. There is nothing to remove' }

Write-Host '== 7. the required apps bundled in the release'
Remove-Item -Path (Join-Path $env:LOCALAPPDATA 'ran-win-*.txt')
$Releases = Join-Path $PortalHome 'releases'
New-Item -ItemType Directory -Force -Path (Join-Path $Releases 'win-check-v0.0.9'), (Join-Path $Releases 'win-checker-v1.0.0') | Out-Null
[IO.File]::WriteAllText($Records, '{"gpu": "win-gpu-v0.1.0"}')
$rc = Run 'log7' @()
Check 'exit 0' { $rc -eq 0 }
Check 'each installer ran, without a Desktop shortcut' { ((Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'ran-win-check-v0.1.0.txt')).Trim() -eq '--no-desktop-shortcut') -and ((Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'ran-win-quickfix-v0.1.0.txt')).Trim() -eq '--no-desktop-shortcut') }
Check 'the releases kept for their uninstallers, .complete with them' { (Test-Path (Join-Path $Releases 'win-check-v0.1.0\install.ps1')) -and (Test-Path (Join-Path $Releases 'win-quickfix-v0.1.0\.complete')) }
Check 'the older release of the app gone, another app''s kept' { -not (Test-Path (Join-Path $Releases 'win-check-v0.0.9')) -and (Test-Path (Join-Path $Releases 'win-checker-v1.0.0')) }
$recorded = Get-Content -Raw -LiteralPath $Records | ConvertFrom-Json
Check 'installed.json names both tags and keeps the other app' { $recorded.check -eq 'win-check-v0.1.0' -and $recorded.quickfix -eq 'win-quickfix-v0.1.0' -and $recorded.gpu -eq 'win-gpu-v0.1.0' }
Check 'the portal installed after them' { Test-Path (Join-Path $A $Exe) }
Check 'the portal''s program has no bundled folder' { -not (Test-Path (Join-Path $A 'bundled')) }
$rc = Run 'log7b' @('--uninstall', '--purge')
if (Test-Path -LiteralPath $SuiteHome) { Remove-Item -LiteralPath $SuiteHome -Recurse -Force }    # --purge took it already
Set-Content -LiteralPath (Join-Path $Bundled 'win-quickfix-v0.1.0\install.ps1') -Value 'exit 3' -Encoding ascii
$rc = Run 'log7c' @()
Check 'an installer that fails stops the install' { $rc -ne 0 -and (Log 'log7c') -match 'win-quickfix-v0.1.0 could not be installed' }
Check 'the portal not installed, its record not written' { -not (Test-Path $A) -and -not ((Get-Content -Raw -LiteralPath $Records) -match 'quickfix') }
if (Test-Path -LiteralPath $SuiteHome) { Remove-Item -LiteralPath $SuiteHome -Recurse -Force }
foreach ($required in @('check', 'Win Board Test'), @('quickfix', 'Win Quickfix')) {
    $key, $name = $required
    Remove-Item -LiteralPath $Bundled -Recurse -Force
    Set-Bundled
    Remove-Item -LiteralPath (Join-Path $Bundled "win-$key-v0.1.0") -Recurse -Force
    Remove-Item -Path (Join-Path $env:LOCALAPPDATA 'ran-win-*.txt')
    $rc = Run "log7-$key" @()
    Check "a release without $name is refused, nothing installed" { $rc -ne 0 -and (Log "log7-$key") -match "$name is missing: run install.ps1 from the extracted release folder" -and -not (Test-Path $SuiteHome) -and -not (Test-Path (Join-Path $env:LOCALAPPDATA 'ran-win-*.txt')) }
}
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
