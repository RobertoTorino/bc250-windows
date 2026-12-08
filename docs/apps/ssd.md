<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win SSD Check](../assets/ssd/win-ssd-check.webp){ .app-logo }

# Win SSD Check

Win SSD Check shows how an NVMe drive is doing, on **Windows**. You see these values:

- its **health**
- its **free space**
- its **power cycles**
- its **power-on hours**
- the drive's specs
- whether the board lets it run at its full speed

SSD Check only reads the drive. The speed test writes a test file and deletes it. Nothing on the drive changes, and
the app needs no administrator rights.

| Value | What it shows | From the drive's health log |
|---|---|---|
| Health | how much of its rated life the drive has left, in percent | 100 minus "percentage used" |
| Power cycles | how often the drive was turned on | "power cycles" |
| Power-on hours | how long it has run in all. Hover it to see the years. | "power-on hours" |

SSD Check reads NVMe drives only. Windows gives a SATA drive's values to an administrator only. A SATA drive or a
drive on USB is not listed.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\ssd\run.ps1
```

A release of the app is `win-ssd-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-ssd-check\app`: the program, `Win-SSD-Check.exe`.
- A Start-menu entry named Win SSD Check, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

## Using it

- **The top row**, under the title:

  | Pill | What it does |
  |---|---|
  | Health | the drive's health, see above |
  | Free space | the space left on the drive's mounted volumes. Each volume counts once, also when it has a drive letter and a folder. Hover it to see the total size and how many volumes it counts. A drive without a drive letter shows a dash. |
  | Serial | the drive's serial number, hidden. Click the pill to see it in a small window below it. There you can select it to copy. A click anywhere else closes it. It also closes when you choose another drive or refresh. |
  | Measured R / W MB/s | **Test**. Click it to measure the drive's read and write speed in this board, see below. |

- **The refresh symbol**, at the right end of the title's line, reads the drives again. The **i** beside it says what
  the values mean.

- **Drive:** with more than one drive, choose it by its number (Drive 1, Drive 2) in the list under the top row.
  Under the list are the drive's model and size. A line below them says when SSD Check read the drive.
- **Screenshot**, beside the list, saves the window with the values it shows now as a PNG. The file goes in your
  Pictures folder, in a folder named Win SSD Check. The file's name holds the date and time, for example
  `Pictures\Win SSD Check\Win SSD Check 2026-11-05 18-04-09.png`. Explorer opens on the folder with the new file
  selected. The line beside the button names the file. Hover it for the folder. The serial stays hidden in the
  picture, even while its small window is open.
- The specs, a pill each:

  | Pill | What it shows |
  |---|---|
  | Power cycles | how often the drive was turned on |
  | Power-on hours | how long it has run in all |
  | Power-on days | the power-on hours in full days. A day not yet complete does not count, so 4,025 hours are 167 days. |
  | Drive | the disk's number, as Disk Management gives it. Hover it for the name Windows gives the disk. |
  | Host reads | how much data the computer has read from the drive in all |
  | Host writes | how much data the computer has written to the drive in all |
  | Firmware | the version of the drive's firmware |
  | Update | the drive's maker. Click it to open the maker's firmware page, see below. |
  | Interface | NVMe with its version |
  | Speed | the PCIe generation and lanes the drive runs at now. Hover it to see what the drive could do. |
  | Board link | the most the board's PCIe port offers the drive. Orange means the port carries less than the drive can do, so the board holds the drive back. Green means the port is fast enough. Hover it for the numbers. |
  | Rated R / W MB/s | the maker's rated read and write speed, from SSD Check's list of drives, see below |

- The drive symbol beside the name shows the state. It is green when the drive reports no problems, and orange
  otherwise. Hover it to see the state:

    | State | Meaning |
    |---|---|
    | No problems reported | the drive flags nothing |
    | The drive reports a problem | the drive itself flags a problem. Hover the symbol to see which, from the list below this table. Back up what you want to keep. |
    | Partly read | Windows did not give the drive's health log this time. The specs still show. The refresh symbol tries again. |
    | No NVMe drive found | Windows lists no NVMe drive |
    | The drives could not be read | Windows did not list the disks. The line under the boxes says what it answered. |

    A drive can flag these problems:

    - little spare space left
    - too hot or too cold
    - less reliable
    - read-only
    - its backup power failed

- The **Health** box is green, and orange at 0 % or when the drive reports a problem. At 0 % the drive has used
  its rated endurance. Many drives keep working long after that, but make sure your backup is current.
- The small **i** explains the values.

### Where the values come from

Windows answers these questions for any user, without administrator rights:

- the drive's NVMe health log, with the health, the hours, the power cycles and the data read and written
- the drive's descriptor, with its model, firmware and serial
- Identify Controller, with the NVMe version
- the PCIe link of the drive's controller and of the port it sits in

SSD Check reads them each time it opens and on each refresh. An NVMe drive reports these values in the same way on
every make. Windows' own reliability counters hold the same values, but they need administrator rights.

**Host reads** and **Host writes** come from the drive's own counters, in units of 512,000 bytes.

### Speed: the drive, the board and the measurement

The last row of specs and the **Test** pill at the top answer whether the drive can run at its full speed in
this board.

- **Board link** is the most the board's PCIe port carries, with about how many MB/s that is. Windows reports the
  link of some ports only. Where it reports none, Board link shows a dash. The **Speed** pill then still shows
  whether the drive runs below its own fastest link.

    On the BC-250, the M.2 slot is a PCIe 2.0 x2 port. It carries at most about 1,000 MB/s. So the board holds a
    PCIe 3.0 or 4.0 drive back there.

- **Rated R / W** is what the maker says the drive reads and writes, in MB/s. No drive reports it. So SSD Check
  keeps a list from the makers' data sheets. It holds the NVMe drives of PCIe 3.0 and later. Where the maker rates
  the capacities apart, the list gives each one its own speeds:

    | Maker | Drive | Capacities |
    | --- | --- | --- |
    | Samsung | 970 EVO Plus | 250GB, 500GB, 1TB, 2TB |
    |  | 980 | 250GB, 500GB, 1TB |
    |  | 980 PRO | 250GB, 500GB, 1TB, 2TB. With heatsink: 1TB, 2TB |
    |  | 990 EVO | 1TB, 2TB |
    |  | 990 EVO Plus | 1TB, 2TB, 4TB |
    |  | 990 PRO | 1TB, 2TB, 4TB, also with heatsink |
    |  | 9100 PRO | 1TB, 2TB, 4TB, 8TB, also with heatsink |
    | WD_BLACK | SN750 | 250GB, 500GB, 1TB, 2TB, 4TB |
    |  | SN750 SE | 250GB, 500GB, 1TB |
    |  | SN770 | 250GB, 500GB, 1TB, 2TB |
    |  | SN770M | 500GB, 1TB, 2TB |
    |  | SN850 | 500GB, 1TB, 2TB |
    |  | SN850X, SN850P | 1TB, 2TB, 4TB, 8TB |
    |  | SN7100 | 500GB, 1TB, 2TB, 4TB |
    |  | SN8100 | 1TB, 2TB, 4TB, 8TB |
    | Crucial | P3, P3 Plus | 500GB, 1TB, 2TB, 4TB |
    |  | P5 Plus | 500GB, 1TB, 2TB |
    |  | T500 | 500GB, 1TB, 2TB, 4TB |
    |  | P310 | 500GB, 1TB, 2TB |
    |  | T700, T705, T710 | 1TB, 2TB, 4TB |
    |  | P510 | 1TB |
    | SK hynix | Gold P31, Platinum P41 | 500GB, 1TB, 2TB |

    A drive that is not in the list shows **Unknown**. Hover it to see what its fastest link carries instead. A few
    drives are left out on purpose, because their maker's rated speeds are not clear:

    - the Crucial E100, because only shops give speeds
    - the Crucial P310 4TB and the P510 2TB
    - SK hynix's Platinum P51, because the maker's only document rates it lower than the drive that went on sale

    Two brands always show Unknown:

    - **Netac:** every Netac NVMe drive tells the system only its capacity ("Netac NVMe SSD 1TB"), never which
      model it is. A 1TB Netac can be anything from a PCIe 3.0 NV3000 (3,100 MB/s read) to a PCIe 5.0 NV150HK
      (13,000 MB/s). So SSD Check cannot know its rated speed. Netac's product pages list them per model.
    - **CUSU:** its drives do tell their model ("CUSU CV3500Q 1TB"). But CUSU publishes no specifications, and
      the speeds sellers list are not the maker's.

- **Measured R / W** is what the drive does in this board. Click the **Test** pill at the top. SSD Check writes a test
  file of about 1 GB to the drive, reads it back and deletes it. This takes a few seconds. On a slow drive it writes
  for at most ten seconds. The file goes in the app's own folder when that is on the drive
  (`%LOCALAPPDATA%\bc250-windows-suite\win-ssd-check`). Otherwise, it goes on the drive's first drive letter or folder
  you can write to. SSD Check cannot measure a drive without a drive letter. The test needs about 2 GB of free space.
  It writes random data and bypasses Windows' file cache, so the numbers are the drive's.

When the board holds the drive back, the measured speeds stay under what the board link carries. The maker's rated
speed does not change that.

### Firmware updates

Windows has no catalog of drive firmware. The **Update** pill names the drive's maker. Click it to open the maker's
firmware page in your browser. Then compare the newest firmware there with the **Firmware** pill.

| Maker | Page |
|---|---|
| Samsung | `semiconductor.samsung.com/consumer-storage/support/tools/` |
| SK hynix | `ssd.skhynix.com/download/` |

For another maker the pill says **Search**. A click searches the web for the drive's model and its firmware.

SSD Check never installs firmware. The maker's tool does that. Back up first.

The serial number shows only when you click its pill, and is never written to a log.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-ssd-check\app\Win-SSD-Check.exe"              # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-ssd-check\app\Win-SSD-Check.exe" --version    # the app's and core's version
```

