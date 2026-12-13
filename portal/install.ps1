# SPDX-License-Identifier: GPL-3.0-or-later
# Installs the BC250 Windows Suite portal from the extracted portal release (win-portal-v<x.y.z>.zip):
#
#   powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
#   powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # the Start-menu entry only
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the portal; the apps stay
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove the settings and the state
#
# Run it as your own user, not as administrator: everything goes in your own folders.
#  * %LOCALAPPDATA%\bc250-windows-suite\portal\app: the program (Windows-Suite.exe with the Python, Qt and bc250_core
#    it was tested with), its LICENSE and THIRD-PARTY-NOTICES.txt, and build.sha256: the sha256 of the zip it came
#    from, when that is known, so the portal knows a new build of its own version.
#  * %LOCALAPPDATA%\bc250-windows-suite\portal: installed.json (which release of each app the portal installed),
#    releases\<tag>\ (the extracted releases the apps were installed from, kept for their uninstallers), the
#    wallpaper and the music.
#  * %APPDATA%\bc250-windows-suite\bc250-windows-suite-portal.ini: the settings.
#  * A Start-menu entry in the BC250 Windows Suite folder, and a Desktop shortcut.
#  * The required apps (Win Board Test and Win Quickfix), which the suite always includes: each from its release in
#    bundled\<tag>\, with its own installer, and kept in releases\<tag>\ and installed.json as the portal keeps an
#    app it installs.
# The other apps are installed from the portal, each with its own installer. Nothing goes in the registry.
# BC250_DESKTOP_DIR and BC250_ELEVATED stand in for the Desktop folder and the administrator check in the installer
# tests.
$ErrorActionPreference = 'Stop'

$AppName = 'BC250 Windows Suite'
$Exe = 'Windows-Suite.exe'
$Suite = 'bc250-windows-suite'
$SuiteHome = Join-Path $env:LOCALAPPDATA $Suite
$PortalHome = Join-Path $SuiteHome 'portal'
$AppDir = Join-Path $PortalHome 'app'
$RecordsFile = Join-Path $PortalHome 'installed.json'
$SettingsDir = Join-Path $env:APPDATA $Suite
$Settings = Join-Path $SettingsDir "$Suite-portal.ini"
$MenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$AppName"
$MenuEntry = Join-Path $MenuDir "$AppName.lnk"
if ($env:BC250_DESKTOP_DIR) { $DesktopDir = $env:BC250_DESKTOP_DIR } else { $DesktopDir = [Environment]::GetFolderPath('Desktop') }
$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"
$Src = $PSScriptRoot

function Info($text) { Write-Host '==> ' -ForegroundColor Magenta -NoNewline; Write-Host $text }
function Die($text) { Write-Host "ERROR: $text" -ForegroundColor Red; exit 1 }
function Usage { Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 3 -First 4 | ForEach-Object { $_ -replace '^# ?', '' } }

