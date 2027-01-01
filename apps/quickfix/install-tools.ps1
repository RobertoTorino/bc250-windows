# SPDX-License-Identifier: GPL-3.0-or-later
# Win Quickfix's installer of the optional tools of Win Board Test and Win Core Unlock, the counterpart of the Bazzite
# suite's install-requirements.sh. It puts each tool in a folder of its own under
# %LOCALAPPDATA%\bc250-windows-suite\tools, where the engine's Find-Tool and Win Core Unlock look. It skips a tool the
# tests find already, needs no administrator, and changes nothing outside that folder.
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1            # asks for each group
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Bins      # memtest_vulkan, vkpeak and PresentMon
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -SpeedTest # Ookla's speedtest CLI
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -StressNg  # stress-ng, Win Core Unlock's load
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Prime95   # Prime95, Win Core Unlock's longer burn-in
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Vulkaninfo # vulkaninfo, which lists the Vulkan devices
#   powershell -ExecutionPolicy Bypass -File install-tools.ps1 -All       # every group, no questions
# memtest_vulkan, vkpeak and PresentMon come from their latest GitHub release, checked against the SHA-256 GitHub lists
# for it. stress-ng is Cygwin's build: only its 12 files, from the packages Cygwin's package list (setup.ini) names,
# each checked against the SHA-512 listed there. Prime95 is the release on mersenne.org's download page, checked
# against the SHA-256 listed there. These two are updated when a newer release is listed: .release in their folder
# names the downloads unpacked there. speedtest is the release this script names, and it replaces an older one that it
# installed. vulkaninfo comes from the Vulkan Runtime files of LunarG's newest release, checked
# against the SHA-256 LunarG lists: the program and the Vulkan loader it was built with, in their own folder.
param([switch]$Bins, [switch]$SpeedTest, [switch]$StressNg, [switch]$Prime95, [switch]$Vulkaninfo, [switch]$All, [string]$ToolsDir = '')
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$SpeedtestVersion = '1.2.0'
$CygwinMirror = 'https://mirrors.kernel.org/sourceware/cygwin/'
# stress-ng's package and those of the 11 libraries it loads, each with the one file taken from it (in usr/bin)
$StressNgFiles = [ordered]@{ 'stress-ng' = 'stress-ng.exe'; 'cygwin' = 'cygwin1.dll'; 'libbsd0' = 'cygbsd-0.dll'
  'libcrypt2' = 'cygcrypt-2.dll'; 'libgcc1' = 'cyggcc_s-seh-1.dll'; 'libgmp10' = 'cyggmp-10.dll'
  'libiconv2' = 'cygiconv-2.dll'; 'libintl8' = 'cygintl-8.dll'; 'libjpeg8' = 'cygjpeg-8.dll'; 'libmpfr6' = 'cygmpfr-6.dll'
  'libstdc++6' = 'cygstdc++-6.dll'; 'zlib0' = 'cygz.dll' }
$P95Page = 'https://www.mersenne.org/download/'
# The release this script knows, for when the download page can't be read
$P95Known = [pscustomobject]@{ Url = 'https://download.mersenne.ca/gimps/v30/30.19/p95v3019b20.win64.zip'
  Name = 'p95v3019b20.win64.zip'; Sha = 'd9475f2ff3f4a6a701abc49a86a66126cb48abd10bda6fa87039d98fa8756bca' }
# LunarG names its newest release here, and lists each file of a release with its SHA-256
$LunarGLatest = 'https://vulkan.lunarg.com/sdk/latest/windows.txt'
$LunarGFiles = 'https://sdk.lunarg.com/sdk'
$Tar = Join-Path $env:SystemRoot 'System32\tar.exe'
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
function Get-Checked { param($Asset, [string]$File, [string]$Source = 'GitHub', [string]$Algorithm = 'SHA256')
  $shown = $Algorithm -replace '^SHA', 'SHA-'
  Say "Downloading $($Asset.Url)"
  Invoke-WebRequest $Asset.Url -OutFile $File -UseBasicParsing
  if (-not $Asset.Sha) { throw "$Source lists no $shown for $($Asset.Name), so it is not installed." }
  $h = (Get-FileHash $File -Algorithm $Algorithm).Hash.ToLowerInvariant()
  if ($h -ne $Asset.Sha) { throw "$($Asset.Name) does not match the $shown $Source lists ($h, expected $($Asset.Sha))." }
  Say "The $shown matches." }
