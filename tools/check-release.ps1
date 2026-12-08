# SPDX-License-Identifier: GPL-3.0-or-later
# The portal checks of a release of the BC250 Windows Suite, as the Nexus Release Tool's buttons run them, and
# what they leave on this computer:
#
#   check-release.ps1 local             # before the push: start the portal from this checkout; it installs the
#                                       # apps apps.toml pins from their GitHub releases
#   check-release.ps1 release [TAG]     # after release.yml built the portal: download the published portal
#                                       # release (default win-portal-v<portal\VERSION>), verify it, install it
#                                       # and start it; while the release is still a draft, the draft
#   check-release.ps1 draft [TAG]       # the device test of a release: the portal's draft release the release
#                                       # workflow made, downloaded with gh (a draft needs the sign-in)
#   ... --no-start                      # install only, do not start the portal
#   ... --keep                          # keep what the test installed: it is this computer's own install from then on
#   check-release.ps1 restore           # put your own install back, after a test that did not get to it
#   check-release.ps1 status            # what of the suite is installed here, and whether a test put it there
#   check-release.ps1 remove [--purge]  # remove the suite: every app and the portal, each with its own installer;
#                                       # --purge also removes their settings and state
#
# A test on a computer without the suite removes everything again when the portal closes: the portal and the apps
# installed during the test. It marks its install (TEST-INSTALL in the suite's folder, with the time of the
# portal's Start-menu entry, which every install writes anew: an install by hand ends the mark), which status
# shows. A computer that had the suite installed gets it back: the test saves the installed portal (before-test in
# the suite's folder), installs the tested portal over it, and when that portal closes puts the saved one back and
# removes the apps installed during the test. An app updated during the test stays updated. --keep makes the tested
# portal your own; restore does the putting back by hand, after --no-start or a test that was cut short.
# The release is downloaded into %TEMP%\bc250-release-check\, emptied first. BC250_RELEASE_URL overrides the
# download address and BC250_DESKTOP_DIR the Desktop folder (tests). Run it as your own user, not as administrator.
$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path        # the checkout: portal\VERSION, portal\run.ps1
$Url = if ($env:BC250_RELEASE_URL) { $env:BC250_RELEASE_URL } else { 'https://github.com/RobertoTorino/bc250-windows/releases/download' }
$GhRepo = 'RobertoTorino/bc250-windows'
$Cache = Join-Path $env:TEMP 'bc250-release-check'
$AppName = 'BC250 Windows Suite'
$SuiteHome = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite'
$PortalHome = Join-Path $SuiteHome 'portal'                     # what the portal remembers (installed.json)
$AppDir = Join-Path $PortalHome 'app'                           # the installed portal (portal\install.ps1)
$Program = Join-Path $AppDir 'Windows-Suite.exe'
$Records = Join-Path $PortalHome 'installed.json'
$MenuEntry = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$AppName\$AppName.lnk"
$DesktopDir = if ($env:BC250_DESKTOP_DIR) { $env:BC250_DESKTOP_DIR } else { [Environment]::GetFolderPath('Desktop') }   # tests
$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"
$Saved = Join-Path $SuiteHome 'before-test'                     # your own install, while a test's portal stands in
$Mark = Join-Path $SuiteHome 'TEST-INSTALL'                     # where the test came from, and the entry's time

function Info([string]$Text) { Write-Host '==> ' -ForegroundColor Magenta -NoNewline; Write-Host $Text }
function Die([string]$Text) { Write-Host "ERROR: $Text" -ForegroundColor Red; exit 1 }

# The checkout's Python, for apps.toml and installed.json: its venv, else the py launcher.
$Venv = Join-Path $Repo '.venv-windows\Scripts\python.exe'
function Invoke-Python([string]$Code, [string[]]$Arguments) {
    if (Test-Path -LiteralPath $Venv) { $Code | & $Venv - @Arguments } else { $Code | & py -3 - @Arguments }
    if ($LASTEXITCODE -ne 0) { Die "Python could not read $($Arguments -join ' ')." }
}