function Elevated {
    if ($env:BC250_ELEVATED) { return $env:BC250_ELEVATED -eq '1' }
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Remove-IfThere($path) {
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
}

function Remove-IfEmpty($folder) {
    if ((Test-Path -LiteralPath $folder) -and -not (Get-ChildItem -LiteralPath $folder -Force)) {
        Remove-Item -LiteralPath $folder -Force
    }
}

function Get-Build {
    # The sha256 of the zip this release folder was unpacked from: <tag>.zip beside the folder, as the portal's own
    # update and a download unpacked by hand leave it. "" when it is not there: the portal then offers the newest
    # build once.
    $zip = Join-Path (Split-Path -Parent $Src) "$(Split-Path -Leaf $Src).zip"
    if (Test-Path -LiteralPath $zip) { return (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLower() }
    return ''
}

function Install-Folder($new, $dir, $name) {
    # $new in the place of $dir, deleting nothing of $dir until $new is in place. A running program cannot be
    # replaced on Windows: the installer stops and says so. A folder a process uses as its working directory (the
    # window an older portal's update ran in) cannot be removed or renamed: then its contents move instead, and the
    # folder stays.
    $running = Get-Process -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -and $_.Path.StartsWith("$dir\", [StringComparison]::OrdinalIgnoreCase) }
    if ($running) { Remove-IfThere $new; Die "$dir could not be replaced: close $name first." }
    $old = "$dir.old"
    try { Remove-IfThere $old } catch { $old = "$dir.old-" + [guid]::NewGuid().ToString('N').Substring(0, 8) }
    if (Test-Path -LiteralPath $dir) {
        try {
            Rename-Item -LiteralPath $dir -NewName (Split-Path -Leaf $old) -ErrorAction Stop
        } catch {
            New-Item -ItemType Directory -Force -Path $old | Out-Null
            $moved = @()
            try {
                foreach ($item in Get-ChildItem -LiteralPath $dir -Force) {
                    Move-Item -LiteralPath $item.FullName -Destination $old -ErrorAction Stop
                    $moved += $item.Name
                }
            } catch {
                foreach ($item in $moved) { Move-Item -LiteralPath (Join-Path $old $item) -Destination $dir }
                Remove-IfThere $new
                Die "$dir could not be replaced: close $name first. ($_)"
            }
            foreach ($item in Get-ChildItem -LiteralPath $new -Force) {
                Move-Item -LiteralPath $item.FullName -Destination $dir
            }
            Remove-IfThere $new
            try { Remove-IfThere $old } catch { }
            return
        }
    }
    Rename-Item -LiteralPath $new -NewName (Split-Path -Leaf $dir)
    try { Remove-IfThere $old } catch { }
}

function New-Shortcut($link, $target) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $link) | Out-Null
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
    $shortcut.TargetPath = $target
    $shortcut.WorkingDirectory = Split-Path -Parent $target
    $shortcut.IconLocation = "$target,0"
    $shortcut.Description = $AppName
    $shortcut.Save()
}

function Write-Record($key, $tag) {
    # installed.json gets the app's tag, as the portal writes it when it installs an app
    $records = Read-Records
    $records[$key] = $tag
    $sorted = [ordered]@{}
    foreach ($name in ($records.Keys | Sort-Object)) { $sorted[$name] = $records[$name] }
    New-Item -ItemType Directory -Force -Path $PortalHome | Out-Null
    $tmp = "$RecordsFile.tmp"
    [IO.File]::WriteAllText($tmp, (ConvertTo-Json $sorted) + "`n")
    Move-Item -LiteralPath $tmp -Destination $RecordsFile -Force
}

function Install-Required($folder) {
    # A bundled release, win-<key>-v<x.y.z>: its own installer, as apps.toml's install command runs it. Then the
    # release goes in releases\<tag>\ for its uninstaller, the app's older releases there go, and installed.json
    # names the tag.
    $tag = Split-Path -Leaf $folder
    if ($tag -notmatch '^win-(?<key>[a-z0-9-]+)-v\d+\.\d+\.\d+$') { Die "bundled\$tag is not a release folder." }
    $key = $Matches['key']
    Info "Installing $tag"
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $folder 'install.ps1') --no-desktop-shortcut
    if ($LASTEXITCODE -ne 0) { Die "$tag could not be installed: its installer stopped (exit code $LASTEXITCODE)." }
    $releases = Join-Path $PortalHome 'releases'
    $kept = Join-Path $releases $tag
    New-Item -ItemType Directory -Force -Path $releases | Out-Null
    Get-ChildItem -LiteralPath $releases -Directory |
        Where-Object { $_.Name -match "^win-$key-v\d+\.\d+\.\d+$" } |
        ForEach-Object { Remove-IfThere $_.FullName }
    Copy-Item -LiteralPath $folder -Destination $kept -Recurse
    Write-Record $key $tag
}

function Read-Records {
    # installed.json: which release of each app the portal installed (bc250_portal/sources.py writes it)
    $records = @{}
    if (Test-Path -LiteralPath $RecordsFile) {
        try {
            $data = Get-Content -Raw -LiteralPath $RecordsFile | ConvertFrom-Json
            foreach ($property in $data.PSObject.Properties) { $records[$property.Name] = [string]$property.Value }
        } catch { }
    }
    return $records
}