function New-Temp { $t = Join-Path ([IO.Path]::GetTempPath()) ("win-quickfix-" + [guid]::NewGuid().ToString('N')); New-Item -ItemType Directory $t | Out-Null; $t }
# The tool's own folder, emptied first, so an update leaves no old file
function Tool-Dir { param([string]$Name) $d = Join-Path $ToolsDir $Name; if (Test-Path $d) { Remove-Item $d -Recurse -Force }; New-Item -ItemType Directory $d -Force | Out-Null; $d }
# The downloads unpacked in a tool's folder, as .release names them: the same names are the same release
function Get-Release { param([string]$Dir) $f = Join-Path $Dir '.release'; if (Test-Path $f) { ([IO.File]::ReadAllText($f)).Trim() } else { '' } }
function Set-Release { param([string]$Dir, [string]$Text) [IO.File]::WriteAllText((Join-Path $Dir '.release'), "$Text`n") }
# A program on PATH only: one there was not installed by this script, which leaves it alone
function On-Path { param([string]$Name) $c = @(Get-Command "$Name.exe" -CommandType Application -ErrorAction SilentlyContinue)[0]; if ($c) { $c.Source } else { $null } }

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
  $d = Join-Path $ToolsDir 'speedtest'; $w = Found 'speedtest'
  if ($w -and $w -ne (Join-Path $d 'speedtest.exe')) { Say "speedtest is there already: $w. This script did not install that one and leaves it alone."; return }
  if ($w -and (Get-Release $d) -eq $SpeedtestVersion) { Say "speedtest is already release ${SpeedtestVersion}: $w"; return }
  Say "Downloading Ookla's speedtest CLI $SpeedtestVersion. Running it accepts Ookla's license and privacy terms."
  $t = New-Temp
  try { $z = Join-Path $t 'speedtest.zip'
    Invoke-WebRequest "https://install.speedtest.net/app/cli/ookla-speedtest-$SpeedtestVersion-win64.zip" -OutFile $z -UseBasicParsing
    Expand-Archive $z -DestinationPath (Join-Path $t 'x'); $exe = @(Get-ChildItem (Join-Path $t 'x') -Recurse -Filter 'speedtest.exe')[0]
    if (-not $exe) { throw 'The download holds no speedtest.exe.' }
    $d = Tool-Dir 'speedtest'; Copy-Item (Join-Path $exe.DirectoryName '*') $d -Recurse; Set-Release $d $SpeedtestVersion; Say "Installed $d\speedtest.exe" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

# A package's current download in Cygwin's package list: the first install line of its block, before [prev] or [test]
function Cygwin-Package { param([string]$Ini, [string]$Name)
  $i = $Ini.IndexOf("`n@ $Name`n"); if ($i -lt 0) { throw "Cygwin's package list has no package $Name." }
  $block = $Ini.Substring($i + 1); $end = [regex]::Match($block, "\n(\[|@ )"); if ($end.Success) { $block = $block.Substring(0, $end.Index) }
  $m = [regex]::Match($block, '(?m)^install: (\S+) \d+ ([0-9a-f]{128})\s*$')
  if (-not $m.Success) { throw "Cygwin's package list has no download for $Name." }
  [pscustomobject]@{ Url = $CygwinMirror + $m.Groups[1].Value; Name = Split-Path $m.Groups[1].Value -Leaf; Sha = $m.Groups[2].Value
    File = $StressNgFiles[$Name] } }

function Install-StressNg {
  $w = On-Path 'stress-ng'; if ($w) { Say "stress-ng is on PATH already: $w. This script did not install that one and leaves it alone."; return }
  if (-not (Test-Path $Tar)) { throw "Windows' tar.exe is not in $(Split-Path $Tar), so Cygwin's packages can't be unpacked." }
  $t = New-Temp
  try { $ini = Join-Path $t 'setup.ini'
    Say "Reading Cygwin's package list: ${CygwinMirror}x86_64/setup.ini"
    Invoke-WebRequest "${CygwinMirror}x86_64/setup.ini" -OutFile $ini -UseBasicParsing
    $text = ([IO.File]::ReadAllText($ini)) -replace "`r`n", "`n"
    $packages = @(foreach ($name in $StressNgFiles.Keys) { Cygwin-Package $text $name })
    $release = ($packages | ForEach-Object Name) -join "`n"
    $d = Join-Path $ToolsDir 'stress-ng'
    if ((Test-Path (Join-Path $d 'stress-ng.exe')) -and (Get-Release $d) -eq $release) { Say "stress-ng is already the release Cygwin lists: $d\stress-ng.exe"; return }
    $x = Join-Path $t 'x'; New-Item -ItemType Directory $x | Out-Null
    foreach ($p in $packages) { $f = Join-Path $t $p.Name; Get-Checked $p $f 'Cygwin' 'SHA512'
      & $Tar -xf $f -C $x "usr/bin/$($p.File)"
      if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $x "usr\bin\$($p.File)"))) { throw "$($p.Name) holds no usr/bin/$($p.File)." } }
    $d = Tool-Dir 'stress-ng'
    foreach ($p in $packages) { Copy-Item (Join-Path $x "usr\bin\$($p.File)") $d }
    # The 12 files are all it loads: it starts from its own folder, or the folder is removed again
    try { $out = & (Join-Path $d 'stress-ng.exe') --version 2>&1 | Out-String } catch { $out = "$_"; $global:LASTEXITCODE = 1 }
    if ($LASTEXITCODE -ne 0 -or $out -notmatch 'stress-ng') { Remove-Item $d -Recurse -Force
      throw "stress-ng did not start from its 12 files, so it is not installed. Cygwin's packages may have changed. $($out.Trim())" }
    Set-Release $d $release; Say "Installed $d\stress-ng.exe: $($out.Trim())" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

