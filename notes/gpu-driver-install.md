<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Installing the GPU driver on the BC-250 under Windows 11

A record of the first install on the test board, 1 December 2026. The driver is upstream's
[D-Ogi/amdgpu-wddm](https://github.com/D-Ogi/amdgpu-wddm) ("Nagi"), installed from its release as it is. Nothing of
it is in this repository: its licence is PolyForm Noncommercial, this repository is GPL-3.0-or-later.

## The board before the install

- ASRock BC-250, stock BIOS P5.00, 6 cores. Windows 11 Pro Insider Preview, build 26320.10022.
- `bc250acpi.efi` 0.1.0 first in the boot order (see `bc250-acpi-efi/docs/process.md`, section 10).
- GPU on `Microsoft Basic Display Adapter`, 1024x768. No Secure Boot, no TPM, BitLocker off.
- Smart App Control in evaluation mode, as a fresh Windows install has it.
- All steps were run over OpenSSH in an administrator session, with the owner at the board for the logons.

## What was installed

Release `0.7.216.112-tester.38` (published 12 November 2026), the zip download:
`amdgpu-wddm-tester-0.7.216.112-tester.38.zip`, SHA-256
`3967fd1bfd36cdb4505230f67f529a0f2039d8a106f482d87f572349e4ed4120`. That value is the one in the release's own
`nagi-update.json`; it was checked after the download and again on the board.

## Steps

1. **Unpack** the zip to a local folder on the board (`C:\amdgpu-wddm-tester`).
2. **Dry run**, in the folder `files`. It runs every check and changes nothing:

   ```
   install.cmd -Console -DryRun -NoComponents -NoModels -NoWallpaper -NoBootLogo
   ```

   Every preflight line was `ok`, with one `warn`: the Microsoft Visual C++ runtime was missing, and the installer
   brings it. The Insider build was accepted.
3. **Install**, the same line without `-DryRun`. The switches leave out the language-model extras, the wallpaper
   and the picture on the start screen. The number of compute units was left at the default of 24.
4. **Phase 1** ran over SSH: Smart App Control off, test signing on, then a restart after 15 seconds.
5. **Logon at the board.** The installer continues by itself at logon (a `RunOnce` entry) and asks for
   administrator rights. Phase 2 downloads the eight AMD firmware files from kernel.org, checks their SHA-256,
   installs the certificate, the driver and the control application, and restarts.
6. **Second logon.** Phase 3 verifies the install. It took about 75 seconds and ended with `verified`.

From the start of phase 1 to the verified driver: about 8 minutes, two restarts.

## What the install changed

Read from the installer's own output. `uninstall.cmd` in `C:\Program Files\amdgpu-wddm` takes these out again
unless the line says otherwise.

| Change | Note |
|---|---|
| Smart App Control off | **Cannot be undone**: Windows turns it on again only through a reset of Windows |
| Test signing on (`bcdedit /set {current} testsigning on`) | "Test Mode" shows on the desktop |
| Upstream's test certificate in the machine's Root and TrustedPublisher stores | |
| Kernel driver `bc250kmd`, user-mode drivers, eight AMD firmware files | |
| Microsoft Visual C++ runtime 14.44, Vulkan loader 1.3.300 to 1.4.363 | The uninstaller leaves both in place |
| `TdrDelay=10`, MSI interrupts for the GPU's audio device, one folder on the machine `PATH` | |
| Nagi Control App with Start menu and desktop shortcuts | |
| Three scheduled tasks that confirm each start of the driver | After two unconfirmed starts the driver steps back to the basic adapter |

Not changed: the UEFI boot entries and the EFI partition. `bc250acpi.efi` stayed first in the boot order and ran at
every restart of the install.

The installer printed "restore point created", but Windows had refused the new restore point, because one had been
made within the last 24 hours. Two older restore points existed.

## Result

- Display adapter: `BC-250 GPU (amdgpu-wddm)`, driver 40.7.216.112, device status OK.
- Direct3D 12 device at feature level 12_1; Vulkan 1.4 device `AMD BC-250 (RADV GFX1013)`, 64-bit and 32-bit.
- Automatic GPU clock control (DPM) on, maximum 2000 MHz. Start confirmed, `UnconfirmedStarts 0`.
- The GPU's HDMI audio device, which failed to start before, reports no error.
- `bc250acpi.efi` still active: status `pm=1 stub=1 dropped=1 pstates=8 cpus=12 err=0x0`, idle at 800 MHz, above
  99 % of the time in C2.
- The desktop stayed at 1024x768, and Windows offered no other size (see "Problems on this board").

## Power at the wall

Measured by the owner with a plug-in power meter, the board idle at the Windows desktop (load under 1 %), the same
meter and the same session as the readings in `bc250-acpi-efi/docs/process.md`.

| State | Wall power |
|---|---|
| Basic display adapter, without the ACPI fix | 95.7 to 96.1 W |
| Basic display adapter, with the ACPI fix | 95.7 to 96.1 W |
| amdgpu-wddm driver (24 compute units, DPM on), with the ACPI fix | 71.2 to 72.0 W |
| The same with 8 cores and the fan on the board's own curve, nobody logged on | about 69 W |

The last row was read later the same evening, after the core unlock, the compute unit unlock and the change of
the fan (load 0.1 %, fan 1157 rpm at 39 C). It differs from the row above it in four things at once, and in the
row above the owner was logged on, so the 2 to 3 W between them cannot be put down to one of them.

**The GPU driver lowers idle power by about 24 W.** Without a driver nothing manages the GPU's power. The driver
without the ACPI fix was not measured, so the table does not say how the two add up.

## Problems on this board

The screen is a Xiaomi "Mi TV" (2024, EDID `XMD0030`), connected with a DisplayPort-to-HDMI cable (one cable, no
separate converter), the TV's HDMI input set to its advanced mode. On Bazzite the same board, cable and TV run
at 3840x2160, 120 Hz, by the owner's account. Two problems showed with the driver. The owner had
the driver removed, looked at the basic adapter, and had it installed again the same evening.

**One desktop size only.** Display settings offer 1024x768 and nothing else, greyed out. The same is true on
`Microsoft Basic Display Adapter`. The driver's log (`bc250kmd_cli log`) gives the cause:

```
display modes: preferred 3840x2160 60.000 Hz, pixel clock 594000 kHz; native (firmware) 1024x768
display modes: EDID HDMI 1 max sink TMDS 340000 kHz; inherited output timing and transform retained
display modes: requested 2 level 0, 1 source modes, descriptor served
connector: inherited-only child ... source 1024x768 pitch 4096 target 2560x1440 pixel 497750000
connector: inherited-only keeps scaler and output timing; no mode change or hotplug programming
```

The BIOS drives this TV at 2560x1440, about 120 Hz, and stretches a 1024x768 picture onto it. Windows' advanced
display page shows the same: active signal 2560x1440, desktop 1024x768, 120 Hz. On HDMI the driver keeps what the
BIOS set and offers that one source size. Upstream's design notes say so (`docs/design/inherited-hdmi.md`,
`docs/design/display-modes.md`). Linux sets the mode itself, so the problem does not show there. Not tried:
another screen, or a DisplayPort monitor, which uses the driver's other display path.

