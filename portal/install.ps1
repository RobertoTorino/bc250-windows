# SPDX-License-Identifier: GPL-3.0-or-later
# Installs the BC250 Windows Suite portal from the extracted portal release (win-portal-v<x.y.z>.zip):
#
#   powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
#   powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # the Start-menu entry only
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # the portal, Board Test, Quickfix, the others asked
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove the settings and the state
#   powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --all        # the whole suite, one question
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
# --uninstall removes the portal, Board Test and Quickfix, and asks about each other app that is installed: y
# uninstalls it, s skips it, c cancels the whole uninstall before anything is removed. --all asks once for the whole
# suite instead, and with --purge the apps' own settings go too. Each app goes with its own installer, from the
# release the portal kept for it. The shared cache of upstream versions goes with the last app.
# BC250_DESKTOP_DIR, BC250_STARTUP_DIR and BC250_ELEVATED stand in for the Desktop and Startup folders and the
# administrator check in the installer tests, BC250_INTERACTIVE for a terminal.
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
$LogDir = Join-Path $SuiteHome $Suite
$Releases = Join-Path $PortalHome 'releases'
$Upstream = Join-Path $SuiteHome 'upstream'
$MenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$AppName"
$MenuEntry = Join-Path $MenuDir "$AppName.lnk"
if ($env:BC250_DESKTOP_DIR) { $DesktopDir = $env:BC250_DESKTOP_DIR } else { $DesktopDir = [Environment]::GetFolderPath('Desktop') }
$DesktopIcon = Join-Path $DesktopDir "$AppName.lnk"
if ($env:BC250_STARTUP_DIR) { $StartupDir = $env:BC250_STARTUP_DIR } else { $StartupDir = [Environment]::GetFolderPath('Startup') }
$StartupEntry = Join-Path $StartupDir "$AppName.lnk"
$Src = $PSScriptRoot

function Info($text) { Write-Host '==> ' -ForegroundColor Magenta -NoNewline; Write-Host $text }
function Die($text) { Write-Host "ERROR: $text" -ForegroundColor Red; exit 1 }
function Usage { Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 3 -First 5 | ForEach-Object { $_ -replace '^# ?', '' } }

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

$Zip = Join-Path (Split-Path -Parent $Src) "$(Split-Path -Leaf $Src).zip"

function Get-Build {
    # The line of build.sha256: the sha256 of the zip this release folder was unpacked from, <tag>.zip beside the
    # folder, as the portal's own update and a download unpacked by hand leave it. Once the zip is removed below,
    # the copy of that line in the release folder, so install.ps1 run again from there still records the build.
    # "" without either: the portal then offers the newest build once.
    if (Test-Path -LiteralPath $Zip) {
        return "$((Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLower())  $(Split-Path -Leaf $Zip)`n"
    }
    $kept = Join-Path $Src 'build.sha256'
    if (Test-Path -LiteralPath $kept) { return [IO.File]::ReadAllText($kept) }
    return ''
}

function Remove-Download {
    # The download is unpacked and recorded now: the zip goes, and the SHA256SUMS beside it when it lists that zip
    # (another download's SHA256SUMS stays). The unpacked folder stays.
    if (-not (Test-Path -LiteralPath $Zip)) { return }
    $name = Split-Path -Leaf $Zip
    $sums = Join-Path (Split-Path -Parent $Zip) 'SHA256SUMS'
    $removed = $name
    if ((Test-Path -LiteralPath $sums) -and
        (Get-Content -LiteralPath $sums | Where-Object { (-split $_)[1] -replace '^\*', '' -eq $name })) {
        Remove-Item -LiteralPath $sums -Force
        $removed = "$name and SHA256SUMS"
    }
    Remove-Item -LiteralPath $Zip -Force
    Info "Removed the download: $removed"
}

