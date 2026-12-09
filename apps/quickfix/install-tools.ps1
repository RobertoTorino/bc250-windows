# SPDX-License-Identifier: GPL-3.0-or-later
# Win Quickfix's installer of Win Board Test's optional tools, the counterpart of the Bazzite suite's
# install-requirements.sh. It puts each tool in a folder of its own under %LOCALAPPDATA%\bc250-windows-suite\tools,
# where the engine's Find-Tool looks. It skips a tool the tests find already, needs no administrator, and changes
# nothing outside that folder.
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1            # asks for each group
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Bins      # memtest_vulkan, vkpeak and PresentMon
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -SpeedTest # Ookla's speedtest CLI
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -All       # both groups, no questions
# memtest_vulkan, vkpeak and PresentMon come from their latest GitHub release, checked against the SHA-256 GitHub lists
# for it.
param([switch]$Bins, [switch]$SpeedTest, [switch]$All, [string]$ToolsDir = '')
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$SpeedtestVersion = '1.2.0'
if (-not $ToolsDir) { $ToolsDir = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\tools' }
$Headers = @{ 'User-Agent' = 'win-quickfix'; 'Accept' = 'application/vnd.github+json' }

function Say  { param([string]$t) Write-Host "==> $t" -ForegroundColor Green }
function Warn { param([string]$t) Write-Host "WARNING: $t" -ForegroundColor Yellow }
function Ask  { param([string]$q) (Read-Host "$q [y/N]") -match '^(y|yes)$' }
# Where the tests would find the tool: PATH, then anywhere under the tools folder (board-test.ps1's Find-Tool)
function Found { param([string]$Name)
  $c = @(Get-Command "$Name.exe" -CommandType Application -ErrorAction SilentlyContinue)[0]; if ($c) { return $c.Source }
  if (Test-Path $ToolsDir) { $f = @(Get-ChildItem $ToolsDir -Recurse -Filter "$Name.exe" -ErrorAction SilentlyContinue)[0]; if ($f) { return $f.FullName } }
  $null }
# The latest release's asset whose name matches: its address and its SHA-256
function Latest-Asset { param([string]$Repo, [string]$Pattern)
  $r = Invoke-RestMethod "https://api.github.com/repos/$Repo/releases/latest" -Headers $Headers
  $a = @($r.assets | Where-Object { $_.name -match $Pattern })[0]
  if (-not $a) { return $null }
  [pscustomobject]@{ Url = $a.browser_download_url; Name = $a.name; Sha = $(if ("$($a.digest)" -match '^sha256:([0-9a-f]{64})$') { $Matches[1] } else { '' }) } }
function Get-Checked { param($Asset, [string]$File)
  Say "Downloading $($Asset.Url)"
  Invoke-WebRequest $Asset.Url -OutFile $File -UseBasicParsing
  if (-not $Asset.Sha) { throw "GitHub lists no SHA-256 for $($Asset.Name), so it is not installed." }
  $h = (Get-FileHash $File -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($h -ne $Asset.Sha) { throw "$($Asset.Name) does not match the SHA-256 GitHub lists ($h, expected $($Asset.Sha))." }
  Say 'The SHA-256 matches.' }
function New-Temp { $t = Join-Path ([IO.Path]::GetTempPath()) ("win-quickfix-" + [guid]::NewGuid().ToString('N')); New-Item -ItemType Directory $t | Out-Null; $t }
# The tool's own folder, emptied first, so an update leaves no old file
function Tool-Dir { param([string]$Name) $d = Join-Path $ToolsDir $Name; if (Test-Path $d) { Remove-Item $d -Recurse -Force }; New-Item -ItemType Directory $d -Force | Out-Null; $d }

function Install-Memtest {
  $w = Found 'memtest_vulkan'; if ($w) { Say "memtest_vulkan is there already: $w"; return }
  $a = Latest-Asset 'GpuZelenograd/memtest_vulkan' '\.exe$'
  if (-not $a) { Warn 'Could not find a Windows build of memtest_vulkan. Install it by hand from https://github.com/GpuZelenograd/memtest_vulkan/releases'; return }
  $t = New-Temp
  try { Get-Checked $a (Join-Path $t $a.Name); $d = Tool-Dir 'memtest_vulkan'; Copy-Item (Join-Path $t $a.Name) (Join-Path $d 'memtest_vulkan.exe'); Say "Installed $d\memtest_vulkan.exe" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

function Install-Vkpeak {
  $w = Found 'vkpeak'; if ($w) { Say "vkpeak is there already: $w"; return }
  $a = Latest-Asset 'nihui/vkpeak' 'windows\.zip$'
  if (-not $a) { Warn 'Could not find a Windows build of vkpeak. Install it by hand from https://github.com/nihui/vkpeak/releases'; return }
  $t = New-Temp
  try { $z = Join-Path $t $a.Name; Get-Checked $a $z; Expand-Archive $z -DestinationPath (Join-Path $t 'x')
    $exe = @(Get-ChildItem (Join-Path $t 'x') -Recurse -Filter 'vkpeak.exe')[0]; if (-not $exe) { throw "$($a.Name) holds no vkpeak.exe." }
    $d = Tool-Dir 'vkpeak'; Copy-Item (Join-Path $exe.DirectoryName '*') $d -Recurse; Say "Installed $d\vkpeak.exe" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

function Install-PresentMon {
  $w = Found 'PresentMon'; if ($w) { Say "PresentMon is there already: $w"; return }
  $a = Latest-Asset 'GameTechDev/PresentMon' '^PresentMon-[\d.]+-x64\.exe$'
  if (-not $a) { Warn 'Could not find the console build of PresentMon. Install it by hand from https://github.com/GameTechDev/PresentMon/releases'; return }
  $t = New-Temp
  try { Get-Checked $a (Join-Path $t $a.Name); $d = Tool-Dir 'presentmon'; Copy-Item (Join-Path $t $a.Name) (Join-Path $d 'PresentMon.exe'); Say "Installed $d\PresentMon.exe" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

function Install-Speedtest {
  $w = Found 'speedtest'; if ($w) { Say "speedtest is there already: $w"; return }
  Say "Downloading Ookla's speedtest CLI $SpeedtestVersion. Running it accepts Ookla's license and privacy terms."
  $t = New-Temp
  try { $z = Join-Path $t 'speedtest.zip'
    Invoke-WebRequest "https://install.speedtest.net/app/cli/ookla-speedtest-$SpeedtestVersion-win64.zip" -OutFile $z -UseBasicParsing
    Expand-Archive $z -DestinationPath (Join-Path $t 'x'); $exe = @(Get-ChildItem (Join-Path $t 'x') -Recurse -Filter 'speedtest.exe')[0]
    if (-not $exe) { throw 'The download holds no speedtest.exe.' }
    $d = Tool-Dir 'speedtest'; Copy-Item (Join-Path $exe.DirectoryName '*') $d -Recurse; Say "Installed $d\speedtest.exe" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

if ($All) { $Bins = $true; $SpeedTest = $true }
if (-not ($Bins -or $SpeedTest)) {
  Say "Binaries: memtest_vulkan, vkpeak and PresentMon, the latest GitHub releases, into $ToolsDir"
  Write-Host '    memtest_vulkan: GPU load and a VRAM error check in test 41'
  Write-Host '    vkpeak: GPU score in test 42, GPU load in test 41 when memtest_vulkan is missing'
  Write-Host '    PresentMon: the frame rate of a game, on Board Test''s Game details page'
  $Bins = Ask 'Install memtest_vulkan, vkpeak and PresentMon?'
  Say "Speed test: Ookla's speedtest CLI $SpeedtestVersion, into $ToolsDir"
  Write-Host "    speedtest: test 44 (Internet Speed). Running it accepts Ookla's license and privacy terms."
  $SpeedTest = Ask "Install Ookla's speedtest CLI?" }
if ($Bins) { Install-Memtest; Install-Vkpeak; Install-PresentMon }
if ($SpeedTest) { Install-Speedtest }
Say 'Done.'
