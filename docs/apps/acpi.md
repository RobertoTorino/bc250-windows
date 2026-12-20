<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Persistent ACPI](../assets/acpi/win-persistent-acpi.webp){ .app-logo }

# Win Persistent ACPI

!!! warning "Changes the board"
    The app copies bc250acpi.efi to the folder \EFI\bc250 on the EFI partition. It adds a boot entry for it to the
    firmware's boot entries. Test uses that entry for the next start only. Keep puts the entry first in the boot
    order, so every start goes through it. Keep also turns on Windows' boot option highestmode when it is off. With
    it the boot programs use the largest picture mode the firmware offers. The file, the entry, the boot order and
    the boot option stay across restarts and power offs. The program builds the CPU's ACPI tables in memory at every
    start. Nothing is written to the BIOS or the CMOS. Before a change the app saves the boot configuration to
    C:\bc250\backup. Remove deletes the entries and the app's own files in that folder. Files of other programs
    there stay. It turns highestmode off again when Keep turned it on. After the next restart the board runs on the
    BIOS's own tables again.

Win Persistent ACPI gives the CPU of the **AMD BC-250** its frequency steps and idle states on **Windows**. The
frequency scales from 800 MHz to 3.2 GHz in 8 steps. The fix is **persistent**, so it stays across restarts. You
don't flash the BIOS for it.

The BIOS's own CPU power tables are broken. With them, Windows finds no frequency steps and one idle state. The
app installs `bc250acpi.efi`, a small program the firmware starts before Windows. It builds corrected tables from
the CPU's own registers, in memory, and then starts Windows.

| | BIOS tables | With the fix |
|---|---|---|
| Frequency steps | none | 8, from 800 MHz to 3.2 GHz |
| Idle states | 1 | 2 |

The fix gives Windows correct CPU power tables and working frequency scaling. On the board it was measured on, it
did not lower the idle power at the wall.

## Before you start

- A BC-250 with **Windows**, and an account that can approve Windows' administrator prompt.
- **Secure Boot off.** The program is not signed, so the firmware would not start it. The app stops and changes
  nothing while Secure Boot is on.
- **BitLocker suspended.** A changed boot path can make BitLocker ask for the recovery key. The app stops and
  changes nothing while BitLocker protects the system drive.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\acpi\run.ps1
```

A release of the app is `win-acpi-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-persistent-acpi\app`: the program, `Win-Persistent-ACPI.exe`.
- A Start-menu entry named Win Persistent ACPI, in the BC250 Windows Suite folder, and a Desktop shortcut.

Installing the app changes nothing on the board. Removing the app leaves the fix on the board. Use **Remove** in
the window first when you want the fix gone.

## Using it

Open **Win Persistent ACPI** and go through these steps.

1. **Test.** The app copies the program to the EFI partition as a test file. It adds a boot entry that is used
   for the next start only. The boot order stays as it is.
2. **Restart the board.** Use Restart, not Shut down. If the board hangs, switch it off and on. Windows should
   then start the normal way. If it doesn't, choose Windows Boot Manager in the BIOS boot menu.
3. **Status.** Open the app again. The chip symbol in the title's line is green. Click **Status** to read how this
   start went.
4. **Keep.** The app copies the program to its final place and puts its boot entry first in the boot order. It
   removes the test entry and the test file. Every start now goes through the fix. When Windows' boot option
   `highestmode` is off, Keep turns it on. From the next start the desktop can use the larger picture sizes of
   the screen.

Every action shows Windows' administrator prompt once. Opening the window shows none.

**Keep** is off until **Status** shows that this start went through the test entry. The script behind it checks
three more things, and changes nothing when one fails:

- the test file on the EFI partition is the program this app carries
- the program found a BC-250
- the program reported no error

### The window

The chip symbol at the right end of the title's line shows the state. It is green when Windows loaded the fix's
tables at this start, and orange otherwise. Click it to read the state. The refresh symbol beside it reads it again. The **i** beside it shows the version and what the
app does.

| Box | What it shows |
|---|---|
| ACPI fix | **Active** or **Not active** at this start. Hover it for the names of the tables. |
| Boot entry | **Kept**, **Test**, **Incomplete** or **None**, after **Status** read it |
| Frequency steps | the number of steps the program published at this start, after **Status** read it. Hover it for the program's status line. |

| Pill | What it does |
|---|---|
| Test | uses the fix for the next start only |
| Keep | keeps the fix for every start |
| Remove | deletes the boot entries and the fix's files on the EFI partition |
| Status | reads the boot entries, the files on the EFI partition and this start's status. It also shows the start log of the last 16 starts, the restarts that hung before the program, and the picture sizes the firmware offers. It changes nothing. |

The box under the pills shows what the last action printed.

## Remove

**Remove** deletes both boot entries and the fix's own files in the folder `\EFI\bc250` on the EFI partition.
It also deletes the start log in the firmware's variables.
After the next restart the board uses the BIOS's own tables again.

Those files include `cores.on`, the switch of [Win Core Unlock](cores.md). The GPU driver's installer keeps files in the same
folder. **Remove** leaves those alone, and deletes the folder only when it is empty.

When **Keep** turned on the boot option `highestmode`, **Remove** turns it off again. The file `highestmode.set`
in that folder records it. A `highestmode` that was on before **Keep** stays on.

The saved boot configurations in `C:\bc250\backup` and the logs in `C:\bc250\logs` stay.

## What goes where

| Where | What |
|---|---|
| `\EFI\bc250\bc250acpi.efi` on the EFI partition | the program, after **Keep** |
| `\EFI\bc250\bc250acpi-test.efi` on the EFI partition | the program, between **Test** and **Keep** |
| `\EFI\bc250\bc250acpi-previous.efi` on the EFI partition | another version of the program that **Keep** replaced |
| `\EFI\bc250\highestmode.set` on the EFI partition | the record that **Keep** turned on `highestmode` |
| The firmware's boot entries | "BC-250 ACPI fix" and "BC-250 ACPI fix (test)" |
| The firmware's variables | the start log `Bc250StartLog`, with the last 16 starts and the step each one reached |
| Windows' boot configuration | the boot option `highestmode`, after **Keep** |
| `C:\bc250\backup` | the boot configuration, saved before every change |
| `C:\bc250\logs` | a log of every action, with its errors, readable after the restart |
| `%LOCALAPPDATA%\bc250-windows-suite\win-persistent-acpi` | the output of a running action, removed when it ends |

## From a terminal

The window runs the `install.ps1` it carries. In a checkout that is `apps\acpi\persistent_acpi\board\install.ps1`,
a copy of the script of `bc250-acpi-efi`. The same steps by hand, in an administrator PowerShell in that folder:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 status    # changes nothing
powershell -ExecutionPolicy Bypass -File install.ps1 test      # the next start only
powershell -ExecutionPolicy Bypass -File install.ps1 persist   # every start
powershell -ExecutionPolicy Bypass -File install.ps1 remove    # undo
```
