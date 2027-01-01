# SPDX-License-Identifier: GPL-3.0-or-later
# Win Quickfix's installer of ViGEmBus, the driver that plugs in the Virtual Controller. The maker's own setup comes with
# the app (binaries.toml), so nothing is downloaded. This script checks the setup's SHA-256 and its maker's signature, then
# starts it. Windows asks for an administrator. Remove the driver in Windows' Installed apps.
#   powershell -ExecutionPolicy Bypass -File install-vigembus.ps1
$ErrorActionPreference = 'Stop'
$Name = 'ViGEmBus_1.22.0_x64_x86_arm64.exe'
$Sha = '89220a7865076b342892f98865f3499fb7c4cfd673159e89d352c360fd014c6a'
$Maker = 'Nefarius Software Solutions'

function Say { param([string]$t) Write-Host "==> $t" -ForegroundColor Green }
# The driver works when Windows has its device. Its files alone are not enough
function Bus-There { [bool](Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Service -eq 'ViGEmBus' -and $_.Status -eq 'OK' }) }

if (Bus-There) { Say 'ViGEmBus is there already.'; exit 0 }
# Beside this script in a release, and in the build folder for a checkout
$folders = $PSScriptRoot, (Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\build\win-quickfix')
$setup = @($folders | ForEach-Object { Join-Path $_ $Name } | Where-Object { Test-Path -LiteralPath $_ })[0]
if (-not $setup) { throw "$Name is not with the app. In a checkout, run: python tools\build_release.py --binaries quickfix" }
$h = (Get-FileHash -LiteralPath $setup -Algorithm SHA256).Hash.ToLowerInvariant()
if ($h -ne $Sha) { throw "The setup does not match the known SHA-256 ($h, expected $Sha), so it is not started." }
$s = Get-AuthenticodeSignature -LiteralPath $setup
if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch [regex]::Escape($Maker)) { throw "The setup is not signed by $Maker, so it is not started." }
Say "The SHA-256 matches, and $Maker signed it."
Say 'Starting the setup. Windows asks for an administrator.'
$p = Start-Process $setup -Verb RunAs -Wait -PassThru
if ($p.ExitCode -notin 0, 3010) { throw "The setup ended with code $($p.ExitCode)." }
if (Bus-There) { Say 'ViGEmBus is installed.' }
elseif ($p.ExitCode -eq 3010) { Say 'Restart Windows to finish.' }
else { throw 'The setup ended, but Windows does not have the driver''s device. Run Install once more.' }
