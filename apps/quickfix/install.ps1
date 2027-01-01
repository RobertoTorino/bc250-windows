# SPDX-License-Identifier: GPL-3.0-or-later
# Installs Win Quickfix from the extracted release (win-quickfix-v<x.y.z>.zip):
#
#   powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
#   powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps settings and log
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings and log
#
# Run it as your own user, not as administrator: everything goes in your own folders.
#  * %LOCALAPPDATA%\bc250-windows-suite\win-quickfix\app: the program (Win-Quickfix.exe with the Python, Qt and bc250_core it was
#    tested with), its LICENSE and THIRD-PARTY-NOTICES.txt.
#  * %LOCALAPPDATA%\bc250-windows-suite\win-quickfix: the log.
#  * %APPDATA%\bc250-windows-suite\win-quickfix.ini: the settings.
#  * A Start-menu entry in the BC250 Windows Suite folder, and a Desktop shortcut.
#  * Made by the app, when Rescue is turned on: "Win Quickfix Rescue.lnk" in your Startup folder. An install or update
#    lets it start the installed program and starts Rescue's service again. --uninstall stops the service and removes
#    the shortcut.
# Nothing goes in the registry.
# BC250_DESKTOP_DIR, BC250_STARTUP_DIR and BC250_ELEVATED stand in for the Desktop and Startup folders and the
# administrator check in the installer tests (tools/installer-tests/quickfix.ps1).
$ErrorActionPreference = 'Stop'

$AppId = 'win-quickfix'
$AppName = 'Win Quickfix'
$Exe = 'Win-Quickfix.exe'
$Suite = 'bc250-windows-suite'
$SuiteName = 'BC250 Windows Suite'
$AppHome = Join-Path $env:LOCALAPPDATA "$Suite\$AppId"
$AppDir = Join-Path $AppHome 'app'
$Settings = Join-Path $env:APPDATA "$Suite\$AppId.ini"
$MenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$SuiteName"
$MenuEntry = Join-Path $MenuDir "$AppName.lnk"
if ($env:BC250_DESKTOP_DIR) { $DesktopDir = $env:BC250_DESKTOP_DIR } else { $DesktopDir = [Environment]::GetFolderPath('Desktop') }
$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"
if ($env:BC250_STARTUP_DIR) { $StartupDir = $env:BC250_STARTUP_DIR } else { $StartupDir = [Environment]::GetFolderPath('Startup') }
$RescueLink = Join-Path $StartupDir "$AppName Rescue.lnk"     # rescue.link()
$Src = $PSScriptRoot

function Info($text) { Write-Host '==> ' -ForegroundColor Magenta -NoNewline; Write-Host $text }
function Die($text) { Write-Host "ERROR: $text" -ForegroundColor Red; exit 1 }
function Usage { Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 1 -First 6 | ForEach-Object { $_ -replace '^# ?', '' } }

