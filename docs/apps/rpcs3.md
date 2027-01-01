<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win RPCS3 Manager](../assets/rpcs3/win-rpcs3.webp){ .app-logo }

# Win RPCS3 Manager

Win RPCS3 Manager plays **PS3 games** on the **AMD BC-250** under Windows with [RPCS3](https://rpcs3.net), an
open-source PS3 emulator. The app does these things for you:

- It installs a pinned build of RPCS3, the one chosen for this version of the app.
- It gives RPCS3 the PS3's firmware.
- It finds your games.

[**Start game**](#start-game) starts the game you choose. [Win Game Loader](loader.md) lists and starts your games
too. The app puts no games in Steam. See [Old shortcuts in Steam](#old-shortcuts-in-steam).

The app sets RPCS3 up for that:

- It turns off RPCS3's welcome dialog and RPCS3's own update check.
- It puts player 1 on your controller.
- It sets each game's screen.

RPCS3 installs the firmware and the packages itself, without opening its window. RPCS3's own window opens only for
[RPCS3's settings](#rpcs3s-settings).

Whether a game runs, and how well, is up to RPCS3. Its [compatibility list](https://rpcs3.net/compatibility) shows
what others found.

## What you need

- **Your games**, from your own discs or installed from your own packages. The app never downloads games.
- **The PS3's firmware** (`PS3UPDAT.PUP`), the PS3's system software. RPCS3 needs it to start any game. The app
  cannot ship it. Download the firmware from
  [PlayStation's firmware page](https://www.playstation.com/en-us/support/hardware/ps3/system-software/). Then put
  it in `Games\PS3\Firmware` in your user folder. The app gives it to RPCS3.
- About 145 MB for each RPCS3 build.
- **Windows 11**. RPCS3 comes as a `.7z` archive, which Windows 11's own `tar` unpacks. The `tar` of Windows 10
  cannot, and **Install** then says so.
- **Microsoft's Visual C++ runtime**. The app tells you when its files are missing. It then gives the address of
  Microsoft's installer.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

## Using it

The header has four pills:

- **RPCS3 version**, which opens the list of builds
- **RPCS3 Install**
- **RPCS3 Uninstall**
- **Refresh**, which reads everything again

At the right end of the title row are round symbols. Each one shows a state. A symbol is green when all is
well, and orange when not. Hold the pointer over a symbol to read its state in full.

- **RPCS3**, an arrow into a tray, shows **Ready**, **No games**, **No firmware** or **Not installed**.
- **Controller**, a gamepad, shows **Controller connected** or **No controller**. The app looks again every few
  seconds.
- **RPCN**, a globe, shows the state of RPCS3's online service. See [RPCN](#rpcn).
- **Info**, an *i*, opens on a click. It shows the app's version, with links to RPCS3's release notes and to this
  wiki.

The window is black with silver text, whatever theme you choose in the portal.

A game reads the controller that is connected when the game starts. So switch your controller on first.

When the window opens without a controller, a Windows notification says so too. It asks you to switch the controller
on or wake it. A click on it brings the window to the front.

Under the header is a second row of pills. Each pill shows what it is for on top and what it does under it:

- **Games Install**
- **Games Uninstall**
- **RPCN Account**. See [RPCN](#rpcn).
- **Play time**, the time spent in all your games together, as RPCS3 counts it. The tooltip shows each game's time.
- **Steam Clean up**, which shows only while Steam has [old shortcuts](#old-shortcuts-in-steam) of this app

Your disc games and the firmware go into the app's own folder. See [Where your games go](#where-your-games-go). You
never choose or browse to a folder for them.

Below the pills are two columns. The first column has five lines:

- **RPCS3:**
- **Firmware:**
- **Disc games:**
- **PKG games:**
- **RPCN:**

Each line says in short where that part stands. Its tooltip says more.

The second column shows the **Installed version:** of RPCS3. Under it, **Recording** and **Screenshot** name the keys
of [Record a game](#record-a-game) and [Take a screenshot](#take-a-screenshot).

Then comes a row of five tabs:

- **Your games**
- **Start game**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game** and **Clear logs** are buttons.

The state lines say this:

- **RPCS3** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.**
    - The version box in the header shows the version installed.
    - The tooltip says which build you have, or which build **Install** downloads. It also says when a newer RPCS3 is
      out.
    - When another build is in use, the tooltip and the log say so. **RPCS3 Install** then puts the app's own build
      back in use.
    - **RPCS3 Install** downloads RPCS3 from GitHub, about 36 MB. The app checks it against its checksum before it
      installs it.
    - **RPCS3 Uninstall** removes every installed build of RPCS3. RPCS3's own folder stays, with the firmware, your
      saves, settings and installed games. While RPCS3 runs, the app asks you to close it first.
- **Firmware** says **Uninstalled.**, or shows the version RPCS3 has and nothing else, such as **4.93**.
    - The folder's path is in the tooltip.
    - The **i** beside it says where the firmware comes from.
    - Put the `PS3UPDAT.PUP` you downloaded in `Games\PS3\Firmware` in your user folder. Once RPCS3 is installed,
      the app gives it to RPCS3 by itself, when the window opens and on **Refresh**.
    - RPCS3 installs it without opening its window. The line under the tabs says when RPCS3 has finished. The Firmware
      line then shows the new version.
    - The app leaves a file alone when RPCS3 has its version already. It also leaves alone a file that RPCS3 refused,
      until that file changes.
    - The app does not give RPCS3 a firmware older than the one installed.
    - The file stays in the folder.
- The **Disc games** line shows where the app looks for disc games. These are `Games\PS3` in your user folder and a
  removable drive's `Games\PS3`.
    - The count is in the tooltip.
    - The **i** beside it says what goes there.
    - Each game goes in a folder of its own. The app also finds games in subfolders, up to five folders deep.
- The **PKG games** line shows RPCS3's games folder, `dev_hdd0/game/` within RPCS3's own folder, while it holds an
  installed game. Without one, the line shows **—**.
    - The whole path and the count are in the tooltip.
    - **Games Install** asks for the folder with your `.pkg` files. RPCS3 then installs them without opening its
      window.
    - First RPCS3 copies the license of a PSN game into its own folder. The license is a `.rap` or `.edat` file beside
      the packages.
    - Then RPCS3 installs each package, a game's update last. An update needs its game installed first.
    - RPCS3 starts once per file, and a large package takes minutes.
    - The line under the tabs says what came. The line and the table follow.
    - The app takes the files in the folder itself, not those in its subfolders.
    - A game's update is a package too. RPCS3 uses it when it starts the game, and the table lists the game once.

### Versions

The version box in the header is a pill. A click opens the list of the RPCS3 builds you installed. A check mark shows
the one in use. Pick another build to put it in use. A game always starts in the build in use. Every build shares
RPCS3's own folder, with the firmware, saves, settings and installed games.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - The list marks the build that this version of the app installs as **Tested**.
    - **Use** puts the chosen build in use.
    - **Delete** removes it. You cannot delete the one in use.
    - **Add** (**Custom build**) takes an RPCS3 archive of your own. It is a `.7z`, like RPCS3's own Windows builds.
      The app does not check it.
- **Download** gets another build from GitHub.
    - **Refresh** asks GitHub which builds there are. It lists RPCS3's newest Windows build only. GitHub lists
      RPCS3's thousands of builds by name, not by date.
    - **Download** fetches the chosen build and checks it against the SHA-256 that GitHub publishes for it. The build
      then sits beside the others.
    - **Use** then puts it in use.

To go back to the app's own build, pick it in the version pill's list. You can also press **RPCS3 Install**. When the
build is still there, Install puts it back in use without a download.

Each build has a folder of its own, with RPCS3's program and the Qt files it needs. A small file named `current`
beside the folders names the build in use.

### Where your games go

The app has folders of its own. It makes the ones in your user folder when it opens. You never choose or browse to a
folder for them.

- `Games\PS3` in your user folder holds your disc games, each in a folder of its own. They then show on **Your
  games**.
- On a USB drive or an SD card, make a folder `Games\PS3`. The app looks there too while the drive is in. It takes
  every drive that Windows names removable.
- `Games\PS3\Firmware` in your user folder holds `PS3UPDAT.PUP`. The app gives it to RPCS3.

```
%USERPROFILE%\Games\PS3\
├── Firmware\PS3UPDAT.PUP     the firmware you put here
└── Demon's Souls\
    ├── PS3_DISC.SFB
    └── PS3_GAME\             PARAM.SFO, ICON0.PNG, USRDIR\EBOOT.BIN, ...
```

You still install packages from a folder you choose with **Games Install**. These are `.pkg` files, with their
`.rap` or `.edat` licenses. The window to choose it opens in `Games\PS3`.

### Your games

The table lists every game the app found. For each game it shows:

- its title and **ID** (BLUS…, NPUB…), from the game's own files
- its version
- its **Folder**, the folder's name. The path is in the tooltip.
- its **Screen setting**

The table has three kinds of games:

- **Disc games** in the game folders, each in a folder of its own, as copied from the disc. That is `PS3_DISC.SFB`
  and the `PS3_GAME` folder. RPCS3 does not start a disc game without its `PS3_DISC.SFB`. The table then shows its
  folder in orange.
- **Disc games RPCS3 knows**. RPCS3 started these before, wherever they are.
- **Installed games**. These come from a package, and are in RPCS3's `dev_hdd0\game`.

**Exit RPCS3**, the first button under the games, closes RPCS3 from the app. Use it when the line under the tabs asks
you to close RPCS3 first. You can click it only while RPCS3 runs. A click ends RPCS3 at once, with no question. A game
that is running ends without saving.

**Games Uninstall**, the pill above, deletes the chosen game from the disk.

1. A window first lists what it will delete. Each part has a row, and a folder's row shows its size. For a disc game,
   the list has its folder and its update in RPCS3's games folder. For a package game, it has the game's folder there.
   The game's old shortcut in Steam is in the list too, when there is one.
2. Every row starts checked. Uncheck what you want to keep.
3. Press **Delete marked**. **Cancel** deletes nothing.

The saves and the licenses stay. The app will not delete a game at the top of a drive, or one in a folder that
holds another game. The line under the tabs then says so. Delete such a game by hand.

The **i** under the list says in short what **Start game** and **Screen setting** do.

#### Old shortcuts in Steam

Earlier versions of the app put games in Steam. [Win Game Loader](loader.md) starts your games now, so the app adds nothing
to Steam anymore. The shortcuts it made before keep working until you take them out.

While Steam has such shortcuts, the line under the tabs says how many, and the pill **Steam Clean up** shows. It asks
first. Then it takes out every shortcut this app made, with its pictures. Your games stay, and so do all other
shortcuts in Steam.

Steam keeps these files in memory. So a running Steam closes for the change and then starts again.

#### Screen setting

**Screen setting** sets how the game fills the screen. You choose it per game:

- **16:9**: the PS3's picture for a wide screen, as RPCS3 draws it by default.
- **4:3**: the picture for a 4:3 screen, with borders on a wide one. Use it for a game made for 4:3.
- **Fill screen**: the picture stretched to fill the window, whatever its shape.

RPCS3 keeps the choice in the game's own settings. That is the file RPCS3's own window writes for a game's custom
configuration. The app changes its two lines and leaves the rest.

The app writes the choice the moment you change it, but only while RPCS3 is closed. A running RPCS3 writes its own
settings when it closes. That would undo any change made meanwhile.

#### Start game

The **Start game** tab, beside **Your games**, is a button. Choose a game in the table and click it. The game starts
directly in RPCS3. It starts full screen in the [play mode](#the-play-mode), as [Win Game Loader](loader.md) starts
it. On the controller, **Share + Options** together open RPCS3's own menu with **Exit Game**. See
[Controllers](#controllers).

The line under the tabs says **Starting…** until RPCS3 runs. When RPCS3 does not run within 30 seconds, the line
says so. The emulator log under **View logs** then says why. While RPCS3 already runs, the app starts no second game.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60
frames a second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The
keys work while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Demon's Souls 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the app saves the video.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

Start the game from Win Game Loader or with **Start game**. The keys cannot record a game that you start from RPCS3's
own window.

#### Take a screenshot

**Alt+F11** saves a picture of the game in your **Pictures** folder. It gets the same kind of name as a video. The key
works with or without a recording.

**Alt+F7** saves ten pictures in a row, three a second. Their names end in 01 to 10. A notice tells you when the app
has saved the last one.

### RPCS3's settings

**RPCS3 settings**, under the games, opens RPCS3's own window. You set RPCS3 there:

- its settings, such as the renderer, the resolution scale, the frame limit and the sound
- its controllers beyond player 1 and 2 (**Pads**)
- its online service (RPCN)

The app sets these by itself, before RPCS3's window first opens:

- RPCS3's welcome dialog off. It would first wait for a check in "I have read the Quickstart guide".
- RPCS3's question before a game's window closes off ("Exit Game?"). A game that the play mode closes would stop at it.
- RPCS3's own update check off. See [New RPCS3 builds](#new-rpcs3-builds).
- RPCS3's dark style when the suite's theme is dark. The welcome dialog would have offered it.
- Player 1 on your controller. See [Controllers](#controllers).

The log says what the app set up.

RPCS3's Settings may open with a `config.yml` that another build of RPCS3 wrote. RPCS3 then asks **Remove obsolete
settings?**, because the two builds know different settings. Answer **Yes** to let RPCS3 tidy its file for the
build that runs.

### Memory cards

A PS3 game keeps each save as a folder, not on a card file. This tab lists the saves on RPCS3's hard disk. They are
in `dev_hdd0\home\00000001\savedata` in RPCS3's own folder, and in the same folder of every other user. For each save
the tab shows:

- the game
- the save's title
- its folder
- its size
- when it was last written

Select a save to see its picture and what the game says is in it.

- **Export…** writes the selected saves to one `.zip`. Each save keeps its own folder in it. You can keep the file or
  share it.
- **Import…** puts the saves from a `.zip` there. A `.zip` exported here goes back as it is. A `.zip` with a save's
  files at the top goes in under the `.zip`'s own name. The app asks before it replaces a save that is there already.
- **Delete…** deletes the selected saves after the app asks. A deleted save is gone. Export it first to keep a copy.

The app imports and deletes nothing while RPCS3 runs. Close RPCS3 first.

### View logs

This tab shows everything the app said and did, with the time. The log holds, among other things:

- RPCS3 installed or removed
- what the app set up in RPCS3
- each game the play mode starts
- the firmware
- the packages, with the result of each one from RPCS3's own log
- every change to Steam
- every error

Every line has the same parts, in this order:

- the time
- `Logwatch`
- the level
- the app
- the kind of line
- the text

These are the kinds:

- START, when the app starts
- ACTION, what you pressed
- CHANGE, a setting
- RESULT, what came of it
- END, when the app closes

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\win-rpcs3.log`. The file turns over at 1 MB. The
app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs tab. It
also removes the three older files. The log holds what the app did, and nothing personal. Every line writes your user
folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

Two buttons sit above the log. **Win RPCS3 Manager** shows the app's own log. **RPCS3** shows what RPCS3 wrote
while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\emulator.log`. It copies in RPCS3's own log of each run, line by
line. Every line starts with its time and a level: INFO, WARNING or ERROR. Every line writes your user folders as
`%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This file also turns over at 1 MB, and the app keeps the three
older files. With **RPCS3** chosen, **Clear logs** empties that log and removes its three older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started RPCS3
- the RPCS3 build
- the computer's name, its board and its BIOS
- the processor, its threads and the version of Windows
- the game and where it is
- each controller, or a warning that there is none
- whether Steam started the game, and what Steam passed on about controllers
- each monitor with its graphics card and its mode, such as 1920x1080 at 60 Hz
- the memory and page file left

It ends with these lines:

- the exit code, as an error for a crash
- how long the game ran
- the memory and page file left
- from Windows' event logs, a display driver that stopped and recovered, memory that ran low, or a crash of
  RPCS3 while the game ran

A line RPCS3 writes is an ERROR when it starts with error or tells of a crash. A line is a WARNING when it starts with
warning or tells of something that failed.

A game can be ended together with the play mode that logs it. The next start then says so first, with what the event
logs have from the time that game started.

## RPCN

RPCN is RPCS3's online service. It offers online play, friends and scores in the games it supports. RPCS3 signs in by
itself when a game starts, once it knows your account. **RPCN Account** opens a window for it:

- **Server**: the RPCN server. It is `np.rpcs3.net`, RPCS3's own, unless you fill in another one.
- **RPCN name** and **Password**: your account.
    - The name has 3 to 16 letters, digits, `-` or `_`.
    - The name is case-sensitive when you sign in.
    - The app does not show a password RPCS3 has already. Leave the field empty to keep it.
- **Email**: needed to create an account, and only then.
- **Token**: the 16 characters the server mails you after it creates the account.

The window has these buttons:

- **Create account** makes a new account on the server with that name, password and email. The server mails the
  token.
- **Try sign-in** signs in once and out again, to check the name, password and token.
- **Resend token** has the server mail the token again. The server does that once every 24 hours.
- Press **Save** to keep it all in RPCS3's own files. Check **Sign in to RPCN when a game starts** to use the
  account, or uncheck it to stop. Close RPCS3 before you save.

The **RPCN** line under the pills names the account that signs in, or says **Off**. In the title row, the globe
shows RPCN's state. Its tooltip says the state in full:

- **RPCN Online**, with a green globe
- **RPCN Offline**, with an orange globe
- **RPCN Off**, with an orange globe

While RPCS3 runs, it shows whether RPCS3 signed in, as its log says. Otherwise, it shows whether the server answers.

The app keeps and sends your password scrambled, as RPCS3 does, and never as you typed it. The app sends the email
address to the server once, and does not keep it.

## The play mode

**Start game** and [Win Game Loader](loader.md) do not start RPCS3 itself. They start the app's own program with
`--play`, which starts RPCS3 with the game alone, full screen. An old shortcut in Steam does the same. The play mode
shows no window of the app.

- The play mode starts whichever RPCS3 build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  RPCS3 then has ten seconds to close before the app ends it.
- The play mode gives RPCS3 its own folder, with the firmware, saves, settings and installed games.
- The play mode copies RPCS3's log into the emulator log under [View logs](#view-logs).
- When the game starts without a controller, a notice over the game says so for 8 seconds. It goes when a controller
  connects.
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New RPCS3 builds

RPCS3 has no stable releases. It publishes a new build for almost every change. Now and then it marks one with a
version number. Each version of the app holds one build, the one **RPCS3 Install** puts in.

When the window opens, the app asks GitHub for RPCS3's newest version number. When that one is newer, the RPCS3 line's
tooltip and the log say so. They give the address of what is new. The app does not install it by itself, but the
[version manager](#versions) can.

A newer RPCS3 comes with a newer version of the app. After you update the app, the tooltip and the log say so, and
**RPCS3 Install** brings it.

RPCS3's own window looks for a newer build when it opens, and offers to update itself. The app turns that check off.
So the build stays the one the app installed. RPCS3's **Help** menu can still update it by hand. If you update it
there, the RPCS3 line's tooltip says that RPCS3 updated itself. **RPCS3 Install** then puts the app's own build back.

## How it works

### RPCS3's own folder

RPCS3 on Windows keeps its settings, firmware and saves beside its program. The environment variable
`RPCS3_CONFIG_DIR` can name another folder. So the app sets that variable for RPCS3 each time it starts RPCS3. Every
build then shares `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\RPCS3`, with the firmware, saves, settings and
installed games.

Only RPCS3 gets the variable. Steam never sees it.

RPCS3 keeps its settings files in `config` in that folder. Its firmware and hard disk are `dev_flash` and `dev_hdd0`
there. Its own log is `log\RPCS3.log` there, and its shader cache is in `cache`.

### Controllers

RPCS3 only reads a controller that its pad settings name. Until they name one, it plays with the keyboard. So the app
writes them:

- Player 1 is on the first controller. A second controller is player 2.
- They go through RPCS3's SDL controller setting, with RPCS3's own button layout for it. So Cross is the bottom face
  button.
- **Share + Options** together, or the Guide button, open RPCS3's own menu in the game, with **Exit Game** in it.

RPCS3 has no button combination that quits a game outright. That menu is its way out on the controller, beside the
play mode's **View**, **LB** and **RB**.

RPCS3 knows a controller by the name SDL gives it. So the app asks SDL for the names whenever a controller comes or
goes. The app reads them through pygame-ce, with SDL2. RPCS3 has SDL3 built in. Both name the PlayStation, XBOX and
Switch Pro controllers the same. SDL3 has other names for a few newer models. For those, set the controller in RPCS3's
own **Pads** settings.

The log says which player went on which name. Once you save RPCS3's own **Pads** settings in its window, that file is
RPCS3's. The app then leaves it alone.

A controller can leave during a game and come back. For example, its idle timer or an empty battery switches it off.
This RPCS3 build looks for a controller that comes back by its name and its serial.

### Recording

The play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds RPCS3's window by
RPCS3's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes it
there. So a recording takes no memory of the graphics card.

The sound comes from Windows' own loopback of the default sound output. What ffmpeg says goes to `recording.log`
beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game that is gone

A game may no longer be there. It was deleted, renamed or moved, or its drive is not in. An old shortcut in Steam then
does not start RPCS3. A window says which file is missing and what to do. The window closes by itself after a minute,
so Steam sees the game end.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\app` |
| RPCS3, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\emulator` |
| RPCS3's firmware, saves, settings, installed games | `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\RPCS3` (RPCS3's own folder) |
| RPCS3's play time per game | `GuiConfigs\persistent_settings.dat` in RPCS3's folder, RPCS3's own |
| RPCS3's settings (**RPCS3 settings**) | `config\config.yml` in RPCS3's folder, RPCS3's own |
| RPCS3's GUI settings for the welcome dialog, the exit question, the update check and the style | `GuiConfigs\CurrentSettings.ini` in RPCS3's folder, RPCS3's own |
| Player 1 and 2 on your controllers | `config\input_configs\global\Default.yml` in RPCS3's folder, RPCS3's own |
| Each game's screen setting | `config\custom_configs\config_<Id>.yml` in RPCS3's folder, RPCS3's own |
| RPCN | `config\rpcn.yml` in RPCS3's folder, RPCS3's own |
| RPCS3's own log, which the app reads to see what RPCS3 installed | `log\RPCS3.log` in RPCS3's folder |
| Your disc games and the firmware file | `Games\PS3` and `Games\PS3\Firmware` in your user folder, and `Games\PS3` on a removable drive |
| The app's settings | `%APPDATA%\bc250-windows-suite\win-rpcs3.ini` |
| The app's log | `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\win-rpcs3.log` |
| The emulator log | `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\emulator.log` |
| What ffmpeg said in the last recording | `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\recording.log` |
| Recordings and screenshots | Your **Videos** and **Pictures** folders |
| The old shortcuts in Steam | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers an earlier version kept | `%LOCALAPPDATA%\bc250-windows-suite\win-rpcs3\covers` |

RPCS3 can keep its drives elsewhere, in its **Configuration > Virtual File System**. The app reads where they are.

Nothing goes in the registry. The app only reads these things there:

- Steam's folder
- for the emulator log, the board, its BIOS, the processor and the monitors

## Install and remove

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\rpcs3\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and the RPCS3 it installed
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, covers and log
```

Removing the app also removes the RPCS3 it installed. RPCS3's own folder always stays, with the firmware, your saves,
settings and installed games. Your games stay too. Without `--purge`, the app's settings, the covers and all the logs
stay. `--purge` removes them too.

Without the app, Win Game Loader no longer starts your PS3 games. Old shortcuts in Steam no longer start them either.
So press **Steam Clean up** first when it is there.

## Disclaimer

The BC250 Windows Suite is an independent community project and is not affiliated with, endorsed by, or sponsored by
AMD, ASRock, Sony, Microsoft, NVIDIA, Valve, or the developers of the emulators and other software supported by its
applications.

BC-250, FSR and FidelityFX are trademarks or product names associated with AMD. PlayStation, PS4, PS5, PS3, PS2, PSP,
PS Vita, PSN, DualSense and Remote Play are trademarks or product names of Sony. XBOX, XBOX 360, XBOX Cloud Gaming,
Game Pass, DirectX and Windows are trademarks or product names of Microsoft. NVIDIA and DLSS are trademarks or product
names of NVIDIA. Steam, Steam Deck and Big Picture are trademarks or product names of Valve.

The names of the emulators (shadPS4, KytyPS5, RPCS3, PPSSPP, PCSX2, Vita3K and Xenia), as well as HelixSR, OptiScaler,
DirectMesh, Nagi and amdgpu-wddm, belong to their respective owners.

These names are used solely to identify the products, platforms and software with which the suite's applications are
compatible. All other product names, trademarks and company names remain the property of their respective owners.

## License

GPL-3.0-or-later. RPCS3 is a separate program under its own license (GPL-2.0). The app downloads it from RPCS3's own
releases.
