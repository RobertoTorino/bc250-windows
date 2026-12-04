# SPDX-License-Identifier: GPL-3.0-or-later
# Starts the BC250 Windows Suite's portal from the checkout, with the checkout's Windows venv and bc250_core from
# core\. It installs the apps its apps.toml pins from their GitHub releases, as the installed portal does: a
# Windows app's installer needs the built program, which a checkout does not have. Start an app from the checkout
# with its own run.ps1.
#
#   portal\run.ps1                    # open the portal
#   portal\install.ps1                # install a built release (tools\build_release.py)
$ErrorActionPreference = 'Stop'
$portal = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $portal '..')).Path
if ($args -contains '-h' -or $args -contains '--help') {
    Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 1 -First 7 | ForEach-Object { $_ -replace '^# ?', '' }
    exit 0
}
$python = Join-Path $repo '.venv-windows\Scripts\python.exe'
if ($env:PYTHON) { $python = $env:PYTHON }
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "No Windows venv in $repo. Create it from the repository's root:" -ForegroundColor Red
    Write-Host '  py -m venv .venv-windows; .venv-windows\Scripts\python.exe -m pip install -r requirements-dev.txt'
    exit 1
}
Set-Location -LiteralPath $portal
$env:PYTHONPATH = Join-Path $repo 'core'
& $python -m bc250_portal @args
exit $LASTEXITCODE
