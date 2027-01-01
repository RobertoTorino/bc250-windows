# SPDX-License-Identifier: GPL-3.0-or-later
# Makes the checkout's dev venv when there is none: .venv-windows with everything in requirements-dev.txt, the venv
# the Nexus tools in dev\ and ./test.sh run with. Every install.ps1 in dev\ runs it, so an installed tool starts.
#
#   powershell -ExecutionPolicy Bypass -File tools\dev-venv.ps1     # create .venv-windows; nothing happens when the checkout has a working venv
#
# Nothing is done with $env:PYTHON set, or with a .venv-windows\ or .venv\ whose python works. A .venv-windows made
# by a Python that is gone (winget moved Python to the next version) is made again. A venv that could not be filled
# is removed, so no half one is left and the next run starts over.
# BC250_DEV_VENV_DIR: the venv's folder instead of <checkout>\.venv-windows; only for testing.
$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Requirements = Join-Path $Repo 'requirements-dev.txt'

function Info($text) { Write-Host '==> ' -ForegroundColor Magenta -NoNewline; Write-Host $text }
function Die($text) { Write-Host "ERROR: $text" -ForegroundColor Red; exit 1 }

if ($args.Count -gt 0) {
    if ($args[0] -in '-h', '--help') {
        Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 1 -First 9 | ForEach-Object { $_ -replace '^# ?', '' }
        exit 0
    }
    Die "Unknown option: $($args[0]) (use --help)."
}
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
$elevated = if ($env:BC250_ELEVATED) { $env:BC250_ELEVATED -eq '1' } else {
    $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }
if ($elevated) { Die 'Run this as your own user, not as administrator. The venv belongs to the checkout.' }

# Whether the venv's python runs and has a site-packages folder of its own version, as the portal's installer asks.
function Test-Fits($venv) {
    $python = Join-Path $venv 'Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { return $false }
    & $python -c 'import os, sysconfig; raise SystemExit(not os.path.isdir(sysconfig.get_path(''purelib'')))' 2>$null
    return $LASTEXITCODE -eq 0
}

if ($env:BC250_DEV_VENV_DIR) {
    $Venv = $env:BC250_DEV_VENV_DIR
} else {
    if ($env:PYTHON) { exit 0 }                 # the caller brings its own interpreter
    $Venv = Join-Path $Repo '.venv-windows'
    if (-not (Test-Path -LiteralPath $Venv) -and (Test-Fits (Join-Path $Repo '.venv'))) { exit 0 }
}
if (Test-Fits $Venv) { exit 0 }

if (-not (Test-Path -LiteralPath $Requirements)) { Die "$Requirements is missing: this is not a checkout of the suite." }
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Die 'Python is not installed (no py launcher). Run winget install --id Python.Python.3.12 --scope user'
}

if (Test-Path -LiteralPath $Venv) { Info "The dev venv in $Venv does not work with this Python: making it again" }
Info "Creating the dev venv in $Venv (downloads about 750 MB the first time, which takes a few minutes)"
# Until it is whole: stopped or failed, nothing stays.
function Remove-Venv { if (Test-Path -LiteralPath $Venv) { Remove-Item -LiteralPath $Venv -Recurse -Force } }
Remove-Venv
$whole = $false
try {
    & py -m venv $Venv
    if ($LASTEXITCODE -ne 0) { Die 'The dev venv could not be made (see above); nothing is left of it.' }
    $python = Join-Path $Venv 'Scripts\python.exe'
    & $python -m pip install -q --disable-pip-version-check -r $Requirements
    if ($LASTEXITCODE -ne 0) {
        Die 'The dev venv could not be filled (see above). Nothing is left of it. Run this again when it is solved.'
    }
    & $python -c 'import PyQt6.QtWidgets'
    if ($LASTEXITCODE -ne 0) { Die 'PyQt6 does not load from the dev venv; nothing is left of it.' }
    $whole = $true
} finally {
    if (-not $whole) { Remove-Venv }
}
Info 'The dev venv is ready.'