function Install-Folder($new, $dir, $name) {
    # $new in the place of $dir, deleting nothing of $dir until $new is in place. A running program cannot be
    # replaced on Windows: the installer stops and says so. A folder a process uses as its working directory (the
    # window an older portal's update ran in) cannot be removed or renamed: then its contents move instead, and the
    # folder stays.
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
    New-Item -ItemType Directory -Force -Path $PortalHome | Out-Null
    Write-Records $records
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
    if ($LASTEXITCODE -ne 0) { Die "$tag could not be installed. Its installer stopped with exit code $LASTEXITCODE." }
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

function Write-Records($records) {
    # installed.json with *records* only, sorted; none: the file goes
    if (-not $records.Count) { Remove-IfThere $RecordsFile; return }
    $sorted = [ordered]@{}
    foreach ($name in ($records.Keys | Sort-Object)) { $sorted[$name] = $records[$name] }
    $tmp = "$RecordsFile.tmp"
    [IO.File]::WriteAllText($tmp, (ConvertTo-Json $sorted) + "`n")
    Move-Item -LiteralPath $tmp -Destination $RecordsFile -Force
}

# --- The uninstall's list of apps ----------------------------------------------------------------
function Read-Manifest {
    # The apps of the installed portal's apps.toml, the one that installed them (else this release's, or the
    # checkout's): key -> name, tag, required, detect and uninstall. Only those fields, each on one line, as
    # portal/tests/test_manifest.py keeps them; the quickfixes' tables and the multi-line texts are skipped.
    $path = @((Join-Path $AppDir '_internal\apps.toml'), (Join-Path $Src 'program\_internal\apps.toml'),
              (Join-Path $Src 'apps.toml')) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    $apps = [ordered]@{}
    if (-not $path) { return $apps }
    $app = $null
    $text = $false
    foreach ($line in Get-Content -LiteralPath $path -Encoding UTF8) {
        if ($text) { if ($line -match '"""\s*$') { $text = $false }; continue }
        if ($line -match '^\[apps\.(?<key>[a-z0-9-]+)\]\s*$') {
            $app = @{ name = $Matches['key']; tag = ''; required = $false; detect = @(); uninstall = @() }
            $apps[$Matches['key']] = $app
            continue
        }
        if ($line -match '^\[') { $app = $null; continue }
        if ($line -match '^\w+ = """') { if ($line -notmatch '""".*"""\s*$') { $text = $true }; continue }
        if ($null -eq $app -or $line -notmatch '^(?<field>name|tag|required|detect|uninstall) = (?<value>.+)$') { continue }
        $field, $value = $Matches['field'], $Matches['value'].Trim()
        $strings = @([regex]::Matches($value, '"((?:[^"\\]|\\.)*)"') |
            ForEach-Object { $_.Groups[1].Value -replace '\\"', '"' -replace '\\\\', '\' })
        switch ($field) {
            'required' { $app.required = $value -eq 'true' }
            { $_ -in 'detect', 'uninstall' } { $app[$field] = $strings }
            default { if ($strings.Count) { $app[$field] = $strings[0] } }
        }
    }
    return $apps
}

function Test-Present($paths) {
    foreach ($path in $paths) {
        if ($path -and (Test-Path -LiteralPath ([Environment]::ExpandEnvironmentVariables($path)))) { return $true }
    }
    return $false
}

function Get-InstallerValue($folder, $name) {
    # $AppId or $AppName as the install.ps1 in $folder sets it, or '' when it does not
    $file = Join-Path $folder 'install.ps1'
    if (-not (Test-Path -LiteralPath $file)) { return '' }
    $found = Select-String -LiteralPath $file -Pattern "^\`$$name = '([^']*)'" | Select-Object -First 1
    if ($found) { return $found.Matches[0].Groups[1].Value }
    return ''
}

function Get-OtherApps($manifest) {
    # The other suite apps that are installed: key, name, the release folder the portal kept for its uninstaller
    # ('' when there is none) and its uninstall commands. An app this portal no longer lists (dropped from the
    # manifest, installed by an earlier portal) is found by the record and release folder the portal kept for it,
    # and uninstalled with that release's installer. An installed app holds only its program, so an app without a
    # kept release cannot be found here.
    $records = Read-Records
    $found = @()
    foreach ($key in $manifest.Keys) {
        $app = $manifest[$key]
        if ($app.required -or -not (Test-Present $app.detect)) { continue }
        $folder = @($records[$key], $app.tag) | Where-Object { $_ } | ForEach-Object { Join-Path $Releases $_ } |
            Where-Object { Test-Path -LiteralPath (Join-Path $_ 'install.ps1') } | Select-Object -First 1
        $found += [pscustomobject]@{ Key = $key; Name = $app.name; Folder = [string]$folder; Commands = @($app.uninstall) }
    }
    $candidates = @{}
    foreach ($key in $records.Keys) { if (-not $manifest.Contains($key)) { $candidates[$key] = $records[$key] } }
    if (Test-Path -LiteralPath $Releases) {
        foreach ($folder in Get-ChildItem -LiteralPath $Releases -Directory) {
            if ($folder.Name -match '^win-(?<key>[a-z0-9-]+)-v\d+\.\d+\.\d+$' -and -not $manifest.Contains($Matches['key']) -and
                -not $candidates.ContainsKey($Matches['key'])) {
                $candidates[$Matches['key']] = $folder.Name
            }
        }
    }
    foreach ($key in ($candidates.Keys | Sort-Object)) {
        $folder = Join-Path $Releases $candidates[$key]
        $appId = Get-InstallerValue $folder 'AppId'
        if (-not $appId -or -not (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA "$Suite\$appId\app"))) { continue }
        $name = Get-InstallerValue $folder 'AppName'
        if (-not $name) { $name = $key }
        $found += [pscustomobject]@{ Key = $key; Name = $name; Folder = $folder
                                     Commands = @('powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall') }
    }
    return $found
}

function Test-Terminal {
    # Whether someone can answer: a console that is not redirected (BC250_INTERACTIVE: the installer tests)
    return [bool]$env:BC250_INTERACTIVE -or ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected)
}

function Read-Answer($prompt, $default) {
    Write-Host -NoNewline "$prompt "
    $line = [Console]::In.ReadLine()
    if ($null -eq $line) { return $default }
    return $line.Trim().ToLower()
}

function Invoke-Uninstaller($app, $purge) {
    # The app's uninstall commands, in its kept release folder, stopping at the first that fails
    $commands = $app.Commands
    if ($purge) { $commands = $commands | ForEach-Object { $_ -replace ' --uninstall( |$)', ' --uninstall --purge$1' } }
    Push-Location -LiteralPath $app.Folder
    try {
        foreach ($command in $commands) {
            $global:LASTEXITCODE = 0
            Invoke-Expression $command
            if ($LASTEXITCODE -ne 0) { return $false }
        }
        return $true
    } catch {
        Write-Host $_
        return $false
    } finally {
        Pop-Location
    }
}

function Remove-AppRecord($key, $folder) {
    # As the portal does after an uninstall: the app's record and the release folder it kept go
    if ($folder -and $folder.StartsWith("$Releases\", [StringComparison]::OrdinalIgnoreCase)) { Remove-IfThere $folder }
    $records = Read-Records
    if ($records.ContainsKey($key)) { $records.Remove($key); Write-Records $records }
}

function Uninstall-OtherApps($manifest) {
    # Asks about every other installed suite app before anything is removed: uninstall it, skip it, or cancel the
    # whole uninstall. Without a terminal nothing is asked and the apps stay, as they are named at the end. With
    # --all, one confirmation instead, then every app goes (with --purge, their settings too); it needs a terminal.
    $list = @(Get-OtherApps $manifest)
    $chosen = @()
    if ($All -and $list.Count) {
        if (-not (Test-Terminal)) { Die '--all needs a terminal to confirm. Nothing was removed.' }
        Info ("WARNING: --all removes the whole suite from this computer: " + (($list | ForEach-Object { $_.Name }) -join ', ') +
              ', with the portal, Board Test and Quickfix.')
        if ($Purge) { Info 'WARNING: --purge removes their settings, history and results as well.' }
        if ((Read-Answer 'Are you sure you want to delete everything permanently? [y/N]' 'n') -notin 'y', 'yes') {
            Info 'Canceled. Nothing was uninstalled.'
            exit 1
        }
        $chosen = @($list | ForEach-Object { $_.Key })
    } elseif ($list.Count -and (Test-Terminal)) {
        Info 'Other suite apps are installed. For each one, type y to remove it, s to skip and keep it, or c to cancel.'
        foreach ($app in $list) {
            while ($true) {
                $answer = Read-Answer "Uninstall $($app.Name)? [y/s/c]" 'c'
                if ($answer -in 'y', 'yes') { $chosen += $app.Key; break }
                if ($answer -in 's', 'skip') { break }
                if ($answer -in 'c', 'cancel') { Info 'Canceled. Nothing was uninstalled.'; exit 1 }
            }
        }
    }
    $failed = @()
    foreach ($app in $list | Where-Object { $_.Key -in $chosen }) {
        if (-not $app.Folder) {
            Info "No uninstaller found for $($app.Name). Remove it with its own install.ps1 --uninstall."
            $failed += $app.Name
            continue
        }
        Info "Removing $($app.Name)"
        if (Invoke-Uninstaller $app ($All -and $Purge)) {
            Remove-AppRecord $app.Key $app.Folder
        } else {
            Info "$($app.Name) could not be removed. See above."
            $failed += $app.Name
        }
    }
    if ($failed.Count) { Info ("Not removed: " + ($failed -join ', ')) }
    if ($Purge -and $chosen.Count -and -not $All) {
        Info 'Their own settings stay. --purge applies to the portal, Board Test and Quickfix. With --all, it applies to every app.'
    }
}

function Uninstall-Required($manifest) {
    # Board Test and Quickfix, which the portal installed with itself: each with its own installer, from the release
    # the portal kept for it
    $records = Read-Records
    foreach ($key in $manifest.Keys) {
        $app = $manifest[$key]
        if (-not $app.required -or -not (Test-Present $app.detect)) { continue }
        $folder = @($records[$key], $app.tag) | Where-Object { $_ } | ForEach-Object { Join-Path $Releases $_ } |
            Where-Object { Test-Path -LiteralPath (Join-Path $_ 'install.ps1') } | Select-Object -First 1
        if (-not $folder) { Info "No uninstaller found for $($app.name). Remove it with its own install.ps1 --uninstall."; continue }
        Info "Removing $($app.name)"
        $entry = [pscustomobject]@{ Key = $key; Name = $app.name; Folder = $folder; Commands = @($app.uninstall) }
        if (-not (Invoke-Uninstaller $entry $Purge)) { Info "$($app.name) could not be removed. See above." }
    }
}

function Optimize-State($manifest) {
    # After the uninstall without --purge: keep only what an app that is still installed needs (its record and the
    # release folder its uninstaller runs from); records and folders of apps that are gone, and the required apps',
    # go. The portal's own update download (portal-update, kept until the next one) goes: it is of a portal that is
    # gone. The rest (the wallpaper, the music) stays; an empty state folder goes.
    $records = Read-Records
    $kept = @{}
    foreach ($key in $records.Keys) {
        $app = $manifest[$key]
        if ($null -eq $app -or (-not $app.required -and (Test-Present $app.detect))) { $kept[$key] = $records[$key] }
    }
    if (Test-Path -LiteralPath $Releases) {
        foreach ($folder in Get-ChildItem -LiteralPath $Releases -Directory) {
            $key = if ($folder.Name -match '^win-(?<key>[a-z0-9-]+)-v\d+\.\d+\.\d+$') { $Matches['key'] } else { $folder.Name }
            if ($folder.Name -notin $kept.Values -and ($manifest.Contains($key) -or -not $kept.ContainsKey($key))) {
                Remove-IfThere $folder.FullName
            }
        }
        Remove-IfEmpty $Releases
    }
    if (Test-Path -LiteralPath $PortalHome) { Write-Records $kept }
    Remove-IfThere (Join-Path $PortalHome 'portal-update')
    Remove-IfEmpty $PortalHome
}

$DesktopShortcut = $true
$Uninstall = $false
$Purge = $false
$All = $false
foreach ($arg in $args) {
    switch -CaseSensitive ($arg) {
        '--no-desktop-shortcut' { $DesktopShortcut = $false }
        '--uninstall' { $Uninstall = $true }
        '--purge' { $Purge = $true }
        '--all' { $All = $true }
        { $_ -in '-h', '--help' } { Usage; exit 0 }
        default { Usage | Write-Host; Die "Unknown option: $arg" }
    }
}
if ($Purge -and -not $Uninstall) { Die '--purge only goes with --uninstall.' }
if ($All -and -not $Uninstall) { Die '--all only goes with --uninstall.' }

if (Elevated) { Die "Run this as your own user, not as administrator. The suite and its shortcuts belong in your own folders." }

if ($Uninstall) {
    $manifest = Read-Manifest
    # Nothing of the portal, of Board Test, of Quickfix or of another suite app: nothing to uninstall
    $left = @($MenuEntry, $DesktopIcon, $StartupEntry, $AppDir)
    if ($Purge) { $left += @($Settings, $PortalHome, $LogDir) }
    $required = @($manifest.Values | Where-Object { $_.required -and (Test-Present $_.detect) })
    if (-not ($left | Where-Object { Test-Path -LiteralPath $_ }) -and -not $required.Count -and -not @(Get-OtherApps $manifest).Count) {
        Info "$AppName is not installed. There is nothing to remove."
        exit 0
    }
    $running = Get-Process -ErrorAction SilentlyContinue |
        Where-Object { ([string]$_.Path).StartsWith("$AppDir\", [StringComparison]::OrdinalIgnoreCase) }
    if ($running) { Die "Close $AppName first. Nothing was removed." }
    Uninstall-OtherApps $manifest
    Uninstall-Required $manifest
    # The other suite apps that stay (skipped, failed, or not asked about without a terminal), read while the
    # portal's list is still there
    $stay = @(Get-OtherApps $manifest | ForEach-Object { $_.Name })
    if (-not $Purge) { Optimize-State $manifest }
    Info 'Removing the Start-menu entry, the Desktop shortcut, the Startup shortcut and the portal'
    Remove-IfThere $MenuEntry
    Remove-IfThere $DesktopIcon
    Remove-IfThere $StartupEntry
    try { Remove-IfThere $AppDir } catch { Die "$AppDir could not be removed. Close $AppName first. ($_)" }
    if ($Purge) {
        Info "Removing the portal's settings, what it remembers and its log"
        Remove-IfThere $Settings
        Remove-IfThere $PortalHome
        Remove-IfThere $LogDir
        Remove-IfEmpty $SettingsDir
    } else {
        Info "Keeping your settings in $Settings, any wallpaper and music track of yours in $PortalHome, and the log in $LogDir"
    }
    if (-not $stay.Count -and (Test-Path -LiteralPath $Upstream)) {
        Info "Removing the suite's cache of upstream versions"
        Remove-IfThere $Upstream
    }
    Remove-IfEmpty $MenuDir
    Remove-IfEmpty $SuiteHome
    if ($stay.Count) {
        Info ("Still installed: " + ($stay -join ', ') + ". Remove them with their own installers, or reinstall the portal.")
    }
    Info "$AppName is uninstalled."
    exit 0
}

# --- Checks ------------------------------------------------------------------------------------
$Program = Join-Path $Src 'program'
if (-not (Test-Path -LiteralPath (Join-Path $Program $Exe))) {
    Die ("No program\$Exe beside install.ps1: this installs a release (win-portal-v<x.y.z>.zip, unpacked). " +
         'Build a release with tools/build_release.py.')
}
$Bundled = Join-Path $Src 'bundled'
foreach ($required in @('check', 'Win Board Test'), @('quickfix', 'Win Quickfix')) {
    $found = Get-ChildItem -LiteralPath $Bundled -Directory -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -match "^win-$($required[0])-v\d+\.\d+\.\d+$" -and (Test-Path -LiteralPath (Join-Path $_.FullName 'install.ps1')) }
    if (-not $found) { Die "$($required[1]) is missing: run install.ps1 from the extracted release folder." }
}

# --- The required apps, bundled in the release ---------------------------------------------------
# First, while the release folder is whole: the portal's own update runs this script from a folder under the
# portal's state.
foreach ($folder in Get-ChildItem -LiteralPath $Bundled -Directory | Sort-Object Name) {
    Install-Required $folder.FullName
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
if ($Build) {
    [IO.File]::WriteAllText((Join-Path $New 'build.sha256'), $Build)
    try { [IO.File]::WriteAllText((Join-Path $Src 'build.sha256'), $Build) } catch { }
}
Install-Folder $New $AppDir $AppName
Remove-Download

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
$From = if ($DesktopShortcut) { 'the Start menu or the Desktop' } else { 'the Start menu' }
Info "$AppName is installed. Start it from $From, or run $Target"
