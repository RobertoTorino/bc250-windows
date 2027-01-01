# SPDX-License-Identifier: GPL-3.0-or-later
# The way back before and after a GPU driver install: restore points, a backup of Windows on another drive, and
# restarts. Win GPU Driver (recovery.py) runs it, hidden and as administrator, and shows what it prints.
#
#   recovery.ps1 check                 reads the board; changes nothing
#   recovery.ps1 point                 makes a restore point
#   recovery.ps1 goback -Value 26      goes back to restore point 26; Windows restarts by itself
#   recovery.ps1 backup -Value E       backs up Windows to drive E:
#   recovery.ps1 restore               restarts into Windows' recovery environment, where an image is put back
#   recovery.ps1 reboot | bios | safemode
#   ... -Practice                      prints each change and makes none of them
#
# Everything that changes something goes through Invoke-Change. It never touches the GPU driver.
param([string]$Action = '', [string]$Value = '', [switch]$Practice)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }

$System = $env:SystemDrive.Substring(0, 1)
$Sys32 = Join-Path $env:SystemRoot 'System32'
$SafeEntry = 'BC-250 Safe Mode, once'           # our own boot entry; only entries with this name are deleted
$StockBios = 'P5.00'
$RestartIn = 5                                  # seconds, so the window can still show what was printed

function Say([string]$Text) { Write-Output $Text }

function Invoke-Change([string]$What, [scriptblock]$Do) {
    if ($Practice) { Write-Output "  practice: $What"; return }
    Write-Output "  $What"
    & $Do
}

function Invoke-Program([string]$Exe, [string[]]$Arguments) {
    # Runs a program of Windows and gives its output; an error when it fails. Use it for a change inside Invoke-Change.
    $ErrorActionPreference = 'Continue'
    $out = & (Join-Path $Sys32 $Exe) @Arguments 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
    if ($code -ne 0) { throw "$Exe $($Arguments -join ' ') failed with exit code ${code}: $(($out -join ' ').Trim())" }
    return $out
}

function Try-Read([scriptblock]$Read, $Otherwise) { try { & $Read } catch { $Otherwise } }

# --- Reading -----------------------------------------------------------------------------------------------------

function Get-Points {
    @(Get-ComputerRestorePoint -ErrorAction Stop | ForEach-Object {
        @{ number = [int]$_.SequenceNumber; description = "$($_.Description)"
           time = $_.ConvertToDateTime($_.CreationTime).ToString('yyyy-MM-dd HH:mm') }
    } | Sort-Object { $_.number } -Descending)
}

function Get-Drives {
    # NTFS drives on another disk than Windows', and whether what is in use on C: fits.
    $disk = (Get-Partition -DriveLetter $System).DiskNumber
    $own = Get-Volume -DriveLetter $System
    $needed = $own.Size - $own.SizeRemaining
    @(foreach ($part in Get-Partition) {
        if ($part.DiskNumber -eq $disk -or "$($part.DriveLetter)" -notmatch '\A[A-Za-z]\z') { continue }
        $volume = Get-Volume -DriveLetter $part.DriveLetter
        if ("$($volume.FileSystem)" -ne 'NTFS') { continue }
        @{ letter = "$($part.DriveLetter)".ToUpper(); label = "$($volume.FileSystemLabel)"
           free = [long]$volume.SizeRemaining; enough = ($volume.SizeRemaining -gt $needed) }
    })
}

function Get-Backups($Drives) {
    # The image backups of this PC on those drives. Windows names each folder by its time in UTC.
    @(foreach ($drive in $Drives) {
        $folder = "$($drive.letter):\WindowsImageBackup\$env:COMPUTERNAME"
        if (-not (Test-Path -LiteralPath $folder)) { continue }
        foreach ($one in Get-ChildItem -LiteralPath $folder -Directory) {
            if ($one.Name -notmatch '\ABackup (\d{4}-\d\d-\d\d) (\d{6})\z') { continue }
            $utc = [datetime]::ParseExact("$($Matches[1]) $($Matches[2])", 'yyyy-MM-dd HHmmss',
                [cultureinfo]::InvariantCulture, [Globalization.DateTimeStyles]::AssumeUniversal)
            @{ letter = $drive.letter; time = $utc.ToString('yyyy-MM-dd HH:mm') }
        }
    }) | Sort-Object { $_.time } -Descending
}

function Test-Recovery {
    # reagentc's words follow Windows' language. A recovery environment that is on has a place on a disk.
    [bool]((Invoke-Program 'reagentc.exe' @('/info')) -match 'GLOBALROOT\S*harddisk[1-9]?\d*\S*WindowsRE')
}

