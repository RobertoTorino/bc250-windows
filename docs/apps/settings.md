<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Settings Manager](../assets/settings/win-settings.webp){ .app-logo }

# Win Settings Manager

!!! warning "Changes the board"
    When you choose Apply, the app writes the switches that you changed. Widgets and Game Bar are packages of Windows,
    which the app removes for your account. Gaming Services is a package too. The app removes it for every account,
    with its two services. Windows may have no copy of Game Bar or Gaming Services to put back. You then install them
    again from the Microsoft Store. The Windows AI Components, Location, the Compatibility inventory, Windows Search
    and Diagnostic data are services, and the app disables them. With Diagnostic data it also turns off 16 tasks of
    Windows that collect data. The Phone link is a value of your own Windows account. Windows starts its program all
    the same, so a task of the app, BC250 settings phone, ends that program after you sign in. Virtualization is one of
    Windows' start options, which the app sets with bcdedit. Memory integrity is a value of the registry. Without it
    Windows checks its drivers less. Power saving is the active power plan, and the power button's action is a value of
    the power plans. The app sets both with powercfg. Visual effects and Game Bar's recording are values of your own
    Windows account. For Game Bar the app also gives three of its links a command that does nothing. A program that
    starts with Windows goes off as in Task Manager. For the updaters of Chrome, Brave, Edge and Ubisoft Connect, the
    app disables their services and tasks. A browser without its updater gets no security fixes by itself. A pin adds a
    shortcut to your Startup folder. It starts the app once after you sign in, without a window, to turn off what came
    back. Widgets, Visual effects, Power saving, Game Bar, its recording and your own startup programs need no
    administrator. The others need an administrator's approval. Changes to Widgets, the Phone link, Gaming Services,
    Virtualization, Memory integrity and the five services named above count after a restart of Windows. Every change
    stays across restarts and power offs. Nothing is written to the BIOS or the firmware. Before a change the app keeps
    how the setting was. Undo all puts every setting back and removes the task and the links. Removing the app does not
    put the settings back, so choose Undo all first.

Win Settings Manager turns off what can slow down a game, so Windows has less to do while you play. It turns off parts
of Windows, and programs that start with Windows. It can also put them back.

## Install

Install it from the portal, on the **System** tab. The portal also updates and removes it.