The window opens once. A second launch brings the open window to the front.

## Files

- `%APPDATA%\bc250-windows-suite\win-ssd-check.ini`: the settings. The app keeps no values of the drives.
- `%LOCALAPPDATA%\bc250-windows-suite\win-ssd-check`: the speed test's file while the test runs.
- `Pictures\Win SSD Check`: the screenshots you save.

## Privacy

The app collects no personal data and sends none. It makes no network requests. A click on **Update** opens a
maker's page or a web search for the drive's model in your browser. The serial number never leaves the window.

## When something does not work

- **"No NVMe drive found":** the computer has no NVMe drive, or its drives are SATA or on USB. SSD Check reads NVMe
  drives only.
- **"Partly read":** Windows did not give the health log. Hover the state for what Windows answered. The refresh
  symbol tries again.
- **Board link shows a dash:** Windows reports no link for the port the drive sits in.
- **The Test pill shows a dash:** the drive has no drive letter or folder you can write to.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `ssd_check/` at the app root
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

`disks.py` asks Windows, through kernel32 and cfgmgr32. `smart.py` turns its answers into drives. The tests give
`smart.py` recorded answers instead, so they run on any computer. The answers of a Samsung SSD 9100 PRO are in
`tests/recorded.py`, with its serial replaced. The window is tested offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\ssd\tests     # this app's tests only
```

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- It opens each disk with no access rights. Windows then answers questions about the disk, but nothing can read or
  write the disk through it.
- The only dependency is PyQt6, pinned to a major version (`PyQt6>=6.11,<7`). The release's program carries the
  PyQt6 and the `bc250_core` it was tested with. [Nexus Dependencies](../development/dashboard.md#deps) lists the
  version and its known vulnerabilities, from a checkout.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