# The suite's apps as apps.toml lists them: key, name and the first detect path, expanded.
function Get-Apps {
    $code = @'
import os, sys, tomllib
with open(sys.argv[1], "rb") as handle:
    for key, app in tomllib.load(handle).get("apps", {}).items():
        path = os.path.expandvars(os.path.expanduser((app.get("detect") or [""])[0]))
        print(key, app.get("name", key), path, sep="\t")
'@
    foreach ($line in @(Invoke-Python $code @((Join-Path $Repo 'portal\apps.toml')))) {
        if (-not $line) { continue }
        $key, $name, $detect = ([string]$line).Split("`t")
        [pscustomobject]@{ Key = $key; Name = $name; Detect = $detect }
    }
}

function Get-InstalledApps { @(Get-Apps | Where-Object { $_.Detect -and (Test-Path -LiteralPath $_.Detect) }) }

# The version of the portal in a program folder: build.sha256 names the zip it came from (portal\install.ps1).
function Get-PortalVersion([string]$Dir) {
    $file = Join-Path $Dir 'build.sha256'
    if ((Test-Path -LiteralPath $file) -and ((Get-Content -LiteralPath $file -Raw) -match 'win-portal-v([0-9.]+)\.zip')) {
        return $Matches[1]
    }
    return '?'
}

function Get-EntryTime {
    if (Test-Path -LiteralPath $MenuEntry) { return [string](Get-Item -LiteralPath $MenuEntry).LastWriteTimeUtc.Ticks }
    return 'none'
}

# Whether the portal installed is a test's: the mark is there and names the Start-menu entry as it is.
function Test-TestInstall {
    (Test-Path -LiteralPath $Mark) -and (Test-Path -LiteralPath $Program) -and
        ((Get-Content -LiteralPath $Mark)[1] -eq (Get-EntryTime))
}

# Whether your own install is saved and a test's portal stands in its place: the save is there and names the entry
# as it is (an install by hand since ends it), or the test's install did not get as far as naming it.
function Test-SavedOwn {
    if (-not (Test-Path -LiteralPath (Join-Path $Saved 'app'))) { return $false }
    $time = Join-Path $Saved 'entry-time'
    (-not (Test-Path -LiteralPath $time)) -or ((Get-Content -LiteralPath $time) -eq (Get-EntryTime))
}

# The portal's processes: the installed program, or (local) the checkout's portal run by Python.
function Get-PortalProcesses {
    @(Get-Process -ErrorAction SilentlyContinue | Where-Object {
        $_.Path -and $_.Path.StartsWith("$AppDir\", [StringComparison]::OrdinalIgnoreCase) })
}

function Close-Portal {
    # An open portal cannot be replaced (its install.ps1 stops): asked to close as its window would, ended after 10 s.
    $open = Get-PortalProcesses
    if (-not $open) { return }
    Info 'The portal is open: closing it for the test'
    foreach ($process in $open) { [void]$process.CloseMainWindow() }
    $until = (Get-Date).AddSeconds(10)
    while ((Get-Date) -lt $until -and ($open | Where-Object { -not $_.HasExited })) { Start-Sleep -Milliseconds 250 }
    foreach ($process in $open | Where-Object { -not $_.HasExited }) {
        Info 'It did not close within 10 s: ended'
        Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
        [void]$process.WaitForExit(5000)
    }
}

function New-Shortcut([string]$Link, [string]$Target) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Link) | Out-Null
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($Link)
    $shortcut.TargetPath = $Target
    $shortcut.WorkingDirectory = Split-Path -Parent $Target
    $shortcut.IconLocation = "$Target,0"
    $shortcut.Description = $AppName
    $shortcut.Save()
}

# Saves your own install before a test goes over it: the portal's program folder, what the portal remembers of the
# apps, which apps are installed and whether the Desktop shortcut is there.
function Save-Own {
    if (Test-Path -LiteralPath $Saved) { Remove-Item -LiteralPath $Saved -Recurse -Force }
    New-Item -ItemType Directory -Path $Saved | Out-Null
    Copy-Item -LiteralPath $AppDir -Destination (Join-Path $Saved 'app') -Recurse
    if (Test-Path -LiteralPath $Records) { Copy-Item -LiteralPath $Records -Destination (Join-Path $Saved 'installed.json') }
    if (Test-Path -LiteralPath $DesktopIcon) { New-Item -ItemType File -Path (Join-Path $Saved 'desktop-icon') | Out-Null }
    Set-Content -LiteralPath (Join-Path $Saved 'apps') -Value @(Get-InstalledApps | ForEach-Object { $_.Key }) -Encoding Ascii
}

function Uninstall-App($App, [string[]]$Options) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Repo "apps\$($App.Key)\install.ps1") --uninstall @Options
    if ($LASTEXITCODE -ne 0) { Write-Host "$($App.Name) could not be removed." -ForegroundColor Red; return $false }
    return $true
}

