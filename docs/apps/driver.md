<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win GPU Driver](../assets/driver/win-gpu-driver.webp){ .app-logo }

# Win GPU Driver

!!! warning "Changes the board"
    The page Settings changes the GPU clock limit, the Compute Units (CUs) and the fan in the GPU driver's settings.
    The driver keeps them in its own part of Windows' registry and reads them when it starts. A change counts after the
    next restart of Windows. It stays across restarts and power offs. The clock goes from 1000 to 2000 MHz. The CUs are
    24, or the number this board already ran with. The fan follows the BIOS curve or one of the driver's three curves.
    Windows asks for an administrator at each change. Nothing is written to the BIOS or the firmware. Undo puts back
    what was set before the last change. The page Practice changes nothing.

Win GPU Driver shows whether the GPU of the **AMD BC-250** runs the suite's driver on **Windows**. You can also:

- change the driver's GPU clock limit, Compute Units (CUs) and fan
- turn the driver's logs on and off
- practice a driver install and the way back, with restore points, backups and restarts

**Powered by**<br>
[![Nagi](../assets/driver/nagi-lockup-dark.svg){ width="210" }](https://github.com/D-Ogi/amdgpu-wddm)

!!! note "The install is practice"
    No button on the **Practice** page changes anything on the board. The app installs no driver, makes no restore point
    or backup, and never restarts the board. The **Driver** and **Settings** pages are real.

The project [bc250-windows-driver](https://github.com/RobertoTorino/bc250-windows-driver) builds the driver. The app
does not contain the driver and downloads nothing.

## Install

Install it from the portal, on the **Graphics** tab. The portal also updates and removes it.

To install it on its own, download `win-driver-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-driver-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-driver-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-driver-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## The window

The window fills the screen. **☰** opens a menu. It has the switch between full screen and a window. The line
under the title shows what the board does now. The app reads that only while its window has the focus.

The buttons **Driver**, **Settings** and **Practice** at the right open the three pages. On a controller, LB and RB go
from page to page.

## The Driver page

| Box | What it shows |
|---|---|
| GPU driver | **Installed**, **Other**, **None**, **No BC-250** or **Unknown** |
| Version | The version of the driver. Hover it for the full name. |
| Driver logs | **Off**, or **On** with the minutes left |
| Log files | How many logs there are |

| GPU driver | What it means |
|---|---|
| Installed | The GPU runs the suite's driver, a build this app knows |
| Other | The GPU runs another build of the BC-250 driver |
| None | The GPU runs on another driver, such as Microsoft Basic Display Adapter |
| No BC-250 | This PC has no BC-250 GPU |
| Unknown | Windows did not say which driver the GPU runs |

The app reads this from Windows' registry. It also takes the checksum of the installed driver's INF file, which describes
the driver to Windows. It compares that checksum with those of the suite's builds. This needs no administrator.

### The driver's logs

A log says what the driver did in a game. The driver's developer can use it to find a problem or a slow part. These are
the driver's own logs. The results of a benchmark are in [Win Game Benchmark](benchmark.md).

| Symbol | What it does |
|---|---|
| Record | Turns the logs on for 60, 30, 20 or 10 minutes. Choose a time that fits the whole benchmark. |
| Stop | Turns the logs off. The logs you have stay. |
| Folder | Opens the folder with the logs |
| Refresh | Reads the driver again |

1. Press **Record** and choose a time.
2. Windows asks for your permission. The app needs it for this one setting.
3. Start the game. Every game you start in that time writes a log.

The logs go off by themselves when the time is over, also in the middle of a game. A restart of Windows does not turn
them off earlier. One log is 64 MB at most.

The app deletes no log, and it sends none. To share one, open the folder and send the file yourself. Read it first. A
log can hold the paths of your games, and a path can hold your username.

The app has a log of its own too. It says:

- which driver the GPU runs
- when the driver's logs went on or off, or why that failed
- every change on the Settings page
- which steps you practiced on the Practice page, marked as practice

[Logwatch Manager](logwatch.md) reads the app's log and the driver's logs.

## The Settings page

On this page you change the driver's GPU clock speed, Compute Units and fan speed. The driver reads these settings when
it starts, so a change counts after the next restart of Windows. It stays until you change it again.

| Box | What it shows |
|---|---|
| GPU clock speed | The highest clock the GPU runs at now |
| Compute Units | How many Compute Units (CUs) the GPU uses now |
| Fan speed | What sets the fan's speed now |
| Driver settings | **No change**, or **Restart needed** when a change waits for a restart. Hover it to see what changes. |

The lowest row is only to read:

| Box | What it shows |
|---|---|
| GPU clock at rest | The clock of the GPU when it has nothing to do |
| GPU power limit | Above this power of the whole chip the GPU's clock goes down, or **Off** |
| GPU overclocking | **Off**, **Air cooling** or **Liquid cooling** |
| Highest CPU temperature | Above this temperature the CPU slows down |

| Button | What you can choose |
|---|---|
| Change, GPU clock speed | 1000 to 2000 MHz, in steps of 50. The driver's own value is 2000. |
| Change, Compute Units | 24, or the number of CUs this board already ran with |
| Change, Fan speed | BIOS curve, or the driver's own Quiet, Standard or Performance curve |
| Undo, Last change | Puts back what you had before your last change |

1. Press **Change** under the setting and choose a value.
2. The app asks first. Then Windows asks for your permission.
3. Restart Windows when it suits you.

The app never chooses which CUs go on. The driver keeps a list of the ones this board ran with. A change to 24 leaves that
list alone. Without such a list the button for the CUs is off.

Undo goes one change back. It also works after a restart. Like a change, it counts after the next restart.

A lower clock limit makes games slower and the board cooler. Fewer CUs do the same. On **BIOS curve** the driver leaves the
fan alone.

The page works with the BC-250 driver only. The app reads and writes the settings in the driver's own store in the
registry. It does not use the driver's tool `bc250kmd_cli.exe`. It never writes a value that the driver would not take.

## All settings of the driver

The driver has 124 settings in its own list. The app changes only the ones on its Settings page.
The others are here to read.

The list comes from driver 0.7.216.122-tester.39v10, the base of the suite's driver. **Own value** is what the driver uses
when nobody set anything.

### GPU

| Setting | Own value | What it does |
|---|---|---|
| `CuMode` | 24 | 24 or 40 Compute Units |
| `CuDisableWgp` | Not set | Which Compute Units stay off, in pairs |
| `DpmMaxMHz` | 2000 | The highest clock in MHz, in steps of 50 |
| `DpmMode` | 1 | 0 = a fixed clock. 1 = the driver controls the clock. 2 = the firmware does. |
| `DpmIdleMHz` | 500 | The clock at rest in MHz. 0 = no clock at rest. |
| `DpmIdleHoldMs` | 3000 | How long the GPU must have no work before it rests, in milliseconds |
| `DpmIdleBusyPermille` | 2 | The load that still counts as rest, in thousandths |
| `DpmIdleLeavePermille` | 150 | The load that ends the rest, in thousandths |
| `DpmCurve1000` to `DpmCurve2000` | Not set | The voltage in mV, for each 100 MHz |
| `DpmCurveTrialMs` | 25000 | How long the driver tries a new voltage, in milliseconds |
| `DpmWideUv` | 0 | 1 = allows lower voltages, 700 to 1000 mV |
| `DpmPowerCapW` | 0 | The power limit, 60 to 150 W. 0 = no limit. |
| `DpmJointGovernor` | 1 | 1 = lowers the CPU's clock while heat holds the GPU's clock back |
| `DpmComputeProfile` | 1 | 1 = compute programs have their own load limits, the next three |
| `DpmComputeUpPermille` | 400 | For compute programs, the load that raises the clock, in thousandths |
| `DpmComputeTargetPermille` | 300 | For compute programs, the load a raise aims at, in thousandths |
| `DpmComputeDownPermille` | 200 | For compute programs, the load that lowers the clock, in thousandths |
| `DpmThermalZone` | 1 | 1 = lowers the clock in small steps as the GPU gets hot |
| `DpmThermalRate` | 1500 | Lowers the clock when the GPU heats up this fast, in thousandths of a degree a second |
| `DpmThermalRateFromMc` | 80000 | The temperature from which `DpmThermalRate` works, in thousandths of a degree |
| `DpmThermalHighZoneMc` | 80000 | The temperature from which high clocks step down, in thousandths of a degree |
| `DpmThermalHighZoneMHz` | 2000 | `DpmThermalHighZoneMc` works above this clock, in MHz |
| `OcTier` | Not set | Overclocking. 0 = off. 1 = air cooling. 2 = liquid cooling. |
| `OcTierBoard` | Not set | The board on which `OcTier` was chosen |

### Fan

| Setting | Own value | What it does |
|---|---|---|
| `FanMode` | 1 | 0 = the BIOS curve. 1 = the driver's curve. |
| `FanProfile` | 1 | The driver's curve. 0 = your own. 1 = standard. 2 = quiet. 3 = performance. |
| `FanCurvePoints` | Not set | The number of points in your own curve, 2 to 8 |
| `FanCurve0` to `FanCurve7` | Not set | The points of your own curve |
| `FanLoadBoost` | 1 | 1 = full speed at a long, heavy load |
| `FanRiseConfirm` | 0 | 1 = the boost waits for two rises of the temperature |
| `EnableFanControl` | 1 | 1 = the driver may control the fan |

### CPU

| Setting | Own value | What it does |
|---|---|---|
| `CoreMask` | Not set | Which cores are on. 119 = 6 cores. 255 = all 8. |
| `CpuMaxMHz` | Not set | The highest clock, 2800 to 4100 MHz |
| `CpuTempC` | Not set | The highest temperature, 85 to 100 °C. Without a value the driver uses 87. |
| `CpuUvSteps` | Not set | A lower voltage, in steps |
| `CpuTune` | 1 | 1 = the driver accepts CPU settings |
| `CpuWideUv` | 0 | 1 = allows up to 40 of those steps |
| `CpuLab` | 0 | 1 = allows the higher clock limit of the driver's own tests |
| `CpuTrialMs` | 25000 | How long the driver tries a CPU change, in milliseconds |

### Sensors

| Setting | Own value | What it does |
|---|---|---|
| `EnableHwmon` | 1 | 1 = reads the fan and the temperatures |
| `HwmonBasePort` | 0 | The address of the sensor chip. 0 = the usual one. |
| `HwmonDutyProven` | 0 | 1 = the fan's percentage has proven right |
| `HwmonExpectId` | Not set | The number the sensor chip must have |
| `EnableSmuMetrics` | 1 | 1 = reads power and voltage from the GPU's firmware |
| `SmuMetricsLayout` | 0 | The layout of those readings. 0 = found by itself. |
| `EnableNativeSmu` | 1 | 1 = the driver talks to the power controller itself |

### Picture

| Setting | Own value | What it does |
|---|---|---|
| `EnableDisplayModes` | 2 | 1 and 2 = the driver reads the monitor's own description |
| `EnableDcnWrite` | 1 | 1 = the driver may control the display part of the GPU |
| `EnableVidPnFlip` | 1 | 1 = the hardware changes the picture, in step with the screen |
| `EnableDirectFlipHandshake` | 1 | 1 = a game's picture may go straight to the screen |
| `EnableScanoutAdmit` | 1 | 1 = the driver checks which pictures may go straight to the screen |
| `EnableScanoutPlaneFormats` | 1 | 1 = more picture formats may do so |
| `OfferComposedSourceModes` | 1 | 1 = offers Windows more formats for the desktop |
| `EnableHdmiTakeover` | 1 | 1 = the driver may take over an HDMI picture that is on at the start |
| `EnablePresentBlit` | 1 | 1 = a test copy of the picture by the CPU |
| `EnableGpuPresentBlit` | 1 | 1 = the GPU copies the picture |
| `EnableCddDwmInterop` | 1 | 1 = Windows draws the desktop with the GPU |
| `EnableGdiHwAccel` | 1 | 1 = older Windows programs draw with the GPU |
| `BootLogo` | 1 | 1 = a logo at the start |
| `BootLogoAnchorPermille` | 350 | The place of that logo on the screen, in thousandths |

### Sound

| Setting | Own value | What it does |
|---|---|---|
| `EnableDpAudio` | 1 | 1 = sound over the display cable |
| `EnableDpAudioEndpoint` | 1 | 1 = the sound device for it |
| `EnableDpAudioStream` | 1 | 1 = the sound itself |
| `EnableDpAudioContainerId` | 1 | 1 = tells Windows which monitor the sound belongs to |

### Memory

| Setting | Own value | What it does |
|---|---|---|
| `EnableVram` | 1 | 1 = finds the graphics memory at the start |
| `EnableVramWrite` | 1 | 1 = allows test writes to it |
| `EnableGart` | 1 | 1 = the GPU can use system memory |
| `EnableGpuVa` | 1 | 1 = writes the GPU's own address tables |
| `EnablePagingNode` | 1 | 1 = the engine that moves memory is on |
| `EnableSharedResidency` | 1 | 1 = data may be in graphics memory or in system memory |
| `LargePages` | 1 | Large memory blocks. 0 = off. 1 = on. 2 = a test of the layout only. |
| `ApertureSegmentMegabytes` | 384 | The size of the window on system memory, 256 to 447 MB |
| `UmaUnifiedBudget` | Not set | 0 = two memory budgets. 1 = one. |
| `EnableVmidPool` | 1 | 1 = each program has a memory number of its own |
| `EnableRingVmFlush` | 1 | 1 = the work queue itself clears old addresses |
| `EnableVmFlushElide` | 1 | 1 = skips that when nothing changed |
| `EnableNativePteCopy` | 1 | 1 = another way to copy the address tables |
| `EnableSdmaIbControl` | 0 | 1 = a test of the memory engine at the start |
| `EnableSdmaVaControl` | 0 | 1 = a second test of it |
| `EnableSdmaPteControl` | 0 | 1 = a third test of it |

### The driver's base

| Setting | Own value | What it does |
|---|---|---|
| `EnableFullWddm` | 2 | 0 = picture only. 1 and 2 = the full graphics driver. |
| `WddmVersionCap` | 10496 | The highest Windows driver model it reports. 10496 is 2.9. |
| `EnableMmio` | 1 | 1 = access to the GPU's registers |
| `EnableMmioWrite` | 0 | 1 = allows test writes to them |
| `EnablePsp` | 1 | 1 = starts the GPU's security processor |
| `EnableGfx` | 1 | 1 = starts the graphics engine |
| `EnableGpuSubmit` | 1 | 1 = sends work to the GPU |
| `EnableComputeQueue` | 1 | 1 = a queue of its own for compute work |
| `EnableIh` | 1 | 1 = the GPU reports when work is done |
| `NotifyDpcInReport` | 1 | 1 = Windows hears of finished work one step sooner |
| `EnableRlcReloadReset` | 0 | 1 and 2 = a test of a GPU reset at the start |

### After a hang

| Setting | Own value | What it does |
|---|---|---|
| `HangRecoveryMode` | 1 | 1 = recovers the part of the GPU that hangs |
| `AdapterRecoveryMode` | 2 | 0 = off. 1 and 2 = recovers the whole GPU. It needs `HangRecoveryMode`. |
| `HangRecoveryWaves` | 1 | 1 = saves what the GPU was doing |
| `EnableHangBugcheck` | 0 | 1 = Windows stops with a blue screen when it hangs |
| `HangBugcheckSeconds` | 10 | How long the hang must last for that, 5 to 60 seconds |
| `SubmitWatchdogMs` | 0 | An old setting that no longer stops anything |

### Logs and tests

| Setting | Own value | What it does |
|---|---|---|
| `KeepLog` | 0 | 1 = writes the driver's log to a file |
| `HotSubmitLog` | 0 | 1 = logs each piece of work for the GPU |
| `TelemetryIdleLogMs` | 120000 | The time between two log entries at rest, in milliseconds |
| `TraceUmdProbes` | 0 | 1 = more readings for the driver's developer |
| `LabDiagnostics` | 0 | 1 = test access, in a test build only |
| `EnableHandleIdentityProbe` | 1 | 1 = a check for the driver's developer |

### PS5

| Setting | Own value | What it does |
|---|---|---|
| `EnablePs5Bridge` | 1 | 1 = the driver may use the PS5's own display chip |
| `EnablePs5ExtendedModes` | 1 | 1 = more resolutions |
| `EnablePs5Frl` | 0 | 1 = allows HDMI's FRL mode |
| `EnablePs5VerdeModeset` | 0 | 1 = may change the picture on a PS5 with the Verde chip. 0 = keeps the firmware's picture. |

## Settings outside the driver's list

The driver reads 7 more settings that its own tool does not show. They are values in the driver's `Parameters` key.

| Setting | Own value | What it does |
|---|---|---|
| `DpmGovernorMode` | 0 | 1 = sets the clock limits of the GPU and the CPU together |
| `EnableHardwarePointer` | 1 | 1 = the hardware draws the mouse pointer |
| `DwmForceCpu` | 0 | 1 = Windows draws the desktop without the GPU, to repair a broken desktop |
| `DwmUseDxvk` | 1 | 1 = Windows draws the desktop through DXVK |
| `LargePagesSmallCarveout` | 0 | 1 = `LargePages` also works with little graphics memory |
| `SystemPages64K` | 0 | 1 = larger blocks of system memory for the GPU |
| `SystemSizes64K` | 0 | 1 = sizes in those blocks too. It needs `SystemPages64K`. |

## The Practice page

| Button | What it practices |
|---|---|
| Install | Putting the driver on the board |
| Restart, Driver | The restart after which the GPU takes the driver |
| Finish | The last step, after the restart |
| Repair | Installing again in three parts, with a restart between them |
| Remove | Taking the driver off the board |

An install button is on only when its step is next.

| Button | What it practices |
|---|---|
| Create, Restore point | Making a restore point |
| Go back, Restore point | Going back to a restore point that you choose from a list. Create one first. |
| Create, Backup | A backup of Windows to another drive |
| Restore, Backup | Putting the newest backup back. Create one first. |
| Check, Board | The checks before a driver install, such as Secure Boot, test signing and the drive for a backup |
| Restart, Board | A restart of the board |
| BIOS, Restart | A restart into the BIOS |
| Safe Mode, Restart | A restart into Safe Mode, for one start |
| On or Off, 24 h limit | Windows makes one restore point in 24 hours at most. This turns that limit off or on. |

Each button asks first, except Check. The box under the buttons shows what the step prints. A line that starts with
**later** shows the command that the real step will run. The refresh symbol starts the practice again.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-gpu-driver\app\` | The program, `Win-GPU-Driver.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-gpu-driver\win-gpu-driver.log` | The app's own log |
| `%ProgramData%\amdgpu-wddm\logs\games` | The driver's logs. The app makes this folder at the first Record, with access rules for it. |
| `GameLogUntil` in `HKLM\SOFTWARE\amdgpu-wddm\Diagnostics` | The time until which the driver writes logs. In this app only Record and Stop change it. [Win Game Benchmark](benchmark.md) also changes it for the warm-up of its driver test. |
| `DpmMaxMHz`, `CuMode`, `FanMode` and `FanProfile` in the driver's own settings | The GPU clock limit, the CUs and the fan. Only Change and Undo change them. They stay when you remove the app. To undo a change, press Undo or choose the old value before you remove the app. |
| `Undo` in `HKLM\SOFTWARE\bc250-windows-suite\win-gpu-driver` | What Undo puts back. It goes when you press Undo. |
| `Values` in the key `Running` under it | What this start of Windows runs with. Windows forgets it at a restart. |
