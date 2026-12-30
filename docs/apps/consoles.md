<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

![Win PS Remote Play](../assets/consoles/win-console-link.webp){ .app-logo }

# Win PS Remote Play

Win PS Remote Play connects the **AMD BC-250** on **Windows** to a PS4 or PS5 on your network. It shows the console's
picture and plays its sound in a window on the board. You play with the controllers connected to the board.

The app finds the consoles, wakes them from rest mode and registers the board with them. Then it starts a session and
its stream. The consoles' own name for this is Remote Play, and it has to be switched on there.

The window fills the screen and works with a controller, a keyboard and a mouse. The app does not change how the board
runs. It needs no administrator, and nothing goes in the registry. It talks to a console, or to PSN for your account
ID, only when you press a button.

## What you need

- **Remote Play on the console:** Settings > System > Remote Play > Enable Remote Play.
- **To wake it from rest mode:** on a PS5, go to Settings > System > Power Saving > Features Available in Rest Mode.
  Switch on **Stay Connected to the Internet** and **Enable Turning On PS5 from Network**. A PS4 has the same two
  switches under Settings > Power Saving Settings > Set Features Available in Rest Mode.
- **The same network:** the board and the console in one local network. Remote Play over the internet is not part of
  this app.
- **Your PSN account ID:** the number of your PlayStation Network account, not your online name. PlayStation does not
  show it anywhere. **Find my account ID…** reads it through the PlayStation sign-in, as described below. The app
  also takes the number itself (for example `4782394583276428394`). It takes the 12-character code that ends with
  `=` too, as other Remote Play apps show it. The ID is the same for every console you register with this account.
- **A controller on the board:** connected by USB cable or paired over Bluetooth with the board, not with the
  console. A DualShock 4 or DualSense works best. Any controller SDL knows will do, such as an XBOX controller. The
  app reads them with SDL3, which a release of the app carries. A controller that is paired with the console
  connects to the console itself when you press its PS button. The console then ends Remote Play. To pair a
  DualShock 4 with the board, hold Share and PS until the light bar flashes. It then no longer connects to the
  console until you plug it into the console with a USB cable. A cable to the board needs no pairing.

## Using it

The window has three pages. LB and RB go from one to the next:

- **Play:** the consoles the board is registered with. Here you start the stream.
- **Register:** the consoles on the network, and what the board needs to register with one.
- **Tests:** a test of the session, of the stream and of your controllers, above the log.

The window opens on **Register** when the board is not registered with a console yet. The D-pad or the arrow keys move
through the window. A or Enter chooses. B or Escape closes the window. The line above the keys says what the app does
and how it ended.

The controllers work the window until a stream or the controller test starts. Then they belong to that, and they work
the window again when it ends.