# Puts your own install back: removes the apps installed during the test, puts the saved program folder back with
# its shortcuts, and gives the portal back what it remembered of the apps. An app that was there before and was
# updated during the test stays as it is, with its record.
function Restore-Own {
    $failed = $false
    $before = @(Get-Content -LiteralPath (Join-Path $Saved 'apps') -ErrorAction SilentlyContinue)
    foreach ($app in Get-InstalledApps) {
        if ($before -contains $app.Key) { continue }
        Info "Removing $($app.Name), installed during the test"
        if (-not (Uninstall-App $app @())) { $failed = $true }
    }
    Info "Putting back the portal that was installed before the test ($(Get-PortalVersion (Join-Path $Saved 'app')))"
    Close-Portal
    if (Test-Path -LiteralPath $AppDir) { Remove-Item -LiteralPath $AppDir -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path $Saved 'app') -Destination $AppDir -Recurse
    New-Shortcut $MenuEntry $Program
    if (Test-Path -LiteralPath (Join-Path $Saved 'desktop-icon')) { New-Shortcut $DesktopIcon $Program }
    elseif (Test-Path -LiteralPath $DesktopIcon) { Remove-Item -LiteralPath $DesktopIcon -Force }
    $code = @'
import json, sys
from pathlib import Path

path, saved = Path(sys.argv[1]), Path(sys.argv[2])


def read(file):
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


there = set((saved / "apps").read_text(encoding="utf-8").split()) if (saved / "apps").is_file() else set()
now, before = read(path), read(saved / "installed.json")
now = {key: tag for key, tag in now.items() if key in there or key in before}
path.parent.mkdir(parents=True, exist_ok=True)
tmp = path.with_suffix(".tmp")
tmp.write_text(json.dumps(now, indent=2, sort_keys=True) + "\n", encoding="utf-8")
tmp.replace(path)
'@
    Invoke-Python $code @($Records, $Saved)
    Remove-Item -LiteralPath $Saved -Recurse -Force
    if ($failed) { Die 'Not everything the test installed could be removed: see above.' }
    Info 'Your own install is back.'
}

function Show-Status {
    $found = $false
    if (Test-Path -LiteralPath $Program) {
        $found = $true
        $version = Get-PortalVersion $AppDir
        if (Test-TestInstall) {
            Write-Host "Portal ${version}: a test install ($((Get-Content -LiteralPath $Mark)[0]))"
        } elseif (Test-SavedOwn) {
            Write-Host "Portal ${version}: a test's portal, over your own install: check-release.ps1 restore puts that back"
        } else {
            Write-Host "Portal ${version}: your own install (by hand, or kept from a test)"
        }
    } else {
        Write-Host 'Portal: not installed'
    }
    foreach ($app in Get-InstalledApps) { $found = $true; Write-Host "  $($app.Name) ($($app.Key))" }
    if (-not $found) { Write-Host 'Nothing of the suite is installed.' }
}

