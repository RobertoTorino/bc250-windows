# SPDX-License-Identifier: GPL-3.0-or-later
# Installs Logwatch Manager from the extracted release (win-logwatch-v<x.y.z>.zip):
#
#   powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
#   powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps settings and log
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings and log
#
# Run it as your own user, not as administrator: everything goes in your own folders.
#  * %LOCALAPPDATA%\bc250-windows-suite\win-logwatch\app: the program (Logwatch-Manager.exe with the Python, Qt and bc250_core it was
#    tested with), its LICENSE and THIRD-PARTY-NOTICES.txt.
#  * %LOCALAPPDATA%\bc250-windows-suite\win-logwatch: the log.
#  * %APPDATA%\bc250-windows-suite\win-logwatch.ini: the settings, and beside it win-logwatch-ignored.json: the ignored lines.
#  * A Start-menu entry in the BC250 Windows Suite folder, and a Desktop shortcut.
# This installs no service: Turn on in the app does. An update gives a service that is there the new version, for which
# Windows asks for an administrator; on a no the old one keeps running. --uninstall takes the service away first, for which
# Windows asks for an administrator, and --purge the recorded logs in %ProgramData%\bc250-windows-suite\logwatch too.
# BC250_DESKTOP_DIR, BC250_ELEVATED and BC250_SERVICE_TEST stand in for the Desktop folder, the administrator check and
# the service in the installer tests (tools/installer-tests/logwatch.ps1).
$ErrorActionPreference = 'Stop'

$AppId = 'win-logwatch'
$AppName = 'Logwatch Manager'
$Exe = 'Logwatch-Manager.exe'
$Suite = 'bc250-windows-suite'
$SuiteName = 'BC250 Windows Suite'
$AppHome = Join-Path $env:LOCALAPPDATA "$Suite\$AppId"
$AppDir = Join-Path $AppHome 'app'
$Settings = Join-Path $env:APPDATA "$Suite\$AppId.ini"
$Ignored = Join-Path $env:APPDATA "$Suite\$AppId-ignored.json"
$MenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$SuiteName"
$MenuEntry = Join-Path $MenuDir "$AppName.lnk"
if ($env:BC250_DESKTOP_DIR) { $DesktopDir = $env:BC250_DESKTOP_DIR } else { $DesktopDir = [Environment]::GetFolderPath('Desktop') }
$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"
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

function Test-Service {
    if ($env:BC250_SERVICE_TEST) { return $env:BC250_SERVICE_TEST -ne 'none' }
    return [bool](Get-Service -Name 'LogwatchService' -ErrorAction SilentlyContinue)
}

function Set-ServiceByApp($action) {
    # The service and its copy in Program Files, by the installed app as administrator (control.py): its exit code.
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $line = '--set {0} --home "{1}" --config "{2}" --user {3}' -f $action, $env:LOCALAPPDATA, $env:APPDATA, $sid
    if ($env:BC250_SERVICE_TEST) {
        Set-Content -LiteralPath $env:BC250_SERVICE_TEST -Value $line -Encoding ascii
        return [int]$env:BC250_SERVICE_CODE
    }
    try {
        return (Start-Process -FilePath (Join-Path $AppDir $Exe) -ArgumentList $line -Verb RunAs -WindowStyle Hidden -Wait -PassThru).ExitCode
    } catch { return 1 }
}

function Update-Service {
    # The service runs its own copy of the program, which the install of the app does not reach. Not asked when that
    # copy has this version already.
    if (-not (Test-Service)) { return }
    $file = Join-Path $env:ProgramData "$Suite\logwatch\service.json"
    try { $has = [string](Get-Content -Raw -LiteralPath $file -ErrorAction Stop | ConvertFrom-Json).version } catch { $has = '' }
    if ($has -and (Split-Path -Leaf $Src) -eq "$AppId-v$has") { return }
    Info 'Updating Logwatch Service. Windows asks for an administrator''s approval.'
    if ((Set-ServiceByApp 'on') -eq 0) { Info 'Logwatch Service has the new version too' }
    else { Info "Logwatch Service was not updated. Choose Turn on on the Service page of $AppName" }
}

function Remove-Service {
    $data = Join-Path $env:ProgramData "$Suite\logwatch"
    $service = Test-Service
    $lines = $Purge -and (Test-Path -LiteralPath $data)
    if (-not ($service -or $lines)) { return }
    $program = Join-Path $AppDir $Exe
    if (-not (Test-Path -LiteralPath $program)) {
        Die "Logwatch Service or its logs are still there, and only the app can remove them. Install $AppName again, then remove it."
    }
    if ($Purge) { $action = 'remove' } else { $action = 'uninstall' }
    Info 'Removing Logwatch Service. Windows asks for an administrator''s approval.'
    if ((Set-ServiceByApp $action) -ne 0) { Die "Logwatch Service was not removed, so the app stays too. Allow it when Windows asks, or see the log in $AppHome." }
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
    $left = @($AppDir, $MenuEntry, $DesktopIcon)
    if ($Purge) { $left += @($Settings, $Ignored, $AppHome) }
    if (-not ($left | Where-Object { Test-Path -LiteralPath $_ })) {
        Info "$AppName is not installed. There is nothing to remove."
        exit 0
    }
    Remove-Service
    Info 'Removing the Start-menu entry, the Desktop shortcut and the app'
    Remove-IfThere $MenuEntry
    Remove-IfThere $DesktopIcon
    Remove-IfEmpty $MenuDir
    try { Remove-IfThere $AppDir } catch { Die "$AppDir could not be removed. Close $AppName first. ($_)" }
    if ($Purge) {
        Info 'Removing the settings, the ignored lines and the log'
        Remove-IfThere $Settings
        Remove-IfThere $Ignored
        Remove-IfThere $AppHome
        Remove-IfEmpty (Split-Path -Parent $Settings)
    } else {
        Info "Keeping your settings in $Settings, any ignored lines in $Ignored, the app's log in $AppHome and any recorded logs in $env:ProgramData\$Suite\logwatch"
        Remove-IfEmpty $AppHome
    }
    Remove-IfEmpty (Split-Path -Parent $AppHome)
    Info "$AppName is uninstalled."
    exit 0
}

# --- Checks ------------------------------------------------------------------------------------
$Program = Join-Path $Src 'program'
if (-not (Test-Path -LiteralPath (Join-Path $Program $Exe))) {
    Die ("No program\$Exe beside install.ps1: this installs a release (win-logwatch-v<x.y.z>.zip, unpacked). From the " +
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
# A message can still wait until nothing is full screen, and it runs from the old program
Get-CimInstance Win32_Process -Filter "Name='$Exe'" -ErrorAction SilentlyContinue |
    Where-Object { ([string]$_.ExecutablePath).StartsWith("$AppDir\", [StringComparison]::OrdinalIgnoreCase) -and $_.CommandLine -match ' --(notify|failed)\b' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Wait-Process -Id $_.ProcessId -Timeout 5 -ErrorAction SilentlyContinue }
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
Update-Service
Info "$AppName is installed. Start it from the Start menu, or run $Target"
Remove-Download