**The mouse pointer lagged badly** after the first install, by the owner's observation at the board. During the
lag the load was near zero: CPU under 1 %, the desktop compositor at 0 %, GPU engines at 0 %, no warnings from the
driver in the System log. It was gone after the uninstall, with the ACPI fix still active, so the fix is not the
cause. After the second install the owner used another HDMI input of the TV, and the pointer was normal with the
driver. The cause was not pinned down: the HDMI input changed together with the reinstall, and the first input
was not tried again.

Windows showed 59 Hz with the driver on the first input and 64 Hz with the basic adapter. Neither is the rate on
the cable.

## Uninstall and second install

`uninstall.cmd` in `C:\Program Files\amdgpu-wddm`, about one minute, then a restart after 15 seconds. It removed
the driver, the certificate, the scheduled tasks, the shortcuts, the registry values and `TdrDelay`, and turned
test signing off. The GPU was back on `Microsoft Basic Display Adapter`. Left in place: Smart App Control off, the
Visual C++ runtime, the Vulkan loader, and the folders `profiles` and `system-tuning-recovery` in
`C:\ProgramData\amdgpu-wddm`. `bc250acpi.efi` stayed first in the boot order.

With the basic adapter the owner read 100 to 101.4 W for 10 to 15 minutes. The board was not idle then: one Windows
service process used 965 CPU-seconds in 938 seconds of uptime.

The second install used the same package and the same command line. It took three restarts, one more than the
first, and ended with `verified`.

## The driver's own tool