# Every installed app with its own installer, then the portal. A test's install leaves nothing: what its portal
# remembered (the state folder, which the portal's installer keeps without --purge) goes too.
function Remove-Suite([string[]]$Options) {
    $failed = $false
    $wasTest = Test-TestInstall
    foreach ($app in Get-InstalledApps) {
        Info "Removing $($app.Name)"
        if (-not (Uninstall-App $app $Options)) { $failed = $true }
    }
    if ((Test-Path -LiteralPath $Program) -or (Test-Path -LiteralPath $AppDir)) {
        Info 'Removing the portal'
        Close-Portal
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Repo 'portal\install.ps1') --uninstall @Options
        if ($LASTEXITCODE -ne 0) { $failed = $true }
    }
    foreach ($path in $Mark, $Saved) { if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force } }
    if ($wasTest -and (Test-Path -LiteralPath $PortalHome)) { Remove-Item -LiteralPath $PortalHome -Recurse -Force }
    if ((Test-Path -LiteralPath $SuiteHome) -and -not (Get-ChildItem -LiteralPath $SuiteHome -Force)) { Remove-Item -LiteralPath $SuiteHome }
    if ($failed) { Die 'Not everything could be removed: see above, and check-release.ps1 status.' }
    Info 'The suite is removed.'
}

# After the install ($Where: where it came from): mark a test's install, start the portal and remove the test's
# install again when the portal is closed.
function Finish([string]$Where) {
    if ($script:isSaved) {
        Set-Content -LiteralPath (Join-Path $Saved 'entry-time') -Value (Get-EntryTime) -Encoding Ascii
    } elseif ($script:own) {
        Info 'The suite was installed here already: what this test installed stays, as your own install.'
    } elseif ($script:keep) {
        Info 'Kept (--keep): what this test installed stays, as your own install.'
    } else {
        New-Item -ItemType Directory -Force -Path $SuiteHome | Out-Null
        Set-Content -LiteralPath $Mark -Value @("$Where, $(Get-Date -Format 'dd-MM-yyyy HH:mm')", (Get-EntryTime)) -Encoding Ascii
    }
    if (-not $script:start) {
        if (Test-TestInstall) { Info 'A test install: check-release.ps1 remove takes it away again.' }
        if ($script:isSaved) { Info 'Your own install is saved: check-release.ps1 restore puts it back.' }
        exit 0
    }
    if (-not $script:isSaved -and -not (Test-TestInstall)) {
        Info 'Starting the portal.'
        Start-Process -FilePath $Program
        exit 0
    }
    if ($script:isSaved) {
        Info 'Starting the portal. Close it to finish: the test then puts your own install back.'
    } else {
        Info 'Starting the portal. Close it to finish: the test then removes what it installed.'
    }
    Start-Process -FilePath $Program -Wait
    Start-Sleep -Seconds 3                  # a portal that starts itself again (its Restart) is back within this
    while (Get-PortalProcesses) { Start-Sleep -Seconds 2 }
    if ($script:isSaved) {
        Info 'The portal is closed: putting your own install back'
        Restore-Own
    } else {
        Info 'The portal is closed: removing the test install'
        Remove-Suite @()
    }
}

$Mode = if ($args.Count -gt 0) { [string]$args[0] } else { '' }
$Tag = ''
$script:start = $true
$script:keep = $false
$Purge = @()
foreach ($arg in ($args | Select-Object -Skip 1)) {
    switch -Wildcard ([string]$arg) {
        '--no-start' { $script:start = $false }
        '--keep' { $script:keep = $true }
        '--purge' { $Purge = @('--purge') }
        'win-portal-v*' { $Tag = [string]$arg }
        default { Die "Unknown argument: $arg (see the top of $PSCommandPath)" }
    }
}
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Die 'Run this as your own user, not as administrator.'
}
if ($Purge -and $Mode -ne 'remove') { Die '--purge only goes with remove.' }

# The suite is your own when a portal is installed that no test marked. A test over it saves it first, to put it
# back when the tested portal closes: not with --keep, and not again when an earlier test's save still waits.
$script:own = (Test-Path -LiteralPath $Program) -and -not (Test-TestInstall)
$script:isSaved = $false
if ($Mode -in 'release', 'draft' -and $script:own) {
    if ($script:keep) {
        if (Test-Path -LiteralPath $Saved) { Remove-Item -LiteralPath $Saved -Recurse -Force }
    } elseif (Test-SavedOwn) {
        $script:isSaved = $true
        Info "An earlier test's portal is installed: your own install is still saved, and comes back after this test."
    } else {
        Close-Portal
        Save-Own
        $script:isSaved = $true
        Info 'The suite is installed here: saved your own install, to put it back after the test.'
    }
}

