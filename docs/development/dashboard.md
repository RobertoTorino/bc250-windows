<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-dashboard-outline:</span>

# Dashboard

The **Nexus Dashboard for Windows** opens every tool for working on the suite from one window. Its tiles start the
development apps of the checkout, each in a window of its own. Other tiles open the suite's tools. The **Test local
apps** tab starts the suite's own apps and its wiki from the checkout. The dashboard is in `dev/dash/` in the
repository.

Like every development app, the dashboard runs from the checkout it lives in. It takes Nexus's design and icon. It has
no releases of its own, so the portal never installs it. The portal's Development tab has one tile, **Development
Board**. It opens the dashboard. The tile needs the Start-menu entry that `dev\dash\install.ps1` writes.

The suite's own scripts stay in `tools/`, and the dashboard runs them there. A tile turns gray where it cannot run. Its
tooltip says why.

## Start it

Run these lines in PowerShell from the repository's root, with the checkout's venv (`.venv-windows`). [Set up and
test](index.md#set-up-and-test) says how to make the venv. The installer copies nothing. The Start-menu entry always
starts the app of the checkout you installed it from. After you move the checkout, install it again.

```powershell
dev\dash\run.ps1                                                                    # open it
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1                       # Start-menu entry and Desktop shortcut
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1 --no-desktop-shortcut # Start-menu entry only
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1 --uninstall           # remove them
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1 --uninstall --purge   # also remove the settings and logs
```

Run it as your own user. The installer refuses an administrator's window. Nothing goes in the registry. Then
double-click **Nexus Dashboard for Windows** on the Desktop to open the dashboard. Its Start-menu entry opens it too.
The dashboard keeps these files in the suite's folders:

| What | Where |
|---|---|
| The settings | `%APPDATA%\bc250-windows-suite\nexus-dashboard-windows.ini` |
| The logs and the shortcuts' icon | `%LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows\` |

`--uninstall` keeps the settings and the logs. `--uninstall --purge` removes them too.

You can open the dashboard again while it is open. The open window then closes and a new one opens. The app runs from
the checkout, so the new window has the code as it is now. The dashboard ends an open dashboard that does not answer
within 5 seconds.

### The other development apps

Each development app has its own `install.ps1`, with the same options. It adds a Start-menu entry and a Desktop
shortcut that start the app in the checkout. They run `tools/start.pyw`, so no terminal shows.

The installer needs the checkout's venv. When there is none, it first makes one with `tools\dev-venv.ps1`. That
downloads about 750 MB once. When that fails, it installs nothing. These are the lines for Nexus Release Tool:

```powershell
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1                       # Start-menu entry and Desktop shortcut
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1 --no-desktop-shortcut # Start-menu entry only
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1 --uninstall           # remove them
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1 --uninstall --purge   # also remove the settings
```

| App | Installer | The settings |
|---|---|---|
| Nexus Dependencies for Windows | `dev\deps\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-deps.ini` |
| Nexus Improvements for Windows | `dev\improvements\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-improvements.ini` |
| Nexus Installer Tests | `dev\itests\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-installer-tests.ini` |
| Nexus Release Tool | `dev\nrt\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-release-tool.ini` |
| Nexus Sound Lab | `dev\sounds\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-sound-lab.ini` |
| Nexus Remix Studio | `dev\studio\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-remix-studio.ini` |
| Nexus TTS | `dev\text\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-text-to-speech.ini` |
| Nexus Text Check for Windows | `dev\textcheck\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-text-check.ini` |
| Nexus Website for Windows | `dev\website\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-website.ini` |

The shortcuts' icon is in `%LOCALAPPDATA%\bc250-windows-suite\<app ID>\`. While Nexus Sound Lab is open, it keeps the
last sound it played in that folder too. Nexus TTS keeps its speech engine there. `--uninstall` keeps the settings and
that folder's other files. `--uninstall --purge` removes them too. The installer of Nexus Dependencies also adds its
[hourly check](#the-hourly-check) to your Startup folder. When nothing of an app is installed, `--uninstall` says so
and removes nothing.

## The window

The dashboard opens fullscreen and looks like the portal. Its colors stay Nexus's teal and silver. The icons and the
title have the portal's sizes. The tiles of a tab are all as high as the one that shows the most. A lower screen shows
the same view smaller, as the portal does.

The header holds the name and the checkout's last commit with its time. It has no icon. A development app has no
version. The line under the title says what the open tab is for. The buttons to minimize and to close the window are at
the top right.

Two tabs sit under the header:

- **Development** holds the tiles below
- **Test local apps** holds the suite's apps from the checkout ([below](#test-local-apps))

Under the tabs, a box answers each click. It says which app started and where its log is, or why a tile is off.

The keyboard and a controller work the dashboard as they work the portal. The line at the bottom names the keys.

| Key | Controller | What it does |
|---|---|---|
| Arrow keys | D-pad or left stick | Move to the nearest tile or button |
| Enter | A | Open the tile with the focus |
| Page Up and Page Down, or Q and E | LB and RB | Open the other tab |
| Esc | B | Close the dashboard |
| Menu key, or a right click | | Open the tile's menu |

A tile's menu has two entries. **Open** does what a click does. **Shortcut to Desktop** puts a development app's icon
on the Desktop. The app's own `install.ps1` makes the same shortcut. It starts the app from the checkout, without a
terminal.

The entry is gray in these cases, and its tooltip says why:

- for a tool that opens inside the dashboard
- for an app under **Test local apps**
- for a development app without a `run.ps1`
- for a shortcut that is on the Desktop already

The first tiles are the development apps of the checkout. A tile leaves "Nexus" and "for Windows" out of the name,
because its icon says Nexus already. Nexus Website for Windows shows as Website. A click starts the app with its
`run.ps1`. The app opens in a window of its own, which keeps running when the dashboard closes. An app without a
`run.ps1` has its tile off, and its tooltip says so.

| Tile | What it opens |
|---|---|
| **Nexus Release Tool** | Works on a release's versions, CHANGELOG entries, pins, portal bump and board checks ([Releases](releases.md)). |
| **Nexus Dependencies for Windows** | Shows the suite's Python packages and tools on this machine, and what is missing or outdated, with **Fix** for it ([below](#deps)). |
| **Nexus Improvements for Windows** | Keeps the issues of the suite's apps. It shows the open ones, the done ones and what another suite still needs ([below](#improvements)). |
| **Nexus Installer Tests** | Runs the suite's installer tests, one at a time ([below](#installer-tests)). |
| **Nexus Website for Windows** | Writes an article that presents the portal and its apps, as a web page to share ([below](#website)). |
| **Nexus Remix Studio** | Mixes a voice with a synthesized background and saves the result ([below](#remix-studio)). |
| **Nexus Sound Lab** | Makes short sound effects for the suite's windows with sliders ([below](#sound-lab)). |
| **Nexus TTS** | Speaks an English text in a natural voice and saves it as a sound file ([below](#nexus-tts)). |
| **Nexus Text Check for Windows** | Runs the suite's text check. It lists the files, the worst first, and each file's problems ([below](#text-check)). |

The other tiles work on the suite:

| Tile | What it opens |
|---|---|
| **Convert icons** | Makes a category's icons from your images ([below](#convert-icons)). |
| **Portal video tour** | Records the portal's tour ([below](#video-tours)). |
| **Apps video tour** | Records a short tour of each app you check ([below](#video-tours)). |

## Test local apps

**Test local apps** lets you try a change to the suite's apps before its release. The tab shows the suite's portal
first, then every app window of the suite in the checkout. Each has a tile with its version under the name. A click
starts that app from the checkout. The apps start as `python -m <package>` with the checkout's venv and its `core`.
`run.ps1` starts a development app the same way.

When the portal is already open, the dashboard warns you and starts nothing. A second portal never opens. A new start
only brings the open window to the front. So close the open portal first.

An app that changes how the board runs has an orange **!** on its icon. It asks first, as in the portal. Started from
the checkout, it uses the scripts in the checkout.

Each app writes its output to `%LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows\local\<package>.log`. When an
app stops with an error, the end of its log shows below. The apps keep running when you close the dashboard. Click the
round **i** beside **Wiki on the network** to read about the tab in the window.

The last icon is the wiki, **BC250 Windows Suite wiki (local)**. It serves the wiki from the checkout with
`mkdocs serve`, which the development venv has. The wiki opens in the browser at
`http://127.0.0.1:8765/bc250-windows/`, with its design panel open. It rebuilds on every save. Its log is
`mkdocs-root-local.log` in the same folder as the apps' logs. When the wiki is already running, a click only opens the
page again.

Like the apps, the wiki keeps running when you close the dashboard. The dashboard has no button to stop it. This
PowerShell line stops it:

```powershell
Get-CimInstance Win32_Process | Where-Object CommandLine -like '*mkdocs serve*' | ForEach-Object { Stop-Process -Id $_.ProcessId }
```

A wiki started before the checkout changed can still show the old setup. That happens after a pull, or after a change
to `mkdocs.yml` or the design panel. Then stop the wiki and click its icon again.

Check **Wiki on the network** to open the wiki on a handheld, a laptop or the TV too. The icon then serves the wiki on
every address of the computer, at port 8785. The addresses for those devices show below once the wiki has started. The
computer's firewall has to let them in.

## Video tours

The tours show the real windows of the checkout as it is now. The recording runs offscreen, so you see nothing of it on
the screen. The videos go to your Videos folder, even when you moved that folder. Music plays under them and fades out
over the last two seconds. For a video without sound, uncheck **Music under the video, faded out over the last two
seconds**.

**Size** is 1080p (1920 × 1080) by default. The copy on the wiki is always 1280 × 720. Choose 2160p (4K, 3840 × 2160)
for YouTube. YouTube shows a 4K upload far sharper than a 1080p one. A 4K video is the same tour, drawn at twice the
scale, so the text stays crisp. It takes about four times as long to record. Its name has `-2160p` before `.mp4`. 1440p
is the size between the two.

A recording runs in the background, without a window, and its output shows in the dialog. **Stop** ends it with
everything it started. **Play** opens the video in your video player.

In **Portal video tour**, **Play** opens the newest video there is, even one you recorded another time. **Open folder**
opens the folder that video is in. [Nexus Release Tool](releases.md) records only the wiki's copy, so after a release
that folder is `docs/videos` in the checkout.

**Portal video tour** records the portal's tour. With the voice, it runs about six minutes. The video is
`win-portal-tour-v<portal version>.mp4`. These two boxes are also checked when the dialog opens:

- **A voice reads the captions out, with Nexus TTS's speech engine**. Uncheck it for a tour without the voice. [Nexus
  Dependencies](#deps) shows whether the speech engine is set up.
- **Also write the copy on the wiki's Portal Tour page**. It writes `docs/videos/portal-tour.mp4` and its poster in the
  checkout. You review and commit them. Uncheck it for a video that is not for the wiki.

**Apps video tour** records a tour of each app you check. It lists every app of the suite, even one that
`portal\apps.toml` does not list yet. An app with two programs has a row for each program.

1. Check the apps. **All** checks them all and **None** unchecks them.
2. Set the **Length**. It is 40 seconds by default.
3. Choose **Record**. Each tour takes a few seconds to record.

An app's video is `win-<app>-tour-v<version>.mp4`. Double-click an app to play its video. What an app reads from this
computer is real, so watch a video before you publish it.

An app's tour starts the app in a temporary home folder. Its `%USERPROFILE%`, `%LOCALAPPDATA%`, `%APPDATA%` and
`%TEMP%` are folders in it. Its settings are `.ini` files there. They never go in the registry. The tour refuses to run
in an administrator's window. It also refuses every request of the app for an administrator.

The dialogs run `tools/record-tour.sh` and `tools/record-app-tour.sh` with the checkout's `.venv-windows`. The scripts
run in Git Bash, which comes with Git for Windows. The dialogs find it through `git`. They never use the `bash` on the
`PATH`, as that is often WSL's. They need ffmpeg on the `PATH` (`winget install --id Gyan.FFmpeg`). You can also run
the same scripts in Git Bash by hand. [The wiki's pictures and tours](index.md#the-wikis-pictures-and-tours) says how.
The music under every tour is in `tools/sounds/`.

## Convert icons

The **Convert icons** tile makes a category's icons from your images. Every app in a category shares the category's
icon. The icon is in `icons/<category>/` at 1024, 512, 256 and 128 px. You give one image for every size, or an image
for a single size. Images must be square.

The tool scales your images and saves them as WebP, named after the category. Only the 128 px icon is a PNG. Then the
tool copies them to every app of the category, the portal's tiles and the wiki. `icons/categories.toml` says which.

The dialog shows the current icons of the chosen category. **Convert and copy to the apps** runs `tools/sync_icons.py`,
and its output shows in the dialog. The icons and their copies change in the checkout, for you to review and commit.

## Installer tests

**Nexus Installer Tests** (`dev/itests/`) runs the suite's installer tests, one at a time. Check the tests and choose
**Run selected**, or choose **Run all**. Their live output shows on the right. Each test's result shows at the end of
its row. **Stop** ends the test that runs and skips the rest. The tests are `tools/installer-tests/*.ps1`. They run in
Windows PowerShell, as CI's `installers` job runs them.

Most tests install an app the way its installer does on a computer. Then they remove the app again. An app with
releases is installed from a release folder, and a development app from the checkout. This happens in a temporary
folder, so it touches nothing of yours.

Each test uses a fixed folder in `%TEMP%`. So never run the same test twice at once. The app's window runs one test at
a time, but nothing else prevents a second run.

`dev\itests\run.ps1` starts the app on its own. `dev\itests\install.ps1` adds it to the Start menu, as [The other
development apps](#the-other-development-apps) describes.

## Sound Lab

With **Nexus Sound Lab** (`dev/sounds/`) you make and try the short sound effects a window plays. An example is the
tick when the controller moves the focus in the portal.

Choose a **Preset** to start from: Tick, High tick, Blip, Thock, Click, Select, Back, Error or Tick after silence. Then
choose a **Waveform** out of sine, triangle, square, saw and noise. Shape the sound with the sliders:

- the pitch at the start and at the end of a tone, which make a sweep when they differ
- the length of a tone
- the attack, the rise to full volume
- the decay, how fast the sound dies away per second
- the number of tones
- the interval between the tones in semitones, where two tones a fifth apart make a blip
- the noise over the tone
- the decay of the noise
- the silence before the sound
- the volume, its peak

The window draws the sound beside the sliders. The sound plays each time you let go of a slider, and with **Play**.
After any change of the sound, the **Preset** box says Custom.

The sound also plays when the focus moves between the buttons of **Try it**, as in a window while you navigate. Move
the focus with Tab, the arrow keys or a controller's d-pad. The controller's A plays the sound again.

**Save as WAV…** writes the sound as 16-bit mono at 44.1 kHz. Save it in the portal's sounds folder,
`portal/bc250_portal/sounds/`. The portal plays a sound there by its file name. The app remembers the last sound, the
preset and the save folder.

**Keep the audio link awake**, on by default, plays a silent loop while the window is open. Without it, a short sound
can stay silent on a TV. The audio output pauses when nothing plays. An HDMI TV mutes a moment after the stream stops.
It needs time to unmute when the stream starts again. So a 50 ms tick is over before you hear it.

The preset Tick after silence shows the same from the other side. It plays silence first, then the tick. With the link
asleep, only the tick of this preset comes through. A window that plays such sounds needs the same loop while it is
open. `dev\sounds\run.ps1` starts the app on its own, and the dashboard's tile uses that script. Its settings are
`%APPDATA%\bc250-windows-suite\nexus-sound-lab.ini`. `dev\sounds\install.ps1` adds the app to the Start menu, as [The
other development apps](#the-other-development-apps) describes.

## Nexus TTS

**Nexus TTS** speaks an English text in a natural voice and saves the speech as a sound file. Use it for a video's
voice-over or a spoken note. The voices run on the machine itself, and nothing of your text leaves it. The app is in
`dev/text/`.

Type or paste the text, choose a **Voice** and a **Speed**, and click **Speak**. Ctrl+Enter does the same. The first
sentence plays while the app makes the next ones. An empty line in the text gives a longer pause. **Stop** ends the
speech, and so does Esc.

- **Voice** lists the 15 English female voices of the Kokoro model. Each one shows whether it is American or British.
  The list opens on Heart. The app does not offer the model's male voices or its voices in other languages.
- **Speed** goes from 0.50 to 2.00. At 1.00 the voice speaks at its own pace. The app opens on 0.85.
- **Save as…** writes the speech as an Ogg Vorbis, MP3, FLAC or WAV file, at 24 kHz mono. The file's suffix sets the
  format. You do not have to click **Speak** first. The app saves a text you just heard as you heard it.

The text must be English. The app does not speak a text with letters of another script, such as Cyrillic or Chinese. It
says so in the status line. It cannot tell another language in Latin letters from English. It reads such a text with
English sounds.

The app remembers the text, the voice, the speed, the save folder and the format.

### The speech engine

The speech engine is the program that makes the speech. The repository does not hold it, so the app downloads it once.
The first time, the window shows **Set up the speech engine** in place of the text. Click it, and the window shows each
step. The download is about 350 MB, and it goes to `%LOCALAPPDATA%\bc250-windows-suite\nexus-text-to-speech\`. After
that, the window opens on the text.

The setup needs one of these:

- [uv](https://docs.astral.sh/uv/), which brings the right Python by itself. Install it with
  `winget install --id astral-sh.uv`.
- A Python from 3.10 to 3.13 that the `py` launcher knows, such as one from
  `winget install --id Python.Python.3.13 --scope user`

The engine has its own Python because onnxruntime, one of its packages, has no build for the Python of the checkout's
venv. It also needs Microsoft's Visual C++ runtime, which a fresh Windows does not have. The setup puts that in the
engine's own folder, and does not change Windows. The app checks each model file against its SHA-256 before it keeps
the file.

When a step fails, the window says so. Click **Set up the speech engine** again to retry.

The app uses the half-precision model, `kokoro-v1.0.fp16.onnx`, a file of 164 MB. On a BC-250 it makes speech about
three times faster than the voice speaks it. The model is as fast as the full one, at half the download. The engine
starts with the window and stays, so the model loads once. When the engine stops by itself, the window says so.
**Speak** starts it again. The engine's own messages are in the app's log. The dashboard names that log when it starts
the app.

`dev\text\run.ps1` starts the app without the dashboard. `dev\text\install.ps1` adds it to the Start menu, as [The
other development apps](#the-other-development-apps) describes. To remove the speech engine, delete its folder.
`dev\text\install.ps1 --uninstall --purge` removes it too, with the app's shortcuts and settings.

## Remix Studio

**Nexus Remix Studio** mixes a voice with a synthesized background and saves the result as a sound file. Use it to put
a soft pad under a voice-over. The app makes everything on the machine itself. The app is in `dev/studio/`.

The window has three parts, from top to bottom.

### Voice

- **Open a sound file…** takes a WAV, Ogg Vorbis, FLAC or MP3 file as the voice.
- **From a text…** opens a small window. Type an English text, choose a voice and a speed, and click **Make the
  voice**. [Nexus TTS](#nexus-tts) speaks it, so set up its speech engine first.
- **Remove** takes the voice out. The mix is then the background alone.
- **Remove silence** cuts the silence at the start and the end of the voice. A pause inside the voice stays.
- **Save a copy…** writes the voice alone, as it is now, as an Ogg Vorbis, MP3, FLAC or WAV file.

The window draws the voice below the buttons.

**Silence below** sets what counts as silence, from -60 dB to -20 dB. The app opens with -40 dB. A higher level cuts
further into a soft start or end. Choose -20 dB to cut a slow fade-in up to the first loud sound. The status line says
how much the app removed.

**Remove silence** changes only the voice in the window. The sound file stays as it is. Open the file again to get the
whole voice back. To trim a sound file, open it, click **Remove silence** and then **Save a copy…**. The copy gets a
name of its own, because the app never writes over the voice's file.

### Background

The background is a sustained sound, such as a pad or a drone. The app makes it itself.

- **Preset** is a sound to start from. You choose from Warm pad, Soft strings, Drone, Glass, Choir and Dark. The box
  says Custom once you change a control.
- **Key**, **Octave** and **Chord** set the notes that sound together.
- **Tone** goes from dark and soft to bright.
- **Movement** sets how much the sound drifts and swells over time. With the slider at 0, the sound stands still.
- **Space** is the reverb, from a dry sound to a large hall.

**Try background** plays 12 seconds of the background alone.

### Mix

- **Voice volume** and **Background volume** set how loud each track is. The app opens with the background at 40 %, so
  the voice stays clear.
- **Lead-in** is how long the background plays before the voice starts.
- **Tail** is how long the background goes on after the voice.
- **Fade** is the background's fade in at the start and its fade out at the end.
- **Length** is how long the mix lasts. Without a voice you set it freely, from 5 to 600 seconds. With a voice, it is
  the lead-in, the voice and the tail together. Moving it then changes the tail.

The pills at the top work on the mix. **Play** makes the mix and plays it. Ctrl+Enter does the same. **Stop** ends it,
and so does Esc. The window draws the mix below the sliders, with its length. A minute of mix takes about five seconds
to make.

**Save as…** writes the mix as an Ogg Vorbis, MP3, FLAC or WAV file, at 48 kHz stereo. The file's suffix sets the
format. You do not have to click **Play** first. The app saves a mix you just heard as you heard it. The same settings
always give the same sound.

**Reset** puts the background and the mix back on the values the app starts with. The voice stays.

When both tracks together are too loud for the file, the app turns the whole mix down. It says by how much under the
drawing. So nothing clips.

The app remembers the voice file, the silence level, the background, the mix, the save folder and the format.

`dev\studio\run.ps1` starts the app without the dashboard. `dev\studio\install.ps1` adds it to the Start menu, as [The
other development apps](#the-other-development-apps) describes.

## Dependencies {#deps}

**Nexus Dependencies for Windows** (`dev/deps/`) shows what the suite's apps need on this machine. It also shows what
is missing or outdated. It lists the Python packages and external tools that the suite's apps use. For each one, it
shows which apps and features use it. It also shows whether it is missing or needs an update. **Fix** installs a
missing tool and the machine's updates.

On top, it shows the updates of the development machine:

- what winget can upgrade
- Rust, when rustup is installed
- the development venv (`.venv-windows`)

It runs from the checkout, like every development app. Its catalog of the suite is
`dev/deps/nexus_deps/catalogs/bc250-windows.toml`. The catalog lists the programs that the portal, the apps and core
run on Windows. Every app carries core, so core's programs count while any app is installed.

The catalog also lists what recording the [Portal Tour](#video-tours) needs, under **Portal Tour recording**:

- ffmpeg
- the speech engine of [Nexus TTS](#nexus-tts)

The recording needs both while the checkout has `tools/record-tour.sh`. A missing speech engine shows as **Missing**.
Set it up with **Set up the speech engine** in Nexus TTS. Its launcher in the catalog is
`%CHECKOUT%/tools/record-tour.sh`, a file of the checkout.

The apps find a program that is not on the `PATH` in other places. The catalog names them, and the check looks there
too:

- `probe = "app-paths"` reads the App Paths entry of the program's file name in the registry
- `probe = "steam"` looks in the folder that Steam's own registry key names
- `locations` name a file, and may use `%SystemRoot%` and other variables of Windows
- `every = true` finds the tool only when every one of its `locations` is there. A `*` in a file name matches any end.
  The speech engine counts only with its Python, its three packages and the two files of its voice model.

Nexus Dependencies only reads the registry.

```powershell
dev\deps\run.ps1                    # open it
dev\deps\run.ps1 --fix              # open it and offer Fix as soon as the check is done
dev\deps\run.ps1 --hourly           # no window: the hourly check in the background
dev\deps\run.ps1 --sync-upstreams   # the list of firmware and emulators in line with the apps again
```

`dev\deps\install.ps1` adds the app to the Start menu, as [The other development apps](#the-other-development-apps)
describes.

**The machine's updates** come first, under **System**, with a card per source the machine has. Each card shows what is
newer, as installed → new.

Nexus Dependencies asks every source at the same time. It also asks for the firmware, the emulators and each pinned
release then. A card shows as soon as its own answer is in. A slow source holds back only its own card. **Updates** in
the header shows … until it finds an update. With none, it waits for every answer.

| Card | Asked with | Update runs |
|---|---|---|
| winget | `winget upgrade`, in English whatever the language of Windows | `winget upgrade` of the checked packages |
| Rust | `rustup check` (the toolchains and rustup) | `rustup update` |
| Python venv (.venv-windows) | `pip list --outdated` and a dry run of `requirements-dev.txt` | `pip install --upgrade` of the outdated packages within `requirements-dev.txt` |

**Update** on a card asks first with its command. Then it runs the command in a window with its output. **Fix** runs
every card's command, after it installs the missing tools. A source whose tool is missing has no card. When a
check fails, for example offline, the card says why.

The winget card lists each package by its winget ID. It lists only the programs the suite uses. Those are:

- the tools in the catalog with a winget package
- the tools of [The development machine](index.md#the-development-machine)
- Python

The machine's other programs stay out, and `winget upgrade` lists them all. Windows asks for an administrator for each
package installed for all users. To keep a package where it is, run `winget pin add --id <id>`. A package that winget
keeps pinned stays out.

The venv card lists the packages that `requirements-dev.txt` holds back, such as MkDocs below 2. No Update installs
those. The card also lists the packages missing from the venv. A venv has its packages for one version of Python. After
a new Python install, the venv can run a newer Python without its packages. The card then says so.

**Updates** in the header counts the updates. It also counts those of the firmware, the emulators and the pinned
releases below.

The **i** beside each card's name says what its Update does. It also says how to handle what goes wrong. Examples are
going back to the version before, or keeping one package where it is. The card itself says what needs care, in orange:

- a new **major** version, marked on its row, because it can change how a tool behaves
- a venv that runs a newer Python without its packages

An update that a click should not install has no **Update** button. Its card shows **By hand**.

**Firmware** follows. This is the firmware the suite's apps work with. Each card shows the latest version. Its **i**
says how to handle it. Nexus Dependencies installs none of it.

| Card | Asked | What an update means |
|---|---|---|
| DualSense firmware (and the Edge's) | Sony's firmware list | A new version since the last look. Connect the controller with a USB cable and update it in Win Controller Manager. |
| PS4 system software | Sony's PS4 update list | A new version since the last look. Update it on the console. |
| PS5 system software | Sony's PS5 system software page | A new version since the last look. Update it on the console. |
| PlayStation Portal | Sony's PlayStation Portal system software page | A new version since the last look. The Portal updates itself when it is online. |
| Webcam firmware | The firmware file Win Webcam Manager downloads, at its pinned commit and on the repository's default branch | At the pinned commit, the file is gone or has another SHA-256. Or it changed on the default branch. A new pin comes with a release of Win Webcam Manager. |

Each new version from Sony is news once. The first look learns the versions, and a later one shows what changed.

Each card's i links to Sony's pages for it. For the controllers, these are Sony's steps to update them on a PC.

**Emulators** follow. An emulator manager installs the build we tested it with on a board. Only Win shadPS4 Manager
installs the newest nightly. Each card shows the tested build and the latest release on GitHub.

| Card | Asked | What an update means |
|---|---|---|
| shadPS4 | the latest nightly on GitHub, and the latest stable release beside it | A newer nightly. **Install** in the manager puts it in. |
| PCSX2 | the latest nightly on GitHub, and the latest stable release beside it | A newer nightly. It comes with a release of the manager, after a test on a board. |
| PPSSPP | the latest stable release on GitHub | A newer release. It comes with a release of the manager, after a test on a board. |
| RPCS3 | the latest stable release on GitHub, and the latest Windows build beside it | A newer version number. It comes with a release of the manager, after a test on a board. |
| Vita3K | the latest build on GitHub | It publishes builds only, with no stable releases. A newer build comes with a release of the manager, after a test on a board. |
| Xenia, KytyPS5 | the latest build on GitHub | They publish builds only, with no stable releases. A newer build comes with a release of the manager, after a test on a board. |

For some emulators, the table names a second release beside the first. The card only shows that one. It never marks the
card as newer.

Nexus Dependencies installs no emulator. A card shows a newer build until the manager's pin in this checkout is on it.
Each card's **i** links to the release on GitHub.

A card with a newer build has a **Move pin** button. It runs `tools/move_pin.py` for that emulator, after the same
question as **Fix**. The tool writes the newest build into the app's `emulator.py` in this checkout. It also adds the
entry to the app's CHANGELOG. **Fix** and the hourly reminder never move a pin. Afterward, run the app's tests and try
the build on a board. [Upstream releases an app pins or follows](index.md#upstream-releases-an-app-pins-or-follows)
describes the tool.

GitHub answers 60 requests an hour without a sign-in. Signed in with `gh auth login`, it answers 5,000. Nexus
Dependencies sends the token of that sign-in to GitHub's API only and stores none of it.

The list is `dev/deps/nexus_deps/catalogs/upstreams.json`. Most of it is written by hand.
`dev\deps\run.ps1 --sync-upstreams` fills in the rest:

- the names and launchers of the apps, from the portal's `apps.toml`
- an emulator's repository and tested build, from its manager's `emulator.py`

Run it after you rename an app or change a pin. CI fails until the list is in line.

**Pinned releases** follow. These are the other releases the apps pin. Nexus Dependencies reads each pin from the app's
own file in the checkout. Then it asks the upstream, where the release comes from. The code is
`dev/deps/nexus_deps/pins.py`.

| Card | Asked | What moved means |
|---|---|---|
| Emulator downloads, under Emulators | Xenia's, PCSX2's, PPSSPP's, RPCS3's, Vita3K's and KytyPS5's pinned releases and shadPS4's newest nightly on GitHub | A pinned file is gone or has another SHA-256. Or the nightly lacks the Windows SDL zip with a SHA-256. |
| HelixSR | The latest stable release on GitHub | A newer release than the one we checked Win Upscaler Manager with, or a new major version it does not offer |
| FFmpeg | FFmpeg's release tags on GitHub | A newer release on the branch Win PS Remote Play builds. The card's i names a newer branch. |
| speedtest CLI | Ookla's Homebrew formula | A newer release than Win Quickfix installs |

A card that moved shows **By hand**, with a row per thing that moved, as pinned → new. Its **i** says what to do for
each and where the pin is. Nexus Dependencies installs and changes nothing here, except for the speedtest CLI. Its card
has an **Update** button. After a question, it puts the new release in Win Quickfix's script in this checkout. It also
replaces the `speedtest.exe` that Win Quickfix installed on this computer. A new pin comes with a release of the
app, after a try on a board. An app that is not in the checkout has no card. [Upstream releases an app pins or
follows](index.md#upstream-releases-an-app-pins-or-follows) describes each pin.

**Python packages** follow. Nexus Dependencies checks them where each app runs. It finds every installed app by its
launcher. Each app's program carries its own Python packages. `THIRD-PARTY-NOTICES.txt` beside the program names each
one with its version, and Nexus Dependencies reads them there.

A card shows the version in each installed app, and whether it meets the app's requirement. It also shows the latest
version on PyPI. A package that no installed app uses shows as **Not needed**.

A card whose latest version on PyPI is above an app's cap has a **Move cap** button. The cap is the upper bound in the
app's requirement, such as `<52` in `cryptography>=42,<52`. The button runs `tools/move_requirement.py` for that
package, after the same question as **Fix**. The tool raises the caps in the apps' requirements and in the catalog of
Nexus Dependencies, in this checkout. It also adds the entry to each app's CHANGELOG. Then it runs the tests of what
changed. A failing test shows in the window. **Fix** never moves a cap. Afterward, try the apps with the new version on
a board. [Upstream releases an app pins or follows](index.md#upstream-releases-an-app-pins-or-follows) describes the
tool.

Nexus Dependencies also looks up each installed version in [OSV.dev](https://osv.dev). That database collects the
GitHub, PyPA and NVD advisories:

- A green **✓ CVE** means no known vulnerability.
- A red **✗ CVE** lists each vulnerability by its CVE ID, with the release that fixes it. Each CVE ID links to [Snyk's
  vulnerability database](https://security.snyk.io/).
- **CVE ?** means the check could not run. There is no network, or no installed app has the package.

**External tools** come last. Nexus Dependencies looks for them where the apps look:

- on the `PATH`
- in the App Paths entry of the registry, with `probe = "app-paths"`
- in Steam's folder, with `probe = "steam"`
- at the `locations` the catalog names

Each app on the card says (required) or (optional). An app needs a required tool. It uses an optional tool when it is
there. The links open the app's chapter in the wiki. Some tools work only with an administrator's rights. Their cards
say **Needs an administrator.** Windows asks before such a tool runs. Where a tool has two forms, one is enough.

### Fix

**Fix** sits beside **Refresh**, which runs the check again. **Fix** is on when it can fix something, and its tooltip
says what. A click lists every command it will run and asks first. **No** changes nothing. **Yes** runs the commands
one after the other, in a window that shows their output. It stops at the first that fails. The check runs again as
soon as the commands end. The window still shows their output then.

- Fix never changes the packages an app's program carries. A package with **Missing**, **Wrong version** or **Needs
  update** comes with a release of the app. The card's advice names the version that release needs.
- The machine's updates come after the missing tools. Fix runs each card's **Update** command, described above.
- Fix installs a missing tool that an installed app **needs** with winget, when the catalog names its winget package.
  Otherwise, the question names the tool, and the app's chapter says how to install it.
- Fix leaves optional tools out, because the apps work without them. Their card names the winget command, where the
  catalog has one.

The catalog names a tool's winget package with `winget`, such as `winget = "Valve.Steam"`.

### The hourly check

The hourly check tells you when something needs you, even with the window closed. `dev\deps\install.ps1` puts a
shortcut in your Startup folder. It starts the check without a window when you sign in. The check runs two minutes
later, then every hour. It names any of these:

- the machine's updates, with the number per source
- the firmware with news, each piece of news once
- each newer build of an emulator and each moved pin, once
- Python packages missing or to update
- tools an installed app needs

The message comes from an icon in the notification area. A click opens the window. When Fix can help, the window asks
to fix it, with the same question as the button. When all is well, the check says nothing and shows no icon.
`install.ps1 --uninstall` removes the shortcut. Only one check runs per user, even when you start it more than once.

### What the statuses mean

Each card has one status, the most urgent that applies. The boxes at the top count them.

| Status | For | Meaning |
|---|---|---|
| **Up to date** | package | Installed where the apps need it, at PyPI's latest version, no known vulnerability. |
| **Update available** | package | PyPI has a newer version. Nothing is wrong. Newer versions come with an app release, after a test. Fix leaves it. |
| **Needs update** | package | An installed app needs a newer version, or a newer release fixes a known vulnerability. A release of the app brings it. |
| **Vulnerable** | package | An installed version has a known vulnerability that no release fixes yet. |
| **Wrong version** | package | An installed version does not meet an app's requirement. A release of the app brings one that does. |
| **Missing** | package | The program of an installed app that uses it does not have it. A release of the app brings it. |
| **Missing** | tool | Not found, and an installed app needs it. Fix installs it with winget when the catalog names its package. Otherwise, install it by hand. |
| **Not installed** | tool | Not found, but the installed apps only use it when it is there. |
| **Available** | tool | Found. The card shows where, and the version where the check can read one. |
| **Not needed** | both | No installed app uses it. |
| **Check failed** | package | The check could not reach PyPI (no network). |

The check of the Python packages sends their names to PyPI. It sends their names and versions to OSV.dev. It sends
nothing else.

## Website

**Nexus Website for Windows** (`dev/website/`) writes the suite's website. Its pages have one menu bar:

- **Home**, `index.html`, is the article that presents the portal and every app in it.
- **Scores**, `scores.html`, shows the board's 3DMark score next to well-known graphics cards, and our own driver
  tests. The page is there only once we measured every number on it.
- **Driver trends**, `trend.html`, shows how the benchmark games run on each newer GPU driver.
- **h-12/21/2026** is the newest benchmark report in `dev/website/results/`, with the menu bar on top. The report names
  its own tab, in the `tab` line of its head. This one compares Windows with Bazzite, once.

The menu bar also links the wiki and GitHub. All pages have the look of the benchmark report. That is near-black with
the font Saira, Bazzite's orange and Windows' blue.

The article covers only the portal and its apps, never the development apps. It has these parts:

- a hero with the short lines of **Slogan**, the headline, the Nagi logo and the buttons
- the run lines of the newest benchmark report under the buttons, with its caption and a link to it
- a card with the newest report's frame rates, which links the report
- a card with the trend, which links its page
- the board's numbers, when `copy.md` has them
- the lines of **Ecosystem**, with the note of the asterisk
- the portal, with a picture of its Settings page
- each category with a picture of its tab and a card per app
- **And more...**, the small touches of the portal and the apps
- **Changes the board**, a part about the apps that change how the board runs
- the Portal Tour, the four steps to get it, and the links
- the license and the disclaimer from the suite's README
- the part about the website and its design from `copy.md`
- the notes on the board's numbers

You write the words in `copy.md`. In its **Headline** part, each line is a line on the page. Words between `**` show in
Bazzite's orange. Words between single `*` show in Windows' blue.

The board's numbers come from the **Specs** part of `copy.md`. Each line is a number, a space and its label. A label
that ends in `*` or `**` gets a small mark. Its note under **Spec notes** starts with the same mark. The notes show at
the bottom of the page.

The links go to the latest release, the wiki, the Portal Tour and the repository on GitHub. **Watch the tour** and the
video's picture play the video itself. Only the footer's link opens the Portal Tour page. Each app's card opens its
chapter of the wiki. An app that changes the board carries **Changes the board** on its card, in the portal's orange.

Win GPU Driver's card is the first of its category and two cards high. It shows the Nagi logo. The line under the
headline shows the logo too. The logo and its license come from `apps/driver/images/`.

The article keeps up with the suite by itself. The apps, their order, their categories and their marks come from
`portal/apps.toml`. The words come from `dev/website/nexus_website/copy.md`, with a line for each category and each
app.

The window lists every app of the portal with its line. **Apps with a line** turns red when an app has none. The app's
tests fail then too. The pencil after the line under the table opens `copy.md` in your text editor. Write the new line
there, then click the round symbol to read it again.

The pictures of the portal are stills of the real portal from this checkout, in `dev/website/images/shots/`.
`tools/portal_shots.py` takes them offscreen, the way `tools/portal_tour.py` records the Portal Tour. **Screenshots**
shows whether they are **Current**. It says **Out of date** when the portal changed since. Then the **Screenshots**
pill takes them again. For the hero's background, put a picture named `hero.webp` in the app's `images` folder. Without
one, the hero has the report's blue glow.

The page **Driver trends** is a template. Everything on it comes from `dev/website/results/trend.json`. A new benchmark
is one more version at the end of `versions`. The page puts it on top by itself.

Each version has a `name`, a `date` and its `games`. Each game has its `fps` and `low`, the 1% low. You can add these:

- `start` marks the version that is 100%. Without it, the oldest one is.
- `with` is the second half of the name, in blue.
- `short` is the name in the graphs.
- `note` is a sentence for the foot of the page.

The page shows these parts:

- the newest version on top, with three boxes, a graph per game and a bar per game
- the versions before it, the newest first
- the average of all games, only for the versions measured in every game

The page shows at most 11 versions. Those are the start and the 10 newest of the others.

`slogan` holds the short lines above the title. `next` is the line in the blue box. `lines` holds the runs drawn under
the title, with their game and version. Each run is a list of its frame rate in every second. `seconds()` in `trend.py`
reads that list from the files Shadow of the Tomb Raider writes.

The page **Scores** is a template too. Everything on it comes from `dev/website/results/scores.json`:

- `mark` holds the 3DMark test:
    - `runs` has the board's own scores, and the page shows their average.
    - `cards` has the other graphics cards. Each has the middle score of all users.
    - `read` is the date we read those scores.
- `scenes` holds the scenes of Win Game Benchmark's driver test. `start` is the frame rate that is 100%, and `fps` is
  the newest one. Without `fps`, the start is the newest.
- `shader_ms` is how long the driver takes to translate one new shader.
- `geekbench` holds Geekbench's part. `start` has the board's total score of each run, and their average is 100%.
  `points` has those of the newest driver. Each of its `parts`, the tests, has a `start` and `points` too, in the same
  order of runs.

Every benchmark runs six times. The first run warms up and does not count, so it is not in the file. The other five are
in it. The page shows their average, with the lowest and the highest beside it.

The page and its link in the menu bar show up by themselves. That needs five runs in `runs`, a `start` in every scene
and `shader_ms`. Geekbench's part does not hold up the page. It shows up when its total and every test have five runs.
The pictures of the scenes are in `dev/website/images/scenes/`.

The page draws Geekbench's tests as **the peaks**. A peak is green above a line and orange below it. What the line is
depends on `points`:

- Without `points`, the line is the total score. The peaks then show what the board is good at.
- With `points`, the line is the start. The peaks then show what a new driver changed.

`peaks()` in `peaks.py` draws the peaks for any row of results. Give it each name, its points and its percentage.

Older versions stay in the benchmark apps, never on the website. Without versions, the trend page says that we still
have to measure the start. The scores, the trend and the report end with a line that links the license and the
disclaimer on Home.

The pills:

- **Preview** opens the whole website in the browser, before you publish it. Every tab of its menu bar works.
- **Export** writes the website to a new folder in the folder you choose. The folder holds the pages with their
  pictures and fonts. An export never writes over a folder that is there already. The exception is a git checkout, such
  as the website's folder. There, Export writes the files straight into it, over the old ones. It removes nothing.
  Publish then commits and pushes them.
- **Screenshots** takes the stills of the portal again. While they are out of date, the pill has an orange edge.
- **Text check** runs `tools/text_check.py` on `copy.md`. Its output shows below the table.
- **Publish** sends the article to the website.

The caption of **Publish** counts the files that GitHub doesn't have yet, or says **Up to date**. These are files that
differ from the website's folder. Files written there but not committed or pushed yet count too, such as the folder's
`CHANGELOG` and `README.md`. While a change waits, the pill has an orange edge. The pill is off while the website is up
to date.

The first click asks for the website's folder, the checkout of its repository. The app takes only a checkout of
`RobertoTorino/bc250-windows-suite`, this suite's website, and remembers it. Before it publishes, the app asks. **Other
folder…** in the question takes another folder. After **Yes**, Publish does this:

1. It writes the article into the folder and removes the pictures the article no longer has.
2. It commits every change in the folder as "see the changelog", the article's and the others. When the commit is there
   already, it skips this step.
3. It pushes to GitHub.

You don't commit or push in the folder yourself. The website shows the new article a minute or two later.

If the website stays old after Publish, look at **Settings → Pages** of `RobertoTorino/bc250-windows-suite` on GitHub.
**Source** must be **Deploy from a branch**, with **main** and **/ (root)**. With **GitHub Actions**, nothing goes
online, because that repository has no workflow. GitHub shows no error then. After a change of the setting, this
command puts the files that are already on GitHub online. It adds no commit:

```bash
gh api -X POST repos/RobertoTorino/bc250-windows-suite/pages/builds
```

The answer says `"status": "queued"`, and the website is new after about a minute.

A browser keeps the files of a website for 10 minutes. So the pages link `article.css` with a mark that changes with
the file. That way, a new page never shows with the old style. The page itself can still be the old one for 10 minutes.
**Ctrl+F5** reads it again.

The globe beside the round **i** opens the website in the browser. Its address comes from the website's folder. A
`CNAME` file there gives a domain of your own. Without one, the address is GitHub Pages' address of the repository,
such as `https://robertotorino.github.io/bc250-windows-suite/`. The globe is off until Publish knows the folder.

`python -m nexus_website --check` says why the website is behind this checkout, with a line for each reason. It then
exits with 1. When the website is not behind, it exits with 0. [Nexus Release Tool](releases.md) runs it for its orange
banner **Release the website**.

## Text Check

**Nexus Text Check for Windows** (`dev/textcheck/`) shows what the suite's text check finds. The text check is
`tools/text_check.py`. It reads the text a person reads, such as the wiki, the READMEs and the text in the apps'
windows. Three checks read it:

- **rules**, the rules of `.claude/writing.md`
- **LanguageTool**, for spelling, grammar and American English
- **Vale**, for style and readability

The app runs the tool as a program of its own and shows its results. It checks nothing itself. It reads the results
from the tool's `--json` file and the order of the files from the table the tool prints.

The pills:

- **Check all** checks the whole suite.
- **Check…** opens a menu. **A file…** and **A folder…** check one file or folder of this checkout.
- **Start** keeps one LanguageTool server running for many checks. It runs the tool with `--server start`.
- **Stop** ends that server with `--server stop`.

**Start** is off while the server runs. **Stop** is off while the server is off. Only one run goes at a time, so the
pills are off during a check. The round symbol at the right of the title looks at the server again.

**LanguageTool server** shows the server's state:

| State | What it means |
|---|---|
| **Running** | The shared server runs. Every check uses it. |
| **Off** | Each check starts LanguageTool for itself and stops it afterward. |
| **Not downloaded** | LanguageTool is not on this machine yet. The first check or **Start** downloads it, about 250 MB, once. Then the tool builds its image. |
| **No podman** | The text check needs podman, so every pill is off. On Windows it uses the podman in WSL when Windows has none. Install podman, then click the round symbol. |

The upper table lists the files with problems. The worst file comes first. That is the file with the most problems to
fix per 1000 words, as the tool counts them. The columns:

- **To fix**, the problems to fix
- **Per 1000 words**, the problems to fix per 1000 words of the file
- **Advice**, Vale's style hints, such as passive voice
- **Rules**, **LanguageTool** and **Vale**, the problems each check found

Take Vale's advice where the sentence reads better for it. Select a file to see its problems in the lower table. Each
row has the line, the check, the kind, the problem, the text and a suggestion. Hold the pointer over a cell to read a
long text in full.

The line at the bottom says what runs. During a check, it shows the tool's last line, such as how many files it reads.
After the check, it shows the tool's summary. When the tool stops with an error, the line shows the end of its output
in red. Without Vale, for example, it says
`This tool needs Vale: brew install vale, or on Windows winget install --id errata-ai.Vale`.

A long check never holds up the window. When you close the window during a check, the app ends the tool. The tool then
stops the LanguageTool it started for that check.

## Improvements

**Nexus Improvements for Windows** (`dev/improvements/`) keeps the issues of the suite's apps. Parts of Win Quickfix
and the tools of the dashboard have places of their own in the list, named after the app.

Three pills show the lists. Each pill shows how many issues its list has. A click opens the list:

- **Open issues** shows what you still have to do.
- **Done issues** shows what you finished.
- **To copy** shows what another suite still needs from this one.

The apps are on the left, with the number of their issues. Choose an app to see its issues on the right. **Done
issues** and **To copy** list only the apps that have something in them.

- Check an issue when it is done. The app asks first. **Yes** moves it to **Done issues** with today's date.
  **Cancel** and **No** leave it open.
- Uncheck it there to open it again.
- Click **Add issue** for a new one. Choose its app, type the issue and click **Save**. A note is optional.
- The number of an open issue is its priority in its app. Number 1 is the highest, and a new issue comes last.
- Drag an issue by the dots at its left to change its priority. A line shows where it lands, and Esc stops the drag.
- A word at the right of an issue, such as bc250-bazzite, says which suite it is for.
- The round i at the right of an issue opens its note. **Edit** changes the note and **Save** keeps it.

Right-click an issue for its menu:

| Choice | Keys | What it does |
|---|---|---|
| **Bold**, **Italic**, **Strikethrough** | Ctrl+B, Ctrl+I, Ctrl+Shift+X | Formats the words you selected. Without a selection, it formats the whole issue. |
| **Edit** | F2 | Changes the text in place. Enter saves it, Shift+Enter starts a new line and Esc brings the old text back. |
| **Note…** | | Opens the note, or an empty one to type. |
| **Move to top**, **Move up**, **Move down** | | Changes the priority of an open issue. |
| **Mark as done** or **Open again** | | Does the same as the checkbox. |
| **Delete…** | | Deletes the issue and its note. The app asks first. |

The app saves every change at once, in `dev/improvements/issues.json`. The file is in git, so each computer with the
checkout has the same issues. Each suite has a file of its own. The app reads the file again before each change, so a
change made elsewhere in the meantime stays. The round symbol at the right of the title reads the file again.

The file has a list of apps, and each app has a list of issues. An issue has these values:

- `id` is its number, which no other issue gets. `next` at the top of the file is the next one.
- `text` is the issue, with `**bold**`, `*italic*` and `~~strikethrough~~`.
- `note` is a longer text in Markdown.
- `tag` is the word at its right.
- `copy` is `true` for an issue that belongs under **To copy**.
- `done` is the day you finished it, as DD-MM-YYYY.

Only `id` and `text` are always there. The open issues of an app stand in the order of their priority.