# The Windows 64-bit release on mersenne.org's download page: its address and the SHA-256 listed beside it
function Prime95-Latest {
  try { $page = (Invoke-WebRequest $P95Page -UseBasicParsing -TimeoutSec 30).Content -replace "[`r`n]", '' } catch { return $null }
  $row = [regex]::Match($page, 'https://(www\.|download\.)?mersenne\.(org|ca)/[^" ]+/p95v[0-9a-z]+\.win64\.zip".{0,900}')
  if (-not $row.Success) { return $null }
  $url = $row.Value.Substring(0, $row.Value.IndexOf('"'))
  $sha = [regex]::Match($row.Value, 'SHA256:(&nbsp;|\s)*([0-9a-f]{64})')
  if (-not $sha.Success) { return $null }
  [pscustomobject]@{ Url = $url; Name = $url.Substring($url.LastIndexOf('/') + 1); Sha = $sha.Groups[2].Value } }

function Install-Prime95 {
  $w = On-Path 'prime95'; if ($w) { Say "Prime95 is on PATH already: $w. This script did not install that one and leaves it alone."; return }
  $a = Prime95-Latest
  if ($a) { Say "The release on mersenne.org's download page: $($a.Name)" }
  else { $a = $P95Known; Warn "Could not read $P95Page. Using the release this script knows: $($a.Name)" }
  $d = Join-Path $ToolsDir 'prime95'
  if ((Test-Path (Join-Path $d 'prime95.exe')) -and (Get-Release $d) -eq $a.Name) { Say "Prime95 is already that release: $d\prime95.exe"; return }
  $t = New-Temp
  try { $z = Join-Path $t $a.Name; Get-Checked $a $z 'mersenne.org'; Expand-Archive $z -DestinationPath (Join-Path $t 'x')
    $exe = @(Get-ChildItem (Join-Path $t 'x') -Recurse -Filter 'prime95.exe')[0]; if (-not $exe) { throw "$($a.Name) holds no prime95.exe." }
    $d = Tool-Dir 'prime95'; Copy-Item (Join-Path $exe.DirectoryName '*') $d -Recurse; Set-Release $d $a.Name
    Say "Installed $d\prime95.exe" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

# The Vulkan Runtime files of LunarG's newest release: the download's address and the SHA-256 LunarG lists for it
function Vulkan-Runtime {
  $agent = @{ 'User-Agent' = 'win-quickfix' }
  $v = "$(Invoke-RestMethod $LunarGLatest -Headers $agent -TimeoutSec 30)".Trim()
  if ($v -notmatch '^\d+(\.\d+){3}$') { throw "LunarG did not name its newest release." }
  $n = "VulkanRT-X64-$v-Components.zip"
  $s = Invoke-RestMethod "$LunarGFiles/sha/$v/windows/$n.json" -Headers $agent -TimeoutSec 30
  [pscustomobject]@{ Url = "$LunarGFiles/download/$v/windows/$n"; Name = $n; Sha = $(if ("$($s.sha)" -match '^[0-9a-f]{64}$') { "$($s.sha)" } else { '' }) } }

function Install-Vulkaninfo {
  $w = Found 'vulkaninfo'; if ($w) { Say "vulkaninfo is there already: $w"; return }
  $a = Vulkan-Runtime
  $t = New-Temp
  try { $z = Join-Path $t $a.Name; Get-Checked $a $z 'LunarG'; Expand-Archive $z -DestinationPath (Join-Path $t 'x')
    $exe = @(Get-ChildItem (Join-Path $t 'x') -Recurse -Filter 'vulkaninfo.exe' | Where-Object { $_.Directory.Name -eq 'x64' })[0]
    if (-not $exe -or -not (Test-Path (Join-Path $exe.DirectoryName 'vulkan-1.dll'))) { throw "$($a.Name) holds no x64\vulkaninfo.exe with its vulkan-1.dll." }
    # The program, the Vulkan loader it was built with and their license. Nothing goes into Windows' own folders
    $d = Tool-Dir 'vulkaninfo'
    foreach ($f in 'vulkaninfo.exe', 'vulkan-1.dll') { Copy-Item (Join-Path $exe.DirectoryName $f) $d }
    $license = Join-Path $exe.Directory.Parent.FullName 'VulkanRT-License.txt'; if (Test-Path $license) { Copy-Item $license $d }
    Set-Release $d $a.Name; Say "Installed $d\vulkaninfo.exe" }
  finally { Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue } }

if ($All) { $Bins = $true; $SpeedTest = $true; $StressNg = $true; $Prime95 = $true; $Vulkaninfo = $true }
if (-not ($Bins -or $SpeedTest -or $StressNg -or $Prime95 -or $Vulkaninfo)) {
  Say "Binaries: the latest GitHub releases of memtest_vulkan, vkpeak and PresentMon, into $ToolsDir"
  Write-Host '    memtest_vulkan: GPU load and a VRAM error check in test 41'
  Write-Host '    vkpeak: GPU score in test 42, GPU load in test 41 when memtest_vulkan is missing'
  Write-Host '    PresentMon: the frame rate of a game, on Board Test''s Games page'
  $Bins = Ask 'Install memtest_vulkan, vkpeak and PresentMon?'
  Say "Speed test: Ookla's speedtest CLI $SpeedtestVersion, into $ToolsDir"
  Write-Host "    speedtest: test 44 (Internet Speed). Running it accepts Ookla's license and privacy terms."
  $SpeedTest = Ask "Install Ookla's speedtest CLI?"
  Say "stress-ng: Cygwin's build, only its 12 files, into $ToolsDir"
  Write-Host '    stress-ng: Win Core Unlock''s load. No Board Test test uses it.'
  $StressNg = Ask 'Install stress-ng?'
  Say "Prime95: the latest release from mersenne.org, into $ToolsDir"
  Write-Host '    Prime95: Win Core Unlock''s longer burn-in (load tool prime95). No Board Test test uses it.'
  $Prime95 = Ask 'Install Prime95?'
  Say "vulkaninfo: from LunarG's Vulkan Runtime files, into $ToolsDir"
  Write-Host '    vulkaninfo: the Vulkan devices in test 20 and the feature matrix in test 47'
  $Vulkaninfo = Ask 'Install vulkaninfo?' }
if ($Bins) { Install-Memtest; Install-Vkpeak; Install-PresentMon }
if ($SpeedTest) { Install-Speedtest }
if ($StressNg) { Install-StressNg }
if ($Prime95) { Install-Prime95 }
if ($Vulkaninfo) { Install-Vulkaninfo }
Say 'Done.'