`C:\Program Files\amdgpu-wddm\tools\bc250kmd_cli.exe` reads the driver without Nagi Control App: `info`, `stages`,
`health read`, `clock read`, `dpm 1`, `fan 1`, `telemetry 1`, `cpu readback`, `log`. At idle on this board:
GPU clock 500 MHz, 41.8 C, fan 1277 rpm on the "standard" curve, about 32 W by the SMU's own power figure. The same
tool has commands that set the clock, the fan, the CPU tuning and the number of CPU cores. None of the setting
commands was run.

## Seen later the same evening

**The fans go to full speed for about a minute, at about 40 C.** The driver's fan control does this by itself. Its
log (`bc250kmd_cli log`) says:

```
fan: load boost on (rise): full speed at guard 44.5 C, duty was 100%
fan: load boost off after 65488 ms, duty 100%, guard 40.5 C
fan: telemetry boost 2 times, 65488 ms
```

After the boost the fan goes down in steps of 10 % to the curve's target (53 % at 40 C, 1230 rpm). The curve is
`40:50,60:70,70:85,76:95,80:100`. The boost follows a fast rise of the temperature, not a high temperature.

**The fix on the test board: the fan is back on the board's own curve.** That is the curve of the BIOS's "Fan
Setting", the one that runs the fan on Bazzite under the suite's Fan Control. One command, no restart:

```
bc250kmd_cli fan auto store
```

The driver's log then says `fan: stored FanMode 0` and `fan: now board ... reason user`, and the fan ran at 1153 to
1171 rpm at 39 to 41 C. The driver still reads the fan and the temperatures; it no longer sets the fan, and its load
boost does not run in this mode. `bc250kmd_cli fan curve standard store` puts the driver's curve back. Other ways
the driver offers, not used: `FanLoadBoost` 0 keeps the driver's curve without the boost, `EnableFanControl` 0
keeps the driver from ever taking the fan.

With the fan on the board's curve nothing on Windows watches the temperature the way the suite's thermal guard does
on Bazzite (warn, full speed, clean shutdown).

**With 8 cores the driver cannot read the SMU's metrics table.** With 6 cores: `smu metrics: ok, 109 tables`.
After the 8-core unlock: `smu metrics: bad table, 0 tables, 3 failures`, and the driver's power figure is `?`.
Two readings, one before and one after the unlock; the cause was not looked for. The fan control is not affected:
it reads the board's hardware monitor.

**One Windows service uses a full processor thread all the time.** `svchost` with the service `Appinfo`
(Application Information), 5 CPU-seconds in every 5 seconds while the owner is logged on. Not there at 17:49 with
the first install; there at every look since the uninstall at 17:59. Cause unknown, not looked for. It keeps the
board from idling, so the meter readings since then are not idle readings.

## What Nagi Control App stores and contacts

A look on the test board and in upstream's source, 1 December 2026, because the owner does not trust the
application. It is a look at one evening, not a watch over days.

**On the network.** The control application checks for a new release. Its source (`UpdateCheck.cs`) says: one GET
without a login to `https://api.github.com/repos/D-Ogi/amdgpu-wddm/releases`, at its start and then at most once
an hour, with the user agent `amdgpu-wddm-control/<version>`; "no account, no token, no upload". On the board its
record of the last check is in `HKCU\Software\amdgpu-wddm\Control\Update` (last attempt 17:26 UTC, the newest
release named). GitHub sees the board's address and that user agent. A search of the application's source found no
code that sends a file or a form. The web addresses inside the installed program are the two GitHub release pages,
a Steam page and a page of a game demo. The installer itself downloads the AMD firmware from kernel.org or
gitlab.com. At the time of the look no program of the package was running and none had a connection open.

**On disk.**

| Where | What |
|---|---|
| `%LOCALAPPDATA%\amdgpu-wddm\recent-launches.txt` | A list of programs that used the GPU, with their full paths. The graphics drivers write it, the control application shows it. On the board: Edge, the Windows widget board, Chrome |
| `%LOCALAPPDATA%\amdgpu-wddm\dxvk`, `vkd3d` | Shader caches, one set of files per program, the program's name in some file names |
| `C:\ProgramData\amdgpu-wddm` | The start-confirmation log, the installer's logs and state, the result of the verification, a record of the desktop compositor |
| `HKCU\Software\amdgpu-wddm\Control` | The application's own settings and the update record |

Nothing was found that leaves the board by itself other than the update check. Not done: a capture of the
network traffic over time, which is the only way to see what really leaves.

## Is Nagi Control App needed

2 December 2026. A reading of upstream's source (checkout d58af2be), not a test: nothing below was tried on the
board, and whether the installed release tester.38 matches that source in every line was not checked. The owner
has closed the application's network access with a firewall rule.

