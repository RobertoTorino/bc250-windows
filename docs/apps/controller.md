<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Controller Manager](../assets/controller/win-controller.webp){ .app-logo }

# Win Controller Manager

Win Controller Manager is for the **DualSense** and **DualSense Edge** controllers on **Windows**. It shows their
battery, their firmware and the Edge's profiles. It also updates the controllers' firmware. Officially, you can update
that firmware only on a PS5 and in an app for Windows. This app gets the same firmware from the official update server
and sends it over a USB cable. The app needs no administrator rights.

The app talks to the controller through Windows' own HID driver. Windows passes the controller's input to every
program that has it open. So Steam and games see the controller as usual while the app is open.

## Install

Install it from the portal, on the **Management** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\controller\run.ps1
```

A release of the app is `win-controller-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings, firmware, profile backups and log
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, firmware, profile backups and log
```

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-controller\app`: the program, `Win-Controller-Manager.exe`.
- A Start-menu entry named Win Controller Manager, in the BC250 Windows Suite folder, and a Desktop shortcut.
- A shortcut named Win Controller Manager idle watch, in your Startup folder. It starts the idle watch at sign-in,
  as [the Controller page](#the-controller-page) describes. The installer also starts the watch at once.

Install it again to update.

## The window

The window is full screen and has three pages: **Controller**, **Firmware** and **Profiles**. Use the mouse, or the
arrow keys and Enter. You cannot use a controller to work this window, because the window shows and tests it. Escape
closes the window. ↻ reads the controller again, for example after you changed its profiles on a PS5.

When you connect more than one controller, each gets a button at the top of the Controller page. Examples are **Edge,
USB · 100 %** and **DualSense, Bluetooth · 40 %**. Choose one to show that controller on all three pages. With one
controller there are no such buttons.

After the first controller connects, an introduction of three short steps opens. It explains what the app does, how
the firmware update works and what the Edge's profiles are. On a plain DualSense, the third step is about the battery.
**Skip** closes it. **Introduction**, on the Controller page, brings it back.

While another window has the focus, such as a game, the app does not read the controller's input, and nothing in the
window moves.

## The Controller page

| Box | What it shows |
|---|---|
| **Controller** | Edge for the DualSense Edge, DualSense for the plain one |
| **Connection** | USB or Bluetooth |
| **Battery** | The level the controller reports, in steps of 10 %. The words under it say when the controller charges. The box is orange at 20 % or less, unless the controller charges. |
| **Reports** | How many input reports a second the controller sends now, for example `250 Hz`. Steady and high is a good connection. A low or jumpy number over Bluetooth points to interference or distance. |
| **Switches off in** | For a controller on Bluetooth, the time left before it switches off unused, in minutes and seconds. Any button, stick or trigger starts it over. The box shows **Cable** on the USB cable, **Never** if that is the time you chose, and "—" when the idle watch is not running. |

Without a controller, the page shows a drawing of one with a USB-C cable going into its port. The app
finds the controller by itself once you plug it in or pair it.

The drawing is the app's own, not the official artwork. Its face buttons have the colors of the first PlayStation
pads. The drawing follows your controller live:

- a button lights while you press it, also the Edge's Fn and back buttons
- the sticks move
- the triggers fill as far as you pull them

Hover over a part to see its name, for example Cross, L2 trigger, Left back button or Light bar.

During a firmware update the drawing shows the cable plugged in, data flowing down it and the touchpad filling as
the firmware goes in.

These are the buttons beside the drawing:

- **Light bar** opens a menu with Blue, Red, Green, Purple, White and Off. **Another color…** gives any color. The
  button names the current color, and the drawing shows it. The app sets the color at once, and again each time the
  controller connects while the app is open. The controller forgets the color when it disconnects. Steam or a game
  may set another. **Off** saves some battery.
- **Turn off** is for a controller on Bluetooth. The app asks Windows' Bluetooth radio to end the connection, and the
  controller then switches itself off. The PS button switches the controller on again. On the USB cable it stays on,
  because the cable powers it.
- **10 minutes**, with **Off when unused** under it, switches off an unused controller on Bluetooth, as a PS5
  does. The button shows the chosen time and opens a menu to choose another. The controller goes off after 10, 30 or
  60 minutes in which you press no button, move no stick and pull no trigger. **Never** leaves it on. 10 minutes is the
  default. The idle watch, a small program without a window, does this. Its rules are below.
- **Test vibration** runs the left motor, then the right one, almost a second each. The drawing shakes on that
  side. You should feel each motor on its own side. A motor that stays still while the drawing shakes is worth a
  closer look.
- **Specifications** opens the controller's spec sheet.
- **Introduction** opens the three steps on what the app does.

These are the rules of the idle watch:

- It starts at each sign-in, from the shortcut the installer adds. So it also works while the window is closed.
- It ignores the motion sensors. A controller lying on a table counts as unused.
- It leaves controllers on the USB cable alone.
- While Steam runs a game, every controller stays on, whether you use it or not. A game does not always pick up a
  controller again that went away and came back. The wait starts over when the game ends.
- A game started without Steam keeps a controller on only while you use it.
- Each controller has its own wait. One in use stays on while an unused one goes off.

When the watch switches a controller off, a message in the notification area says which one. An example is **DualSense
Edge switched off: Not used for 10 minutes. Press the PS button to switch it on again.** If switching it off fails, the
message says so and why. Hold the PS button for 10 seconds then.

The app's log says the same. It also has:

- when the watch started
- when a game started and ended
- when a controller came
- when a controller left or stopped answering, with the number of reports it had sent
- why the watch could not look at the controllers

After such a failure, the watch tries again in 10 seconds.

The short row of small lights just under the touchpad is the player indicator. The drawing shows these lights off.
Windows does not say which ones a program lit.

### The specifications

The spec sheet has three parts:

- What the controller reports now, such as its model, connection, firmware, hardware version and battery.
- The model's specifications, with the official source of each. For the DualSense Edge, the sources are its
  instruction manual and the PlayStation Blog. They give model CFI-ZCP1, released 26 January 2023 at $199.99, a
  1,050 mAh battery and about 325 g.
- The parts the drawing leaves out because the controller does not report them.

On the DualSense Edge, the parts left out are:

- the L2 and R2 stop sliders
- the RELEASE latch
- the reset button
- the back button slots
- the connector housing
- the headset jack
- the charging contacts
- the microphone
- the speaker

On the plain DualSense, they are the last four of these.

The plain DualSense has no specifications in the app yet. Only facts from an official source go in.

## The Firmware page {#the-firmware-update}

| Box | What it shows |
|---|---|
| **Installed** | The firmware the controller runs, as the update server numbers it, for example `0x0217`. The box is orange when a newer one is out. |
| **Latest** | The latest official version for this controller |
| **Built on** | The build date of the installed firmware |
| **Checked** | When the update server last answered the app |

**Check now** asks the official update server (`fwupdater.dl.playstation.net`) for the latest version of each
controller. The button **On**, with **Check when the app opens** under it, makes the window ask by itself, at most once
a day. Choose it to turn that off.

When a newer version is out and the controller is on the USB cable, you can choose **Update**. The app asks first, and
then does four things:

1. It downloads the firmware from the update server, about 1 MB, and keeps it. A second try then needs no network.
2. It checks that the firmware fits. The firmware names the controller it is for, by its USB product ID and its
   *target*. Its version must be newer than the one the controller runs.
3. It saves a backup of the Edge's profiles, as [Profiles](#profiles) describes.
4. It sends the firmware to the controller. The button and the text below it show how far it is.

It takes about half a minute. The controller then checks the firmware's signature, switches to it and restarts. It
leaves USB for a moment and comes back. **Installed** then shows the new version. The profiles stay as they were.

The update ends the Bluetooth pairing. To use the controller without the cable again:

1. Remove it from the Bluetooth settings of Windows.
2. Hold Create and PS until the light bar blinks quickly. Without that, it blinks for a while and switches off.
3. Pair it again in the Bluetooth settings of Windows.

Before it starts:

- **Connect the controller with a USB cable.** The update does not go over Bluetooth.
- **Quit Steam** (Steam › Exit), and any other program that reads the controller. Windows tells the app whether
  another program has the controller open. The app then asks whether to update anyway. That way, nothing else talks
  to the controller during the update.
- **Leave the cable in and the computer on** until the window says the update is done.

If the controller refuses the firmware or stops answering, the window says what it reported. Unplug the controller
and plug it in again. **Installed** then shows which firmware it runs, and you can try the update again.

### The firmware files

The update server has one file per *target* and only the latest version of it. The DualSense's target depends on its
revision. The DualSense Edge's is `0044`. The app knows the files that were on the update server on 23-10-2026 by
their SHA-256:

| Target | Controller | Version | SHA-256 |
|---|---|---|---|
| `0044` | DualSense Edge | `0x0217` | `c157eec635f809232e06c255a0847e6b915b0032ca661b12ae35fb2e4eac49df` |
| `0004` | DualSense | `0x0630` | `861ad95a99b16805ff20f5690372988662c4f69c6ad0b266e793d7fc2292315a` |
| `000B` | DualSense | `0x0630` | `b66528795683d214ca06fe4672d298de75bf019bd5046442cbec63fc02974f86` |
| `000E` | DualSense | `0x0641` | `b9c217d8ded5f09f03034e7e5037af0c174c3c77a3cbd201ee5fd219ee448fc8` |

A newer file from the update server works too. The confirmation then says the app does not know it yet. The
controller checks its signature either way. The app keeps the files in
`%LOCALAPPDATA%\bc250-windows-suite\win-controller\firmware`, named after their target and version, for example
`FWUPDATE0044-0217.bin`. The text on the page names the kept file of the latest version
with its SHA-256, and says whether the app knows that file.

**Use a file** sends a firmware file you have, for example one you kept from the update server. The app checks it
the same way. It refuses a file for another controller, and a file that is not newer.

## The Profiles page {#profiles}

The DualSense Edge keeps four profiles. To choose one, hold Fn and press Triangle, Square, Cross or Circle. Triangle is
the default profile. Each has a button on this page, as the controller reports them. The line under its name says
**In use now** for the profile the controller uses, and follows when you switch with Fn. For the others it says what
sets them apart.

Choose a profile to see what it sets. The text beside the drawing gives:

- the name
- each stick's curve, which is Default, Quick, Precise, Steady, Digital or Dynamic, and its level
- each trigger's range
- the buttons that send something other than themselves, the back buttons included

The drawing lights the Fn buttons, and the sticks, triggers and buttons the profile changes from their defaults. Until
you choose one, the page shows the profile in use. It says so when a profile's checksum does not match.

**Back up** saves all four in a JSON file, exactly as the controller holds them. The app also saves a backup before
every firmware update and before every change to a profile, in
`%LOCALAPPDATA%\bc250-windows-suite\win-controller\profiles`.

### Create, edit and clear

With the controller on the USB cable:

- **Create** makes a profile in an empty slot, starting from the default profile's settings.
- **Edit** changes the chosen profile.
- **Clear** removes it from the controller, after asking.

The app never changes the default profile (Fn + Triangle). Over Bluetooth, and during a firmware update, the buttons are
grayed out.

The editor sets:

- **Name**: up to 39 characters.
- **Sticks**: each stick's curve and its sensitivity, 0 to 10. The curve is Default, Quick, Precise, Steady, Digital
  or Dynamic. When a curve matches none of the app's levels, "as it is" shows next to the slider. A new profile
  starts that way. The curve then stays exactly as it was until you change the curve or the slider.
- **Triggers**: where on its travel L2 and R2 start and stop counting, in percent. The controller keeps the range in
  the profile, but it still reports the trigger's whole travel. A test on a DualSense Edge showed this. With R2 set to
  0 to 50 %, the drawing filled it like L2. A PS5 may use the range.
- **Buttons**: what each button sends, the back buttons included. A button sends its own, another button, Options or
  the touchpad's click.

**Save to the controller** saves a backup of all four profiles and writes the profile. It then reads the profile back
to check that the controller kept it. If it did not, the window says so and names the backup. The parts of a profile
the app does not show stay as the controller holds them.

The controller applies a profile itself after you switch to it. The drawing shows what the controller sends. When you
set Cross to send Circle, pressing Cross lights Circle. The sticks follow their curves too. On Digital, a stick jumps to
the edge. The triggers' range is the exception, as above.

The plain DualSense has no profiles.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-controller\app\Win-Controller-Manager.exe"              # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-controller\app\Win-Controller-Manager.exe" --info       # each controller, without a window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-controller\app\Win-Controller-Manager.exe" --idle-watch # the idle watch, without a window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-controller\app\Win-Controller-Manager.exe" --version    # the app's and core's version
```

`--info` prints each controller's connection, battery, firmware and profiles, without the network. The window opens
once. A second launch brings the open window to the front.

`--idle-watch` is what the shortcut in the Startup folder runs. It runs once for each user. A second start leaves at
once. From a checkout, start it with `apps\controller\run.ps1 --idle-watch`.

## Files

- `%APPDATA%\bc250-windows-suite\win-controller.ini`: the settings and the latest firmware versions the update
  server gave.
- `%LOCALAPPDATA%\bc250-windows-suite\win-controller\firmware`: the firmware the app downloaded.
- `%LOCALAPPDATA%\bc250-windows-suite\win-controller\profiles`: the backups of the Edge's profiles.
- `%LOCALAPPDATA%\bc250-windows-suite\win-controller\win-controller.log`: the app's log. It has the controllers that
  come and go, your steps, why one failed, and what the idle watch did.
- `%LOCALAPPDATA%\bc250-windows-suite\win-controller\idle.json`: when each controller on Bluetooth was last used,
  for the countdown on the Controller page. It names a controller by a hash, not by its Bluetooth address.

## Privacy

The app collects no personal data and sends none. It asks Sony's update server for the latest firmware, and
downloads the firmware when you update. The requests name the app and its version. The controller's Bluetooth
address and serial number never leave the computer and are never shown.

## When something does not work

- **"No controller is connected":** Windows lists no DualSense or DualSense Edge. Plug it in with a USB cable, or pair
  it in the Bluetooth settings of Windows.
- **"The controller could not be read":** Windows did not give the controller's firmware report. The window says what
  Windows answered. Unplug the controller and plug it in again.
- **The battery shows nothing:** the controller has sent no report with its battery yet. ↻ reads the controller again.
- **Turn off does not work:** the window says what Windows answered. Hold the PS button for 10 seconds to
  switch the controller off.
- **Switches off in shows "—" on Bluetooth:** the idle watch is not running. Run `install.ps1` again, or sign out
  and in.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `controller/` at the app root
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

These are three of the modules:

- `hid.py`, in `bc250_core`, talks to Windows' HID driver through hid.dll, cfgmgr32 and kernel32. It lists the HID
  devices. It reads and writes feature, input and output reports.
- `bluetooth.py` reads the controller's Bluetooth address and ends its connection.
- `idle.py` is the idle watch. It reads each Bluetooth controller's input reports in a thread of its own. It reads
  which game Steam runs from `RunningAppID`, a value in Steam's registry key.

The tests give the app a fake list of devices and a fake controller with the reports of a DualSense Edge. So they run
on any computer. They test the window offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\controller\tests     # this app's tests only
```

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- The app checks every firmware file before it sends it. The controller then checks the firmware's signature.
- The only dependency is PyQt6, pinned to a major version (`PyQt6>=6.11,<7`). The release's program carries the
  PyQt6 and the `bc250_core` it was tested with. [Nexus Dependencies](../development/dashboard.md#deps) lists the
  version and its known vulnerabilities, from a checkout.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## Credits

The update protocol comes from [dualsense-updater-rs](https://github.com/nchie/dualsense-updater-rs) by nchie. The
layout and writing of the Edge's profiles come from
[dualsense-edge-profile-web-application](https://github.com/steffalon/dualsense-edge-profile-web-application) by
steffalon. The app reads the controller's reports as Linux's `hid-playstation` driver reads them.

## License

GPL-3.0-or-later. See [LICENSE](https://github.com/RobertoTorino/bc250-windows/blob/main/apps/controller/LICENSE).
The code ported from the two projects above is MIT. The app's README keeps their notice. The controllers' firmware
is Sony's and is not part of the app. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