switch ($Mode) {
    'status' { Show-Status }
    'restore' {
        if (-not (Test-SavedOwn)) { Die "Nothing to put back: no test's portal stands over an install of your own here." }
        if (Get-PortalProcesses) { Die 'The portal is open: close it first.' }
        Restore-Own
    }
    'remove' {
        Show-Status
        Remove-Suite $Purge
    }
    'local' {
        # The portal from this checkout: it installs the apps apps.toml pins from their GitHub releases. Those go
        # again when it closes, unless they were there before or --keep.
        if (-not $script:start) { Info 'Nothing to install: local starts the portal from this checkout.'; exit 0 }
        $before = @(Get-InstalledApps | ForEach-Object { $_.Key })
        Info "Starting the portal from this checkout ($Repo). Close it to finish."
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Repo 'portal\run.ps1')
        if ($script:keep) { exit 0 }
        foreach ($app in Get-InstalledApps) {
            if ($before -contains $app.Key) { continue }
            Info "Removing $($app.Name), installed during the test"
            [void](Uninstall-App $app @())
        }
    }
    { $_ -in 'release', 'draft' } {
        if (-not $Tag) { $Tag = 'win-portal-v' + (Get-Content -LiteralPath (Join-Path $Repo 'portal\VERSION') -Raw).Trim() }
        if (Test-Path -LiteralPath $Cache) { Remove-Item -LiteralPath $Cache -Recurse -Force }
        New-Item -ItemType Directory -Path $Cache | Out-Null
        if ($Mode -eq 'release') {
            Info "Downloading $Tag"
            $ProgressPreference = 'SilentlyContinue'                # the progress bar slows the download down
            try {
                Invoke-WebRequest -Uri "$Url/$Tag/$Tag.zip" -OutFile (Join-Path $Cache "$Tag.zip") -UseBasicParsing
                Invoke-WebRequest -Uri "$Url/$Tag/SHA256SUMS" -OutFile (Join-Path $Cache 'SHA256SUMS') -UseBasicParsing
            } catch {
                # A draft has no public address: GitHub answers 404 until the release is published.
                $draft = & gh release view $Tag --repo $GhRepo --json isDraft --jq .isDraft 2>$null
                if ($draft -ne 'true') { Die "$Tag has no $Tag.zip yet. Is the tag pushed, and has GitHub finished the release workflow?" }
                Info "$Tag is still a draft on GitHub: testing the draft. Publish it after the test."
                $Mode = 'draft'
            }
        }
        if ($Mode -eq 'draft') {
            Info "Downloading the draft of $Tag"
            Get-ChildItem -LiteralPath $Cache | Remove-Item -Recurse -Force
            & gh release download $Tag --pattern "$Tag.zip" --pattern 'SHA256SUMS' --dir $Cache --repo $GhRepo
            if ($LASTEXITCODE -ne 0) { Die "No draft of $Tag to download (gh ended with $LASTEXITCODE). Has the release workflow built it, and is gh signed in?" }
        }
        Info 'Verifying the checksum'
        $zip = Join-Path $Cache "$Tag.zip"
        $line = Get-Content -LiteralPath (Join-Path $Cache 'SHA256SUMS') |
            Where-Object { $_ -match "\s\*?$([regex]::Escape("$Tag.zip"))$" } | Select-Object -First 1
        if (-not $line) { Die "SHA256SUMS has no line for $Tag.zip" }
        $expected = (-split $line)[0].ToLower()
        $actual = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLower()
        if ($actual -ne $expected) { Die "$Tag.zip does not match its SHA256SUMS." }
        Expand-Archive -LiteralPath $zip -DestinationPath $Cache -Force
        Close-Portal
        Info "Installing $Tag"
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Cache "$Tag\install.ps1")
        if ($LASTEXITCODE -ne 0) { Die "Its install.ps1 ended with $LASTEXITCODE." }
        Finish "$Mode $Tag"
    }
    default { Die 'Usage: check-release.ps1 local|release|draft [win-portal-vX.Y.Z] [--no-start] [--keep] | status | restore | remove [--purge]' }
}
