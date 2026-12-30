# SPDX-License-Identifier: GPL-3.0-or-later
# End to end from a release zip, as the portal installs an app: build Win Password Manager's release with
# tools\build_release.py, let the portal's own code (portal\bc250_portal\sources.py, Sources.prepare) fetch it from a
# folder that stands in for GitHub and check it against its SHA256SUMS, refuse a tampered copy, then run the install
# and uninstall commands of its entry in portal\apps.toml in the fetched folder, as the portal does. The entry's tag
# is set to the built one, so the test does not depend on what apps.toml pins. Win Board Test's release is built too:
# its program must know the checksum of the test engine beside it, and block a changed engine. The user's folders are a temp
# folder's: LOCALAPPDATA, APPDATA and the Desktop (BC250_DESKTOP_DIR); BC250_ELEVATED stands in for the
# administrator check.
# The builds need a Python with PyInstaller, pillow and the two apps' requirements: -Python names one. Without it, the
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
    Native 'log-venv' $Python @('-m', 'pip', 'install', '-q', '-r', (Join-Path $Suite "apps\$Key\requirements.txt"),
        '-r', (Join-Path $Suite 'apps\check\requirements.txt'), 'pyinstaller', 'pillow') | Out-Null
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

Write-Host '== 5. an update from the small zip, with the files the portal has'
# The portal's program is stood in for by the app's own, under the name of the portal's folder. The commands run in
# the portal's release folder, so the installer moves the program and the shared files stay one file on the disk.
$SuiteHome = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite'
$fetch = @'
import json, shutil, sys
from dataclasses import replace
from pathlib import Path
from bc250_portal import MANIFEST
from bc250_portal.manifest import load
from bc250_portal.sources import Sources, expected_sha256

key, tag, dist, suite, whole = sys.argv[1], sys.argv[2], *map(Path, sys.argv[3:6])
sums = [(dist / name).read_text(encoding="utf-8") for name in ("SHA256SUMS", "small.sha256")]
entry = next(e for e in load(MANIFEST) if e.key == key)
entry = replace(entry, tag=tag, sha256=expected_sha256(sums[0], f"{tag}.zip"),
                small_sha256=expected_sha256(sums[1], f"{tag}-small.zip"))
shutil.copytree(whole, suite / "portal" / "app")
asked = []

def download(url, dest):
    asked.append(url.rsplit("/", 1)[1])
    shutil.copy(dist / asked[-1], dest)

