# SPDX-License-Identifier: GPL-3.0-or-later
# End to end from a release zip, as the portal installs an app: build Win Password Manager's release with
# tools\build_release.py, let the portal's own code (portal\bc250_portal\sources.py, Sources.prepare) fetch it from a
# folder that stands in for GitHub and check it against its SHA256SUMS, refuse a tampered copy, then run the install
# and uninstall commands of its entry in portal\apps.toml in the fetched folder, as the portal does. The entry's tag
# is set to the built one, so the test does not depend on what apps.toml pins. The user's folders are a temp
# folder's: LOCALAPPDATA, APPDATA and the Desktop (BC250_DESKTOP_DIR); BC250_ELEVATED stands in for the
# administrator check.
# The build needs a Python with PyInstaller, pillow and the app's requirements: -Python names one. Without it, the
# test makes a venv in its temp folder and installs them there, which needs the network.
#
#   powershell -ExecutionPolicy Bypass -File tools\installer-tests\release.ps1
#   ... release.ps1 -Python python     # a Python that has PyInstaller, pillow and PyQt6 already
param([string]$Python = '')
$ErrorActionPreference = 'Stop'
$Suite = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$T = Join-Path ([IO.Path]::GetTempPath()) 'win-release-test'
if (Test-Path -LiteralPath $T) { Remove-Item -LiteralPath $T -Recurse -Force }
New-Item -ItemType Directory -Path $T | Out-Null
$script:fail = 0
function Check($label, [scriptblock]$test) {
    if (& $test) { Write-Host "  ok   $label" } else { Write-Host "  FAIL $label"; $script:fail = 1 }
}
# A program's stderr goes to its log: in Windows PowerShell 5.1 it would stop the script under 'Stop'.
function Native($log, $exe, [string[]]$arguments) {
    $ErrorActionPreference = 'Continue'
    & $exe @arguments *>> (Join-Path $T $log)
    return $LASTEXITCODE
}

$Key = 'password'
$Tag = "win-$Key-v$((Get-Content -Raw -LiteralPath (Join-Path $Suite "apps\$Key\VERSION")).Trim())"
$Dist = Join-Path $T 'dist'
$env:SOURCE_DATE_EPOCH = '1790000000'

Write-Host '== 1. build the release'
if (-not $Python) {
    Native 'log-venv' python @('-m', 'venv', (Join-Path $T 'venv')) | Out-Null
    $Python = Join-Path $T 'venv\Scripts\python.exe'
    Native 'log-venv' $Python @('-m', 'pip', 'install', '-q', '-r', (Join-Path $Suite "apps\$Key\requirements.txt"), 'pyinstaller', 'pillow') | Out-Null
}
$rc = Native 'log-build' $Python @((Join-Path $Suite 'tools\build_release.py'), $Tag, $Dist)
$Zip = Join-Path $Dist "$Tag.zip"
Check 'exit 0, the zip and its SHA256SUMS' { $rc -eq 0 -and (Test-Path $Zip) -and (Test-Path (Join-Path $Dist 'SHA256SUMS')) }
Check 'the zip matches its SHA256SUMS' {
    $want = (Get-Content -LiteralPath (Join-Path $Dist 'SHA256SUMS') | Where-Object { $_ -match " \*?$([regex]::Escape("$Tag.zip"))$" }) -replace '\s.*', ''
    $want -and $want -eq (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLower()
}

# The user's folders from here on: the install under test goes into them.
$env:LOCALAPPDATA = Join-Path $T 'local'
$env:APPDATA = Join-Path $T 'roaming'
$env:BC250_DESKTOP_DIR = Join-Path $T 'desktop'
$env:BC250_ELEVATED = '0'

Write-Host "== 2. the portal's code fetches and checks the release"
# The portal's Sources with a download that copies the asset from the dist folder, in place of GitHub's. A second
# fetch serves a copy of the zip with one byte changed. Prints the entry's folder and commands as JSON.
$fetch = @'
import json, shutil, sys
from dataclasses import replace
from pathlib import Path
from bc250_portal import MANIFEST
from bc250_portal.manifest import load
from bc250_portal.sources import Sources, SourceError

key, tag, dist, work = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
entry = replace(next(e for e in load(MANIFEST) if e.key == key), tag=tag, sha256="")

def serve(folder):
    def download(url, dest):
        shutil.copy(folder / url.rsplit("/", 1)[1], dest)
    return download

folder = Sources(work, download=serve(dist)).prepare(entry)
bad = work.parent / "tampered"
shutil.copytree(dist, bad)
data = bytearray((bad / entry.asset).read_bytes())
data[len(data) // 2] ^= 0xFF
(bad / entry.asset).write_bytes(bytes(data))
try:
    Sources(work.parent / "again", download=serve(bad)).prepare(entry)
    refused = ""
except SourceError as exc:
    refused = str(exc)
print(json.dumps({"folder": str(folder), "install": entry.install, "uninstall": entry.uninstall,
                  "detect": entry.detect, "refused": refused}))
'@
Set-Content -LiteralPath (Join-Path $T 'fetch.py') -Value $fetch -Encoding utf8
$env:PYTHONPATH = "$(Join-Path $Suite 'portal');$(Join-Path $Suite 'core')"
$rc = Native 'log-fetch' $Python @((Join-Path $T 'fetch.py'), $Key, $Tag, $Dist, (Join-Path $T 'releases\work'))
$env:PYTHONPATH = ''
$got = $null
if ($rc -eq 0) { $got = (Get-Content -LiteralPath (Join-Path $T 'log-fetch') | Select-Object -Last 1) | ConvertFrom-Json }
Check 'exit 0' { $rc -eq 0 -and $got }
Check 'fetched and unpacked: install.ps1 and the program' {
    (Test-Path (Join-Path $got.folder 'install.ps1')) -and (Test-Path (Join-Path $got.folder 'program\Win-Password-Manager.exe'))
}
Check 'the tampered copy refused' { $got.refused }

# The entry's commands in the fetched folder, each stopping the rest when it fails, as the portal's ps_line runs them.
function Invoke-Commands($log, $commands) {
    $steps = @("Set-Location -LiteralPath '$($got.folder)'")
    foreach ($c in $commands) { $steps += $c; $steps += 'if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }' }
    return Native $log powershell.exe @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ($steps -join '; '))
}
$Detect = @($got.detect | ForEach-Object { [Environment]::ExpandEnvironmentVariables($_) })
$Menu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\BC250 Windows Suite\Win Password Manager.lnk'

Write-Host "== 3. the entry's install commands"
$rc = Invoke-Commands 'log-install' $got.install
Check 'exit 0' { $rc -eq 0 }
Check 'the program is where the entry detects it' { $Detect.Count -and -not @($Detect | Where-Object { -not (Test-Path $_) }).Count }
Check 'Start-menu entry, no Desktop shortcut' { (Test-Path $Menu) -and -not (Test-Path (Join-Path $env:BC250_DESKTOP_DIR 'Win Password Manager.lnk')) }

Write-Host "== 4. the entry's uninstall commands"
$rc = Invoke-Commands 'log-uninstall' $got.uninstall
Check 'exit 0' { $rc -eq 0 }
Check 'the program and the Start-menu entry gone' { -not @($Detect | Where-Object { Test-Path $_ }).Count -and -not (Test-Path $Menu) }

if ($script:fail -eq 0) {
    Write-Host 'ALL OK'
} else {
    Get-ChildItem -LiteralPath $T -Filter 'log*' | ForEach-Object { Write-Host "--- $($_.Name)"; Get-Content -LiteralPath $_.FullName | Write-Host }
}
exit $script:fail
