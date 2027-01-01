<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Quickfix](../assets/quickfix/win-quickfix.webp){ .app-logo }

# Win Quickfix

Win Quickfix gives you small quickfixes, for one job each. They come with the suite. The portal installs them
together with itself and Board Test, and keeps them.

The app is one window with a page for each quickfix. In the portal's **System** tab, each quickfix has a tile of its
own. A tile opens the window on the page of its quickfix. The app's Start-menu entry, **Win Quickfix**, opens the first
page.

| Quickfix | What it does | Changes the board |
|--------|--------------|-------------------|
| [Quickfix](#quickfix) | Shows which optional tools Board Test's tests use and which are there. Installs the missing ones. | No |
| [Logging](#logging) | Adds you to Windows' Performance Log Users group, so PresentMon can record a game's frame rate. | Yes |
| [Rescue](#rescue) | Ends a frozen game or restarts the board when you hold PS and Create on the controller. | Yes |
| [Virtual Controller](#virtual-controller) | Lets games that don't know the DualSense use it, with its rumble. | Yes |

## Install

Install it from the portal, on the **System** tab. The portal also updates and removes it.

To install it on its own, download `win-quickfix-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-quickfix-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-quickfix-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-quickfix-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app. Its settings, its logs and its other files stay |
| `--uninstall --purge` | Also removes the settings, the logs and the app's other files |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\app\` | The program, `Win-Quickfix.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\win-quickfix.log` | The app's log. It names the missing tools, what you install, turn on or turn off, and why that failed |
| `%APPDATA%\bc250-windows-suite\win-quickfix.ini` | The settings |
| `%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\perflog-added.txt` | The account Logging added, for its Turn off |
| `%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\rescue.log` | What Rescue and the Virtual Controller did |
| `%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\virtual-controller.on` | There while the Virtual Controller is turned on |
| `%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\rescue-<date>_<time>.txt` | Windows' last events before a restart by Rescue |
| `Win Quickfix Rescue` in your Startup folder | Starts Rescue after every sign-in. Turn on adds it, and Turn off removes it. Installing or updating the app lets it start the installed app |

## The window

The window fills the screen and works with a controller, a keyboard and a mouse. It has four pages:

| Page | Quickfix |
|---|---|
| **Tools** | [Quickfix](#quickfix) |
| **Frame rate** | [Logging](#logging) |
| **Rescue** | [Rescue](#rescue) |
| **VC** | [Virtual Controller](#virtual-controller) |

The buttons at the right open a page. **LB** and **RB** on the controller do too. The refresh symbol reads the page again.
The page also reads again when you come back to the window. The **i** says what the page does.

The large boxes show what the app reads. A green frame is good, and an orange one needs your attention. The buttons under
them do the work. **Turn on** and **Turn off** change the board. They have the accent color while you can use them. The
line above the keys says when something did not work.

## Quickfix

**Quickfix** shows you which optional tools Win Board Test's tests use, and installs the missing ones. Board Test runs
without them. A test whose tool is missing says so. **Quickfix** also installs the two load tools of
[Win Core Unlock](cores.md#before-you-start).

The page has a box for each tool, which says **Installed** or **Missing**. Point at a box to see which tests use the tool
and where it is. The page looks where the tests look:

- on the `PATH`
- anywhere under `%LOCALAPPDATA%\bc250-windows-suite\tools`

Each group has a button. **Install** runs `install-tools.ps1` for that group in a terminal. The
script comes with Win Quickfix. It puts each tool in a folder of its own under that `tools` folder, and skips what is
there already. It needs no administrator. When everything in the group is there, the button reads
**Installed** and is off. **Install all** installs every group.

| Group | Tools | Where they come from |
|---|---|---|
| Binaries | `memtest_vulkan.exe`, `vkpeak.exe`, `PresentMon.exe` | Their latest GitHub release, checked against the SHA-256 GitHub lists |
| Speed test | `speedtest.exe` of Ookla | Ookla's CLI, the release Win Quickfix names. Running it accepts Ookla's license and privacy terms |
| stress-ng | `stress-ng.exe` | Cygwin's build, only its 12 files. The downloads are checked against the SHA-512 Cygwin lists |
| Prime95 | `prime95.exe` | The latest release from mersenne.org, checked against the SHA-256 listed there |
| vulkaninfo | `vulkaninfo.exe` | LunarG's Vulkan Runtime files, checked against the SHA-256 LunarG lists. The program comes with the Vulkan loader it was built with |
| Vulkan SDK | `vkcube.exe` | LunarG's Vulkan SDK. **Open page** opens LunarG's download page |

The Vulkan SDK has an installer and a license of its own, so Win Quickfix does not install it.
[Win Board Test](check.md#tests-that-load-the-board) lists the tests that use each tool.

The groups **stress-ng** and **Prime95** hold no test's tools. [Win Core Unlock](cores.md#before-you-start) runs them
as its load. Prime95's torture test is its [longer burn-in](cores.md#longer-burn-in-prime95).

`stress-ng` is Cygwin's build. The button reads Cygwin's package list, `setup.ini`, from the mirror
`mirrors.kernel.org`. It downloads the packages of `stress-ng` and of the 11 libraries it loads. It compares each
download with the SHA-512 listed there. It takes one file from each package, 12 files in all, into
`%LOCALAPPDATA%\bc250-windows-suite\tools\stress-ng`. `stress-ng` must then start from that folder. If it does not,
the script removes the folder again.

The Prime95 button installs the release that mersenne.org's download page lists at that moment. It compares the
download with the SHA-256 listed there. When it can't read the page, it uses the release the script knows. It unpacks
Prime95 into `%LOCALAPPDATA%\bc250-windows-suite\tools\prime95`.

A file `.release` in each of the two folders names the downloads unpacked there. To get a newer release later, run
the script with `-StressNg` or `-Prime95` again. It installs a newer release when one is listed.
A `stress-ng.exe` or `prime95.exe` on the `PATH` was not installed by the script, so it leaves that one alone.

## Logging

!!! warning "Changes the board"
    Turn on adds your Windows account to the local group Performance Log Users, after an administrator's approval.
    Members may start event traces, which PresentMon needs to record a game's frame rate. The membership counts from
    your next sign-in. It stays across restarts and power offs. Nothing else changes, and nothing is written to the BIOS
    or the firmware. Turn off removes your account from the group again. It works only on a membership this quickfix
    added.

**Logging** lets PresentMon record a game's frame rate without an administrator. PresentMon records a game's frames
with an event trace. Windows lets only administrators and members of its group Performance Log Users start one. Without
either, PresentMon stops with "access denied". Then Board Test's [Games](check.md#games) page records a
game without its frame rate.

The boxes show three things:

- **Performance Log Users** shows whether your account is in the group.
- **This sign-in** shows whether the group counts now. Windows reads your groups when you sign in.
- **Added by** shows whether this app added you.

You can use **Turn on** only when you are not in the group. The app asks first. Windows then asks for an
administrator's approval once. Sign out and in again afterward. You can use **Turn off** only when this quickfix
added you.

The quickfix finds the group by its fixed ID, `S-1-5-32-559`, so it works in every language of Windows. It adds your
account by its ID too, also when another account approves the prompt. It keeps the file `perflog-added.txt` in
`%LOCALAPPDATA%\bc250-windows-suite\win-quickfix`, with the ID it added.

## Rescue

!!! warning "Changes the board"
    Turn on adds a shortcut to your Startup folder and starts a small program as your own user. The program reads the
    DualSense and DualSense Edge controllers, now and after every sign-in. Holding PS and Create ends the running game
    after 5 seconds and restarts the board after 15 seconds. You then lose what you did not save. The program stays
    across restarts and power offs. Nothing is written to the registry, the BIOS or the firmware. Turn off stops the
    program and removes the shortcut.

**Rescue** gets the board back when a game or the screen freezes, so you don't need the power button.

- Hold **PS** and **Create** on the controller for 5 seconds to end the running game. The controller rumbles once.
- Hold them for 15 seconds to restart the board. The controller rumbles twice. Before the restart, Windows' last events
  go to a file in `%LOCALAPPDATA%\bc250-windows-suite\win-quickfix`. The file leaves out your name and the PC's name.

It works with a DualSense and a DualSense Edge, on USB or Bluetooth. A controller you connect later works too. Letting
go of a button for less than a second does not start the count over.

**Create** is the small button to the left of the touchpad. **Options** is the one to the right.
[Win Game Loader](loader.md) uses **PS** and **Options** for something else. There they pause the game.

Rescue ends every program that runs from a game's folder. It knows the folders of GOG, Epic and Steam games. When no
such game runs, it ends the program in front that fills the screen. That covers an emulator or a game from elsewhere.
When the program in front is one of these, Rescue leaves it alone:

- Windows' own programs
- the suite's own apps
- browsers
- launchers

When Windows itself stops, no program can read the controller. Then only the power button helps.

The page shows three boxes:

- **Watchdog** shows **None**. Windows uses no hardware watchdog on this board.
- **Controller service** shows whether Rescue's program runs.
- **Controllers** shows how many controllers it can read now.

When the shortcut in your Startup folder cannot start, the page says why. It also does that when the shortcut starts
another copy of the app. **Turn on** then writes the shortcut again. Installing or updating Win Quickfix does it too.

**Turn on** needs no administrator. The program has no window. It looks at the buttons four times a second, so it takes
almost nothing from a game. The [Virtual Controller](#virtual-controller) is part of the same program. **Turn off** stops
both.

## Virtual Controller

!!! warning "Changes the board"
    Turn on adds a shortcut to your Startup folder and starts Rescue's small program as your own user. Rescue is then
    on too. The program gives Windows a second controller, now and after every sign-in. Your DualSense or DualSense
    Edge works it. Install adds the driver ViGEmBus to Windows, after an administrator's approval. The shortcut, the
    program and the driver stay across restarts and power offs. Nothing is written to the BIOS or the firmware. Turn
    off unplugs the second controller, and Rescue goes on. Rescue's own Turn off stops the program and removes the
    shortcut. Windows' Installed apps removes the driver.

The **Virtual Controller** lets games that don't know the DualSense use it. Windows gets a second controller that those
games do know. Your DualSense or DualSense Edge works it, on USB or Bluetooth. A game's rumble comes back to your hands.

### Turn it on

1. Open the page **VC**. When **ViGEmBus** says **Missing**, click **Install**.
2. A terminal checks the driver's setup, which comes with the app, and starts it. Windows asks for an administrator.
3. Go back to the window. **ViGEmBus** now says **Installed**.
4. Click **Turn on**. **Virtual Controller** says **Plugged in** when a controller is connected.

It is part of [Rescue](#rescue)'s program, so **Turn on** turns on Rescue too. Holding **PS** and **Create** then ends a
game. **Turn off** unplugs the Virtual Controller, and Rescue goes on. Rescue's own **Turn off** stops both.

The page shows three boxes:

- **ViGEmBus** shows whether Windows has the driver and its device.
- **Virtual Controller** shows **Plugged in**, **Waiting**, **Stopped** or **Off**. It waits when no controller is connected.
- **Controllers** shows how many controllers it can read now.

### The buttons

| On your controller | For the game |
|---|---|
| Cross, Circle, Square, Triangle | A, B, X, Y |
| L1, R1 | LB, RB |
| L2, R2 | LT, RT, with their whole range |
| L3, R3 | The left and the right stick's click |
| Create, Options | Back, Start |
| PS | Guide |
| The sticks and the d-pad | The same |

The touchpad and the Mute button do nothing in a game this way. The motion sensors and the adaptive triggers don't
either. The back buttons of the DualSense Edge do what the controller's own profile gives them.

### Good to know

- Your own controller stays visible to Windows. A game that knows the DualSense can see both controllers. Turn the
  Virtual Controller off for such a game.
- While the Virtual Controller is on, the program reads every report the controller sends. That takes more of
  the CPU than Rescue alone.
- `rescue.log` says when the Virtual Controller is plugged in and when a program asks for a rumble.

### ViGEmBus

ViGEmBus is a driver by Nefarius Software Solutions, under the BSD 3-Clause license. Its maker retired it, so it gets no
more updates. The maker's own setup comes with Win Quickfix, unchanged, so **Install** downloads nothing. Its license is in
`THIRD-PARTY-NOTICES.txt`. `install-vigembus.ps1` compares the setup with a known SHA-256 and checks the maker's signature
before it starts it.

To remove it, turn the Virtual Controller off. Then open **Installed apps** in the Settings of Windows and remove **ViGEm
Bus Driver**.
