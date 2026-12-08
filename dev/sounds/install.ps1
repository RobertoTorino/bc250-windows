# SPDX-License-Identifier: GPL-3.0-or-later
# Installs Nexus Sound Lab for the current user: a Start-menu entry and a Desktop shortcut that start run.ps1 in this
# checkout. Nothing is copied: the app runs from the checkout it lives in, so it always runs the checkout's own code.
# It is not part of a portal's releases. Moving the checkout needs install.ps1 again.
#
#   powershell -ExecutionPolicy Bypass -File dev\sounds\install.ps1                          # Start menu and Desktop
#   powershell -ExecutionPolicy Bypass -File dev\sounds\install.ps1 --no-desktop-shortcut    # Start-menu entry only
#   powershell -ExecutionPolicy Bypass -File dev\sounds\install.ps1 --uninstall              # remove them; the checkout, the settings and the sounds it played stay
#   powershell -ExecutionPolicy Bypass -File dev\sounds\install.ps1 --uninstall --purge      # also remove the settings and the sounds it played
#
# Run it as your own user, not as administrator. The shortcuts start run.ps1 in a hidden PowerShell window.
# The icon is written to %LOCALAPPDATA%\bc250-windows-suite\nexus-sound-lab, where the sounds it played are kept too.
# The settings are %APPDATA%\bc250-windows-suite\nexus-sound-lab.ini. Nothing goes in the registry.
# BC250_DESKTOP_DIR and BC250_ELEVATED stand in for the Desktop folder and the administrator check in the installer
# test (tools/installer-tests/sounds.ps1).
$ErrorActionPreference = 'Stop'

$AppId = 'nexus-sound-lab'
$AppName = 'Nexus Sound Lab'
$Suite = 'bc250-windows-suite'
$App = $PSScriptRoot
$Repo = (Resolve-Path (Join-Path $App '..\..')).Path
$SuiteHome = Join-Path $env:LOCALAPPDATA $Suite
$DataDir = Join-Path $SuiteHome $AppId
$ConfigDir = Join-Path $env:APPDATA $Suite
$Settings = Join-Path $ConfigDir "$AppId.ini"
$Icon = Join-Path $DataDir "$AppId.ico"
$MenuEntry = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$AppName.lnk"
if ($env:BC250_DESKTOP_DIR) { $DesktopDir = $env:BC250_DESKTOP_DIR } else { $DesktopDir = [Environment]::GetFolderPath('Desktop') }
$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"

function Info($text) { Write-Host '==> ' -ForegroundColor Magenta -NoNewline; Write-Host $text }
function Die($text) { Write-Host "ERROR: $text" -ForegroundColor Red; exit 1 }
function Usage { Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 1 -First 8 | ForEach-Object { $_ -replace '^# ?', '' } }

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

# A .lnk takes its icon from an .ico: one that holds the app's 128 px PNG as it is (Windows reads PNG in an .ico).
function Write-Icon($png, $ico) {
    $bytes = [IO.File]::ReadAllBytes($png)
    $stream = New-Object IO.MemoryStream
    $writer = New-Object IO.BinaryWriter($stream)
    $writer.Write([UInt16]0); $writer.Write([UInt16]1); $writer.Write([UInt16]1)      # an icon with one image
    $writer.Write([Byte]128); $writer.Write([Byte]128); $writer.Write([Byte]0); $writer.Write([Byte]0)
    $writer.Write([UInt16]1); $writer.Write([UInt16]32); $writer.Write([UInt32]$bytes.Length); $writer.Write([UInt32]22)
    $writer.Write($bytes)
    $writer.Flush()
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ico) | Out-Null
    [IO.File]::WriteAllBytes($ico, $stream.ToArray())
}

function New-Shortcut($link) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $link) | Out-Null
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
    $shortcut.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$(Join-Path $App 'run.ps1')`""
    $shortcut.WorkingDirectory = $App
    $shortcut.WindowStyle = 7                                   # minimized: no console shows while it starts
    $shortcut.IconLocation = "$Icon,0"
    $shortcut.Description = "Make and try short sound effects for the suites' windows ($Repo)"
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
        default { Die "Unknown option: $arg (use --help)." }
    }
}
if ($Purge -and -not $Uninstall) { Die '--purge only goes with --uninstall.' }

if (Elevated) { Die 'Run this as your own user, not as administrator.' }

if ($Uninstall) {
    $left = @($MenuEntry, $DesktopIcon, $Icon)
    if ($Purge) { $left += @($Settings, $DataDir) }
    if (-not ($left | Where-Object { Test-Path -LiteralPath $_ })) {
        Info "$AppName is not installed: nothing to remove."
        exit 0
    }
    Info 'Removing the Start-menu entry, the Desktop shortcut and the icon'
    Remove-IfThere $MenuEntry
    Remove-IfThere $DesktopIcon
    Remove-IfThere $Icon
    if ($Purge) {
        Info 'Removing the settings and the sounds it played'
        Remove-IfThere $Settings
        Remove-IfThere $DataDir
        Remove-IfEmpty $ConfigDir
        Remove-IfEmpty $SuiteHome
        Info "$AppName is removed. The checkout stays."
    } else {
        Remove-IfEmpty $DataDir
        Remove-IfEmpty $SuiteHome
        Info "$AppName is removed. The checkout, its settings and the sounds it played stay."
    }
    exit 0
}

if (-not (Test-Path -LiteralPath (Join-Path $Repo '.venv-windows\Scripts\python.exe'))) {
    Info 'Note: no .venv-windows yet. Create it from the repository''s root before you start the app:'
    Write-Host '  py -m venv .venv-windows; .venv-windows\Scripts\python.exe -m pip install -r requirements-dev.txt'
}

Write-Icon (Join-Path $App 'images\nexus-sound-lab-128.png') $Icon
Info 'Adding the Start-menu entry'
New-Shortcut $MenuEntry
if ($DesktopShortcut) {
    Info 'Adding the Desktop shortcut'
    New-Shortcut $DesktopIcon
} else {
    Remove-IfThere $DesktopIcon
}
Info "Done. Start `"$AppName`" from the Start menu$(if ($DesktopShortcut) { ' or the Desktop' }), or run dev\sounds\run.ps1"
