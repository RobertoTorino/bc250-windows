<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-dashboard-outline:</span>

# Dashboard

The **Nexus Dashboard for Windows** (`dev/dash/` in the repository) is the one door to the tools for working on the
suite. Its tiles start the development apps of the checkout, each in a window of its own. Other tiles open the suite's
tools. The Test local apps tab starts the suite's own apps and its wiki from the checkout.

Like every development app, the dashboard runs from the checkout it lives in. It takes Nexus's design and icon. It
has no releases of its own, so the portal never installs it. The portal's Development tab has one tile,
**Development Board**, that opens the dashboard. That tile needs the Start-menu entry that `dev\dash\install.ps1`
writes.

The suite's own scripts stay in `tools/`, and the dashboard runs them there. A tile turns gray where it cannot run.
Its tooltip says why.

## Start it

Run these lines in PowerShell from the repository's root, with the checkout's venv (`.venv-windows`).
[Set up and test](index.md#set-up-and-test) says how to make the venv. Installing copies nothing. The Start-menu
entry always starts the app of the checkout you installed it from. After you move the checkout, install it again.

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

When you open the dashboard while it is already open, the open window closes and a new one opens. The app runs from
the checkout, so the new window has the code as it is now. The dashboard ends an open dashboard that does not
answer within 5 seconds.

### The other development apps

Each development app has its own `install.ps1`, with the same options. It adds a Start-menu entry and a
Desktop shortcut that start the app's `run.ps1` in the checkout. It first makes the checkout's venv when there is none
(`tools\dev-venv.ps1`), which downloads about 750 MB once. When that fails, it installs nothing. Nexus Release Tool, for example:

```powershell
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1                       # Start-menu entry and Desktop shortcut
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1 --no-desktop-shortcut # Start-menu entry only
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1 --uninstall           # remove them
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1 --uninstall --purge   # also remove the settings
```

| App | Installer | The settings |
|---|---|---|
| Nexus Dependencies for Windows | `dev\deps\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-deps.ini` |
| Nexus Flight Recorder for Windows | `dev\flight\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-flight-recorder.ini` |
| Nexus Garbage Remover for Windows | `dev\garbage\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-garbage-remover.ini` |
| Nexus Improvements for Windows | `dev\improvements\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-improvements.ini` |
| Nexus Installer Tests | `dev\itests\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-installer-tests.ini` |
| Nexus Release Tool | `dev\nrt\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-release-tool.ini` |
| Nexus Sound Lab | `dev\sounds\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-sound-lab.ini` |
| Nexus Remix Studio | `dev\studio\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-remix-studio.ini` |
| Nexus TTS | `dev\text\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-text-to-speech.ini` |
| Nexus Text Check for Windows | `dev\textcheck\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-text-check.ini` |
| Nexus Website for Windows | `dev\website\install.ps1` | `%APPDATA%\bc250-windows-suite\nexus-website.ini` |

The shortcuts' icon is in `%LOCALAPPDATA%\bc250-windows-suite\<app ID>\`. Nexus Sound Lab keeps the sounds it
played in that folder too. Nexus TTS keeps its speech engine there. `--uninstall` keeps the settings and that
folder's other files. `--uninstall --purge` removes them too. The installers of Nexus Dependencies and Nexus Garbage Remover also add their
[hourly check](#the-hourly-check) to your Startup folder. Nexus Flight Recorder's `--uninstall` removes the
shortcut that **Log on** wrote, and the task of **Log off** after Windows' question. When nothing of an app is installed, `--uninstall`
says so and removes nothing.

## The window

The dashboard opens fullscreen and looks like the portal. Its colors stay Nexus's teal and silver. The icons
and the title have the portal's sizes. A tile is as high as what the tiles of its tab show. A lower screen shows the
same view smaller, as the portal does.

The header holds the name and the checkout's last commit with its time. It has no icon. A development app has no
version. The line under the title says what the open tab is for. Minimize and close sit at the top right.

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

The first tiles are the development apps of the checkout. A tile leaves out Nexus and for Windows, because its icon
says Nexus already. Nexus Website for Windows shows as Website. A click starts the app with its `run.ps1`. The app
opens in a window of its own, which keeps running when the dashboard closes. An app without a `run.ps1` has its
tile off, and its tooltip says so.

| Tile | What it opens |
|---|---|
| **Nexus Release Tool** | The release front end for a release's versions, CHANGELOG entries, pins and portal bump, and the board checks ([Releases](releases.md)). |
| **Nexus Dependencies for Windows** | The suite's Python packages and tools on this machine, what is missing or outdated, and Fix for it ([below](#deps)). |
| **Nexus Flight Recorder for Windows** | What the machine does, one line per second, kept for after a fault ([below](#flight-recorder)). |
| **Nexus Garbage Remover for Windows** | The garbage on this machine, with its size, and Delete for it ([below](#garbage-remover)). |
| **Nexus Improvements for Windows** | The issues of every app, with the open ones, the done ones and what another suite still needs ([below](#improvements)). |
| **Nexus Installer Tests** | The suite's installer tests, one at a time ([below](#installer-tests)). |
| **Nexus Website for Windows** | Writes an article that presents the portal and its apps, as a web page to share ([below](#website)). |
| **Nexus Remix Studio** | Mixes a voice with a synthesized background and saves the result ([below](#remix-studio)). |
| **Nexus Sound Lab** | Short sound effects for the suite's windows, made from sliders ([below](#sound-lab)). |
| **Nexus TTS** | Speaks an English text in a natural voice and saves it as a sound file ([below](#nexus-tts)). |
| **Nexus Text Check for Windows** | The suite's text check, with the files worst first and each file's problems ([below](#text-check)). |

The other tiles work on the suite:

| Tile | What it opens |
|---|---|
| **Convert icons** | Makes a category's icons from your images ([below](#convert-icons)). |
| **Portal video tour** | Records the portal's tour ([below](#video-tours)). |
| **Apps video tour** | Records a short tour of each app you check ([below](#video-tours)). |

## Test local apps

**Test local apps** lets you try a change to the suite's apps before its release. It shows the suite's portal and
every app window of the suite in the checkout, each as a tile with its version under the name. The portal comes
first. A click starts that app from
the checkout. The apps start as `python -m <package>` with the checkout's venv and its `core`. That is how `run.ps1`
starts a development app.

When the portal is already open, its icon warns you and starts nothing. A second portal never opens. Starting one
only brings the open window to the front, so close the open portal first.

An app that changes how the board runs has an orange **!** on its icon. It asks first, as in the portal. Started
from the checkout, it uses the scripts in the checkout.

Each app writes its output to
`%LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows\local\<package>.log`. When an app stops with an error,
the end of its log shows below. The apps keep running when you close the dashboard. The round **i** beside **Wiki on the
network** says the same.

The last icon is the wiki, **BC250 Windows Suite wiki (local)**. It serves the wiki from the checkout with
`mkdocs serve`, which the development venv has. The wiki opens in the browser at
`http://127.0.0.1:8765/bc250-windows/`, with its design panel open. It rebuilds on every save. Its log is
`mkdocs-root-local.log` in the same folder as the apps' logs. When the wiki is already running, a click only opens
the page again.

Like the apps, the wiki keeps running when you close the dashboard. The dashboard has no button that stops it.
This PowerShell line stops it:

```powershell
Get-CimInstance Win32_Process | Where-Object CommandLine -like '*mkdocs serve*' | ForEach-Object { Stop-Process -Id $_.ProcessId }
```

A wiki started before the checkout changed can still show the old setup. That happens after a pull, or after a
change to `mkdocs.yml` or the design panel. Then stop the wiki and click its icon again.

With **Wiki on the network** checked, the icon serves the wiki on every address of the computer, at port 8785.
Then a handheld, a laptop or the TV can open it too. The addresses for those devices show below once the wiki has
started. The computer's firewall has to let them in.

## Video tours

The tours show the real windows of the checkout as it is now. They are recorded offscreen, so nothing shows on the
screen while they record. The videos go to your Videos folder, the one Windows knows, also when you moved it. Music
plays under them and fades out over the last two seconds. For a video without sound, uncheck **Music under the
video, faded out over the last two seconds**.

**Size** is 1080p (1920 × 1080) by default, the size the wiki uses. Choose 2160p (4K, 3840 × 2160) for a video for
YouTube. YouTube shows a 4K upload far sharper than a 1080p one. A 4K video is the same tour, drawn at twice the
scale, so the text stays crisp. It takes about four times as long to record. Its name has `-2160p` before `.mp4`. The
1440p size is the step between.

A recording runs in the background, without a window, and its output shows in the dialog. **Stop** ends it with
everything it started. **Play** opens the video in your video player.

In **Portal video tour**, **Play** opens the newest video there is, also when you recorded it another time.
**Open folder** opens the folder that video is in. [Nexus Release Tool](releases.md) records only the wiki's copy,
so after a release that folder is `docs/videos` in the checkout.

- **Portal video tour** records the portal's tour, about six minutes long. The video is
  `win-portal-tour-v<portal version>.mp4`. The dialog checks **A voice reads the captions out, with Nexus
  TTS's speech engine** at first. Uncheck it for a tour without the voice. [Nexus Dependencies](#deps) shows
  whether the speech engine is set up. **Also write the copy on the wiki's
  Portal Tour page** is checked too. It writes `docs/videos/portal-tour.mp4` and its poster in the checkout. You review
  and commit them. Uncheck it for a video that is not for the wiki.
- **Apps video tour** lists every app of the suite, also an app that `portal\apps.toml` does not list yet. An app
  with two programs has a row for each program. Check the apps (**All**, **None**), set the **Length** (40 seconds
  by default) and choose **Record**. Each tour takes a few seconds. Its video is `win-<app>-tour-v<version>.mp4`.
  Double-click an app to play its video. What an app reads from this computer is real, so watch a video before you
  publish it.

An app's tour starts the app in a temporary home folder. Its `%USERPROFILE%`, `%LOCALAPPDATA%`, `%APPDATA%` and
`%TEMP%` are folders in it. Its settings are `.ini` files there, never the registry. The tour refuses to run in an
administrator's window. It also refuses every request of the app for an administrator.

The dialogs run `tools/record-tour.sh` and `tools/record-app-tour.sh` with the checkout's `.venv-windows`. The
scripts run in Git Bash, the one that comes with Git for Windows. The dialogs find it through `git`, never the
`bash` on the `PATH`, which is often WSL's. They need ffmpeg on the `PATH` (`winget install --id Gyan.FFmpeg`). The
same scripts run in Git Bash by hand. [The wiki's pictures and tours](index.md#the-wikis-pictures-and-tours) says
how. The music under every tour is in `tools/sounds/`.

## Convert icons

**Convert icons** makes a category's icons from your images. The apps in a category share its icon.
The icon is kept in `icons/<category>/` at 1024, 512, 256 and 128 px. You give one image for every size, or an image
for a single size. Images must be square.

The images are scaled and saved under the category's names as WebP. The 128 px icon is saved as PNG. Then they are
copied to every app of the category, the portal's tiles and the wiki, as `icons/categories.toml` says.

An app with an icon of its own is in the list too. Win Game Loader is there as `loader`.

The dialog shows the current icons of the chosen category. **Convert and copy to the apps** runs
`tools/sync_icons.py`, and its output shows in the dialog. The icons and their copies change in the checkout, for
you to review and commit.

## Installer tests

**Nexus Installer Tests** (`dev/itests/`) runs the suite's installer tests, `tools/installer-tests/*.ps1`, one at
a time. They run in Windows PowerShell, as CI's `installers` job runs them. Their live output shows on the right, and
each test's result shows at the end of its row. Check the tests and choose **Run selected**, or choose **Run all**.
**Stop** ends the test that runs and skips the rest.

Each test installs an app from a release folder as its installer does on a computer. Then it removes the app again.
This happens in a temporary folder, so nothing of yours is touched. Each test uses a fixed folder in `%TEMP%`. So the
same test never runs twice at once. `dev\itests\run.ps1` starts the app on its own. `dev\itests\install.ps1` adds
it to the Start menu, as [The other development apps](#the-other-development-apps) describes.

## Sound Lab

**Nexus Sound Lab** (`dev/sounds/`) makes and tries the short sound effects a window plays. An example is the tick
when the controller moves the focus in the portal.

Choose a **Preset** to start from: Tick, High tick, Blip, Thock, Click, Select, Back, Error or Tick after silence.
Then choose a **Waveform** out of sine, triangle, square, saw and noise. Shape the sound with the sliders:

- the pitch at the start and at the end of a tone, a sweep when they differ
- the length of a tone
- the attack, the rise to full volume
- the decay, how fast the sound dies away per second
- the number of tones, and the interval between them in semitones, where two tones a fifth apart make a blip
- the noise over the tone, and its own decay
- the silence before the sound
- the volume, its peak

The sound is drawn beside the sliders. It plays each time you let go of a slider, and with **Play**. It also plays
when the focus moves between the buttons of **Try it**, the way a window plays it while you navigate. Move the focus
with Tab, the arrow keys or a controller's d-pad. The controller's A plays it again. Once a slider has left the preset, the box says
Custom.

**Save as WAV…** writes the sound as 16-bit mono at 44.1 kHz. It is meant for the portal's sounds folder,
`portal/bc250_portal/sounds/`. The portal plays a sound there by its file name. The app remembers the last sound,
the preset and the save folder.

**Keep the audio link awake**, on by default, plays a silent loop while the window is open. Without it, a short
sound can stay silent on a TV. PipeWire pauses the output when nothing plays. An HDMI TV mutes a moment after the
stream stops. It needs time to unmute when the stream starts again. So a 50 ms tick is over before you hear it.

The preset Tick after silence shows the same from the other side. With the link asleep, only its tick comes through.
A window that plays such sounds needs the same loop while it is open. `dev\sounds\run.ps1` starts the app on its
own, and the dashboard's tile uses that script. Its settings are `%APPDATA%\bc250-windows-suite\nexus-sound-lab.ini`.
`dev\sounds\install.ps1` adds the app to the Start menu, as
[The other development apps](#the-other-development-apps) describes.

## Nexus TTS

**Nexus TTS** speaks an English text in a natural voice and saves the speech as a sound file. Use it for a video's
voice-over or a spoken note. The voices run on the machine itself, and nothing of your text leaves it. The app is in
`dev/text/`.

Type or paste the text, choose a **Voice** and a **Speed**, and click **Speak**. Ctrl+Enter does the same. The first
sentence plays while the app makes the next ones. An empty line in the text gives a longer pause. **Stop** ends the
speech, and so does Esc.

- **Voice** lists the 15 English female voices of the Kokoro model. Each one shows whether it is American or
  British. The list opens on Heart. The model's male voices and its voices in other languages are not offered.
- **Speed** goes from 0.50 to 2.00. At 1.00 the voice speaks at its own pace. The app opens on 0.85.
- **Save as…** writes the speech as an Ogg Vorbis, MP3, FLAC or WAV file, at 24 kHz mono. The file's suffix sets the
  format. You do not have to click **Speak** first. A text you just heard is saved as you heard it.

The text must be English. The app does not speak a text with letters of another script, such as Cyrillic or
Chinese. It says so in the status line. It cannot tell another language in Latin letters from English. It reads
such a text with English sounds.

The app remembers the text, the voice, the speed, the save folder and the format.

### The speech engine

The speech engine is the program that makes the speech. It is not in the repository, so the app downloads it once.
The first time, the window shows **Set up the speech engine** in place of the text. Click it, and the window shows
each step. The download is about 350 MB, and it goes to
`%LOCALAPPDATA%\bc250-windows-suite\nexus-text-to-speech\`. After that, the window opens on the text.

The setup needs one of these:

- [uv](https://docs.astral.sh/uv/), which brings the right Python by itself. Install it with
  `winget install --id astral-sh.uv`.
- A Python from 3.10 to 3.13 that the `py` launcher knows, such as one from
  `winget install --id Python.Python.3.13 --scope user`

The engine has its own Python because onnxruntime, one of its packages, has no build for the Python of the
checkout's venv. It also needs Microsoft's Visual C++ runtime, which a fresh Windows does not have. The setup puts that
in the engine's own folder, and changes nothing in Windows. The app checks each model file against its SHA-256 before it keeps the file. When a step fails, the
window says so. Click **Set up the speech engine** again to retry.

The app uses the half-precision model, `kokoro-v1.0.fp16.onnx`, a file of 164 MB. On a BC-250 it makes speech about
three times faster than the voice speaks it. It is as fast as the full model, at half the download. The engine
starts with the window and stays, so the model loads once. When the engine stops by itself, the window says so.
**Speak** starts it again. The engine's own messages are in the app's log. The dashboard names that log when it
starts the app.

`dev\text\run.ps1` starts the app without the dashboard. `dev\text\install.ps1` adds it to the Start menu, as
[The other development apps](#the-other-development-apps) describes. To remove the speech engine, delete its folder.
`dev\text\install.ps1 --uninstall --purge` removes it too, with the app's shortcuts and settings.

## Remix Studio

**Nexus Remix Studio** mixes a voice with a synthesized background and saves the result as a sound file. Use it to
put a soft pad under a voice-over. Everything is made on the machine itself. The app is in `dev/studio/`.

The window has three parts, from top to bottom.

### Voice

- **Open a sound file…** takes a WAV, Ogg Vorbis, FLAC or MP3 file as the voice.
- **From a text…** opens a small window. Type an English text, choose a voice and a speed, and click **Make the
  voice**. [Nexus TTS](#nexus-tts) speaks it, so its speech engine must be set up first.
- **Remove** takes the voice out. The mix is then the background alone.
- **Remove silence** cuts the silence at the start and the end of the voice. A pause inside the voice stays.
- **Save a copy…** writes the voice alone, as it is now, as an Ogg Vorbis, MP3, FLAC or WAV file.

The voice is drawn below the buttons.

**Silence below** sets what counts as silence, from -60 dB to -20 dB. The app opens with -40 dB. A higher level cuts
further into a soft start or end. Choose -20 dB to cut a slow fade-in up to the first loud sound. The status line
says how much was removed.

**Remove silence** changes only the voice in the window. The sound file stays as it is. Open the file again to get
the whole voice back. To trim a sound file, open it, click **Remove silence** and then **Save a copy…**. The copy
gets a name of its own, because the app never writes over the voice's file.

### Background

The background is a sustained sound, a pad or a drone, that the app makes itself.

- **Preset** is a sound to start from. There are six: Warm pad, Soft strings, Drone, Glass, Choir and Dark. The box
  says Custom once you change a control.
- **Key**, **Octave** and **Chord** set the notes that sound together.
- **Tone** goes from dark and soft to bright.
- **Movement** sets how much the sound drifts and swells over time. With the slider at 0, the sound stands still.
- **Space** is the reverb, from a dry sound to a large hall.

**Try background** plays 12 seconds of it alone.

### Mix

- **Voice volume** and **Background volume** set how loud each track is. The app opens with the background at 40 %,
  so the voice stays clear.
- **Lead-in** is how long the background plays before the voice starts, and **Tail** how long it goes on after.
- **Fade** is the background's fade in at the start and its fade out at the end.
- **Length** is how long the mix lasts. Without a voice you set it freely, from 5 to 600 seconds. With a voice it
  is the lead-in, the voice and the tail together, and moving it changes the tail.

The pills at the top work on the mix. **Play** makes the mix and plays it. Ctrl+Enter does the same. **Stop** ends
it, and so does Esc. The mix is drawn below the sliders, with its length. A minute of mix takes about five seconds
to make.

**Save as…** writes the mix as an Ogg Vorbis, MP3, FLAC or WAV file, at 48 kHz stereo. The file's suffix sets the
format. You do not have to click **Play** first. A mix you just heard is saved as you heard it. The same settings
always give the same sound.

**Reset** puts the background and the mix back on the values the app starts with. The voice stays.

When both tracks together are too loud for the file, the app turns the whole mix down. It says by how much under
the drawing. Nothing is clipped.

The app remembers the voice file, the silence level, the background, the mix, the save folder and the format.

`dev\studio\run.ps1` starts the app without the dashboard. `dev\studio\install.ps1` adds it to the Start menu, as
[The other development apps](#the-other-development-apps) describes.

## Dependencies {#deps}

**Nexus Dependencies for Windows** (`dev/deps/`) shows what the suite's apps need on this machine, and what is missing or outdated. It
lists the Python packages and external tools of the suite's apps installed here. For each one, it shows which apps
and features use it, and whether it is missing or must be updated. **Fix** installs what is needed.

On top, it shows the updates of the development machine:

- what winget can upgrade
- Rust, when rustup is installed
- the development venv (`.venv-windows`)

It runs from the checkout, like every development app. Its catalog of the suite is
`dev/deps/nexus_deps/catalogs/bc250-windows.toml`. The catalog lists the programs that the portal, the apps and
core run on Windows. Every app carries core, so core's programs count while any app is installed.

The catalog also lists what recording the [Portal Tour](#video-tours) needs, under **Portal Tour recording**:

- ffmpeg
- the speech engine of [Nexus TTS](#nexus-tts)

The recording needs both while the checkout has `tools/record-tour.sh`. A missing speech engine shows as
**Missing**. Set it up with **Set up the speech engine** in Nexus TTS. Its launcher in the catalog is
`%CHECKOUT%/tools/record-tour.sh`, a file of the checkout.

A program that is on no `PATH` is found the way the apps find it:

- `probe = "app-paths"` reads the App Paths entry of the program's file name in the registry
- `probe = "steam"` looks in the folder that Steam's own registry key names
- `locations` name a file, and may use `%SystemRoot%` and other variables of Windows
- `every = true` finds the tool only when every one of its `locations` is there. A `*` in a file name matches any
  end. The speech engine counts only with its Python, its two packages and the two files of its voice model.

The registry is only read.

```powershell
dev\deps\run.ps1                    # open it
dev\deps\run.ps1 --fix              # open it and offer Fix as soon as the check is done
dev\deps\run.ps1 --hourly           # no window: the hourly check in the background
dev\deps\run.ps1 --sync-upstreams   # the list of firmware and emulators in line with the apps again
```

`dev\deps\install.ps1` adds the app to the Start menu, as [The other development apps](#the-other-development-apps)
describes.

**The machine's updates** follow, with a card per source the machine has. Each card shows what is newer, as
installed → new.

Nexus Dependencies asks every source at the same time, with the firmware, the emulators and each pinned release. A
card shows as soon as its own answer is in. A slow source holds back only its own card. **Updates** in the header
shows … until it finds an update. With none, it waits for every answer.

| Card | Asked with | Update runs |
|---|---|---|
| winget | `winget upgrade`, in English whatever the language of Windows | `winget upgrade` of the checked packages |
| Rust | `rustup check` (the toolchains and rustup) | `rustup update` |
| Python venv (.venv-windows) | `pip list --outdated` and a dry run of `requirements-dev.txt` | `pip install --upgrade` of the outdated packages within `requirements-dev.txt` |

**Update** on a card asks first with its command. Then it runs the command in a window with its output. **Fix**
runs every card's command, with the packages' and tools' fixes. A source whose tool is missing has no card. A card
that could not be checked, for example offline, says why.

The winget card lists each package by its winget ID. It lists only the programs the suite uses. Those are the tools
in the catalog with a winget package, the tools of [The development machine](index.md#the-development-machine) and
Python. The machine's other programs stay out, and `winget upgrade` lists them all. Windows asks for an administrator for
each package installed for all users. A package that winget keeps pinned stays out. `winget pin add --id <id>` keeps one where it is.

The venv card lists the packages that `requirements-dev.txt` holds back, such as MkDocs below 2. No Update installs
those. The card also lists the packages missing from the venv. A venv runs the Python it was made with. After a new
Python install, the venv can run a newer Python without its packages, and the card says so.

**Updates** in the header counts the updates, with the firmware's, the emulators' and the pinned
releases' below.

The **i** beside each card's name says what its Update does. It also says how to handle what goes wrong, such as
going back to the version before, or keeping one package where it is. What needs care is said on the card itself,
in orange:

- a new **major** version, marked on its row, because it can change how a tool behaves
- a venv that runs a newer Python without its packages

An update that should not be installed by a click has no Update and shows **By hand**.

**Firmware** follows. This is the firmware the suite's apps work with. Each is on a card with the latest version
and an i that says how to handle it. None of it is installed from here.

| Card | Asked | What an update means |
|---|---|---|
| DualSense firmware (and the Edge's) | Sony's firmware list | A new version since the last look. Connect the controller with a USB cable and update it in Win Controller Manager. |
| PS4 system software | Sony's PS4 update list | A new version since the last look. Update it on the console. |
| PS5 system software | Sony's PS5 system software page | A new version since the last look. Update it on the console. |
| PlayStation Portal | Sony's PlayStation Portal system software page | A new version since the last look. The Portal updates itself when it is online. |
| Webcam firmware | The firmware file Win Webcam Manager downloads, at its pinned commit and on the repository's default branch | The file is gone or has another SHA-256 at the pinned commit, or it changed on the default branch. A new pin comes with a release of Win Webcam Manager. |

Sony's versions are news once. The first look learns them, and a later one shows what changed.

Each card's i links to Sony's pages for it. For the controllers, these are Sony's steps to update them on a PC.

**Emulators** follow. Each emulator manager installs the build it was tested with on a board. Its card shows
that build and the latest release on GitHub.

| Card | Asked | What an update means |
|---|---|---|
| shadPS4 | the latest nightly on GitHub, and the latest stable release beside it | A newer nightly. **Install** in the manager puts it in. |
| PCSX2 | the latest nightly on GitHub, and the latest stable release beside it | A newer nightly. It comes with a release of the manager, after a test on a board. |
| PPSSPP | the latest stable release on GitHub | A newer release. It comes with a release of the manager, after a test on a board. |
| RPCS3 | the latest stable release on GitHub, and the latest Windows build beside it | A newer version number. It comes with a release of the manager, after a test on a board. |
| Vita3K | the latest build on GitHub | It publishes builds only, with no stable releases. A newer build comes with a release of the manager, after a test on a board. |
| Xenia, KytyPS5 | the latest build on GitHub | They publish builds only, with no stable releases. A newer build comes with a release of the manager, after a test on a board. |

The release beside it is shown only. It never marks a card as newer.

Nothing is installed from here. The card shows a newer build until the manager's release has it. Each card's i
links to the release on GitHub.

A card with a newer build has a **Move pin** button. It runs `tools/move_pin.py` for that emulator, after the same
question as **Fix**. The tool writes the newest build into the app's `emulator.py` in this checkout. It also adds the
entry to the app's CHANGELOG. **Fix** and the hourly reminder never move a pin. Afterward, run the app's tests and try
the build on a board. [Upstream releases an app pins or follows](index.md#upstream-releases-an-app-pins-or-follows)
describes the tool.

GitHub answers 60 requests an hour without a sign-in. Signed in with `gh auth login`, it answers 5,000. Nexus
Dependencies sends the token of that sign-in to GitHub's API only and stores none of it.

The list is `dev/deps/nexus_deps/catalogs/upstreams.json`. It is written by hand. The names and launchers of the apps
in it are read from the portal's `apps.toml`. An emulator's repository and tested build are read from its
manager's `emulator.py`. After an app is renamed or a pin changes, `dev\deps\run.ps1 --sync-upstreams` brings
the list in line. CI fails until it is.

**Pinned releases** follow. These are the other releases the apps pin. Each is read from the app's own file in the
checkout and asked at its upstream. The code is `dev/deps/nexus_deps/pins.py`.

| Card | Asked | What moved means |
|---|---|---|
| Emulator downloads, under Emulators | Xenia's, PCSX2's, PPSSPP's, RPCS3's, Vita3K's and KytyPS5's pinned releases and shadPS4's newest nightly on GitHub | A pinned file is gone or has another SHA-256, or the nightly lacks the Windows SDL zip with a SHA-256 |
| HelixSR | The latest stable release on GitHub | A newer release than Win Upscaler Manager was checked with, or a new major version it does not offer |
| FFmpeg | FFmpeg's release tags on GitHub | A newer release on the branch Win PS Remote Play builds. The card's i names a newer branch. |
| speedtest CLI | Ookla's Homebrew formula | A newer release than Win Quickfix installs |

A card that moved shows **By hand**, with a row per thing that moved, as pinned → new. Its i says what to do for
each and where the pin is written. Nothing is installed or changed from here. A new pin comes with a release of the
app, after a try on a board. An app that is not in the checkout has no card. [Upstream releases an app pins or follows](index.md#upstream-releases-an-app-pins-or-follows) describes each pin.

**Python packages** are checked where each app runs. Nexus Dependencies finds every installed app by its launcher.
Each app's program carries its own Python packages. `THIRD-PARTY-NOTICES.txt` beside the program names each one with
its version, and Nexus Dependencies reads them there. A card shows the version in each installed app, and whether it
meets the app's requirement. It also shows the latest version on PyPI.
A package that no installed app uses is shown as **Not needed**.

A card whose latest version on PyPI is above an app's cap has a **Move cap** button. The cap is the upper bound in
the app's requirement, the end of `cryptography>=42,<52`. The button runs `tools/move_requirement.py` for that
package, after the same question as **Fix**. The tool raises the caps in the apps' requirements and in the
catalog of Nexus Dependencies, in this checkout. It also adds the entry to each app's CHANGELOG. Then it runs the
tests of what changed. A failing test shows in the window. **Fix** never moves a cap. Afterward, try the apps with the new version on a board.
[Upstream releases an app pins or follows](index.md#upstream-releases-an-app-pins-or-follows) describes the tool.

Each installed version is also looked up in [OSV.dev](https://osv.dev), which collects the GitHub, PyPA and NVD
advisories:

- A green **✓ CVE** means no known vulnerability.
- A red **✗ CVE** lists each vulnerability by its CVE ID, with the release that fixes it. Each ID links to
  [Snyk's vulnerability database](https://security.snyk.io/).
- **CVE ?** means the check could not run, because there is no network or no installed app has the package.

**External tools** are looked for where the apps look:

- on the `PATH`
- in the App Paths entry of the registry, with `probe = "app-paths"`
- in Steam's folder, with `probe = "steam"`
- at the `locations` the catalog names

Each app says whether it needs the tool (required) or uses it when it is there (optional). The links open the app's
chapter in the wiki. Tools that do their work only with an administrator's rights are marked **Needs an
administrator.** Windows asks before such a tool runs. Where a tool has two forms, one is enough.

### Fix

**Fix** sits beside **Refresh**, which runs the check again. Fix is on when something can be fixed, and its tooltip says what. A click
lists every command it will run and asks first. **No** changes nothing. **Yes** runs the commands one after the
other, in a window that shows their output. It stops at the first that fails. As soon as the commands end, the
check runs again, while that window still shows their output.

- Fix never changes the packages an app's program carries. Such a package that is **Missing**, at a **Wrong
  version** or that **Needs update** comes with a release of the app. The card's advice names the version that
  release needs.
- The machine's updates come after the packages. Fix runs each card's **Update** command, described above.
- A missing tool an installed app **needs** is installed with winget, when the catalog names its winget package.
  Otherwise, the question names it, and the app's chapter says how to install it.
- Optional tools are left out, because the apps work without them. Their card names the winget command, where the
  catalog has one.

The catalog names a tool's winget package with `winget`, such as `winget = "Valve.Steam"`.

### The hourly check

The hourly check tells you when something needs you, even with the window closed. `dev\deps\install.ps1` puts a
shortcut in your Startup folder. It starts the check without a window when you sign in. The check runs two minutes
later, then every hour. It names any of these:

- the machine's updates, per source, with how many
- the firmware with news, each piece of news once
- each newer build of an emulator and each moved pin, once
- Python packages missing or to update
- tools an installed app needs

The message comes from an icon in the notification area. A click opens the window. When Fix can help, the window
asks to fix it, with the same question as the button. When all is well, the check says nothing and shows no icon.
`install.ps1 --uninstall` removes the shortcut. One check runs per user, however often it is started.

### What the statuses mean

Each card has one status, the most urgent that applies. The boxes at the top count them.

| Status | For | Meaning |
|---|---|---|
| **Up to date** | package | Installed where the apps need it, at PyPI's latest version, no known vulnerability. |
| **Update available** | package | PyPI has a newer version. Nothing is wrong. Newer versions come with an app release, after a test. Fix leaves it. |
| **Needs update** | package | An installed app needs a newer version, or a newer release fixes a known vulnerability. A release of the app brings it. |
| **Vulnerable** | package | An installed version has a known vulnerability that no release fixes yet. |
| **Wrong version** | package | An installed version does not meet an app's requirement. A release of the app brings one that does. |
| **Missing** | package | Not in the program of an installed app that uses it. A release of the app brings it. |
| **Missing** | tool | Not found, and an installed app needs it. Fix installs it with winget when the catalog names its package. Otherwise, install it by hand. |
| **Not installed** | tool | Not found, but the installed apps only use it when it is there. |
| **Available** | tool | Found. The card shows where, and the version where the check can read one. |
| **Not needed** | both | No installed app uses it. |
| **Check failed** | package | The check could not reach PyPI (no network). |

The check sends the names and versions of the Python packages to PyPI and OSV.dev, nothing else.

## Garbage Remover

**Nexus Garbage Remover for Windows** (`dev/garbage/`) shows the garbage on this machine and deletes what you
choose. Garbage is files nobody needs again, which fill up a disk over time. `tools/clean_caches.py` removes our
tools' old leftovers before every local CI run.

The table lists each place that holds 1 MB of garbage or more, the largest first. The Recycle Bin shows whenever it
holds a file, however small:

| What | Where | What goes |
|---|---|---|
| **Crash dumps** | `%LOCALAPPDATA%\CrashDumps` | The `.dmp` files in it |
| **Windows' error reports** | `%LOCALAPPDATA%\Microsoft\Windows\WER` | What is in `ReportArchive` and `ReportQueue` |
| **Steam's crash dumps** | `dumps` in Steam's folder | What is in it |
| **Temporary files** | `%TEMP%` | What did not change for a day |
| **pip's download cache** | `%LOCALAPPDATA%\pip\cache` | What is in it |
| **uv's download cache** | `%LOCALAPPDATA%\uv\cache` | What is in it |
| **VS Code's extension downloads** | `%APPDATA%\Code\CachedExtensionVSIXs` | What is in it |
| **The local CI's cache** | Each `%LOCALAPPDATA%\*-ci-local` folder | What is in it |
| **Recycle Bin** | Every drive | What you deleted in Explorer |

A place shows only when it is on this machine. The app finds Steam's folder in Steam's own registry key. It only
reads the key.

Two folders in `%TEMP%` are left out. `tools/clean_caches.py` looks after them:

- `pytest-of-<your user name>`, the test runs of pytest
- `claude`, the scratch folders of an assistant

The local CI's cache holds the venvs and the downloads the local CI keeps between runs, in
`bc250-windows-ci-local`. `tools/clean_caches.py` only removes a venv that no run used for a week. This row removes
all of it, and the next run builds it again. Keep the row while a run is going.

Claude Code's conversations are not garbage, so the app never lists them. Without them an old conversation cannot be
continued. Claude Code deletes old ones itself, after the days in its `cleanupPeriodDays` setting.

uv's cache is the folder `UV_CACHE_DIR` names when that variable is set.

Each row shows its size and its number of files. Its tooltip says what the files are. **Can be removed** shows the
total. **Places** counts the rows.

**Delete** deletes nothing yet. It opens a list of the places, each with its size and checked to go. Uncheck a place
to keep it. **Delete marked** deletes the places still checked. **Cancel** deletes nothing. The folders themselves
stay, and only their content goes. The Recycle Bin is emptied through Windows itself, on every drive.

Every place belongs to you, so nothing needs an administrator. A file that a program still uses stays. The line
under the table names what was not deleted. The round symbol at the right of the title looks again.

The log is `%LOCALAPPDATA%\bc250-windows-suite\nexus-garbage-remover\nexus-garbage-remover.log`. It names each place
that was deleted, with its size.

The hourly check says when there is 1 GB of garbage or more, even with the window closed. It says so once a day, or
sooner when the garbage grew by another GB. `dev\garbage\install.ps1`
puts a shortcut in your Startup folder, and `--uninstall` removes it. The check works as Nexus Dependencies'
[hourly check](#the-hourly-check). Its message names the total and the three largest places. A click opens the
window. `dev\garbage\run.ps1 --hourly` starts it by hand.

## Flight Recorder

**Nexus Flight Recorder for Windows** (`dev/flight/`) writes down what this machine does, one line per second. After
a crash or a freeze, the minutes before it are on the disk. A test afterward often cannot bring a fault back. The
recording shows what the machine was doing when it happened.

The recorder is a background process of your own, without a window. It needs no administrator. Its files are in
`%LOCALAPPDATA%\bc250-windows-suite\nexus-flight-recorder`, one per day. The recorder keeps the newest 7 days. A
day is about 8 MB. A line reaches the disk within 2 seconds. Each line holds:

- the time and when Windows started
- the CPU's load and clock, and the threads waiting for a CPU
- the CPU's temperature and the chip's power, where AMD's driver reports them
- the GPU's load, temperature and memory, and the shared memory the GPU uses
- the ACPI thermal zone's temperature and its limit
- the memory in use, the memory load and the committed memory
- the page file in use and the pages read from disk
- how busy the disk is
- the name of the program that used the most CPU in that second

Each machine reports other values. The recorder reads what Windows reports at run time, on any machine. A value a
machine doesn't report stays empty, and the table shows **Not reported** for it. An ACPI thermal zone is not always
a real sensor. On some machines its temperature never changes. Windows' WMI also offers an ACPI temperature, but
only to an administrator. On the machine the app was tested on, it gave the same zone with the same value. So the
recorder doesn't ask WMI.

The window shows the recorder's state in its header. **Recording since** is the time it started. **Today's file** is
its size, and **Days kept** counts the days on the disk. Four pills follow:

- **Start** or **Stop** does that with the recorder. It stops at its next second.
- **Log on** starts the recorder when you log on. It puts a shortcut in your own Startup folder.
- **Log off** also records while nobody is logged on. The next paragraphs describe it.
- **Open** opens the folder with the files.

The recorder keeps running when you close the window. Only one recorder runs at a time. A recorder that already runs
keeps its old code when the checkout changes, and the window says so. Stop it, then **Start** runs the new code.

**Log off** starts the recorder when Windows starts, before anyone logs on. So a freeze at start-up or at the log-on
screen is recorded too. It is a task of Windows' Task Scheduler, `\bc250-windows-suite\Nexus Flight Recorder`. The
task runs the recorder as you, with your own rights, and without your password. Only an administrator can add or
remove such a task. So Windows asks for an administrator when you turn **Log off** on or off, for that task only.
The recorder itself never runs as an administrator.

The task's recorder runs in another Windows session. The window sees it by its day file, which it writes every
second. **Stop** stops it with the file `recorder.stop` in the recorder's folder.
`dev\flight\install.ps1 --uninstall` removes the task too, after Windows' question.

Type a time after **Show the minutes around**, such as `00:46`, and pick the day. The table then shows each value's
last, lowest and highest between 5 minutes before and 5 minutes after that time. Without a time it shows the last
10 minutes and follows the recording. The line under the table names the programs that were busiest in those
minutes. It also says when Windows started again in them.

**Or before a fault** lists the faults in Windows' System log of the last days:

- **Unexpected shutdown**: Windows stopped without shutting down, logged as EventLog 6008 or Kernel-Power 41
- **Stop error**: a blue screen, logged as WER-SystemErrorReporting 1001

Windows logs a fault at the next start. Event 6008 holds the last time Windows marked itself as running. Pick a fault,
and the table shows the minutes up to the last line recorded before it.

The recorder uses about 2 percent of one thread. Its log is `recorder.log` in its folder. The window's log is
`nexus-flight-recorder.log` beside it.

## Website

**Nexus Website for Windows** (`dev/website/`) writes the suite's website. Its pages have one menu bar:

- **Home**, `index.html`: the article that presents the portal and every app in it
- **Scores**, `scores.html`: the board's 3DMark score next to well-known graphics cards, and our own driver tests. It is
  there only when every number on it was measured.
- **Driver trends**, `trend.html`: how the benchmark games run on each newer GPU driver
- **h-12/21/2026**: the newest benchmark report in `dev/website/results/`, with the menu bar on top. The report names
  its own tab, in the `tab` line of its head. This one compares Windows with Bazzite, once.

The menu bar also links the wiki and GitHub. All pages have the look of the benchmark report. That is
near-black with the font Saira, Bazzite's orange and Windows' blue. The article covers the portal and its apps only,
never the development apps. It has these parts:

- a hero with the short lines of **Slogan**, the headline, the Nagi logo and the buttons
- the run lines of the newest benchmark report under the buttons, with its caption and a link to it
- a card with the newest report's frame rates and a card with the trend, each linking its page
- the board's numbers, when `copy.md` has them
- the lines of **Ecosystem**, with the note of the asterisk
- the portal, with a picture of its Settings page
- each category with a picture of its tab and a card per app
- **And more...**, the small touches of the portal and the apps
- the Portal Tour, the four steps to get it, and the links
- the license and the disclaimer from the suite's README, the part about the website and its design from `copy.md`, then
  the notes on the board's numbers

In **Headline**, each line in `copy.md` is a line on the page. Words between `**` show in Bazzite's
orange, words between single `*` in Windows' blue.
The board's numbers come from the **Specs** part of `copy.md`. Each line is a number, a space and its label.
A label that ends in `*` or `**` gets a small mark. Its note under **Spec notes** starts with the same mark.
The notes show at the bottom of the page.

The links go to the latest release, the wiki, the Portal Tour and the repository on GitHub. **Watch the tour**
and the video's picture play the video itself. Only the footer's link opens the Portal Tour page. Each app's card
opens its chapter of the wiki. An app that changes the board carries **Changes the board** on its card, in the portal's orange.

Win GPU Driver's card is the first of its category and two cards high. It shows the Nagi logo, and so does the line under
the headline. The logo and its license come from `apps/driver/images/`.

The article keeps up with the suite by itself. The apps, their order, their categories and their marks come from
`portal/apps.toml`. The words come from `dev/website/nexus_website/copy.md`, with a line for each category and
each app. The window lists every app of the portal with its line. **Apps with a line** turns red when an app has
none. The app's tests fail then too. The pencil after the line under the table opens `copy.md` in your
text editor. Write the new line there, then click the round symbol to read it again.

The pictures of the portal are stills of the real portal from this checkout, in `dev/website/images/shots/`.
`tools/portal_shots.py` takes them offscreen, the way `tools/portal_tour.py` records the Portal Tour. **Screenshots** shows whether they
are **Current**. It says **Out of date** when the portal changed since. Then the **Screenshots** pill takes them
again. For the hero's background, put a picture named `hero.webp` in the app's `images` folder. Without one, the
hero has the report's blue glow.

The page **Driver trends** is a template. Everything on it comes from `dev/website/results/trend.json`. A new
benchmark is one more version at the end of `versions`. The page puts it on top by itself.

Each version has a `name`, a `date` and its `games`. Each game has its `fps` and `low`, the 1% low. These may be added:

- `start` marks the version that is 100%, else it is the oldest one
- `with` is the second half of the name, in blue
- `short` is the name in the graphs
- `note` is a sentence for the foot of the page

The page shows these parts:

- the newest version has three boxes, a graph per game and a bar per game
- the versions before it follow, newest first
- the average of all games is only for the versions measured in every game
- the page shows the start and the 10 newest versions beside it

`slogan` holds the short lines above the title. `next` is the line in the blue box. `lines` holds the runs drawn
under the title, with their game and version. Each run is a list of its frame rate in every second. `seconds()` in
`trend.py` reads that list from the files Shadow of the Tomb Raider writes.

The page **Scores** is a template too. Everything on it comes from `dev/website/results/scores.json`:

- `mark` holds the 3DMark test. `runs` has the board's own scores, and the page shows their average. `cards` has the other
  graphics cards with the middle score of all users. `read` is the date they were read.
- `scenes` holds the scenes of Win Game Benchmark's driver test. `start` is the frame rate that is 100%, and `fps` is the
  newest one. Without `fps`, the start is the newest.
- `shader_ms` is how long the driver takes to translate one new shader
- `geekbench` holds Geekbench's part. `start` has the board's total score of each run, and their average is 100%.
  `points` has those of the newest driver. Each of its `parts`, the tests, has a `start` and `points` too, in the
  same order of runs.

Every benchmark runs six times. The first run warms up and does not count, so it is not in the file. The other five are,
and the page shows their average with the lowest and the highest beside it.

The page and its link in the menu bar show up by themselves. That needs five runs in `runs`, a `start` in every scene and
`shader_ms`. Geekbench's part does not hold up the page. It shows up when its total and
every test have five runs. The pictures of the scenes
are in `dev/website/images/scenes/`.

Geekbench's tests are drawn as **the peaks**: green above a line, orange below it. Without `points` the line is the total
score, so the peaks show what the board is good at. With `points` the line is the start, so they show what a new driver
changed. `peaks()` in `peaks.py` draws them for any row of results: give it each name, its points and its percentage.

Older versions stay in the benchmark apps, never on the website. Without versions, the page says the start is
still to be measured. The trend and the report end with a line that links the license and the disclaimer on Home.

The pills:

- **Preview** opens the whole website in the browser, before it is published. Every tab of its menu bar works.
- **Export** writes the website to a new folder in the folder you choose. The folder holds the pages with
  their pictures and fonts. An export never writes over a folder that is there already.
  A git checkout, such as the website's folder, is the exception. There, Export writes the files straight into it,
  over the old ones. It removes nothing. Publish then commits and pushes them.
- **Screenshots** takes the stills of the portal again. While they are out of date, the pill has an orange edge.
- **Text check** runs `tools/text_check.py` on `copy.md`. Its output shows below the table.
- **Publish** sends the article to the website. Its caption counts the files that GitHub doesn't have yet,
  or says **Up to date**. These are files that differ from the website's folder. Files written there but not
  committed or pushed yet count too, such as the folder's `CHANGELOG` and `README.md`. While a change waits, the
  pill has an orange edge. The first click asks for the website's folder, the checkout of its repository. The app
  takes only a checkout of `RobertoTorino/bc250-windows-suite`, this suite's website, and remembers it.
  Then Publish asks first. It writes the article into the folder and removes the pictures it no
  longer has. It commits every change in the folder as "see the changelog", the article's and the others, and
  pushes to GitHub. You don't commit or push in the folder yourself. When the commit is there already, it only
  pushes. The website shows the new article a minute or two later.
  **Other folder…** in the question takes another folder. The pill is off while the website is up to date.

If the website stays old after Publish, look at **Settings → Pages** of `RobertoTorino/bc250-windows-suite` on GitHub.
**Source** must be **Deploy from a branch**, with **main** and **/ (root)**. With **GitHub Actions** nothing goes online,
as that repository has no workflow. GitHub shows no error then. After a change of the setting, this command puts the files
that are already on GitHub online. It adds no commit:

```bash
gh api -X POST repos/RobertoTorino/bc250-windows-suite/pages/builds
```

The answer says `"status": "queued"`, and the website is new after about a minute.

A browser keeps the files of a website for 10 minutes. So the pages link `article.css` with a mark that changes with the
file, and a new page never shows with the old style. The page itself can still be the old one that long. **Ctrl+F5** reads it
again.

The globe beside the round **i** opens the website in the browser. Its address comes from the website's folder. A
`CNAME` file there gives a domain of your own. Without one, the address is GitHub Pages' address of the repository,
such as `https://robertotorino.github.io/bc250-windows-suite/`. The globe is off until Publish knows the folder.

`python -m nexus_website --check` says why the website is behind this checkout, a line each, and exits with 1. It
exits with 0 when the website is up to date. [Nexus Release Tool](releases.md) runs it for its orange banner
**Release the website**.

## Text Check

**Nexus Text Check for Windows** (`dev/textcheck/`) shows what the suite's text check finds. The text check is
`tools/text_check.py`. It reads the text a person reads, such as the wiki, the READMEs and the text in the apps'
windows. Three checks read it:

- **rules**, the rules of `.claude/writing.md`
- **LanguageTool**, for spelling, grammar and American English
- **Vale**, for style and readability

The app runs the tool as a program of its own and shows its results. It checks nothing itself. It reads the
results from the tool's `--json` file and the order of the files from the table the tool prints.

The pills:

- **Check all** checks the whole suite.
- **Check…** opens a menu. **A file…** and **A folder…** check one file or folder of this checkout.
- **Start** keeps one LanguageTool server running for many checks. It runs the tool with `--server start`.
- **Stop** ends that server with `--server stop`.

**Start** is off while the server runs. **Stop** is off while the server is off. Only one run goes at a time, so
the pills are off during a check. The round symbol at the right of the title looks at the server again.

**LanguageTool server** shows the server's state:

| State | What it means |
|---|---|
| **Running** | The shared server runs. Every check uses it. |
| **Off** | Each check starts LanguageTool for itself and stops it afterward. |
| **Not downloaded** | LanguageTool is not on this machine yet. The first check or **Start** downloads it, about 250 MB, once. Then the tool builds its image. |
| **No podman** | The text check needs podman, so every pill is off. On Windows it uses the podman in WSL when Windows has none. Install podman, then click the round symbol. |

The upper table lists the files with problems. The worst file comes first. It has the most problems to fix per
1000 words, as the tool orders them. The columns:

- **To fix**, the problems to fix
- **Per 1000 words**, the problems to fix per 1000 words of the file
- **Advice**, Vale's style hints, such as passive voice
- **Rules**, **LanguageTool** and **Vale**, the problems each check found

Take Vale's advice where the sentence reads better for it. Select a file to see its problems in the lower table.
Each row has the line, the check, the kind, the problem, the text and a suggestion. Hold the pointer over a cell
to read a long text in full.

The line at the bottom says what runs. During a check, it shows the tool's last line, such as how many files it
reads. After the check, it shows the tool's summary. When the tool stops with an error, the line shows the end of
its output in red. Without Vale, for example, it says `This tool needs Vale: brew install vale`.

A long check never holds up the window. When you close the window during a check, the app ends the tool. The tool
then stops the LanguageTool it started for that check.

## Improvements

**Nexus Improvements for Windows** (`dev/improvements/`) keeps the issues of every app of the suite. Each fix of
Win Quickfix and each tool of the dashboard has a place of its own in the list, named after the app.

Three pills show the lists. Each pill shows how many issues its list has. A click opens the list:

- **Open issues**: what still has to be done
- **Done issues**: what is finished
- **To copy**: what another suite still needs from this one

The apps are on the left, with the number of their issues. Choose an app to see its issues on the right. **Done
issues** and **To copy** list only the apps that have something in them.

- Check an issue when it is done. The app asks first. **Yes** moves it to **Done issues** with today's date. **No** and
  **Cancel** leave it open.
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
| **Mark as done** or **Open again** | | Does the same as the check box. |
| **Delete…** | | Deletes the issue and its note. The app asks first. |

Every change is saved at once, in `dev/improvements/issues.json`. The file is in git, so each computer with the
checkout has the same issues. Each suite has a file of its own. The app reads the file again before each change, so a
change made elsewhere in the meantime stays. The round symbol at the right of the title reads the file again.

The file has a list of apps, and each app has a list of issues. An issue has these values:

- `id`: its number, which is not used again. `next` at the top of the file is the next one.
- `text`: the issue, with `**bold**`, `*italic*` and `~~strikethrough~~`
- `note`: a longer text in Markdown
- `tag`: the word at its right
- `copy`: `true` for an issue that belongs under **To copy**
- `done`: the day it was done, as DD-MM-YYYY

Only `id` and `text` are always there. The open issues of an app stand in the order of their priority.
