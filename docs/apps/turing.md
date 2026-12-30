<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Screen Manager](../assets/turing/win-turing-screen.webp){ .app-logo }

# Win Screen Manager

Win Screen Manager shows the live system values of your PC on a small **Turzx USB IPS screen** on **Windows**. It
shows the CPU, GPU, memory, fan, temperatures, network and disk, and the weather if you want it. It reads the same values
as [Win System Overlay](overlay.md). It needs no administrator rights and changes nothing on the computer.

## Screens

The app works with the Turzx screens that report USB ID `1a86:5722`:

| Screen | Size | How the app knows it |
|---|---|---|
| Turing Smart Screen 3.5" | 320 × 480 | it does not answer the app's hello |
| UsbMonitor 3.5" | 320 × 480 | answers 1 |
| UsbMonitor 5" | 480 × 800 | answers 2 |
| UsbMonitor 7" | 600 × 1024 | answers 3 |

The **Screen** page shows which one it found, and its COM port. Its text says whether the screen is connected. To
check which screen you plugged in, in PowerShell:

```powershell
Get-PnpDevice -PresentOnly | Where-Object InstanceId -like 'USB\VID_1A86&PID_5722*'
```

These screens are USB serial devices. Windows' own USB serial driver makes each one a COM port as soon as you plug it
in. The app finds the screen by its USB ID, so the port's number does not matter.

The app opens the screen's COM port for itself alone. Close any other program that uses the screen before you start
this one.

## What it shows

Each value is a tile. Choose the ones you want on the **Values** page. The tiles fill the screen in one column when it
stands up, and in two columns when it lies down. Above them stand your own text and the time, from the **Look** page.
The time zone and the date can stand there too. Hover a value on the **Values** page to see what it shows.

| Tile | What it shows |
|---|---|
| CPU | the load with a bar, and the clock and temperature |
| GPU | the load with a bar, and the clock and temperature. The clock comes from the board's GPU driver. When Windows gives no load, the tile shows the clock instead |
| CPU temp | the CPU's temperature in large, with a bar from 0 to 100 °C |
| GPU temp | the GPU's temperature in large, with a bar from 0 to 100 °C |
| VRAM | used / total of the GPU's own memory, with a bar |
| RAM | used / total, with a bar |
| Fan | the fastest spinning fan and its name. It needs the board's GPU driver |
| Chip power | what the whole chip draws, as AMD's graphics driver or the board's GPU driver reports it. That is the CPU, the GPU and the rest together |
| NVMe temp | the warmest NVMe drive's temperature |
| Network | download, with upload beside it. It measures all network adapters, or the one chosen on the **Values** page |
| Disk | read, with write beside it |
| Weather | the temperature, the sky in words and an icon for it, at the place chosen on the **Weather** page. At night the icon is a moon |

The values come from the same places as Win System Overlay's. Its chapter has a [table of them](overlay.md).
Windows has no source of the board's rails or voltage regulators for a user without administrator rights.

A temperature turns the tile orange from 80 °C. A tile shows "—" when Windows does not offer
its value. The values update every second.

The link to the screen is slow. A whole 3.5" picture takes almost two seconds. So the app sends only the parts that
changed, usually a few KB a second. The **Last update** box shows how much the last one sent.

## Settings

The window fills the screen, on a TV too. Work it with a mouse, a keyboard or a controller. What the small screen shows
is always at the left. The settings are beside it, on four pages. Every change shows on the small screen at once.

Three symbols stand at the left of every page:

- **The camera** saves what the screen shows, at the screen's own size, as a PNG.
- **The arrow** saves every value at that moment as a text file. It also holds the values that are not on the screen,
  with the date, the time and its time zone.
- **i** says what the app does.

### Screen

The boxes show the screen, its COM port, its size and how much the last update sent. An orange frame around the screen's
name means the screen gives an error. The text at the bottom says which one. The buttons:

- **Brightness:** 0 to 100 %, in steps of 10.
- **How the screen stands:** portrait or landscape, each either way up. Choose the one that matches your screen. The
  side with its USB cable tells you.
- **Turn off** makes the screen dark while the app keeps running. **Turn on** lights it again.
- **Start with Windows:** a shortcut in your Startup folder starts the app when you sign in. The window stays
  minimized, and the app keeps updating the screen. Off removes the shortcut.
- **Off when the app quits:** on by default. Then the screen does not keep showing values that no longer change.

### Values

- A button for each tile. An amber frame means the tile is shown.
- **For the Network tile:** the network adapter that tile measures, by the name Windows gives it. The default is
  **All adapters**. That choice adds them up.

### Look

- **Theme:** Dark, Light, Midnight, Ember, Forest or Mono. Dark takes the suite's accent color. Moving through the
  list shows each theme in the window's picture. The screen changes only when you choose one.
- **Text at the top:** your own text, up to 24 characters. Write the PC's name, its CPU or anything else. Empty leaves
  only the time.
- **Picture behind:** a picture of your own behind the tiles, cut to the screen's shape. The tiles let it show through
  a little. The app remembers where the picture is and does not copy it. If you move or remove it, the theme's color
  comes back, and the button says that it cannot be read.
