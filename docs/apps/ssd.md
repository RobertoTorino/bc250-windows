<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win SSD Check](../assets/ssd/win-ssd-check.webp){ .app-logo }

# Win SSD Check

Win SSD Check shows you how your NVMe drives are doing, on **Windows**. For each drive you see these things:

- its **health**
- its **free space**
- its **power cycles**
- its **power-on hours**
- its specs
- whether the board lets it run at its full speed

SSD Check only reads the drive, except in the speed test. That test writes a file and then deletes it. Nothing else
on the drive changes. The app needs no administrator rights.

| Value | What it shows | From the drive's health log |
|---|---|---|
| Health | how much of its rated life the drive has left, in percent | 100 minus "percentage used" |
| Power cycles | how often the drive was turned on | "power cycles" |
| Power-on hours | how long the drive has run in all. Hover over it to see the years. | "power-on hours" |

SSD Check reads NVMe drives only. Windows gives a SATA drive's values to an administrator only. The app does not list
a SATA drive or a drive on USB.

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

`--uninstall` also keeps the app's log. `--purge` removes the log too.

It installs:

- the program `Win-SSD-Check.exe`, in `%LOCALAPPDATA%\bc250-windows-suite\win-ssd-check\app`
- a Start-menu entry named Win SSD Check, in the BC250 Windows Suite folder
- a Desktop shortcut

Install it again to update.

## Using it

The window fills the screen, on a TV too. Work it with a mouse, a keyboard or a controller. It has two pages,
**Drive** and **Speed**. Three symbols stand at the left of both pages:

- **Refresh**, two arrows in a circle, reads the drives again. The app reads them when it opens and when you
  choose this. It never reads them by itself.
- **The camera** saves a picture of the window, with the values it shows now. The picture is a PNG. It goes in your
  Pictures folder, in a folder named Win SSD Check. Its name holds the date and time, for example
  `Pictures\Win SSD Check\Win SSD Check 2026-11-05 18-04-09.png`. Explorer then opens the folder with the new file
  selected. The serial number is never in the picture.
- **i** says what the values mean.

### Drive

| Box | What it shows |
|---|---|
| Health | how much of its rated life the drive has left. An orange frame means the drive reports a problem, or its rated life is used up. |
| Free space | the space left on the drive's volumes that have a drive letter or a folder. A volume that has both counts once. Hover over the box to see the total size and the number of volumes. A drive without a drive letter or a folder shows a dash. |
| Size | the drive's size, in decimal units, as on its label |
| Power-on hours | how long the drive has run in all |
| Power-on days | the power-on hours in full days. A day not yet complete does not count, so 4,025 hours are 167 days. |
| Power cycles | how often the drive was turned on |
| Host reads | how much data the computer has read from the drive in all |
| Host writes | how much data the computer has written to the drive in all |
| Firmware | the version of the drive's firmware |
| In Windows | the disk's number, as Disk Management gives it. Hover over it for the name Windows gives the disk. |

The buttons under the boxes:

- **Drive 1**, **Drive 2** and so on choose the drive. Each button shows the drive's model under the number. With more
  than one drive, the drive you see has an amber frame. With more than three drives there is one button for all of
  them. It goes to the next drive.
- **Show serial** opens the drive's serial number in a small window. **Copy** copies it.
- **Firmware page** opens the maker's firmware page. See [Firmware updates](#firmware-updates).

The text at the bottom says what the drive reports, and when SSD Check read it:

| Text | Meaning |
|---|---|
| No problems reported by the drive | the drive flags nothing |
| The drive reports a problem | the drive itself flags the problem that the text names. The list below this table has them all. Back up what you want to keep. |
| The drive's rated life is used up | the health is 0 %. Many drives keep working long after that, but make sure your backup is current. |
| Partly read | Windows did not give the drive's health log this time. The values from that log show a dash. The other values still show. **Refresh** tries again. |
| No NVMe drive found | Windows lists no NVMe drive |
| The drives could not be read | Windows did not list the disks. The text says what Windows answered. |

A drive can flag these problems:

- little spare space left
- too hot or too cold
- less reliable
- read-only
- its backup power failed

### Where the values come from

Windows answers these questions for any user, without administrator rights:

- the drive's NVMe health log, with the health, the hours, the power cycles and the data read and written
- the drive's descriptor, with its model, firmware and serial
- Identify Controller, with the NVMe version
- the PCIe link of the drive's controller and of the port it sits in

SSD Check asks for them each time it opens and on each refresh. NVMe drives of every make report these values in
the same way. Windows' own reliability counters hold the same values, but they need administrator rights.

**Host reads** and **Host writes** come from the drive's own counters, in units of 512,000 bytes.

### Speed: the drive, the board and the measurement

The **Speed** page answers whether the drive can run at its full speed in this board. The text at the bottom gives the
answer in words. These are the boxes:

- **Interface** is NVMe with its version.
- **Link now** is the PCIe generation and the number of lanes the drive uses now. Hover over it to see what the drive
  can do.
