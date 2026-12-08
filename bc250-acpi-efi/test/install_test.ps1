# SPDX-License-Identifier: GPL-3.0-or-later
# Checks how board/install.ps1 reads the output of bcdedit, on any Windows, without touching the boot configuration:
#   powershell -ExecutionPolicy Bypass -File test\install_test.ps1
# The texts below have the shape of "bcdedit /enum firmware" on a BC-250 (identifiers made up): in English, and with
# translated labels, a boot order of one entry and an entry for the next start only.
$ErrorActionPreference = 'Stop'
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) '..\board\install.ps1') selftest-parse
$fail = 0
function Check { param([string]$what, $got, $want) if ("$got" -eq "$want") { "  ok   $what" } else { "  FAIL ${what}: got '$got', expected '$want'"; $script:fail++ } }

$english = @'

Firmware Boot Manager
---------------------
identifier              {fwbootmgr}
displayorder            {11111111-0000-0000-0000-000000000001}
                        {bootmgr}
                        {11111111-0000-0000-0000-000000000002}
bootsequence            {11111111-0000-0000-0000-000000000003}
timeout                 1

Windows Boot Manager
--------------------
identifier              {11111111-0000-0000-0000-000000000001}
device                  partition=\Device\HarddiskVolume1
path                    \EFI\bc250\bc250acpi.efi
description             BC-250 ACPI fix
locale                  en-US
inherit                 {globalsettings}
default                 {current}
displayorder            {current}
timeout                 30

Windows Boot Manager
--------------------
identifier              {11111111-0000-0000-0000-000000000003}
device                  partition=\Device\HarddiskVolume1
path                    \EFI\bc250\bc250acpi-test.efi
description             BC-250 ACPI fix (test)
locale                  en-US

Windows Boot Manager
--------------------
identifier              {bootmgr}
device                  partition=\Device\HarddiskVolume1
path                    \EFI\MICROSOFT\BOOT\BOOTMGFW.EFI
description             Windows Boot Manager
displayorder            {current}
timeout                 30

Firmware Application (101fffff)
-------------------------------
identifier              {11111111-0000-0000-0000-000000000002}
device                  partition=D:
path                    \EFI\BOOT\BOOTX64.EFI
description             UEFI OS
'@ -split "`r?`n"
$b = @(ConvertFrom-Bcd $english)
Check 'english: blocks' $b.Count 5
Check 'english: order' ((Get-BcdOrder $b) -join ',') '{11111111-0000-0000-0000-000000000001},{bootmgr},{11111111-0000-0000-0000-000000000002}'
Check 'english: next start' ((Get-BcdNext $b) -join ',') '{11111111-0000-0000-0000-000000000003}'
$e = @(Find-BcdEntry $b 'BC-250 ACPI fix')
Check 'english: one entry with the label, not the test entry' $e.Count 1
Check 'english: its identifier' $e[0].Id '{11111111-0000-0000-0000-000000000001}'
Check 'english: its path' $e[0].Path '\EFI\bc250\bc250acpi.efi'
Check 'english: the test entry' (@(Find-BcdEntry $b 'BC-250 ACPI fix (test)')[0].Id) '{11111111-0000-0000-0000-000000000003}'
Check 'english: no entry of another name' @(Find-BcdEntry $b 'No such entry').Count 0

# translated labels, a boot order of one entry, nothing set for the next start, Windows line ends
$german = "Start-Manager f$([char]0xFC)r Firmware`r`n--------------------------`r`nBezeichner              {fwbootmgr}`r`nAnzeigereihenfolge      {bootmgr}`r`nZeitlimit               1`r`n`r`nWindows-Start-Manager`r`n---------------------`r`nBezeichner              {bootmgr}`r`nGer$([char]0xE4)t                   partition=\Device\HarddiskVolume1`r`nPfad                    \EFI\MICROSOFT\BOOT\BOOTMGFW.EFI`r`nBeschreibung            Windows Boot Manager`r`n" -split "`n"
$b = @(ConvertFrom-Bcd $german)
Check 'translated: blocks' $b.Count 2
Check 'translated: order' ((Get-BcdOrder $b) -join ',') '{bootmgr}'
Check 'translated: next start not set' @(Get-BcdNext $b).Count 0
Check 'translated: path' $b[1].Path '\EFI\MICROSOFT\BOOT\BOOTMGFW.EFI'

# no boot order at all: the second element of {fwbootmgr} is the timeout
$b = @(ConvertFrom-Bcd ("Firmware Boot Manager`n---------------------`nidentifier              {fwbootmgr}`ntimeout                 1" -split "`n"))
Check 'empty order' @(Get-BcdOrder $b).Count 0

if ($fail) { "$fail FAILED"; exit 1 } else { 'ALL OK' }