$DesktopShortcut = $true
$Uninstall = $false
$Purge = $false
foreach ($arg in $args) {
    switch -CaseSensitive ($arg) {
        '--no-desktop-shortcut' { $DesktopShortcut = $false }
        '--uninstall' { $Uninstall = $true }
        '--purge' { $Purge = $true }
        { $_ -in '-h', '--help' } { Usage; exit 0 }
        default { Usage | Write-Host; Die "Unknown option: $arg" }
    }
}
if ($Purge -and -not $Uninstall) { Die '--purge only goes with --uninstall.' }

if (Elevated) { Die "Run this as your own user, not as administrator: the suite and its shortcuts belong in your own folders." }

if ($Uninstall) {
    $left = @($MenuEntry, $DesktopIcon, $AppDir)
    if ($Purge) { $left += @($Settings, $PortalHome) }
    if (-not ($left | Where-Object { Test-Path -LiteralPath $_ })) {
        Info "$AppName is not installed: nothing to remove."
        exit 0
    }
    Info 'Removing the Start-menu entry, the Desktop shortcut and the portal'
    Remove-IfThere $MenuEntry
    Remove-IfThere $DesktopIcon
    try { Remove-IfThere $AppDir } catch { Die "$AppDir could not be removed: close $AppName first. ($_)" }
    $records = Read-Records
    if ($records.Count) {
        Info ("Still installed (the portal installed them): " + (($records.Keys | Sort-Object) -join ', ') +
              ". Remove each from the portal before you remove the portal, or with its own installer.")
    }
    if ($Purge) {
        Info 'Removing the settings and the state'
        Remove-IfThere $Settings
        if (-not $records.Count) { Remove-IfThere $PortalHome }
        Remove-IfEmpty $SettingsDir
    } else {
        Info "Keeping your settings in $Settings and the state in $PortalHome"
    }
    Remove-IfEmpty $MenuDir
    Remove-IfEmpty $SuiteHome
    Info "$AppName is uninstalled."
    exit 0
}

# --- Checks ------------------------------------------------------------------------------------
$Program = Join-Path $Src 'program'
if (-not (Test-Path -LiteralPath (Join-Path $Program $Exe))) {
    Die ("No program\$Exe beside install.ps1: this installs a release (win-portal-v<x.y.z>.zip, unpacked). " +
         'Build a release with tools/build_release.py.')
}

# --- The required apps, bundled in the release ---------------------------------------------------
# First, while the release folder is whole: the portal's own update runs this script from a folder under the
# portal's state.
$Bundled = Join-Path $Src 'bundled'
if (Test-Path -LiteralPath $Bundled) {
    foreach ($folder in Get-ChildItem -LiteralPath $Bundled -Directory | Sort-Object Name) {
        Install-Required $folder.FullName
    }
}

# --- The portal --------------------------------------------------------------------------------
Info "Installing $AppName in $AppDir"
$New = "$AppDir.new"
Remove-IfThere $New
New-Item -ItemType Directory -Force -Path $New | Out-Null
Copy-Item -Path (Join-Path $Program '*') -Destination $New -Recurse -Force
foreach ($file in 'LICENSE', 'THIRD-PARTY-NOTICES.txt') {
    if (Test-Path -LiteralPath (Join-Path $Src $file)) { Copy-Item -LiteralPath (Join-Path $Src $file) -Destination $New }
}
$Build = Get-Build
if ($Build) { [IO.File]::WriteAllText((Join-Path $New 'build.sha256'), "$Build  $(Split-Path -Leaf $Src).zip`n") }
Install-Folder $New $AppDir $AppName

# --- Shortcuts ---------------------------------------------------------------------------------
$Target = Join-Path $AppDir $Exe
Info "Adding $AppName to the Start menu"
New-Shortcut $MenuEntry $Target
if ($DesktopShortcut) {
    Info 'Adding a Desktop shortcut'
    New-Shortcut $DesktopIcon $Target
} else {
    Remove-IfThere $DesktopIcon
}
Info "$AppName is installed. Start it from the Start menu, or run $Target"