- **Board link** is the fastest link the board's PCIe port offers. **Board at most** is about how many MB/s that link
  carries. An orange frame around **Board link** means the port carries less than the drive can do. The board then
  holds the drive back.

    Windows reports the link of some ports only. Where it reports none, both boxes show a dash. The tooltip of
    **Link now** then still shows whether the drive runs below its own fastest link.

    On the BC-250, the M.2 slot is a PCIe 2.0 x2 port. It carries at most about 1,000 MB/s. So the board holds
    back a PCIe 3.0 or 4.0 drive there.

- **Rated read** and **Rated write** are the speeds the maker gives for the drive, in MB/s. No drive reports them.
  So SSD Check keeps a list from the makers' data sheets. The list holds these NVMe drives of PCIe 3.0 and later.
  Where the maker gives each capacity its own speeds, the list does too:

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

    A drive that is not in the list shows **Unknown**. The text at the bottom then says what its fastest link
    carries. The list leaves out a few drives on purpose, because their rated speeds are not clear:

    - the Crucial E100, because only shops give speeds
    - the Crucial P310 4TB and the P510 2TB
    - SK hynix's Platinum P51, because the maker's only document rates it lower than the drive that went on sale

    Two brands always show Unknown:

    - **Netac:** every Netac NVMe drive tells the system only its capacity, never its model. It calls
      itself, for example, "Netac NVMe SSD 1TB". A 1TB Netac can be anything from a PCIe 3.0 NV3000 (3,100 MB/s
      read) to a PCIe 5.0 NV150HK (13,000 MB/s). So SSD Check cannot know its rated speed. Netac's product pages
      list the speeds per model.
    - **CUSU:** its drives do tell their model, such as "CUSU CV3500Q 1TB". But CUSU publishes no specifications.
      The speeds that sellers list are not the maker's.

- **Measured read** and **Measured write** are the speeds the drive reaches in this board. Close your game first, then
  choose **Measure speed**. SSD Check writes a test file of about 1 GB to the drive, reads it back and deletes it. This
  takes a few seconds. On a slow drive it writes for at most ten seconds.

    The test needs about 2 GB of free space. It writes random data and bypasses Windows' file cache, so the numbers
    are the drive's.

    The app's own folder is `%LOCALAPPDATA%\bc250-windows-suite\win-ssd-check`. The test file goes there when that
    folder is on the drive. Otherwise, it goes to a folder or a drive letter of the drive that you can write to. SSD
    Check cannot measure a drive that has neither.

When the board holds the drive back, the measured speeds stay under what the board link carries. A higher rated speed
does not change that.

### Firmware updates

Windows has no catalog of drive firmware. **Firmware page** names the drive's maker. It opens the maker's firmware page
in your browser. Compare the newest firmware there with the **Firmware** box.

| Maker | Page |
|---|---|
| Samsung | `semiconductor.samsung.com/consumer-storage/support/tools/` |
| SK hynix | `ssd.skhynix.com/download/` |

For another maker the button says **Search the web**. It searches for the drive's model and its firmware.

SSD Check never installs firmware. The maker's tool does that. Back up your files first.

The serial number shows only when you choose **Show serial**. The app never writes it to a log.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-ssd-check\app\Win-SSD-Check.exe"              # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-ssd-check\app\Win-SSD-Check.exe" --version    # the app's and core's version
```

The window opens once. A second launch brings the open window to the front.

## Files

- `%APPDATA%\bc250-windows-suite\win-ssd-check.ini`: the settings. They hold no values of the drives.
- `%LOCALAPPDATA%\bc250-windows-suite\win-ssd-check`: the speed test's file while the test runs.
- `%LOCALAPPDATA%\bc250-windows-suite\win-ssd-check\win-ssd-check.log`: the app's log. It names each drive's model and
  health, and the speeds you measured. It never has a serial number.
- `Pictures\Win SSD Check`: the screenshots you save.

## Privacy

The app collects no personal data and sends none. It makes no network requests. **Firmware page** opens the
maker's page in your browser, or a web search for the drive's model. The serial number never leaves the app, unless you
copy it.

## When something does not work

- **"No NVMe drive found":** Windows lists no NVMe drive. Your drives may be SATA or on USB. SSD Check reads NVMe drives
  only.
- **"Partly read":** Windows did not give the drive's health log. The text at the bottom says what Windows answered.
  **Refresh** tries again.
- **Board link shows a dash:** Windows reports no link for the port the drive sits in.
- **Measure speed is gray:** the drive has no drive letter or folder you can write to.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `ssd_check/` at the app root
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

`disks.py` asks Windows, through kernel32 and cfgmgr32. `smart.py` turns its answers into drives. The tests give
`smart.py` recorded answers instead, so they run on any computer. The recorded answers of a Samsung SSD 9100 PRO are in
`tests/recorded.py`, with its serial replaced. The tests of the window run offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\ssd\tests     # this app's tests only
```

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- It opens each disk with no access rights. Windows then answers questions about the disk, but nothing can read or
  write the disk through it.
- The app needs PyQt6 (`PyQt6>=6.11,<7`). It needs pygame-ce (`pygame-ce>=2.5,<3`) to read a controller. Each one stays
  within a major version. The release's program carries both, and the `bc250_core` it was tested with. From a
  checkout, [Nexus Dependencies](../development/dashboard.md#deps) lists the versions and their known vulnerabilities.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
