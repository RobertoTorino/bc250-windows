# SPDX-License-Identifier: GPL-3.0-or-later
# Every installer with --uninstall and with --uninstall --purge, on a computer where nothing of the suite is
# installed: the apps' (apps\*\install.ps1), the development apps' (dev\*\install.ps1) and the portal's. Each exits 0
# and writes nothing, and says so in one line. The user's folders are a temp folder's, as in portal.ps1.
#
#   powershell -ExecutionPolicy Bypass -File tools\installer-tests\not-installed.ps1
$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$T = Join-Path ([IO.Path]::GetTempPath()) 'bc250-windows-not-installed'
if (Test-Path -LiteralPath $T) { Remove-Item -LiteralPath $T -Recurse -Force }
New-Item -ItemType Directory -Path $T | Out-Null
$script:fail = 0
function Check($label, [scriptblock]$test) {
    if (& $test) { Write-Host "  ok   $label" } else { Write-Host "  FAIL $label"; $script:fail = 1 }
}

$env:LOCALAPPDATA = Join-Path $T 'local'
$env:APPDATA = Join-Path $T 'roaming'
$env:BC250_DESKTOP_DIR = Join-Path $T 'desktop'
$env:BC250_STARTUP_DIR = Join-Path $T 'startup'      # never the user's own Startup folder
$env:BC250_ELEVATED = '0'
New-Item -ItemType Directory -Path $env:LOCALAPPDATA, $env:APPDATA, $env:BC250_DESKTOP_DIR, $env:BC250_STARTUP_DIR | Out-Null
$Portal = Join-Path $Repo 'portal\install.ps1'
$Installers = @(Get-ChildItem -Path (Join-Path $Repo 'apps\*\install.ps1'), (Join-Path $Repo 'dev\*\install.ps1') |
    Sort-Object FullName) + @(Get-Item -LiteralPath $Portal)

Write-Host "== $($Installers.Count) installers, nothing installed"
$n = 0
foreach ($installer in $Installers) {
    $name = $installer.FullName.Substring($Repo.Length + 1)
    foreach ($line in '--uninstall', '--uninstall --purge') {
        $n++
        $log = Join-Path $T "log$n"
        $options = $line -split ' '
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer.FullName @options *> $log
        $rc = $LASTEXITCODE
        $lines = @(Get-Content -LiteralPath $log)
        $said = $lines.Count -eq 1 -and $lines[0] -match 'is not installed\. There is nothing to remove\.$'
        Check "$name $line" { $rc -eq 0 -and $said }
        if (-not ($rc -eq 0 -and $said)) { $lines | ForEach-Object { Write-Host "       $_" } }
    }
}
Check 'nothing written' {       # Windows keeps its own caches in a Microsoft folder
    -not @(Get-ChildItem -Recurse -Force -LiteralPath $env:LOCALAPPDATA, $env:APPDATA, $env:BC250_DESKTOP_DIR, $env:BC250_STARTUP_DIR |
        Where-Object { $_.FullName -notlike "$env:LOCALAPPDATA\Microsoft*" })
}

if ($script:fail -eq 0) { Write-Host 'ALL OK' }
exit $script:fail
