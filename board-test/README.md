<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# BC-250 Board Test for Windows

The engine of Board Test for the BC-250 under Windows 11: `board-test.ps1`. It is the counterpart of the Bazzite
suite's Board Test (`apps/check`, `test-board.sh`) and keeps that engine's line format and test numbers, so that a
window made for one can read the other and results can be compared test by test. The two suites share no code.

**Status: a first version, 0.1.0, 2 December 2026.** Every test only reads. It ran on a Windows 11 PC that is not a
BC-250, without administrator rights; **it has not run on a BC-250 yet.**

```powershell
powershell -ExecutionPolicy Bypass -File board-test.ps1              # every test
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 00,17  # some tests
powershell -ExecutionPolicy Bypass -File board-test.ps1 -List        # the tests, nothing run
```

Run it in an administrator PowerShell. The report goes to `C:\ProgramData\bc250-board-test`.

## The tests of this version

| # | Test | Reads | Differs from Bazzite |
|---|---|---|---|
| 00 | Platform Identification | Board and BIOS from Windows (`Win32_BaseBoard`, `Win32_BIOS`) | No check of the system image or the kernel |
| 03 | System Uptime | Last start; whether Fast Startup is on | The note on Fast Startup is new |
| 09 | Disk Configuration | Drives and volumes | |
| 17 | GPU Driver | The device PCI 1002:13FE and its driver; the driver tool's `stages`; starts nobody confirmed | On Bazzite the `amdgpu` module |
| 20 | Vulkan | `vulkaninfo --summary` | The same rule: GFX1013 passes, a software renderer is an error |
| 25 | CPU Core and Thread Count | Cores and threads; hardware error events (WHEA) of 14 days | A corrected hardware error is a warning, an uncorrected one an error. On Bazzite every MCE line is an error |
| 26 | CPU Power Management | Five samples of frequency and time in C2 | Measures what the processor does; Bazzite looks whether the kernel has the drivers |
| 34 | Previous Boot Shutdown Integrity | Events Kernel-Power 41 and EventLog 6008 of 30 days | Bazzite reads the last ten boots |
| 35 | GPU Hang and Reset History | Event Display 4101 of 14 days; `TdrDelay` | |
| 36 | Kernel Panic, Lockup and Crash Dump | Stop errors of 30 days; dump files | |
| 70 | Pre-boot Program (bc250acpi.efi) | The status variable, the guard, the firmware's picture sizes | Windows only |
| 71 | GPU Driver Install | Test signing, Secure Boot, the tasks that confirm the driver's starts | Windows only |
| 72 | Desktop Size | The desktop's size; a warning at 1024x768 or less | Windows only |
| 73 | Background Load | Programs that used most of a processor thread during 5 seconds | Windows only |
| 74 | Device Problems | Devices Windows could not start | Windows only; from Windows Portable Test |

Numbers 00 to 60 are Bazzite's. Numbers from 70 exist on Windows only. Not yet written: the other Bazzite tests
that have a Windows source, the tests that need the GPU driver's readings (sensors, clocks, compute units), and
the tests that load the board (41 stress, 42 benchmark, 43 disk speed).

Nothing here looks at translated text: the tests read numbers, identifiers and event numbers, so the language of
Windows does not matter. The dates in the lines of a test follow the language of Windows.