function Elevated {
    if ($env:BC250_ELEVATED) { return $env:BC250_ELEVATED -eq '1' }
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Remove-IfThere($path) {
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
}

# Rescue's service of the installed app that runs now: the program in $AppDir, started with --rescue.
function Stop-Rescue {
    if ($env:BC250_STARTUP_DIR) { return }                    # a test: no service of the user's is touched
    $found = @(Get-CimInstance Win32_Process -Filter "Name='$Exe'" |
        Where-Object { $_.CommandLine -like '*--rescue*' -and $_.ExecutablePath -and
            $_.ExecutablePath.StartsWith("$AppDir\", [StringComparison]::OrdinalIgnoreCase) })
    foreach ($process in $found) {
        Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
        Wait-Process -Id $process.ProcessId -Timeout 5 -ErrorAction SilentlyContinue
    }
}

function Remove-IfEmpty($folder) {
    if ((Test-Path -LiteralPath $folder) -and -not (Get-ChildItem -LiteralPath $folder -Force)) {
        Remove-Item -LiteralPath $folder -Force
    }
}

function Install-Folder($new, $dir, $name) {
    # $new in the place of $dir, deleting nothing of $dir until $new is in place: a folder a process uses as its
    # working directory cannot be removed or renamed, so then its contents move instead, and the folder stays.
    $running = Get-Process -ErrorAction SilentlyContinue |
        Where-Object { ([string]$_.Path).StartsWith("$dir\", [StringComparison]::OrdinalIgnoreCase) }
    if ($running) { Remove-IfThere $new; Die "$dir could not be replaced. Close $name first." }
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
                Die "$dir could not be replaced. Close $name first. ($_)"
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

function Remove-Download {
    # After an install from a download: the zip, its SHA256SUMS and the unpacked folder, on a yes. Not asked when
    # the portal runs the installer (its releases are in the suite's folder), or when nobody can answer;
    # BC250_REMOVE_DOWNLOAD (y or n) answers in the installer tests.
    $suiteData = Join-Path $env:LOCALAPPDATA "$Suite\"
    if ($Src.StartsWith($suiteData, [StringComparison]::OrdinalIgnoreCase)) { return }
    $tag = Split-Path -Leaf $Src
    $downloads = Split-Path -Parent $Src
    $zip = Join-Path $downloads "$tag.zip"
    if (-not (Test-Path -LiteralPath $zip)) { return }
    $sums = @(Get-ChildItem -LiteralPath $downloads -File -Filter 'SHA256SUMS*' |
        Where-Object { (Get-Content -Raw -LiteralPath $_.FullName) -match "\s\*?$([regex]::Escape("$tag.zip"))\s*$" })
    $answer = $env:BC250_REMOVE_DOWNLOAD
    if (-not $answer) {
        if (-not [Environment]::UserInteractive -or [Console]::IsInputRedirected) { return }
        $names = (@("$tag.zip") + ($sums | ForEach-Object { $_.Name }) + @("$tag\")) -join ', '
        $answer = Read-Host "Remove the download from $downloads ($names)? [Y/n]"
    }
    if ($answer -and $answer -notmatch '^\s*y') { Info "Keeping the download in $downloads"; return }
    Set-Location -LiteralPath $downloads
    [Environment]::CurrentDirectory = $downloads           # out of the unpacked folder, so it can go
    Remove-IfThere $zip
    foreach ($file in $sums) { Remove-IfThere $file.FullName }
    try {
        Remove-IfThere $Src
        Info 'Removed the download'
    } catch {
        Info "Removed the zip and SHA256SUMS. Delete $Src yourself once no window is open in it"
    }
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

if (Elevated) { Die "Run this as your own user, not as administrator. The app and its shortcuts belong in your own folders." }

if ($Uninstall) {
    $left = @($AppDir, $MenuEntry, $DesktopIcon, $RescueLink)
    if ($Purge) { $left += @($Settings, $AppHome) }
    if (-not ($left | Where-Object { Test-Path -LiteralPath $_ })) {
        Info "$AppName is not installed. There is nothing to remove."
        exit 0
    }
    if (Test-Path -LiteralPath $RescueLink) { Info 'Stopping Rescue and removing its Startup shortcut' }
    Stop-Rescue
    Remove-IfThere $RescueLink
    Info 'Removing the Start-menu entry, the Desktop shortcut and the app'
    Remove-IfThere $MenuEntry
    Remove-IfThere $DesktopIcon
    Remove-IfEmpty $MenuDir
    try { Remove-IfThere $AppDir } catch { Die "$AppDir could not be removed. Close $AppName first. ($_)" }
    if ($Purge) {
        Info 'Removing the settings, the logs and the app''s other files'
        Remove-IfThere $Settings
        Remove-IfThere $AppHome
        Remove-IfEmpty (Split-Path -Parent $Settings)
    } else {
        Info "Keeping your settings in $Settings, and the logs and the app's other files in $AppHome"
        Remove-IfEmpty $AppHome
    }
    Remove-IfEmpty (Split-Path -Parent $AppHome)
    Info "$AppName is uninstalled."
    exit 0
}

# --- Checks ------------------------------------------------------------------------------------
$Program = Join-Path $Src 'program'
if (-not (Test-Path -LiteralPath (Join-Path $Program $Exe))) {
    Die ("No program\$Exe beside install.ps1: this installs a release (win-quickfix-v<x.y.z>.zip, unpacked). From the " +
         'checkout, start the app with run.ps1, or build a release with tools/build_release.py.')
}

# --- The app -----------------------------------------------------------------------------------
Info "Installing $AppName in $AppDir"
$New = "$AppDir.new"
Remove-IfThere $New
# The portal's release folder is on the same disk: its program moves, so the files it shares with other programs stay
# shared. A download is copied, and so is a program that cannot move.
$Moved = $false
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $New) | Out-Null
if ($Src.StartsWith((Join-Path $env:LOCALAPPDATA "$Suite\"), [StringComparison]::OrdinalIgnoreCase)) {
    try { Move-Item -LiteralPath $Program -Destination $New -ErrorAction Stop; $Moved = $true } catch { Remove-IfThere $New }
}
if (-not $Moved) {
    New-Item -ItemType Directory -Force -Path $New | Out-Null
    Copy-Item -Path (Join-Path $Program '*') -Destination $New -Recurse -Force
}
foreach ($file in 'LICENSE', 'THIRD-PARTY-NOTICES.txt', 'MANUAL.md') {
    if (Test-Path -LiteralPath (Join-Path $Src $file)) { Copy-Item -LiteralPath (Join-Path $Src $file) -Destination $New }
}
Stop-Rescue                                                   # the service of the release before this one
Install-Folder $New $AppDir $AppName

# --- Shortcuts ---------------------------------------------------------------------------------
$Target = Join-Path $AppDir $Exe
Info "Adding $AppName to the Start menu ($SuiteName)"
New-Shortcut $MenuEntry $Target
if ($DesktopShortcut) {
    Info 'Adding a Desktop shortcut'
    New-Shortcut $DesktopIcon $Target
} else {
    Remove-IfThere $DesktopIcon
}
if (Test-Path -LiteralPath $RescueLink) {
    # Turned on in another copy of the app, such as a checkout: its Python may be gone, and then Windows shows an error
    # at every sign-in.
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($RescueLink)
    if ($shortcut.TargetPath -ne $Target -or $shortcut.Arguments -ne '--rescue') {
        Info "Rescue's Startup shortcut starts the installed app now"
        $shortcut.TargetPath = $Target
        $shortcut.Arguments = '--rescue'
        $shortcut.WorkingDirectory = $AppDir
        $shortcut.Description = "$AppName, Rescue's controller service"
        $shortcut.Save()
    }
    if (-not $env:BC250_STARTUP_DIR) {
        Info 'Starting Rescue again'
        Start-Process -FilePath $Target -ArgumentList '--rescue' -WorkingDirectory $AppDir
    }
}
Info "$AppName is installed. Start it from the Start menu, or run $Target"
Remove-Download