To install it on its own, download `win-settings-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-settings-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-settings-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-settings-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and its shortcuts, also the one in the Startup folder. Keeps the settings, the log and how each setting was |
| `--uninstall --purge` | Also removes the settings, the log and how each setting was |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-settings\app\` | The program, `Win-Settings-Manager.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-settings\win-settings.log` | The log |
| `%LOCALAPPDATA%\bc250-windows-suite\win-settings\before.json` | How each setting was before the app turned it off, and which settings have a pin |
| `Win Settings Manager keep off.lnk` in your Startup folder | Starts the app once after you sign in, to look at the settings with a pin. The shortcut is there only while a setting has a pin |
| `HKLM\SOFTWARE\bc250-windows-suite\win-settings` | Notes on what only an administrator can read. They say how Virtualization is set, and which tasks and services the app turned off |
| `%APPDATA%\bc250-windows-suite\win-settings.ini` | The window's own settings |

## The pages

| Page | What is on it |
|---|---|
| **Windows** | Parts of Windows that work in the background |
| **Gaming** | What touches a game itself, such as Game Bar and the power plan |
| **Startup** | What starts with Windows on this PC. The page shows only what is there |

**Startup** never lists Windows Security or the suite's own programs.

## Turn a setting off

1. Set the switches. Nothing changes yet. A box that differs from the PC says **Goes off with Apply** or
   **Comes back with Apply**.
2. Choose **Apply**. It takes the switches of all three pages. When a change needs an administrator, Windows asks once.
3. Choose **Restart**. The app asks first. Until the restart, the box says **Off after a restart**.

The question of **Restart** has three answers:

- **Yes** restarts Windows now
- **No** closes the app, so you can restart later
- **Cancel** goes back to the app

These settings need no restart. Their boxes say **Off** right after **Apply**:

- **Visual effects**, **Sleep on the power button** and **Power saving**
- **Game Bar**
- **Game Bar recording**, from the next game you start
- everything on the **Startup** page

A program from the **Startup** page that runs already keeps running until you close it or sign out.

After the restart, the app checks whether the program or service is really gone. If it still runs, the box says
**Off, but it still runs**.

## Keep a setting off

Some settings come back by themselves. On Windows on BC-250, Game Bar's recording was on again after a new GPU driver.
Ubisoft Connect turns its updates on again when you open it.

The pin at the bottom right of a box keeps that setting off. Turn the setting off first. Then choose the pin. It is
orange while it is set.

1. After you sign in, the app waits 45 seconds. Then it looks once at the settings with a pin.
2. When one is on again, the app turns it off. Windows asks for an administrator only when that setting needs one.
3. Then the app closes, so nothing keeps running.

A service that came back stops at the next restart. The log says what the app turned off again.

Choose the pin again to remove it. Turning the setting on with **Apply** or **Undo all** removes its pin too.

## Undo

**Undo all** puts back every setting that this app turned off, with the value it had before. To put back one setting,
turn its switch on and choose **Apply**. Restart Windows after either, unless the setting
[needs no restart](#turn-a-setting-off).

A setting that you turned off yourself, outside this app, stays off with **Undo all**.

Windows may have no copy of **Game Bar** or **Gaming Services** to put back. The app then opens the page of that setting
in the Microsoft Store, where you install it again. When Windows has neither, the app opens only one of the two pages.

## The settings

| Setting | What it changes | What stops working |
|---|---|---|
| **Widgets and their news** | The package `MicrosoftWindows.Client.WebExperience` is removed for your account | The Widgets button, the news and the weather on the taskbar |
| **Phone link** | `IsResumeAllowed` becomes 0, in `HKCU\Software\Microsoft\Windows\CurrentVersion\CrossDeviceResume\Configuration`. The task `BC250 settings phone` ends `CrossDeviceResume.exe` 30 seconds after you sign in | Resume. Windows no longer offers to continue what you did on your phone |
| **Windows AI Components** | The service `WSAIFabricSvc` is disabled | The AI features that run on the PC itself, such as Recall and Click to Do |
| **Location** | The service `lfsvc` is disabled | Apps no longer know where you are. The automatic time zone and Find my device stop too |
| **Compatibility inventory** | The service `InventorySvc` is disabled | Windows no longer lists your programs to check them against its next version |
| **Windows Search** | The service `WSearch` is disabled | Finding files takes longer. Windows no longer searches inside files |
| **Diagnostic data** | The service `DiagTrack` is disabled, with 16 tasks of Windows that collect data | Windows sends Microsoft less data about this PC. That includes reports of failed updates |
| **Visual effects** | `EnableTransparency` becomes 0, in `HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize` | The taskbar and the Start menu are not see-through |
| **Sleep on the power button** | The power button's action in the power plans becomes Shut down, with `powercfg`. Undo all puts back the action it had | The power button no longer puts the PC to sleep. It shuts Windows down |
| **Power saving** | The active power plan becomes High performance, with `powercfg` | The PC uses more power, even when it does nothing |
| **Virtualization** | Windows starts without its hypervisor, with `bcdedit /set hypervisorlaunchtype off` | WSL, virtual machines, Windows Sandbox and Memory integrity |
| **Memory integrity** | `Enabled` becomes 0, in `HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity` | Windows protects its core less against bad drivers |
| **Game Bar** | The package `Microsoft.XboxGamingOverlay` is removed for your account. Three links get a command that does nothing, so Windows does not ask for a program. They are `ms-gamebar`, `ms-gamebarservices` and `ms-gamingoverlay` | Game Bar, with its widgets and its recording |
| **Game Bar recording** | `GameDVR_Enabled` becomes 0, in `HKCU\System\GameConfigStore` | Game Bar no longer records your games or keeps clips of them |
| **Gaming Services** | The package `Microsoft.GamingServices` is removed for every account | Games from the XBOX app and Game Pass do not install or start |

The **Startup** page shows what the app finds:

| Box | What it changes | What stops working |
|---|---|---|
| A program, such as **Steam** or **OneDrive** | Its value in `StartupApproved`, as Task Manager writes it. The program's own entry stays | It does not start with Windows. You open it yourself |
| An app of the Microsoft Store | Its `State` in your own part of the registry, as the Windows settings write it | The same |
| **Chrome updates**, **Brave updates**, **Edge updates** | The updater's services and tasks are disabled. For Brave, the updater's own entry goes off too | The browser gets no updates or security fixes by itself. Update it yourself |
| **Ubisoft Connect updates** | The task `Ubisoft Connect Background Update` is disabled | Ubisoft Connect updates only when you open it |

Only an administrator can see the tasks of Chrome's and Edge's updaters. So the boxes **Chrome updates** and
**Edge updates** say **On** until this app has turned them off. They say so even when the services are off already.

Microsoft also has a policy that turns Widgets off. Windows guards that policy on a PC such as this one, so the app does
not use it.

Leave the service `SysMain` on. The app does not turn it off, because Windows then stops compressing memory. On Windows
on BC-250, Cyberpunk 2077 did not run faster without it. The board used 0.8 GB more memory and more of the swap file.

The BC-250 cannot sleep. Its firmware has no sleep state, so a power button set to Sleep does nothing there. The app sets
the power button to Shut down in Windows' own power plans and in the active one. So the action stays after a switch to
another plan. Windows' settings page also offers Shut down for the power button. It has no such choice for the sleep
button, and the app leaves that button alone.

A large update of Windows can turn a setting on again. The app then shows it as **On**. A new GPU driver did that with
Game Bar's recording on Windows on BC-250. [Win Game Benchmark](benchmark.md) checks this setting before every series.

## The controller

On a keyboard, **P** sets or removes the pin.

| Button | What it does |
|---|---|
| D-pad or left stick | Goes from box to box |
| A | Turns the switch on or off |
| X | Apply |
| Y | Undo all |
| View | Sets or removes the pin of the box |
| LB and RB | The previous or next page |
| ☰ | The menu, with **Full screen** and **The wiki** |
| B | Closes the window |
