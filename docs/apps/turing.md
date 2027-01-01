<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Screen Manager](../assets/turing/win-turing-screen.webp){ .app-logo }

# Win Screen Manager

Win Screen Manager shows the live system values of your PC on a small **Turzx USB IPS screen** on **Windows**. It
shows the CPU, GPU, memory, fan, temperatures, network and disk. It can show the weather too. It reads the same values
as [Win System Overlay](overlay.md). It needs no administrator rights and changes nothing on the computer.

## Screens

The app works with the Turzx screens that report USB ID `1a86:5722`:

| Screen | Size | How the app knows it |
|---|---|---|
| Turing Smart Screen 3.5" | 320 × 480 | it does not answer the app's hello |
| UsbMonitor 3.5" | 320 × 480 | answers 1 |
| UsbMonitor 5" | 480 × 800 | answers 2 |
| UsbMonitor 7" | 600 × 1024 | answers 3 |

The **Screen** page shows which one it found, and its COM port. Its text says whether the screen is connected. To check
that Windows sees the screen, run this in PowerShell:

```powershell
Get-PnpDevice -PresentOnly | Where-Object InstanceId -like 'USB\VID_1A86&PID_5722*'
```

These screens are USB serial devices. Windows' own USB serial driver makes each one a COM port as soon as you plug it
in. The app finds the screen by its USB ID, so the port's number does not matter.

The app opens the screen's COM port for itself alone. Close any other program that uses the screen before you start
this one.

## What it shows

Each value is a tile. Choose the ones you want on the **Values** page. Hover a tile's button there to see what the tile
shows.

The tiles fill the screen in one column when it stands up, and in two columns when it lies down. Your own text and the
time are above them. You can add the time zone and the date. You choose these on the **Look** page.

| Tile | What it shows |
|---|---|
| CPU | the load with a bar, and the clock and temperature |
| GPU | the load with a bar, and the clock and temperature. The clock comes from the board's GPU driver. When Windows gives no load, the tile shows the clock instead |
| CPU temp | the CPU's temperature in large, with a bar from 0 to 100 °C |
| GPU temp | the GPU's temperature in large, with a bar from 0 to 100 °C |
| VRAM | used / total of the GPU's own memory, with a bar |
| RAM | used / total, with a bar |
| Fan | the speed of the fastest spinning fan, and its name. It needs the board's GPU driver |
| Chip power | what the CPU, the GPU and the rest of the chip draw together. AMD's graphics driver or the board's GPU driver reports it |
| NVMe temp | the warmest NVMe drive's temperature |
| Network | download, with upload beside it. It measures all network adapters, or the one chosen on the **Values** page |
| Disk | read, with write beside it |
| Weather | the temperature, the sky in words and an icon for it, at the place chosen on the **Weather** page. At night the icon has a moon in place of the sun |

The values come from the same places as Win System Overlay's. Its chapter has a [table of them](overlay.md). The app has no
tiles for the board's rails or voltage regulators. Windows does not give those values to a user without administrator
rights.

A tile turns orange when its temperature is 80 °C or higher. It shows "—" when neither Windows nor a driver gives its
value. The values update every second.

The link to the screen is slow. A whole 3.5" picture takes almost two seconds. So the app sends only the parts that
changed, in most cases a few KB a second. The **Last update** box shows how much the last update sent.

## Settings

The window fills the screen, on a TV too. You can use a mouse, a keyboard or a controller. What the small screen
shows is always at the left. The settings are beside it, on four pages. Every change shows on the small screen at once.

Three symbols stand at the left of every page:

- **The camera** saves what the screen shows as a PNG, at the screen's own size.
- **The arrow** saves every value at that moment as a text file. The file includes the values that are not on the
  screen. It also has the date, the time and the time zone.
- **i** says what the app does.

### Screen

The boxes show the screen, its COM port, its size and how much the last update sent. An orange frame around the
**Screen** box means that there is an error. The text at the bottom says which one. The buttons:

- **Brightness:** 0 to 100 %, in steps of 10.
- **How the screen stands:** portrait or landscape, each either way up. Choose the one that matches your screen. Look at
  the side with its USB cable to tell them apart.
- **Turn off** makes the screen dark while the app keeps running. **Turn on** lights it again.
- **Start with Windows:** a shortcut in your Startup folder starts the app when you sign in. The window stays
  minimized, and the app keeps updating the screen. Turning it off removes the shortcut.
- **Off when the app quits:** turns the screen off when you close the app. Otherwise, it would keep showing values that
  no longer change. This is on by default.

### Values

- Each tile has a button that shows or hides it. An amber frame means that the tile is on the screen.
- **For the Network tile:** the network adapter that the tile measures, by the name Windows gives it. The default is
  **All adapters**, which adds them up.

### Look

- **Theme:** Dark, Light, Midnight, Ember, Forest or Mono. Dark takes the suite's accent color. Moving through the
  list shows each theme in the window's picture. The screen changes only when you choose one.
- **Text at the top:** your own text, up to 24 characters. Write the PC's name, its CPU or anything else. Leave
  it empty to show only the time.
- **Picture behind:** a picture of your own behind the tiles, cut to the screen's shape. The tiles let it show through
  a little. The app remembers where the picture is and does not copy it. If you move or remove it, the theme's color
  comes back the next time the app starts. The button then says **Cannot be read**.