**No part of the driver needs the application.** What keeps the driver running is not in it:

| Function | Who does it | Without the application |
|---|---|---|
| Confirming a driver start. The driver counts its starts; at the second one nobody confirmed it refuses to start and Windows uses the Basic Display Adapter (`driver/kmd/guard.c`, limit 2). A start without confirmation also falls back to the floor clock and to 24 compute units | Two scheduled tasks that run `tools\start-confirm.ps1` as Local System, at system start and at logon. They are registered with and without the application | stays |
| The fan: curve, watchdog, full speed from 87 C | The kernel driver | stays |
| Keeping and applying the clock, compute unit, voltage and processor settings | The kernel driver, from its stored state at every start | stays; `bc250kmd_cli` sets them |
| The list of programs that used the GPU (`recent-launches.txt`) | The graphics drivers. It is on unless `HKCU\Software\amdgpu-wddm\Control\RecordRecentLaunches` is 0 | still written, and nothing shows or clears it any more |

What goes with the application:

- Its windows: live readings, the editor for settings per game, the benchmark, the bug report, the update check.
- The notice at sign-in when the driver was refused, with its button to enable the driver again. By hand:
  `bc250kmd_cli stages`, `bc250kmd_cli confirm`, restart.
- The wallpaper, and the shortcuts.
- A sign-in without a console window: the third scheduled task then runs `powershell.exe` and a console window
  can show for a moment.
- A way to change the number of compute units: `bc250kmd_cli` in the release has no command for it. This does not
  matter to us, the CU unlock is to use the suite's own logic (`notes/cu-unlock.md`).

There is no Windows service and no autostart entry, with or without the application.

How to remove it: upstream's installer has `-NoControlApp`, which leaves out the folder `control`, the shortcuts
and the wallpaper. No code was found that removes an application that is already installed, so on this board it
would be an uninstall and a fresh install with `-NoControlApp`. Not tried.

For our own apps: `bc250kmd_cli` reaches the driver through `D3DKMTEscape` (driver-private data, magic `B250`); the
commands are in upstream's `driver/kmd/bc250kmd_escape.h` and `escape_commands.h`. The hardware monitor (command
27), the fan (30) and the clocks (23) are there. Reading and writing GPU registers (2 and 3) exist in upstream's
lab build only, not in the release.

## An installer of our own

Decided with the owner on 2 December 2026: a clean install is the way, in two steps.

**A. A wrapper, now: `gpu-driver/install.ps1`.** Upstream's installer still does the work; our script calls it
with fixed switches and then makes our settings. **Written, not run on a board yet.**

| Command | What it does |
|---|---|
| `status` | The display adapter, whether the control application is there, the scheduled tasks, the driver's own account (`stages`, `health read`, fan, compute units). Upstream's parts against `gpu-driver/reviewed.txt`: the installer's parameters, the files in its folder and its scheduled tasks, each new one by name. As an administrator also upstream's pre-boot stage on the EFI partition. Changes nothing |
| `review` | Writes what is there now into `reviewed.txt`. Run it after an install through this script, and read the difference in git before keeping it. The list holds the 46 parameters of upstream's installer of release 0.7.216.113-tester.39. Its files and tasks follow at the first install through the script |
| `remove` | Upstream's `uninstall.cmd -KeepTestSigning`. It names an error of the uninstaller. Restart the board after it |
| `install -Package <folder>` | Upstream's `install.cmd -Console -NoControlApp -NoWallpaper -NoBootLogo -NoComponents -NoModels -SkipEfiStage -NoEfiStage`. The script leaves out a switch the release's installer lacks. tester.38 has neither, and tester.39 has no `-NoEfiStage`. Refuses while an install is present. `-DryRun` runs upstream's checks only. `-Repair` passes upstream's `-Repair`, for when upstream's record in `C:\ProgramData\amdgpu-wddm` still names the removed version |
| `finish` | The fan back on the board's own curve (`fan auto store`), the list of programs that used the GPU switched off for the person who runs it and deleted. Then `bc250-stage.efi` and `bc250-stage.json` go from `\EFI\bc250` on the EFI partition, with the installer's copy `efi\bc250-stage.efi` in `C:\Program Files\amdgpu-wddm`. Then `status` runs |

The other switches of the install line are the ones of 1 December; `-NoControlApp` is new and not tried.

**B. Our own installer, after A.** A clean board after A shows exactly what an install consists of: files, tasks,
registry values. That list is the specification of B. Read from upstream's source so far, B has six steps: the
certificate and test signing, the AMD firmware files with their checksums, the driver package (`pnputil`), the
driver's registry defaults, the confirmation of each start, and `bc250kmd_cli` with its library.

