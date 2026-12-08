# SPDX-License-Identifier: GPL-3.0-or-later
# Win Board Test's engine. The counterpart of the Bazzite suite's test-board.sh, with the same line format and the
# same test numbers, so that a window made for one can read the other:
#   <date> <time> - [TEST NN] Name          opens a test
#   <date> <time> - TAG: text               TAG is SUCCESS, INFO, WARNING, ERROR, HINT or NOTE
#   <date> <time> - [SUMMARY] Test Results  then one line FAILURE, WARNING or SUCCESS
# A test's result is the worst tag it logged. Numbers 00 to 60 are the Bazzite tests; 70 and up exist on Windows only.
# Every test only reads. The window starts it with one administrator prompt per run (owner, 07-12-2026); without
# an administrator's rights some tests say what they could not read:
#   powershell -ExecutionPolicy Bypass -File board-test.ps1 [-Only 00,17] [-List] [-LogDir <folder>] [-LogFile <file>]
#              [-StopFile <file>]
# The report goes to -LogFile, else to bc250-test-results-<date>-<time>.log in -LogDir, by default
# %LOCALAPPDATA%\bc250-windows-suite\win-check\reports. A run elevated with another account's password has that
# account's %LOCALAPPDATA%, so the window gives the file. Each line goes to the report as it is written, so the window
# follows the file while the test runs. The run stops before the next test once -StopFile exists. The exit code is 0
# also when errors were found, as on Bazzite: the verdict is the summary line.
param([string]$Only = '', [switch]$List,
      [string]$LogDir = (Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\win-check\reports'), [string]$LogFile = '',
      [string]$StopFile = '')
$ErrorActionPreference = 'Stop'
$Cli = Join-Path $env:ProgramFiles 'amdgpu-wddm\tools\bc250kmd_cli.exe'
$Guid = '{bc250acf-1f1e-4c0d-9a51-0b0c250acf01}'
$script:Err = $false; $script:Warn = $false; $script:Tests = [ordered]@{}

function Write-Line { param([string]$t) $l = "{0} - {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $t; $l; if ($script:LogFile) { Add-Content -LiteralPath $script:LogFile -Value $l -Encoding UTF8 } }
function Ok   { param([string]$t) Write-Line "SUCCESS: $t" }
function Info { param([string]$t) Write-Line "INFO: $t" }
function Hint { param([string]$t) Write-Line "HINT: $t" }
function Note { param([string]$t) Write-Line "NOTE: $t" }
function Warn { param([string]$t) $script:Warn = $true; Write-Line "WARNING: $t" }
function Fail { param([string]$t) $script:Err = $true; Write-Line "ERROR: $t" }
function Test { param([string]$Id, [string]$Name, [string]$What, [scriptblock]$Do) $script:Tests[$Id] = [pscustomobject]@{ Id = $Id; Name = $Name; What = $What; Do = $Do } }
# A path with the user's folders written as Windows writes them for anyone, so no user name is in the report
function Private-Path { param([string]$p)
  foreach ($n in 'LOCALAPPDATA', 'APPDATA', 'USERPROFILE') { $f = [Environment]::GetEnvironmentVariable($n)
    if ($f -and $f.Length -gt 3 -and $p.StartsWith($f, [StringComparison]::OrdinalIgnoreCase)) { return "%$n%" + $p.Substring($f.Length) } }
  $p }
function Is-Admin { (New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }
# A program's output as lines of text. What it writes to its error stream is output too, not a failure of the test.
function Run-Tool { param([string]$Exe, [string[]]$a) $ErrorActionPreference = 'Continue'; @(& $Exe @a 2>&1 | ForEach-Object { "$_" }) }
function Run-Cli { param([string[]]$a) if (Test-Path $Cli) { Run-Tool $Cli $a } else { @() } }
# Events of the System log by provider and id, newest first, from the last $Days days. Nothing found is not an error.
function Get-Events { param([string]$Provider, [int[]]$Id, [int]$Days = 14, [int]$Max = 20)
  $f = @{ LogName = 'System'; ProviderName = $Provider; StartTime = (Get-Date).AddDays(-$Days) }; if ($Id) { $f.Id = $Id }
  @(Get-WinEvent -FilterHashtable $f -MaxEvents $Max -ErrorAction SilentlyContinue)
}
function Get-Gpu { @(Get-CimInstance Win32_PnPEntity -Filter "DeviceID LIKE 'PCI\\VEN_1002&DEV_13FE%'" -ErrorAction SilentlyContinue)[0] }

Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class Bc250TestFw {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern uint GetFirmwareEnvironmentVariableW(string name, string guid, byte[] buf, uint size);
  [DllImport("advapi32.dll", SetLastError=true)] static extern bool OpenProcessToken(IntPtr h, uint acc, out IntPtr tok);
  [DllImport("advapi32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool LookupPrivilegeValueW(string sys, string name, out long luid);
  [StructLayout(LayoutKind.Sequential, Pack=1)] struct TP { public uint Count; public long Luid; public uint Attr; }
  [DllImport("advapi32.dll", SetLastError=true)] static extern bool AdjustTokenPrivileges(IntPtr tok, bool dis, ref TP tp, uint len, IntPtr prev, IntPtr ret);
  [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
  public static void Enable() { IntPtr t; if (!OpenProcessToken(GetCurrentProcess(), 0x28, out t)) return;
    TP tp = new TP(); tp.Count = 1; tp.Attr = 2; if (!LookupPrivilegeValueW(null, "SeSystemEnvironmentPrivilege", out tp.Luid)) return;
    AdjustTokenPrivileges(t, false, ref tp, 0, IntPtr.Zero, IntPtr.Zero); }
  public static string Text(string name, string guid) { byte[] b = new byte[4096]; uint n = GetFirmwareEnvironmentVariableW(name, guid, b, (uint)b.Length);
    return n == 0 ? null : System.Text.Encoding.ASCII.GetString(b, 0, (int)n); }
}
'@

# ---- the tests -----------------------------------------------------------------------------------------------------
Test '00' 'Platform Identification Test' 'Verify this is a BC-250 board running Windows' {
  $bb = Get-CimInstance Win32_BaseBoard; $bios = Get-CimInstance Win32_BIOS; $os = Get-CimInstance Win32_OperatingSystem
  Info "Board: $($bb.Manufacturer) $($bb.Product)"
  if ("$($bb.Product)" -match '(?i)bc-?250') { Ok 'BC-250 board detected.' } else { Warn "Board does not identify as BC-250 (got '$($bb.Product)'). BIOS may not expose it." }
  $v = "$($bios.SMBIOSBIOSVersion)"; Info "BIOS: $($bios.Manufacturer) version '$v' (date: $($bios.ReleaseDate))"
  if ($v -match '(?i)meimei|mod|unlock') { Info 'The BIOS version string suggests a modded BIOS, with a core unlock or ACPI fix built in.'; Hint 'Do not combine a modded BIOS with bc250acpi.efi before checking test 70: the tables must not be installed twice.' }
  elseif ($v -match '^[LP]?5\.00$') { Ok "Stock BIOS $v, the version the tools are tested with." }
  elseif ($v -match '^[LP]?[1-4]\.00$') { Warn "BIOS $v is older than 5.00. The tools are tested with 5.00 only." }
  elseif (-not $v) { Warn 'The BIOS version could not be read.' } else { Info "BIOS version '$v' is not one this test knows." }
  Info "System: $($os.Caption), build $($os.BuildNumber)"
}

Test '03' 'System Uptime Test' 'Time since the last start' {
  $os = Get-CimInstance Win32_OperatingSystem; $up = (Get-Date) - $os.LastBootUpTime
  Info ("Started {0}, up {1} days {2} h {3} min" -f $os.LastBootUpTime, $up.Days, $up.Hours, $up.Minutes)
  $hb = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' -Name HiberbootEnabled -ErrorAction SilentlyContinue).HiberbootEnabled
  if ($hb -eq 1) { Note 'Fast Startup is on: "Shut down" in the Start menu keeps the kernel, and with it the processor tables of the start before. A restart, or shutdown /s /t 0, starts fresh.' }
}

Test '09' 'Disk Configuration Test' 'Drives and volumes' {
  Get-CimInstance Win32_DiskDrive | ForEach-Object { Info ("Drive: {0}, {1:N0} GB, {2}" -f $_.Model, ($_.Size / 1e9), $_.InterfaceType) }
  Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object { Info ("Volume {0} {1}: {2:N0} of {3:N0} GB free" -f $_.DeviceID, $_.FileSystem, ($_.FreeSpace / 1e9), ($_.Size / 1e9)) }
}

Test '17' 'GPU Driver Test' 'The graphics driver of the BC-250 (on Bazzite: amdgpu)' {
  $gpu = Get-Gpu
  if (-not $gpu) { Warn 'No GPU with the BC-250 identity (PCI 1002:13FE) was found.' }
  else {
    Info "GPU device: $($gpu.Name), service '$($gpu.Service)', problem code $($gpu.ConfigManagerErrorCode)"
    if ("$($gpu.Service)" -match '(?i)^BasicDisplay$' -or -not $gpu.Service) { Fail 'The GPU runs on the Microsoft Basic Display Adapter: no GPU driver is active.' }
    elseif ($gpu.ConfigManagerErrorCode -ne 0) { Fail "The GPU driver reports problem code $($gpu.ConfigManagerErrorCode)." }
    else { Ok "A GPU driver is active ($($gpu.Service))." }
  }
  Get-CimInstance Win32_VideoController | ForEach-Object { Info "Display adapter: $($_.Name), driver $($_.DriverVersion), status $($_.Status)" }
  if (Test-Path $Cli) {
    Run-Cli @('stages') | ForEach-Object { Info "stages: $_" }
    $u = (Run-Cli @('state', 'get', 'UnconfirmedStarts')) -join ' '
    if ($u -match '(\d+)\s*$' -and [int]$Matches[1] -gt 0) { Warn "The driver has $($Matches[1]) start(s) nobody confirmed. At 2 it refuses to start (see test 71)." }
  } else { Info 'The driver tool bc250kmd_cli.exe is not installed: no account of the driver itself.' }
}

Test '20' 'Vulkan Test' 'The Vulkan device programs get' {
  $vi = Get-Command vulkaninfo.exe -ErrorAction SilentlyContinue
  if (-not $vi) { Warn 'vulkaninfo.exe was not found: the Vulkan runtime is not installed.'; return }
  $names = @(Run-Tool $vi.Source @('--summary') | Where-Object { $_ -match '^\s*deviceName\s*=\s*(.+)$' } | ForEach-Object { ($_ -split '=', 2)[1].Trim() })
  if (-not $names.Count) { Warn 'vulkaninfo reported no Vulkan device.'; return }
  $names | ForEach-Object { Info "Vulkan device: $_" }
  if ($names -match 'GFX1013') { Ok 'The BC-250 GPU is a Vulkan device (GFX1013).' }
  elseif (@($names | Where-Object { $_ -notmatch '(?i)llvmpipe|swiftshader|Basic Render' }).Count -eq 0) { Fail 'Only a software renderer is available: Vulkan does not reach the GPU.' }
  else { Warn 'A Vulkan device exists, but it is not the BC-250 GPU (GFX1013).' }
}

Test '25' 'CPU Core and Thread Count Test' 'Six cores are stock, eight are unlocked' {
  $p = @(Get-CimInstance Win32_Processor); $cores = ($p | Measure-Object NumberOfCores -Sum).Sum; $threads = ($p | Measure-Object NumberOfLogicalProcessors -Sum).Sum
  Info "$($p[0].Name.Trim()): $cores cores, $threads threads"
  if ($cores -eq 8) { Ok '8 cores: the core unlock is active.' } elseif ($cores -eq 6) { Ok '6 cores: the stock state of the board.' }
  elseif ($cores -eq 7) { Info '7 cores: one of the two extra cores is off.' } elseif ($cores -lt 6) { Fail "Only $cores cores are on." } else { Warn "$cores cores is not a count this board has." }
  if ($threads -ne 2 * $cores) { Warn "$threads threads for $cores cores: not two threads per core." }
  $whea = @(Get-Events 'Microsoft-Windows-WHEA-Logger' @() 14 50); $hard = @($whea | Where-Object { $_.Level -le 2 }); $soft = @($whea | Where-Object { $_.Level -eq 3 })
  if ($hard.Count) { Fail "$($hard.Count) hardware error event(s) (WHEA) in the last 14 days, newest $($hard[0].TimeCreated), id $($hard[0].Id)." }
  if ($soft.Count) { Warn "$($soft.Count) corrected hardware error event(s) (WHEA) in the last 14 days, newest $($soft[0].TimeCreated), id $($soft[0].Id)." }
  if (-not $hard.Count -and -not $soft.Count) { Ok 'No hardware error events (WHEA) in the last 14 days.' }
}

Test '26' 'CPU Power Management Test' 'Frequency steps and idle states. Both need the ACPI fix (bc250acpi.efi)' {
  $s = @(1..5 | ForEach-Object { Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -Filter "Name='_Total'"; Start-Sleep -Milliseconds 800 })
  if (-not $s.Count) { Warn 'The processor counters could not be read.'; return }
  $fmin = ($s | Measure-Object PercentofMaximumFrequency -Minimum).Minimum; $c2 = ($s | Measure-Object PercentC2Time -Maximum).Maximum
  $load = ($s | Measure-Object PercentProcessorUtility -Average).Average
  Info ("5 samples: lowest frequency {0} % of maximum, most time in C2 {1} %, load {2:N0} %" -f $fmin, $c2, $load)
  if ($fmin -lt 100) { Ok 'The processor changes its frequency.' } else { Warn 'The frequency stayed at 100 % in every sample: no frequency steps, or the board was busy.' }
  if ($c2 -gt 0) { Ok 'The processor uses the idle state C2.' } else { Warn 'No time in C2 in any sample: no deeper idle state, or the board was busy.' }
  if ($fmin -ge 100 -or $c2 -le 0) { Hint 'Test 70 says whether this start went through bc250acpi.efi.' }
}

Test '34' 'Previous Boot Shutdown Integrity Test' 'Starts that followed a loss of power or a hang' {
  $k = Get-Events 'Microsoft-Windows-Kernel-Power' @(41) 30; $e = Get-Events 'EventLog' @(6008) 30
  if ($k) { Fail "$(@($k).Count) start(s) without a clean shutdown before them in the last 30 days (Kernel-Power 41), newest $($k[0].TimeCreated)." }
  if ($e) { Fail "$(@($e).Count) unexpected shutdown(s) recorded in the last 30 days (EventLog 6008), newest $($e[0].TimeCreated)." }
  if (-not $k -and -not $e) { Ok 'Every start of the last 30 days followed a clean shutdown.' }
  else { Hint 'A power cut, the power switch held down and a full power off for a test count here too.' }
}

Test '35' 'GPU Hang and Reset History Test' 'Times Windows had to reset the graphics driver' {
  $d = Get-Events 'Display' @(4101) 14
  if ($d) { Fail "$(@($d).Count) reset(s) of the display driver in the last 14 days (Display 4101), newest $($d[0].TimeCreated)." } else { Ok 'No reset of the display driver in the last 14 days.' }
  $tdr = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -Name TdrDelay -ErrorAction SilentlyContinue).TdrDelay
  Info ("Time Windows waits before a reset (TdrDelay): " + $(if ($null -eq $tdr) { 'the default of 2 s' } else { "$tdr s" }))
}

Test '36' 'Kernel Panic, Lockup and Crash Dump Test' 'Stop errors (blue screens) and their dumps' {
  $b = Get-Events 'Microsoft-Windows-WER-SystemErrorReporting' @(1001) 30
  if ($b) { Fail "$(@($b).Count) stop error(s) in the last 30 days, newest $($b[0].TimeCreated)."; Info (("$($b[0].Message)" -split "`r?`n")[0]) } else { Ok 'No stop error in the last 30 days.' }
  $mini = @(Get-ChildItem (Join-Path $env:SystemRoot 'Minidump') -Filter *.dmp -ErrorAction SilentlyContinue)
  if ($mini.Count) { Info "$($mini.Count) dump file(s) in $env:SystemRoot\Minidump, newest $(($mini | Sort-Object LastWriteTime)[-1].LastWriteTime)." }
}

Test '70' 'Pre-boot Program Test (bc250acpi.efi)' 'Whether this start went through bc250acpi.efi, and what it did' {
  if (-not (Is-Admin)) { Warn 'Not run as administrator: the firmware variables cannot be read.'; return }
  [Bc250TestFw]::Enable(); $line = [Bc250TestFw]::Text('Bc250AcpiFix', $Guid)
  if (-not $line) { Warn 'This start did not go through bc250acpi.efi: no processor power tables, 6 cores.'; Hint 'bc250-acpi-efi\board\install.ps1 status shows the boot entries.'; return }
  Info "Status: $line"
  if ($line -notmatch 'bc250=1( |$)') { Warn 'bc250acpi.efi did not take this machine for a BC-250 and changed nothing.' }
  elseif ($line -notmatch 'err=0x0( |$)') { Fail 'bc250acpi.efi reported an error for this start.' }
  elseif ($line -match 'pm=1 ' -or $line -match 'already=1 ') { Ok 'The processor power tables of bc250acpi.efi are installed for this start.' }
  else { Warn 'bc250acpi.efi ran but did not install its tables.' }
  if ($line -match 'cores=(\S+)') {
    switch -Regex ($Matches[1]) {
      '^off$' { Info 'Core unlock: switched off (no cores.on).' } '^already$' { Ok 'Core unlock: all cores are up.' }
      '^guard$' { Warn 'Core unlock: stopped by its guard. An earlier start restarted for the unlock and the cores did not come up.'; Hint 'To try again: install.ps1 cores-off, restart, install.ps1 cores-on.' }
      default { Warn "Core unlock: $($Matches[1])." }
    }
  }
  if ([Bc250TestFw]::Text('Bc250CoresGuard', $Guid)) { Warn 'The guard variable of the core unlock is set.' }
  $gop = [Bc250TestFw]::Text('Bc250Gop', $Guid); if ($gop) { Info "Picture sizes the firmware offers: $gop" }
}

Test '71' 'GPU Driver Install Test' 'What the driver needs around it: signing mode and the confirmation of its starts' {
  $opt = "$((Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control' -Name SystemStartOptions -ErrorAction SilentlyContinue).SystemStartOptions)"
  Info ("Test signing: " + $(if ($opt -match 'TESTSIGNING') { 'on' } else { 'off' }))
  $sb = 'unknown'; try { $sb = $(if (Confirm-SecureBootUEFI) { 'on' } else { 'off' }) } catch { }; Info "Secure Boot: $sb"
  $root = Join-Path $env:ProgramFiles 'amdgpu-wddm'
  if (-not (Test-Path $root)) { Info 'The driver package (amdgpu-wddm) is not installed.'; return }
  Info ("Control application: " + $(if (Test-Path (Join-Path $root 'control')) { 'installed' } else { 'not installed' }))
  $tasks = @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $_.TaskName -like 'amdgpu-wddm*confirm*' })
  foreach ($t in $tasks) { $i = $t | Get-ScheduledTaskInfo; Info "Task '$($t.TaskName)': $($t.State), last run $($i.LastRunTime), result $($i.LastTaskResult)"
    if ($t.State -eq 'Disabled') { Warn "Task '$($t.TaskName)' is disabled." } }
  if ($tasks.Count -ge 2) { Ok 'Both tasks that confirm the driver''s starts are registered.' }
  else { Fail "Only $($tasks.Count) of the 2 tasks that confirm the driver's starts exist. After two starts nobody confirmed, the driver refuses to start." }
}

Test '72' 'Desktop Size Test' 'The size of the desktop the driver offers' {
  $v = @(Get-CimInstance Win32_VideoController | Where-Object { $_.CurrentHorizontalResolution })
  if (-not $v.Count) { Info 'No active display.'; return }
  foreach ($c in $v) { Info "$($c.Name): $($c.CurrentHorizontalResolution)x$($c.CurrentVerticalResolution), $($c.CurrentRefreshRate) Hz"
    if ([int]$c.CurrentHorizontalResolution -le 1024) { Warn "The desktop is $($c.CurrentHorizontalResolution)x$($c.CurrentVerticalResolution). On HDMI the driver keeps the picture the BIOS started."; Hint 'Test 70 lists the picture sizes the firmware offers.' }
    else { Ok 'The desktop is larger than 1024x768.' } }
}

Test '73' 'Background Load Test' 'A program that keeps a processor thread busy while the board should idle' {
  $a = @{}; Get-Process | ForEach-Object { if ($null -ne $_.CPU) { $a[$_.Id] = $_.CPU } }
  Start-Sleep -Seconds 5; $busy = @()
  Get-Process | ForEach-Object { if ($a.ContainsKey($_.Id) -and $null -ne $_.CPU) { $d = $_.CPU - $a[$_.Id]; if ($d -ge 3.5 -and $_.Id -ne $PID) { $busy += [pscustomobject]@{ P = $_; S = $d } } } }
  if (-not $busy.Count) { Ok 'No program used most of a processor thread during 5 seconds.'; return }
  foreach ($b in $busy) { $svc = @(Get-CimInstance Win32_Service -Filter "ProcessId=$($b.P.Id)" -ErrorAction SilentlyContinue | ForEach-Object Name) -join ', '
    Warn ("{0} (process {1}{2}) used {3:N1} processor-seconds in 5 seconds. Power and idle readings are not idle readings while it runs." -f $b.P.ProcessName, $b.P.Id, $(if ($svc) { ", services: $svc" }), $b.S) }
}

Test '74' 'Device Problems Test' 'Devices Windows could not start' {
  $bad = @(Get-CimInstance Win32_PnPEntity -Filter 'ConfigManagerErrorCode<>0' -ErrorAction SilentlyContinue)
  if (-not $bad.Count) { Ok 'Every device started.'; return }
  foreach ($d in $bad) {
    if ("$($d.DeviceID)" -match 'VEN_1022&DEV_143E') { Info "No driver for the AMD secure processor ($($d.DeviceID -replace '&SUBSYS.*', '')): known on this board, nothing depends on it." }
    else { Warn "Problem code $($d.ConfigManagerErrorCode): $(if ($d.Name) { $d.Name } else { $d.DeviceID })" }
  }
}

# ---- the run -------------------------------------------------------------------------------------------------------
if ($List) { $script:Tests.Values | ForEach-Object { "{0}  {1}: {2}" -f $_.Id, $_.Name, $_.What }; exit 0 }
$want = @()
if ($Only) {
  if ($Only -notmatch '^\d{1,2}(,\d{1,2})*$') { 'The -Only value must be a comma-separated list of test numbers, for example -Only 04,17.'; exit 1 }
  $want = @($Only -split ',' | ForEach-Object { '{0:d2}' -f [int]$_ })
}
# $LogFile, the parameter, is $script:LogFile, which Write-Line appends to: empty until the report is made
$report = $(if ($LogFile) { $LogFile } else { Join-Path $LogDir ("bc250-test-results-{0}.log" -f (Get-Date -Format 'yyyyMMdd-HHmmss')) })
try { New-Item -ItemType Directory -Force (Split-Path -Parent $report) | Out-Null
      Set-Content -LiteralPath $report -Value ("Starting Win Board Test - {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -Encoding UTF8
      $script:LogFile = $report }
catch { $script:LogFile = $null; "Cannot write the report $(Private-Path $report) (give -LogDir or -LogFile): the results are shown only." }
if (-not (Is-Admin)) { Write-Line 'NOTE: Not run as administrator. Some tests can read less and say so.' }
foreach ($t in $script:Tests.Values) {
  if ($want.Count -and $want -notcontains $t.Id) { continue }
  # The window asks for a stop by making -StopFile: an elevated run takes no signal from it
  if ($StopFile -and (Test-Path -LiteralPath $StopFile)) { break }
  Write-Line "[TEST $($t.Id)] $($t.Name)"; Write-Line $t.What
  try { & $t.Do } catch { Warn "The test could not finish: $($_.Exception.Message)" }
  ''
}
Write-Line $(if ($script:LogFile) { "All tests completed. Review results in $(Private-Path $script:LogFile)." } else { 'All tests completed.' })
''
Write-Line '[SUMMARY] Test Results'
if ($script:Err) { Write-Line 'FAILURE: Errors were found. Please review the report for more details.' }
elseif ($script:Warn) { Write-Line 'WARNING: No hard errors, but warnings were raised. Review the report.' }
else { Write-Line 'SUCCESS: No errors detected during the tests.' }
exit 0