- **Text**, **Tiles**, **Accent** and **Background** take your own color in place of the theme's. The accent is the
  color of the tiles' edge and bars. The window's picture shows each color you try in the color dialog. The screen
  changes when you choose OK. A button with your own color has a frame in that color. **Theme's colors** puts back all
  four. A warm temperature stays orange.
- **Clock:** 24-hour, or 12-hour with AM or PM.
- **Time zone:** not shown, its name or its offset from UTC, such as UTC+1. The name is the one Windows gives, such as
  W. Europe Standard Time.
- **Date:** not shown, or under the time as Thu 22 Oct, 22-10-2026, 10/22/2026 or 2026-10-22.

The screen shows the PC's time, in the time zone Windows uses. Summer and winter time follow by themselves. In
Amsterdam, the name is W. Europe Daylight Time (UTC+2) in summer and W. Europe Standard Time (UTC+1) in winter.

### Weather

- The boxes show the current temperature, sky, wind and humidity.
- **Choose a place** opens a search. Type a city or town and choose **Search**. Then pick the right place from the
  list. The region and country tell places with the same name apart. Choosing a place also turns on
  the **Weather** tile.
- **No weather** forgets the place.
- The weather comes from [Open-Meteo](https://open-meteo.com/), which is free and needs no account or key. **Search**
  sends the name you typed. After that, the app sends the place's coordinates to Open-Meteo every 30 minutes. It does
  so only while you have the **Weather** tile on. Without a place, the app sends nothing. See
  [Privacy](../privacy.md).
- Sometimes the app cannot reach Open-Meteo, or Open-Meteo is busy. Busy means that it answers 429, 502, 503 or 504. The
  page then says so, and gives Open-Meteo's own reason when there is one. It also says that the app asks again in 30
  minutes. Until then, the screen keeps the last weather it had. Without any weather yet, it says *unavailable*.
- The tile cuts a long place name short, so the name never runs into the weather beside it.

### When it rests

The app rests when there is no small screen and its window is minimized or behind another one. It then reads and draws
no values. It still checks whether you plugged a screen in. It also still asks for the weather while you have a place
and the **Weather** tile on.

Each time the app connects to the screen, it restarts the screen once. The screen is then gone from USB for about two
seconds. The restart clears any half-sent picture. Closing the app by force or pulling the cable can leave one. Without
the restart, everything after it would land shifted. If you unplug the screen, the app finds it again when you plug it
back in.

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

`--uninstall` alone also keeps the app's log. Add `--purge` to remove the log too.

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-turing-screen\app`: the program, `Win-Screen-Manager.exe`.
- `%LOCALAPPDATA%\bc250-windows-suite\win-turing-screen\win-turing-screen.log`: the app's log. The app makes it the
  first time it runs. The log never has the place of the weather or your own text.
- A Start-menu entry named Win Screen Manager, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-turing-screen\app\Win-Screen-Manager.exe"                # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-turing-screen\app\Win-Screen-Manager.exe" --minimized    # minimized, as at sign-in
& "$env:LOCALAPPDATA\bc250-windows-suite\win-turing-screen\app\Win-Screen-Manager.exe" --version      # the app's and core's version
```

Only one copy of the app runs at a time, because the screen has one port. A second launch brings the open window to the
front.

## Files

- `%APPDATA%\bc250-windows-suite\win-turing-screen.ini`: the settings above, and whether the window fills the
  screen. The app keeps none of the values it reads.
- `Win Screen Manager.lnk` in your Startup folder, while **Start with Windows** is on.

Nothing goes in the registry.

## Privacy

The app sends nothing until you search for a place on the **Weather** page. **Search** sends the name to Open-Meteo.
After you choose a place, the app sends its coordinates there every 30 minutes, while you have the **Weather** tile on.
See [Privacy](../privacy.md).

## When something does not work

- **The Screen page says No screen found:** Windows lists no USB device with ID `1a86:5722` and a COM port. Plug
  the screen in, or try another USB port or cable. The PowerShell line under [Screens](#screens) shows what Windows
  sees.
- **The Screen page shows Windows' reason, and the Screen box has an orange frame:** Windows did not open the screen's
  COM port, or the screen stopped answering. Another program may have the port open. Close that program. The app tries
  again every two seconds.
- **The screen shows a shifted picture:** quit the app and start it again. It restarts the screen when it connects.
- **Chip power and CPU temp show "—":** neither AMD's graphics driver nor the board's GPU driver reports these values.
  They may not be installed.
- **Fan shows "—":** the board's GPU driver is not installed, or no fan spins.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `turing_screen/` at the app root
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

The values come from core's `sensors.py`. `screen.py` finds the screen in Windows' list of USB devices and talks to
its COM port through Windows' own serial functions. The tests give the window a fake screen and fake readers, so they
run on any computer. They open the window offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\turing\tests     # this app's tests only
```

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- It reads Windows' list of USB devices and their settings, and changes neither. It opens the screen's COM port and no
  other.
- The dependencies are PyQt6 and pygame-ce, which reads the controller. Each stays within one major version
  (`PyQt6>=6.11,<7`). A release carries the PyQt6 and the `bc250_core` it was tested with. From a checkout,
  [Nexus Dependencies](../development/dashboard.md#deps) lists their versions and known vulnerabilities.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