**The confirmation can be our own.** Upstream's rule (`docs/design/wddm-start-confirmation.md`): watch the
driver's health every 5 seconds, and when one start has been ready for 60 seconds, confirm exactly that start.
Its release tool has both halves as commands, `bc250kmd_cli health read` and `health confirm <generation>
<epoch>`. A small program of ours that calls them does the same without a line of upstream's scripts; the thermal
guard service of Fan Control (`ACTIONS.md` 8) is the natural place, since it runs from system start anyway. Not
known until tried: whether anything else that upstream's task does at logon (a record of the desktop compositor,
a record of the running release) is needed by the driver, or only by upstream's own installer and updater.

**The licence.** Upstream is under the PolyForm Noncommercial License 1.0.0: use, changes and copies are allowed
for noncommercial purposes only, with the licence passed on. That cannot be combined with GPL-3.0-or-later, so
none of upstream's files can be copied into this repository. Calling its installer and its tool, as A and the
confirmation above do, copies nothing. An installer B would have to fetch upstream's release, as A does, not
contain it.

## Open

- A desktop larger than 1024x768: a DisplayPort monitor, a way to make the BIOS start higher, or a change to the
  driver. The TV's HDMI mode is already the advanced one, and the owner's second screen is the same kind of TV, so
  neither is a useful test.
- A meter reading at idle after the second install.
- The secure processor (PCI 1022:143E) has no driver. Upstream's verify step reports this as information, not as a
  fault.
- Replacing Nagi Control App with our own tools, on top of `bc250kmd_cli` or the interface it uses. The owner
  wants the control application gone early. By the source the driver does not need it (section above).

## The first `remove` through the script, 10 December 2026

Upstream's uninstaller of release 0.7.216.113-tester.39 removed the driver and its folder
`C:\Program Files\amdgpu-wddm`. Its last step then failed with exit code 1. That step removes the pre-boot stage
from the EFI partition, and it needs `installer\EfiStage.cs` from the folder the uninstaller had already deleted.
The files `bc250-stage.efi` and `bc250-stage.json` in `\EFI\bc250` were therefore not removed by it. The board did
not restart by itself. Windows used the Microsoft Basic Display Adapter afterward.

The install after it stopped at once. Upstream's record `C:\ProgramData\amdgpu-wddm\installer\state.json` still said
"tester.39, verified", so the installer reported the version as installed already. It names `-Repair` for this case.

## The install through the script, 10 December 2026

The script ran upstream's installer of release 0.7.216.113-tester.39 with `-Repair`. The installer restarted the
board three times and recorded "verified". The adapter is "BC-250 GPU (amdgpu-wddm)", driver 40.7.216.113, status OK.
Upstream's folder has no `control` folder. The install left out the wallpaper, the start picture, the components and the models. The
three tasks "amdgpu-wddm start confirm", "amdgpu-wddm start window" and "amdgpu-wddm startup confirm" each ran with
result 0. `CuMode` reads 24, the release default in `registry-defaults.json`. By upstream's `INSTALL.md`, 24 is the
number of compute units the firmware switches on.

The pre-boot stage came back despite `-SkipEfiStage`. Upstream's log lists the switches it keeps for the parts after
its restarts. That list was `-NoControlApp -Repair -NoWallpaper -NoBootLogo`, without `-SkipEfiStage`. The part
after the restart then logged "EFI stage: staged on gpt-nvme". It wrote `bc250-stage.efi` and `bc250-stage.json` to
`\EFI\bc250`, and made no boot entry for it. It also copied `bc250-stage.efi` to
`C:\Program Files\amdgpu-wddm\efi`. This is a fault of upstream's installer. So `finish` deletes the two
files from the EFI partition, and the copy in `C:\Program Files\amdgpu-wddm\efi`.

From tester.39v3 on, upstream's installer sets up its pre-boot stage and Custom Kernel Signers by default.
It keeps `-NoEfiStage` across its restarts, unlike `-SkipEfiStage` (`common.ps1`, `InstallSwitches`). So `install`
passes `-NoEfiStage` as well, and `finish` still deletes any stage files that remain.

## The second `remove` through the script, 10 December 2026

The uninstaller of tester.39 stopped with `state archive failed (exit 1306)`. It had already stopped the GPU device.
1306 is Windows' `ERROR_REVISION_MISMATCH`.

