<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win System Overlay](../assets/overlay/win-system-overlay.webp){ .app-logo }

# Win System Overlay

Win System Overlay is a small window that stays on top of your desktop. It shows the live system values on
**Windows**. It only reads them. Nothing on the computer changes, and it needs no administrator rights.

| Row | What it shows | Source |
|---|---|---|
| CPU | the load over the last second and the average core clock | Windows' CPU times, the counter Processor Information |
| GPU | the load of the busiest engine over the last second, as Task Manager shows it, and the clock | the counter GPU Engine, the board's GPU driver |
| Chip power | what the whole chip draws: CPU, GPU and the rest together | AMD's graphics driver, else the board's GPU driver |
| GPU volt | the GPU's core voltage | the board's GPU driver |
| VRAM | used / total of the GPU's own memory | the counter GPU Adapter Memory, the graphics driver |
| RAM | used / total | Windows' memory status |
| Screen | the resolution, scale and refresh rate of the screen the window is on | Qt |
| Fan | the fastest spinning fan. Hover it to see every fan. | the board's GPU driver |
| CPU temp | the CPU's temperature | AMD's graphics driver, else the board's GPU driver |
| GPU temp | the GPU's temperature | AMD's graphics driver, else the board's GPU driver, else the graphics driver as Task Manager reads it |
| NVMe temp | the warmest NVMe drive | the drive's health log |
| Network | download and upload, all network adapters | the counter Network Interface |
| Disk | read and write, all disks | the counter PhysicalDisk |

The counters are Windows' performance counters. The overlay reads them by their English names, so it works in any
Windows language.

AMD's graphics driver reports the chip power and the CPU temperature through its library `atiadlxx.dll`. On the
BC-250, the board's GPU driver reports them. The overlay asks that driver itself once a second. It does not use the
driver's tool `bc250kmd_cli.exe`.

Without either driver, the rows **Chip power** and **CPU temp** show "—". Hover the "—" to see why. The GPU
temperature then comes from the graphics driver, as Task Manager reads it.

The GPU's clock, the GPU's voltage and the fan speed come from the board's GPU driver only. On another computer, the
**GPU** row shows only the load. The rows **GPU volt** and **Fan** show "—" there.

The overlay has no rows for the board's rails or voltage regulators. Windows does not give those values to a user
without administrator rights.

A row shows "—" when neither Windows nor a driver gives its value. Temperatures turn amber from 80 °C and orange
from 90 °C. The values update every second.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\overlay\run.ps1
```

A release of the app is `win-overlay-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

`--uninstall` alone also keeps the app's log. Add `--purge` to remove the log too.

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-system-overlay\app`: the program, `Win-System-Overlay.exe`.
- A Start-menu entry named Win System Overlay, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

## Using it

- **Move it:** drag it with the left mouse button. It opens where you left it, always inside the screen.
- **Options:** right-click it.
  - **Rows:** check the rows you want to see. The window changes its size to fit them.
  - **Background:** from **Solid** to **Very see-through**. The text stays fully visible.
  - **Always on top:** on by default.
  - **Quit.**
- **Escape** closes it. A controller's B button does not, because you use the controller for the game under the overlay.

The window is frameless and see-through, with rounded corners and a thin amber border. The text is large enough to
read from the couch.

### Where it shows

The overlay shows on top of the desktop, and on top of windowed and borderless games. A game in exclusive
fullscreen can still cover it.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-system-overlay\app\Win-System-Overlay.exe"              # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-system-overlay\app\Win-System-Overlay.exe" --version    # the app's and core's version
```

Only one copy of the app runs at a time. A second launch brings the open window to the front.

## Files

- `%APPDATA%\bc250-windows-suite\win-system-overlay.ini`: the settings. They are the window's place, its rows, its
  background and whether it stays on top. The app does not save the values it reads.
- `%LOCALAPPDATA%\bc250-windows-suite\win-system-overlay\win-system-overlay.log`: the app's log. The log does not
  have those values either.

## Privacy

The app collects no personal data and sends none. It makes no network requests.

## When something does not work

- **Chip power and CPU temp show "—":** no driver reports these values. AMD's graphics driver library is not installed
  or does not report them. The board's GPU driver does not report them either.
- **GPU volt and Fan show "—":** the board's GPU driver is not installed.
- **GPU shows "—":** Windows has no GPU Engine counters for the graphics driver.
- **VRAM shows only what is in use:** the graphics driver does not say how much memory the GPU has.
- **A game covers the overlay:** the game runs in exclusive fullscreen. Choose windowed or borderless in the game.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `system_overlay/` at the app root
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

The values come from core's `sensors.py`. The tests give the window fake readers, so they run on any computer. They
open the window offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\overlay\tests     # this app's tests only
```

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- It opens each disk with no access rights. Windows then answers questions about the disk, but nothing can read or
  write the disk through it.
- The only dependency is PyQt6, pinned to a major version (`PyQt6>=6.11,<7`). A release carries the PyQt6 and
  the `bc250_core` it was tested with. From a checkout,
  [Nexus Dependencies](../development/dashboard.md#deps) lists the version and its known vulnerabilities.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