folder = Sources(suite / "portal" / "releases", download=download, suite=suite).prepare(entry)
print(json.dumps({"folder": str(folder), "asked": asked}))
'@
Set-Content -LiteralPath (Join-Path $T 'small.py') -Value $fetch -Encoding utf8
$Whole = Join-Path $T "releases\work\$Tag\program"
$env:PYTHONPATH = "$(Join-Path $Suite 'portal');$(Join-Path $Suite 'core')"
$rc = Native 'log-small' $Python @((Join-Path $T 'small.py'), $Key, $Tag, $Dist, $SuiteHome, $Whole)
$env:PYTHONPATH = ''
$install, $uninstall = $got.install, $got.uninstall
$got = $null
if ($rc -eq 0) { $got = (Get-Content -LiteralPath (Join-Path $T 'log-small') | Select-Object -Last 1) | ConvertFrom-Json }
Check 'only the small zip fetched, under a quarter of the whole one' {
    $got -and (@($got.asked) -join ',') -eq "$Tag-small.zip" -and
        (Get-Item (Join-Path $Dist "$Tag-small.zip")).Length * 4 -lt (Get-Item $Zip).Length
}
$rc = Invoke-Commands 'log-install2' $install
$Installed = Split-Path -Parent $Detect[0]
Check 'installed, the same files as from the whole release' {
    $rc -eq 0 -and -not (Compare-Object @(Get-ChildItem $Whole -Recurse -File | ForEach-Object { $_.FullName.Substring($Whole.Length) + $_.Length }) `
        @(Get-ChildItem $Installed -Recurse -File | Where-Object { $_.Name -notin 'LICENSE', 'THIRD-PARTY-NOTICES.txt', 'MANUAL.md' -or $_.DirectoryName -ne $Installed } |
            ForEach-Object { $_.FullName.Substring($Installed.Length) + $_.Length }))
}
$Qt = '_internal\PyQt6\Qt6\bin\Qt6Core.dll'
Check 'Qt shared with the portal: one file, two links' {
    @(& fsutil hardlink list (Join-Path $Installed $Qt)).Count -eq 2
}
$rc = Invoke-Commands 'log-uninstall2' $uninstall
Check "uninstalled, the portal's files untouched" {
    $rc -eq 0 -and -not (Test-Path $Installed) -and (Test-Path (Join-Path $SuiteHome "portal\app\$Qt"))
}

Write-Host "== 6. Win Board Test's release knows its test engine"
# The checksum comes out of the built program itself (_build_info in PyInstaller's archive), and the app's own check
# (apps\check\board_test\integrity.py) compares it with the engine in the release.
$CheckTag = "win-check-v$((Get-Content -Raw -LiteralPath (Join-Path $Suite 'apps\check\VERSION')).Trim())"
$CheckDist = Join-Path $T 'dist-check'
$rc = Native 'log-build-check' $Python @((Join-Path $Suite 'tools\build_release.py'), $CheckTag, $CheckDist)
$CheckZip = Join-Path $CheckDist "$CheckTag.zip"
Check 'exit 0, the zip' { $rc -eq 0 -and (Test-Path $CheckZip) }
$engine = @'
import json, shutil, sys, types
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader

exe, work = Path(sys.argv[1]), Path(sys.argv[2])
program = CArchiveReader(str(exe))
modules = program.open_embedded_archive(next(name for name, entry in program.toc.items() if entry[-1] == "z"))
recorded = types.ModuleType("board_test._build_info")
exec(modules.extract("board_test._build_info"), recorded.__dict__)
sys.modules["board_test._build_info"] = recorded
from board_test.integrity import check_engine, warning

engine = exe.parent / "_internal" / "board-test.ps1"
released = check_engine(engine)
changed = work / engine.name
shutil.copy(engine, changed)
with changed.open("ab") as file:
    file.write(b"# changed\n")
print(json.dumps({"release": released.release, "ok": released.ok, "note": warning(released),
                  "blocked": check_engine(changed).blocked}))
'@
Set-Content -LiteralPath (Join-Path $T 'engine.py') -Value $engine -Encoding utf8
$seen = $null
if (Test-Path $CheckZip) {
    Expand-Archive -LiteralPath $CheckZip -DestinationPath (Join-Path $T 'check')
    $env:PYTHONPATH = "$(Join-Path $Suite 'apps\check');$(Join-Path $Suite 'core')"
    $rc = Native 'log-engine' $Python @((Join-Path $T 'engine.py'), (Join-Path $T "check\$CheckTag\program\Win-Board-Test.exe"), $T)
    $env:PYTHONPATH = ''
    if ($rc -eq 0) { $seen = (Get-Content -LiteralPath (Join-Path $T 'log-engine') | Select-Object -Last 1) | ConvertFrom-Json }
}
Check 'Board Test is a release build, without the development note' { $seen -and $seen.release -and -not $seen.note }
Check 'its engine matches the recorded checksum' { $seen -and $seen.ok }
Check 'a changed engine is blocked' { $seen -and $seen.blocked }

if ($script:fail -eq 0) {
    Write-Host 'ALL OK'
} else {
    Get-ChildItem -LiteralPath $T -Filter 'log*' | ForEach-Object { Write-Host "--- $($_.Name)"; Get-Content -LiteralPath $_.FullName | Write-Host }
}
exit $script:fail