☰ opens the settings, with **Show personal details** and **Steam opens on the PS button**. [Privacy](#privacy) explains
the first. [When it does not work](#when-it-does-not-work) explains the second. The symbol with the arrows on the Play
page searches the network again. The info symbol shows the version and what the app does, with a link to this chapter.

### Register a console

1. **Search** asks every PS4 and PS5 on the network to answer. Each one is in the list with its name, model, address,
   state and system software. The list also says whether the board is registered with it. The state is **On** or **Rest
   mode**. A PS4 reports its system software, 14.00 for example. A PS5 reports a code instead.
2. Choose the console in the list. After a search, the first one that is not registered is chosen already.
3. Press the button with **Account ID** under it. **Find my account ID…** reads it, as described below. **Type it in…**
   is for an ID you have.
4. Open the PIN screen on the console. On a PS5, that is Settings > System > Remote Play > **Link Device**. On a PS4, it
   is Settings > Remote Play Connection Settings > **Add Device**. The console shows an 8-digit PIN for a few minutes.
5. Press the button with **PIN of the console** under it, and type the PIN.
6. Press **Register**.

The console hands the board its keys. It is then in the list on the Play page, with its name, model, address and Remote
Play version. That list also says whether a login passcode is set. The line above the keys reports a wrong PIN or a
wrong account ID.

**Search address** asks one address. Use it when the search finds nothing, for example on a network that does not pass
broadcasts. Some mesh systems, a guest network and a VPN are such networks. The app remembers the address.

For the ID, the PIN and an address you need a keyboard.

**Find my account ID…** reads your account ID:

1. Press **Open the PlayStation sign-in**. Your browser opens the PlayStation sign-in page. Sign in with the PSN
   account you use on the console. **Copy the link** is for a browser on another device.
2. The sign-in then shows a page that only says "redirect". Copy that page's address from the browser's address bar.
   The app sees it on the clipboard and takes it by itself. Pasting it in the dialog and pressing **Get account ID**
   works too.

Signing in is PlayStation's own page. It may offer a QR code to scan with the PlayStation App. If that app turns the
sign-in down, choose another way to sign in. Entering the code shown under the QR code in the PlayStation App works.
So does your email address and password.

While the dialog is open, the app looks at the clipboard only for that address. It ignores anything else, and what
was on the clipboard before. The sign-in stays in your own browser, so the app never sees your password. The app
sends the code in that address to PSN once, reads your account ID and fills it in. It keeps only the account ID,
nothing of the sign-in. The code works for a few minutes and only once. If PSN refuses it, sign in again.

### Play

Choose a console in the list, then press a button. A, Enter or a double click on the console starts **Stream**. The
boxes at the top show how things stand:

- **State:** **On** or **Rest mode**, as the last search found it.
- **Console type:** the model and the system software, **PS4 Pro · 14.00** for example. It shows the exact model once a
  session has run. A PS5 does not report its system software this way, so for a PS5 the box shows the model only.
- **On the network:** how many consoles answered the last search.
- **Last session:** how the last session went.

Hold the mouse over **Console type** for more:

- what runs on the console, with the game's name and title ID, as the last search found it
- its Remote Play version
- the last stream's network test

These are the buttons:

- **Stream:** starts a session and shows the console's picture in a window of its own, until you close it.

    **F11** or a double click switches to full screen, **Escape** back. The mouse pointer hides over the picture
    after 2 seconds without moving. It comes back when you move the mouse. The line under the picture shows its size
    and how many pictures per second it shows.

    The sound plays on Windows' default audio output, for example the TV over HDMI. **M** mutes it.

    The controllers on the board play. That covers the buttons with the PS button, the sticks, L2 and R2, and the
    touchpad with its click. The app picks up controllers connected during the stream within a second. The log names
    each one. Several controllers act as one. Without a controller, the console sees one lying still with nothing
    pressed.

    When Steam comes to the front on the PS button, turn off **Steam opens on the PS button** in the settings. See
    [When it does not work](#when-it-does-not-work).

    The motion sensors play too, on a controller that has them, a DualShock 4 or DualSense. Games that steer or aim
    by tilting the controller see the tilt. The other way, the controllers rumble when the game makes them. The
    light bar takes the color the console gives it. Both need a controller with motors and a light bar. A
    DualSense's adaptive triggers do not work yet.

    Closing the window ends the stream. The log then has the same counts as Test stream, and how many controller
    packets went out.
- **Wake:** turns the console on from rest mode. It takes about 20 seconds. A search then shows it as **On**.
- **Rest mode:** puts the console in rest mode, through a short session.
- **Stream settings:** how the selected console streams, from its next stream on. That holds for the stream of its
  Steam entry too. Each console keeps its own.
    - **Resolution:** Automatic asks for 1080p from a PS5 or a PS4 Pro and 720p from a PS4. You can also choose
      360p, 540p, 720p or 1080p. Lower is lighter for the network and the board. A PS4 that is not a Pro streams at
      most 720p.
    - **Frame rate:** 60 or 30 frames per second.
    - **Bitrate:** Automatic or your own, 1 to 50 Mbit/s. Automatic is 2, 6, 10 or 15 Mbit/s by resolution. More is
      sharper in busy scenes and needs a better network. On Wi-Fi less is safer.
    - **Picture:** Fit shows the whole picture with black bars where the screen's shape differs. Stretch fills the
      screen and distorts the picture. Fill fills the screen and cuts off the picture's edges. The console always
      sends 16:9.
    - **Audio delay:** plays the sound later, up to 500 ms. It is for a TV or audio system that shows the picture
      later than it plays the sound.
    - **Low latency:** uses a shorter sound buffer and the decoder's low-delay mode. That gives a little less delay,
      with more risk of short gaps in the sound on a busy network or board.

    **Restore Defaults** puts back the automatic settings.
- **Login passcode** is for a PSN account with a 4-digit login passcode on the console. The console then
  asks for it at the start of a session. Enter it here once. An empty line removes it.
- **History:** the games played through the app, per console, the newest first. Each has the time played and when
  it was last played, and the total is below. During a stream the app asks the console every 30 seconds what it
  runs. It adds the time to that game. Time on the home screen is not counted. Streams from a Steam entry count too.
  Play on the console itself does not. **Clear history** forgets it all.
- **Add to Steam** makes a Steam entry for the selected console, so you can play it from Steam's library like a game.
  The entry is in the library under **Non-Steam**. Its artwork is drawn from the app's icon, with the console's name and
  model on it. Starting it wakes the console when it is in rest mode and streams it full screen. The app asks first.
  When Steam runs, the app closes it for the change and starts it again. After a change of the console's name, press
  **Update in Steam**. The button is grayed out when Steam is not installed. The entry runs the installed program with
  `--stream`, as [From a terminal](#from-a-terminal) shows.
- **Remove** forgets the console's keys on the board, after it asks. When the console has a Steam entry, the app offers
  to remove it from Steam too. When Steam runs, it closes for that and starts again.

    A PS5 lists the board under Link Device. Remove it there too to undo the registration completely. A PS4 has no
    such list. It keeps a history of the connections under Settings > Remote Play Connection Settings >
    **Connection History**. An entry has the date, the account, nearby or over the internet, and the device, which
    shows as PC. The OPTIONS button there clears all entries at once.

### Tests

The first two tests use the console you chose on the Play page.

- **Test session:** starts a Remote Play session, keeps it for 3 seconds and closes it. When it works, the board's
  registration and the connection to the console are in order. The log shows each step.
- **Test stream:** starts a session, runs a short network test, then the stream for 5 seconds, and closes it all. It
  needs the app's native core, which a release carries.

    The network test measures the round trip and the largest packets that pass each way. The stream asks for those.
    When the network test fails, the stream still runs, with safe values.

    The board asks for what the console's **Stream settings** say. By default, that is 1080p at 60 frames per
    second from a PS5 and a PS4 Pro, and 720p from a PS4. All of it is in H.264.

    When it works, the log shows the network test's results and the resolutions the console offers. The message says
    how many frames and sound packets arrived.

    The console sends spare packets along. Frames with a few packets lost are rebuilt from them. The message counts
    those and the frames lost.

    When a frame cannot be rebuilt, the board asks the console for a fresh key frame, a picture that needs no
    earlier one. It leaves out the frames until the key frame comes. It also leaves out any frame whose earlier
    frame was lost. So the picture freezes for a moment instead of smearing. The message counts those too.

    The frames are decoded but not shown. The graphics driver decodes them when it offers video decoding through
    Direct3D 11. Otherwise, the processor does. The log names which one, and how long a frame takes.
- **Controller test:** every button, stick, trigger and the touchpad of the controllers on the board, live, and the
  motion sensors.

    The controllers work nothing else while this window is open. Close it with **Escape** or the mouse. The window
    checks each button once you have pressed it. A stick drifts when it does not come back inside the small circle after you
    let go. **Rumble left**, **Rumble right** and **Light bar** try the motors and the light.
    The line above them says whether the app sent the rumble. If it was sent, and you feel nothing, try another
    controller. When that one rumbles, the first one's motor is faulty. A button or stick that does nothing here is
    the controller's fault, not the app's.

    The window names the model by the ID the controller gives:

    - a DualShock 4 v1 (CUH-ZCT1)
    - a DualShock 4 v2 (CUH-ZCT2)
    - a DualSense
    - a DualSense Edge

    For a Sony DualShock 4 or DualSense it also shows whether the controller is genuine or fake. It reads **Genuine
    DS4v1**, **Genuine DS4v2** or **Fake DS4**, for example. The verdict comes from the controller's firmware
    information, its build date and versions. It also comes from the calibration of its motion sensors, which fake
    controllers get wrong. A controller whose answers do not match is shown as fake. The check only reads from the
    controller.

The log is under the buttons, the newest line last. The symbol above it copies the log, with your personal details
masked.

When a console gets another address from the router, the next search finds it, and the app updates the address of
the registered console.

## Install

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\consoles\run.ps1
```

A release of the app is `win-consoles-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings and the registered consoles
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings and the registered consoles' keys
```

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-console-link\app`: the program, `Win-PS-Remote-Play.exe`.
- A Start-menu entry named Win PS Remote Play, in the BC250 Windows Suite folder, and a Desktop shortcut.

After `--purge`, a PS5 still lists the board under Link Device. Remove it there too.

Install it again to update. The program carries these parts:

- PyQt6 and cryptography
- the app's native core, written in Rust, with FFmpeg inside for the video and the sound
- SDL3, for the controllers in a stream
- pygame-ce, for the controllers in the window

From a checkout, searching, registering and **Test session** work without the native core and SDL3. **Test stream**
and **Stream** need the native core. [Development](#development) says how to build it.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-console-link\app\Win-PS-Remote-Play.exe"                      # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-console-link\app\Win-PS-Remote-Play.exe" --stream <console>   # one console's stream, full screen
& "$env:LOCALAPPDATA\bc250-windows-suite\win-console-link\app\Win-PS-Remote-Play.exe" --version            # the app's and core's version
```

`<console>` is the console's name, host ID or address. The window opens once. A second launch brings the open
window to the front.

## Files

- `%LOCALAPPDATA%\bc250-windows-suite\win-console-link\consoles.json`: the registered consoles, their keys and
  their stream settings. Anyone with these keys can start a session with your account on the console.
- `%LOCALAPPDATA%\bc250-windows-suite\win-console-link\history.json`: the games played through the app and their
  time (**History**). **Clear history** removes it.
- `%LOCALAPPDATA%\bc250-windows-suite\win-console-link\streams\`: a statistics file for each stream, one line per
  second. The app keeps the newest 20. They hold no account details, and the console's address only masked.
  [When it does not work](#when-it-does-not-work) says what a line shows.
- `%LOCALAPPDATA%\bc250-windows-suite\win-console-link\win-console-link.log`: the app's log. Your personal
  details are masked in it, and it has no console's name.
- `%APPDATA%\bc250-windows-suite\win-console-link.ini`: your account ID, the last address you searched and
  whether the window is full screen. The account ID only identifies the account. It gives no access to it.

## Privacy

Your PSN account ID, your PSN online ID and the consoles' addresses are personal details. They identify you and your
home network. The window masks them. The account ID shows only its last four characters, an address only its last
part (`•••.•••.•••.20`), the online ID nothing at all. That holds for the buttons, the lists and the log.

**Show personal details** in the settings (☰) shows them in full until you turn it off again, for example to correct the
account ID. The app starts with them masked every time. Whatever you copy from the log is
masked, even while the window shows the details in full. So a log you send with a question keeps them to yourself.
The consoles' names are not masked, for example PS4-728 or Living room PS5. Check them before you share a log if you
gave a console your own name.

What the app sends, and to whom:

- **To your consoles, on your own network:** the account ID once, when you register. After that it sends the keys
  from registration, to start a session, and the stream itself. The stream carries your controller's input and
  nothing else. During a stream the app also asks the console what it runs, for the history. That answer stays on
  the board.
- **To PlayStation (PSN), only with Find my account ID:** the one-time code from the sign-in, once, to read your
  account ID and online ID. The sign-in itself happens in your browser. The app never sees your password.
- **Nobody else.** The app has no statistics, no crash reports and no connection to anything but your consoles and,
  on that one button, PSN.

[Files](#files) lists what the app keeps. It does not keep the online ID. **Add to Steam** writes the console's name
into Steam's list of non-Steam games on the board. Nothing of it leaves the board.

## When it does not work

- **Search finds nothing:** check that Remote Play is on, and that the console is on or in rest mode with the two
  rest-mode switches on. Try **Search address** with the console's address. The console shows it under Settings >
  Network > Connection Status. The console answers on UDP port 9303 to 9319 of the board. A firewall on the board
  has to let these through.
- **Registration: no answer:** the PIN screen must be open on the console while you register. It is Link Device on a
  PS5 and Add Device on a PS4. The PIN is only valid for a few minutes.
- **The console was switched off completely:** Wake and the tests only reach a console that is on or in rest mode.
  For the board to reach it in rest mode, its rest-mode settings need two switches on. They are **Stay Connected to
  the Internet** and turning it on from the network, see [What you need](#what-you-need).
- **Remote Play is already in use:** another device has a session with the console. Close it there.
- **The console asks for the login passcode:** enter it with **Login passcode** on the Play page.
- **Test stream: no answer on the stream port:** the stream uses UDP port 9296 of the console, the network test
  port 9297. Test session working but Test stream not points to a firewall or router between the two that blocks
  them.
- **Test stream: the native core is not installed:** install the app again from its release. From a checkout, build
  the native core, see [Development](#development).
- **The controller does nothing in the stream:** try it in **Controller test** first. A button that does nothing
  there is the controller's fault. The log names each controller it found. When it names none, check that the
  controller is connected to the board and not to the console. Its light bar is on, and it has a cable or a
  Bluetooth pairing with the board. When the log says SDL3 is not there, install the app again from its release.
- **From Steam the controller has no touchpad or motion, or acts twice:** Steam gives a game it starts a virtual
  controller in place of the real one. The app reads the real one and leaves Steam's out while a real one is there.
  The log names the controllers it uses.
- **The PS button brings up Steam:** Steam reads the controllers too and comes to the front on the PS button. Turn
  off **Steam opens on the PS button** in the settings. That changes Steam's own setting **Guide
  Button Focus Steam**, under Settings > Controller > Show Advanced Settings. The app closes Steam for the change,
  after asking, and starts it again.
- **The sound stutters, or the picture or the controller lags:** every stream writes a statistics file, one line per
  second, in `%LOCALAPPDATA%\bc250-windows-suite\win-console-link\streams\`. The log names it when you start from
  the app. The newest file is the last stream. Each line shows:
    - the frames received and how evenly they came
    - the time to decode a frame
    - the pictures shown and skipped, and how old they were when drawn
    - how late the window ran
    - gaps in the sound, silence because its buffer ran empty
    - the controller's reads
    - how busy the processor and the app's threads were

    Send the file with a question. It shows which part falls behind, and when.
- **The stream ends with "Server shutting down" after you press PS:** the controller most likely connected to the
  console, not to the board. Connect it to the board (see [What you need](#what-you-need)).

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `consoles_link/` at the app root
- `native/`, the native core in Rust, with `native/ffmpeg/build.sh` for its FFmpeg
- `binaries.toml`, which pins the SDL3 download and its SHA-256
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

The stream needs the native core and SDL3. Build and fetch them once, in Git Bash at the repository's root:

```bash
PATH="$PWD/.venv-windows/Scripts:$PATH" bash tools/build_native.sh consoles --setup
.venv-windows/Scripts/python.exe tools/build_release.py --binaries consoles   # SDL3.dll
```

`--setup` installs what the build needs. In MSYS2 those are the MINGW64 compiler, make, pkg-config and nasm. For
Rust, it is the `stable-x86_64-pc-windows-gnu` toolchain. FFmpeg is then built once from its pinned sources, into
`%LOCALAPPDATA%\bc250-windows-suite\build\`. The module is built with maturin, and its wheel is installed in the
venv. Run the script again after a change to `native/`, without `--setup`.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\consoles\tests     # this app's tests only
```

The tests never reach a console or PSN. A fake console on localhost answers like a PS4 or PS5. The tests of the
stream skip when the native core is not built.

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

AGPL-3.0. The protocol code is ported from [chiaki-ng](https://github.com/streetpea/chiaki-ng), which is AGPL-3.0-only
with an OpenSSL exception. Those files keep that license. The app's own files are AGPL-3.0-or-later. The files marked
`SPDX-License-Identifier: AGPL-3.0-only` are modified from chiaki-ng's code, ported to Python and Rust. The code and its
tests call chiaki-ng "the reference". The native core links [FFmpeg](https://ffmpeg.org) (LGPL-2.1-or-later), built from
its own sources by `native/ffmpeg/build.sh` with only its LGPL parts. A release carries [SDL](https://libsdl.org) 3
(Zlib).