- **Text**, **Tiles**, **Accent** and **Background** take your own color, over the theme. The accent is the tiles' edge and
  bars. The window's picture shows each color you try in the color dialog. The screen changes when you choose OK. A
  button with your own color has a frame in it. **Theme's colors** puts back all four. A warm temperature stays orange.
- **Clock:** 24-hour, or 12-hour with AM or PM.
- **Time zone:** not shown, its name or its offset from UTC (UTC+1). The name is the one Windows gives, such as
  W. Europe Standard Time.
- **Date:** not shown, or under the time as Thu 22 Oct, 22-10-2026, 10/22/2026 or 2026-10-22.

The time is Windows', in its time zone. Summer and winter time follow by themselves. In Amsterdam, the screen says
W. Europe Daylight Time (UTC+2) in summer and W. Europe Standard Time (UTC+1) in winter.

### Weather

- The boxes show the temperature, the sky, the wind and the humidity now.
- **Choose a place** opens a search. Type a city or town and choose **Search**. Then pick the right place from the
  list. The region and country tell places with the same name apart. The app shows the Weather tile with it.
- **No weather** forgets the place.
- The weather comes from [Open-Meteo](https://open-meteo.com/), free and without an account or key. **Search** sends
  the name you typed. After that, the app sends the place's coordinates to Open-Meteo every 30 minutes. It does so
  only while the Weather tile is on the screen. Without a place, the app sends nothing.
- Open-Meteo may be out of reach, or busy. Busy means that it answers 429, 502, 503 or 504. The page then says so, with
  Open-Meteo's own reason. It also says that the app asks again in 30 minutes. Until then, the screen keeps the last
  weather it had. Without any weather yet, it says *unavailable*.
- The tile cuts a long place name short, so it never runs into the weather beside it. See [Privacy](../privacy.md).

### When it rests

Without a small screen, and while the window is minimized or behind another one, the app reads and draws nothing. It
only looks whether a screen was plugged in.

Each time the app connects to the screen, it restarts the screen once. The screen is then gone from USB for about two
seconds. The restart also clears a picture that was cut off halfway. An app that was closed by force or a cable that
was pulled can leave such a picture. Without the restart, everything after it would land shifted. If you unplug the
screen, the app finds it again when you plug it back in.

## Install

Install it from the portal, on the **Management** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\turing\run.ps1
```

A release of the app is `win-turing-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and its Startup shortcut; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-turing-screen\app`: the program, `Win-Screen-Manager.exe`.
- `%LOCALAPPDATA%\bc250-windows-suite\win-turing-screen\win-turing-screen.log`: the app's log, once the app has run. It
  never has the place of the weather or your own text.
- A Start-menu entry named Win Screen Manager, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-turing-screen\app\Win-Screen-Manager.exe"                # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-turing-screen\app\Win-Screen-Manager.exe" --minimized    # minimized, as at sign-in
& "$env:LOCALAPPDATA\bc250-windows-suite\win-turing-screen\app\Win-Screen-Manager.exe" --version      # the app's and core's version
```

The window opens once. The screen has one port, so a second launch brings the open window to the front.

## Files

- `%APPDATA%\bc250-windows-suite\win-turing-screen.ini`: the window's place and every setting above. The app keeps no
  values it reads.
- `Win Screen Manager.lnk` in your Startup folder, while **Start with Windows** is on.

Nothing goes in the registry.

## Privacy

The app sends nothing unless you choose a place on the **Weather** page. Then it sends the name you search for, and
the place's coordinates every 30 minutes, to Open-Meteo. See [Privacy](../privacy.md).

## When something does not work

- **The Screen page says No screen found:** Windows lists no USB device with ID `1a86:5722` and a COM port. Plug
  the screen in, or try another USB port or cable. The PowerShell line under [Screens](#screens) shows what Windows
  sees.
- **The Screen page shows Windows' reason, and the screen's box is orange:** Windows did not open the screen's COM port. Another program
  may have it open. Close that program. The app tries again every two seconds.
- **The screen shows a shifted picture:** quit the app and start it again. It restarts the screen when it connects.
- **Chip power and CPU temp show "—":** AMD's graphics driver and the board's GPU driver are not installed, or do not
  report these values.
- **Fan shows "—":** the board's GPU driver is not installed, or no fan spins.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `turing_screen/` at the app root
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

The values come from core's `sensors.py`. `screen.py` finds the screen in Windows' list of USB devices and talks to
its COM port through Windows' own serial functions. The tests give the window a fake screen and fake readers, so they
run on any computer. The window is tested offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\turing\tests     # this app's tests only
```

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- It reads Windows' list of USB devices and only reads their settings. It opens the screen's COM port and no other.
- The dependencies are PyQt6 and pygame-ce, which reads the controller. PyQt6 is pinned to a major version (`PyQt6>=6.11,<7`). The release's program carries the
  PyQt6 and the `bc250_core` it was tested with. [Nexus Dependencies](../development/dashboard.md#deps) lists the
  version and its known vulnerabilities, from a checkout.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
