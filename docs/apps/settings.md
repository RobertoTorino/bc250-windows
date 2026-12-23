<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Settings Manager](../assets/settings/win-settings.webp){ .app-logo }

# Win Settings Manager

!!! warning "Changes the board"
    The app writes the switches that you changed when you choose Apply. Widgets is a package of Windows, which the app
    removes for your account. Windows keeps its own copy of it on the disk. The Windows AI Components, Location and the
    Compatibility inventory are services, and the app disables them. The Phone link is a value of your own Windows
    account. Windows starts its program all the same, so a task of the app, BC250 settings phone, ends that program
    after you sign in. The power button's action is a value of the active power plan, which the app sets with powercfg.
    Game Bar's recording is a value of your own Windows account. All but Widgets and Game Bar's recording need an
    administrator's approval. The power button's change counts at once, Game Bar's from the next game you start, and the
    others after a restart of Windows. Every change stays across restarts and power offs. Nothing is written to the BIOS or the
    firmware. Before a change the app keeps how the setting was. Undo all puts every setting back and removes the task.
    Uninstalling the app does not put them back, so choose Undo all first.

Turns off parts of Windows that a game does not need, and puts them back. Windows then has less to do while you play.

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
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings, the log and how each setting was |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-settings\app\` | The program, `Win-Settings-Manager.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-settings\win-settings.log` | The log |
| `%LOCALAPPDATA%\bc250-windows-suite\win-settings\before.json` | How each setting was before the app turned it off |
| `%APPDATA%\bc250-windows-suite\win-settings.ini` | The window's own settings |

## Turn a setting off

1. Set the switches. Nothing changes yet. A box that differs from the PC says **Goes off with Apply** or
   **Comes back with Apply**.
2. Choose **Apply**. Windows asks for an administrator once.
3. Choose **Restart**. It asks first: **Yes** restarts Windows now, **No** closes the app so that you can restart later,
   and **Cancel** goes back. Until the restart the box says **Off after a restart**.

**Sleep on the power button** and **Game Bar recording** need no restart. Their boxes say **Off** right after Apply.

After the restart the app looks whether the program or service is really gone. When it is not, the box says
**Off, but it still runs**.

## Undo

**Undo all** puts back every setting that this app turned off, with the value it had before. To put back one setting,
turn its switch on and choose **Apply**. Restart Windows after either.

A setting that you turned off yourself, outside this app, stays off with **Undo all**.

## The settings

| Setting | What it changes | What stops working |
|---|---|---|
| **Widgets and their news** | The package `MicrosoftWindows.Client.WebExperience` is removed for your account | The Widgets button, the news and the weather on the taskbar |
| **Phone link** | `IsResumeAllowed` becomes 0, in `HKCU\Software\Microsoft\Windows\CurrentVersion\CrossDeviceResume\Configuration`. The task `BC250 settings phone` ends `CrossDeviceResume.exe` 30 seconds after you sign in | Resume: Windows no longer offers to continue what you did on your phone |
| **Windows AI Components** | The service `WSAIFabricSvc` is disabled | The AI features that run on the PC itself, such as Recall and Click to Do |
| **Location** | The service `lfsvc` is disabled | Apps do not know where you are. The automatic time zone and Find my device stop too |
| **Compatibility inventory** | The service `InventorySvc` is disabled | Windows makes no list of your programs to check them against its next version |
| **Sleep on the power button** | The power button's action in the active power plan becomes Shut down, with `powercfg`. Undo all puts back the action it had | The power button no longer puts the PC to sleep. It shuts Windows down |
| **Game Bar recording** | `GameDVR_Enabled` becomes 0, in `HKCU\System\GameConfigStore` | Game Bar no longer records your games or keeps clips of them |

Microsoft also has a policy that turns Widgets off. Windows guards that policy on a PC such as this one, so the app does
not use it.

Leave the service `SysMain` on. The app does not turn it off, because Windows then stops compressing memory. On Windows
on BC-250, Cyberpunk 2077 did not run faster without it. The board used 0.8 GB more memory and more of the swap file.

The BC-250 cannot sleep. Its firmware has no sleep state, so a power button set to Sleep does nothing there. Windows'
settings page offers Shut down for the power button. The sleep button gets no such choice, and the app leaves it alone.
The setting belongs to the active power plan. After a switch to another plan, the box shows that plan's action.

A large update of Windows can turn a setting on again. The app then shows it as **On**. A new GPU driver did that with
Game Bar's recording on Windows on BC-250. [Win Game Benchmark](benchmark.md) looks at it before every series.

## The controller

| Button | What it does |
|---|---|
| D-pad or left stick | Goes from box to box |
| A | Turns the switch on or off |
| X | Apply |
| Y | Undo all |
| ☰ | The menu, with **Full screen** and **The wiki** |
| B | Closes the window |