function Test-Protection {
    (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore').RPSessionInterval -eq 1
}

function Write-State {
    # The last line, for the app: what its boxes and lists show.
    $points = Try-Read { , @(Get-Points) } $null
    $drives = Try-Read { , @(Get-Drives) } @()
    $backups = Try-Read { , @(Get-Backups $drives) } @()
    $state = @{ points = $points; drives = @($drives); backups = @($backups)
                recovery = [bool](Try-Read { Test-Recovery } $false) }
    Say ('STATE ' + (ConvertTo-Json $state -Compress -Depth 4))
}

function Write-Check([string]$Good, [string]$Bad, [scriptblock]$Read) {
    $answer = Try-Read $Read $null
    if ($null -eq $answer) { Say "  ?     not read: $Good" }
    elseif ($answer) { Say "  ok    $Good" }
    else { Say "  look  $Bad" }
}

function Invoke-Check {
    Say '== Checks before a driver install'
    $bios = Try-Read { "$((Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion)".Trim() } ''
    Write-Check "the BIOS is the stock $StockBios" "the BIOS is '$bios', not the stock $StockBios" `
        { if ($bios) { $bios -match [regex]::Escape($StockBios) } }
    Write-Check 'Secure Boot is off' 'Secure Boot is on, so Windows does not load a test-signed driver' `
        { -not (Confirm-SecureBootUEFI) }
    Write-Check 'test signing is on' 'test signing is off, so Windows does not load the driver' `
        { (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control').SystemStartOptions -match 'TESTSIGNING' }
    Write-Check "BitLocker is off on ${System}:" "BitLocker protects drive ${System}, so keep the recovery key at hand" `
        { "$((Get-BitLockerVolume -MountPoint "${System}:").ProtectionStatus)" -eq 'Off' }
    Write-Check 'Windows waits for no restart' 'Windows waits for a restart after an update. Restart first' {
        -not ((Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') -or
              (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')) }
    $free = Try-Read { [math]::Floor((Get-Volume -DriveLetter $System).SizeRemaining / 1GB) } $null
    Write-Check "${System}: has $free GB free" "${System}: has only $free GB free" { if ($null -ne $free) { $free -ge 20 } }
    Say '== The way back'
    Write-Check "System Protection is on for ${System}:" "System Protection is off for drive ${System}. Create turns it on" `
        { Test-Protection }
    Write-Check 'the recovery environment is on' 'the recovery environment is off, so Windows cannot put a backup back' `
        { Test-Recovery }
    $points = Try-Read { , @(Get-Points) } $null
    if ($null -eq $points) { Say '  ?     not read: the restore points' }
    elseif (-not $points.Count) { Say '  look  no restore point' }
    else { Say "  ok    $($points.Count) restore points, the newest of $($points[0].time)" }
    $drives = Try-Read { , @(Get-Drives) } @()
    if (-not @($drives).Count) { Say '  look  no drive for a backup. Connect an NTFS drive' }
    foreach ($drive in $drives) {
        $gb = [math]::Floor($drive.free / 1GB)
        if ($drive.enough) { Say "  ok    drive $($drive.letter): can hold a backup, $gb GB free" }
        else { Say "  look  drive $($drive.letter): is too full for a backup, $gb GB free" }
    }
    $backups = Try-Read { , @(Get-Backups $drives) } @()
    if (@($backups).Count) { Say "  ok    the newest backup is of $(@($backups)[0].time)" }
}

# --- Changing ----------------------------------------------------------------------------------------------------

function Restart-Board([string[]]$How, [string]$What) {
    Invoke-Change "$What in $RestartIn seconds" {
        $arguments = @('/r') + $How + @('/t', "$RestartIn")
        # Some firmware refuses the first request for its setup and takes the second.
        try { [void](Invoke-Program 'shutdown.exe' $arguments) }
        catch { Start-Sleep -Seconds 1; [void](Invoke-Program 'shutdown.exe' $arguments) }
    }
}

function New-Point {
    Say '== Restore point'
    if (-not (Try-Read { Test-Protection } $false)) {
        Invoke-Change "turn on System Protection for ${System}:" { Enable-ComputerRestore -Drive "${System}:\" }
    }
    $before = Try-Read { @(Get-Points)[0].number } 0
    Invoke-Change 'make the restore point' {
        Checkpoint-Computer -Description 'Win GPU Driver' -RestorePointType MODIFY_SETTINGS -WarningAction SilentlyContinue
    }
    if ($Practice) { return }
    $after = Try-Read { @(Get-Points)[0].number } 0
    if ($after -le $before) { throw 'Windows made no restore point. It makes one in 24 hours at most, unless that limit was changed.' }
    Say "  restore point $after is made"
}

function Invoke-GoBack {
    if ($Value -notmatch '\A\d{1,9}\z') { throw 'goback needs the number of a restore point' }
    Say "== Go back to restore point $Value"
    if (-not $Practice -and -not @(Get-Points | Where-Object { $_.number -eq [int]$Value }).Count) {
        throw "There is no restore point $Value anymore. Press Check."
    }
    Invoke-Change 'Windows puts its files and settings back and restarts by itself' {
        Restore-Computer -RestorePoint ([int]$Value) -Confirm:$false
    }
}

function New-Backup {
    if ($Value -notmatch '\A[A-Za-z]\z') { throw 'backup needs the letter of a drive' }
    $letter = $Value.ToUpper()
    Say "== Backup of Windows to drive ${letter}:"
    if (-not $Practice) {
        $drive = @(Get-Drives | Where-Object { $_.letter -eq $letter })
        if (-not $drive.Count) { throw "Drive ${letter}: is not an NTFS drive on another disk. Nothing was written." }
        if (-not $drive[0].enough) { throw "Drive ${letter}: is too full for a backup. Nothing was written." }
    }
    Invoke-Change 'back up Windows and the partitions it starts from' {
        $ErrorActionPreference = 'Continue'
        & (Join-Path $Sys32 'wbadmin.exe') start backup "-backupTarget:${letter}:" -allCritical -quiet 2>&1 |
            ForEach-Object { if ("$_".Trim()) { "  $_" } }
        if ($LASTEXITCODE -ne 0) { throw "The backup failed with exit code $LASTEXITCODE." }
    }
    Say '  done'
}

function Invoke-Restore {
    Say '== Restore a backup'
    if (-not $Practice) {
        if (-not @(Get-Backups (Get-Drives)).Count) { throw 'No backup of this PC was found on a connected drive.' }
        if (-not (Test-Recovery)) { throw 'The recovery environment is off, so Windows cannot put a backup back.' }
    }
    Restart-Board @('/o') 'restart into the recovery environment'
}

function Invoke-SafeMode {
    # A boot entry of our own, used for the next start only (bootsequence). The normal entry stays as it is, so every
    # start after that is a normal one, also after a crash or a power off.
    Say '== Safe Mode, for one start'
    if (Test-Path 'HKLM:\SYSTEM\CurrentControlSet\Control\SafeBoot\Option') { throw 'Windows is in Safe Mode now. Restart ends it.' }
    Invoke-Change 'add a boot entry for the next start only' {
        $id = ''
        foreach ($line in Invoke-Program 'bcdedit.exe' @('/enum', 'osloader')) {
            if ($line -match '\A-{3,}') { $id = '' }
            elseif (-not $id -and $line -match '(\{[^}]+\})') { $id = $Matches[1] }
            elseif ($line.TrimEnd().EndsWith("  $SafeEntry") -and $id -match '\A\{[0-9a-fA-F-]{36}\}\z') {
                [void](Invoke-Program 'bcdedit.exe' @('/delete', $id))      # ours, of an earlier time
            }
        }
        $made = "$(Invoke-Program 'bcdedit.exe' @('/copy', '{current}', '/d', $SafeEntry))"
        if ($made -notmatch '(\{[0-9a-fA-F-]{36}\})') { throw "Windows made no boot entry: $made" }
        $new = $Matches[1]
        try {
            [void](Invoke-Program 'bcdedit.exe' @('/displayorder', $new, '/remove'))        # no menu at a start
            [void](Invoke-Program 'bcdedit.exe' @('/set', $new, 'safeboot', 'minimal'))
            [void](Invoke-Program 'bcdedit.exe' @('/bootsequence', $new))
        } catch {
            $why = $_
            try { [void](Invoke-Program 'bcdedit.exe' @('/delete', $new)) } catch { }
            throw $why
        }
    }
    Restart-Board @() 'restart into Safe Mode'
}

try {
    switch -CaseSensitive ($Action) {
        'check' { Invoke-Check; Write-State }
        'point' { New-Point; Write-State }
        'goback' { Invoke-GoBack }
        'backup' { New-Backup; Write-State }
        'restore' { Invoke-Restore }
        'reboot' { Say '== Restart the board'; Restart-Board @() 'restart the board' }
        'bios' { Say '== Restart into the BIOS'; Restart-Board @('/fw') 'restart into the BIOS' }
        'safemode' { Invoke-SafeMode }
        default { Say "Unknown action: $Action"; exit 2 }
    }
    exit 0
} catch {
    Say "  stopped: $($_.Exception.Message)"
    exit 1
}