`C:\ProgramData\amdgpu-wddm\installer\state.json` still held `driver_state_removal` from the removal of the night
before. Its transaction was `ef8087261a8245e2a3755c7e12f8323e`, in the phase `archived`. The installation after that
removal kept the record. No script of tester.39 or tester.39v3 clears it.

So the second removal reused the old transaction. The state worker writes `archive-<transaction>.bin` in
`C:\Windows\System32\drivers\DriverData\amdgpu-wddm\StateV2`. That folder already held
`archive-ef8087261a8245e2a3755c7e12f8323e.bin` from 00:17:42 that night. The worker returns 1306 when such a file
holds other bytes. That check is `Matches` in `driver/state/windows_handoff.c`, at tag `v0.7.216.113-tester.39`.

This is a fault of upstream's installer. It shows on the second removal after an installation that followed a
removal.

The failed archive left the settings store frozen for that transaction. The key
`HKLM\SYSTEM\CurrentControlSet\Services\bc250kmd\SharedState\StateV2` held `Frozen` 1, and `FrozenBy` named
`ef8087261a8245e2a3755c7e12f8323e`. The worker keeps a freeze after a failure, for an exact retry.

A retry fails the same way. The archive holds a token of the current boot, so it never matches the file of the night
before. Installing tester.39v3 over it fails as well. Its `prepare` freezes the store for a new transaction, and the
worker refuses a store that another transaction froze. Its `abandon` step releases only the freeze of a stopped
install.

Moving that archive out of `StateV2` let the next `remove` pass the archive step. The folder lets only SYSTEM write,
and the worker checks that access. So a scheduled task ran the move once as SYSTEM. The owner deleted the task after.

That `remove` then stopped at the EFI stage step with "Cannot find path
'C:\Program Files\amdgpu-wddm\installer\EfiStage.cs'". The uninstaller had removed `C:\Program Files\amdgpu-wddm` a few
steps before. `efi-stage.ps1` loads `EfiStage.cs` from its own folder. This is a second fault of upstream's
uninstaller. These steps after it did not run:

- the certificate
- test signing
- the installer state in `C:\ProgramData\amdgpu-wddm`
- the per-user data
- the check of what stays behind

After that removal and a restart, nothing was left of the driver's service, its package in the driver store or its
files. Windows ran the GPU on Microsoft Basic Display Adapter. Four values stayed in the adapter's key
`HKLM\SYSTEM\CurrentControlSet\Control\Video\{88DA0146-F3C1-11F1-BFF6-806E6F6E6963}\0000`:

- `AmdgpuStateCatalog`
- `AmdgpuDriverPackage`
- `VulkanDriverName` and `VulkanDriverNameWow`
- `AmdgpuAdl`, in its subkeys `CopyToVmWhenNewer` and `CopyToVmWhenNewerWow64`

Each names the removed package folder in the driver store. Windows' basic driver used the same key and reads none
of them. Installing tester.39v3 wrote them again.

The owner reported both faults to upstream on Discord, 10 December 2026. The developer answered that a release after
tester.39v3 brings the suggested fixes.

## Our own build: what it needs from Windows, 10 December 2026

The build is `bc250-windows-driver-0.7.216.115-bc250.1`, from upstream's tester.39v3 source. The owner installed it
on 10 December 2026 with the bundle's `install.ps1`, without the state steps.

**The Visual C++ runtime is not needed.** No program or library of the bundle imports `vcruntime140.dll`,
`msvcp140.dll` or the CRT's `api-ms-win-crt` files. That was read in the import tables of its 28 programs and
libraries. Upstream's installer says the same in `common.ps1`. It installs Microsoft's runtime only for its llama.cpp
extra.

**The Vulkan loader is needed.** Four libraries of the package load `vulkan-1.dll` while they run:

- `amdgpu_wddm_dxvk.dll` and its 32-bit copy, for Direct3D 11
- `bc250d3d_zink.dll`, the desktop path
- `amdgpu_wddm_gl.dll`, for OpenGL

Windows has no loader of its own. Upstream's installer brings LunarG's Vulkan Runtime 1.4.363.0
(`VulkanRT-X64-1.4.363.0-Installer.exe`, signed by LunarG). winget offers it as `KhronosGroup.VulkanRT`. It puts the
64-bit loader in `System32` and the 32-bit one in `SysWOW64`. It leaves a newer loader in place. It has no
uninstaller. The bundle's `install.ps1` does not bring the loader. It only reports its version. The test board has
1.4.363.0 in both folders, left from upstream's installer.
