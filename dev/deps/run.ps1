# SPDX-License-Identifier: GPL-3.0-or-later
# Starts Nexus Dependencies for Windows from its checkout, with the Windows venv and bc250_core from core\.
#
#   dev\deps\run.ps1                    # open the window; --fix offers Fix at once
#   dev\deps\run.ps1 --hourly           # no window: the hourly check that the Startup folder's shortcut starts
#   dev\deps\run.ps1 --sync-upstreams   # nexus_deps\catalogs\upstreams.json in line with apps.toml again
$ErrorActionPreference = 'Stop'
$app = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $app '..\..')).Path
if ($args -contains '-h' -or $args -contains '--help') {
    Get-Content -LiteralPath $PSCommandPath | Select-Object -Skip 1 -First 5 | ForEach-Object { $_ -replace '^# ?', '' }
    exit 0
}
$python = Join-Path $repo '.venv-windows\Scripts\python.exe'
if ($env:PYTHON) { $python = $env:PYTHON }
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "No Windows venv in $repo. Create it from the repository's root:" -ForegroundColor Red
    Write-Host '  py -m venv .venv-windows; .venv-windows\Scripts\python.exe -m pip install -r requirements-dev.txt'
    exit 1
}
Set-Location -LiteralPath $app
$env:PYTHONPATH = Join-Path $repo 'core'
if ($args -contains '--hourly') {
    # The background check runs without a console: pythonw beside the venv's python, started on its own
    $pythonw = Join-Path (Split-Path -Parent $python) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $pythonw)) { $pythonw = $python }
    Start-Process -FilePath $pythonw -ArgumentList '-m', 'nexus_deps', '--hourly' -WorkingDirectory $app -WindowStyle Hidden
    exit 0
}
& $python -m nexus_deps @args
exit $LASTEXITCODE
