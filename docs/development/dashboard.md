<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-dashboard-outline:</span>

# Dashboard

The **Nexus Dashboard for Windows** (`dev/dash/` in the repository) is the one door to the tools for working on the
suite. Its tiles start the development apps of the checkout, each in a window of its own. Other tiles open the suite's
tools. Below the tiles, Test local apps starts the suite's own apps and its wiki from the checkout.

Like every development app, the dashboard runs from the checkout it lives in. It takes Nexus's design and icon. It
has no releases of its own, so nothing of it is in the portal.

The suite's own scripts stay in `tools/`, and the dashboard runs them there. A tile turns gray where it does not run
on this system. Its tooltip says why.

## Start it

Run these commands from the repository's root, with the checkout's venv (`.venv-linux`).
[Set up and test](index.md#set-up-and-test) says how to make the venv. Installing copies nothing. The menu entry
always starts the app of the checkout you installed it from. After you move the checkout, install it again.

```bash
dev/dash/run.sh                             # open it
dev/dash/install.sh                         # app menu entry and Desktop icon
dev/dash/install.sh --no-desktop-shortcut   # app menu entry only
dev/dash/install.sh --uninstall             # remove them; the checkout stays
dev/dash/install.sh --uninstall --purge     # also remove the settings
```

Run the installer as your own user, not with sudo. Then double-click **Nexus Dashboard for Windows** on the Desktop to
open the dashboard. Its menu entry opens it too.

On Windows, run these lines in PowerShell from the repository's root, with the checkout's Windows venv
(`.venv-windows`):

```powershell
dev\dash\run.ps1                                                                    # open it
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1                       # Start-menu entry and Desktop shortcut
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1 --no-desktop-shortcut # Start-menu entry only
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1 --uninstall           # remove them
powershell -ExecutionPolicy Bypass -File dev\dash\install.ps1 --uninstall --purge   # also remove the settings and logs
```

Run it as your own user. The installer refuses an administrator's window. Nothing goes in the registry. On Windows the
dashboard keeps these files in the suite's folders:

| What | Where |
|---|---|
| The settings | `%APPDATA%\bc250-windows-suite\nexus-dashboard-windows.ini` |
| The logs and the shortcuts' icon | `%LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows\` |

`--uninstall` keeps the settings and the logs. `--uninstall --purge` removes them too.

When you open the dashboard while it is already open, the open window closes and a new one opens. The app runs from
the checkout, so the new window has the code as it is now. The dashboard ends an open dashboard that does not
answer within 5 seconds.

## The window

The header holds the icon, the name and the checkout's last commit with its time. A development app has no
version. A click on the icon opens the suite's wiki. Below the header are the tiles, then
[Test local apps](#test-local-apps). Under them, a line answers each click. It says which app started and where its
log is, or why a tile is off.

The first tiles are the development apps of the checkout. A click starts the app with its run script. The app opens
in a window of its own, which keeps running when the dashboard closes.

The run script is `run.sh` on Linux and `run.ps1` on Windows. On Windows, only **Nexus Sound Lab** has a `run.ps1`.
The other apps' tiles are off there, and their tooltip says so.

| Tile | What it opens |
|---|---|
| **Nexus Release Tool** | The release front end for a release's versions, CHANGELOG entries, pins and portal bump, and the board checks ([Releases](releases.md)). |
| **Nexus Dependencies for Windows** | The suite's Python packages and tools on this machine, what is missing or outdated, and Fix for it ([below](#deps)). |
| **Nexus Flight Recorder** | What the board does, one line per second, kept for after a fault ([below](#flight-recorder)). |
| **Nexus Garbage Remover** | The garbage on this machine, with its size, and Delete for it ([below](#garbage-remover)). |
| **Nexus Installer Tests** | The suite's installer tests, one at a time ([below](#installer-tests)). |
| **Nexus Marketing for Windows** | Writes an article that presents the portal and its apps, as a web page to share ([below](#marketing)). |
| **Nexus Remix Studio** | Mixes a voice with a synthesized background and saves the result ([below](#remix-studio)). |
| **Nexus Sound Lab** | Short sound effects for the suite's windows, made from sliders ([below](#sound-lab)). |
| **Nexus TTS** | Speaks an English text in a natural voice and saves it as a sound file ([below](#nexus-tts)). |
| **Nexus Text Check for Windows** | The suite's text check, with the files worst first and each file's problems ([below](#text-check)). |

The other tiles work on the suite:

| Tile | What it opens |
|---|---|
| **Portal video tour** | Records the portal's tour ([below](#video-tours)). |
| **Apps video tour** | Records a short tour of each app you check ([below](#video-tours)). |
| **Convert icons** | Makes a category's icons from your images ([below](#convert-icons)). |
| **Close issues** | Closes the open issues on GitHub that you check ([below](#close-issues)). |

## Test local apps

**Test local apps** lets you try a change to the suite's apps before its release. It shows the suite's portal and
every app window of the suite in the checkout, each as an icon. The portal comes first. A click starts that app from
the checkout. The apps start as `python -m <package>` with the checkout's venv and its `core`. That is how `run.sh`
starts a development app.

When the portal is already open, its icon warns you and starts nothing. A second portal never opens. Starting one
only brings the open window to the front, so close the open portal first.

An app that changes how the board runs has an orange **!** on its icon. It asks first, as in the portal. Started
from the checkout, it uses the scripts in the checkout.

Each app writes its output to `~/.cache/nexus-dashboard-windows/local/<package>.log`. On Windows that is
`%LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows\local\<package>.log`. When an app stops with an error,
the end of its log shows below. The apps keep running when you close the dashboard. The round **i** beside the title
says the same.

The last icon is the wiki, **BC250 Windows Suite wiki (local)**. It serves the wiki from the checkout with
`mkdocs serve`, which the development venv has. The wiki opens in the browser at
`http://127.0.0.1:8765/bc250-windows/`, with its design panel open. It rebuilds on every save. Its log is
`mkdocs-root-local.log` in the same folder as the apps' logs. When the wiki is already running, a click only opens
the page again.

Like the apps, the wiki keeps running when you close the dashboard. The dashboard has no button that stops it.
`pkill -f "mkdocs serve"` stops it. A wiki started before the checkout changed can still show the old setup. That
happens after a pull, or after a change to `mkdocs.yml` or the design panel. Then stop the wiki and click its icon
again.

With **Wiki on the network** checked, the icon serves the wiki on every address of the computer, at port 8785.
Then a handheld, a laptop or the TV can open it too. The addresses for those devices show below once the wiki has
started. The computer's firewall has to let them in.

## Close issues

The **Close issues** dialog shows the open issues on GitHub, such as the weekly Upstream review. Each issue has a
checkbox. **Run** closes the checked ones with `gh issue close`, one after the other. It adds your comment when you
write one. Their output shows below. When one fails, the ones after it stay open. Double-click an issue to open it
on GitHub.

The dialog needs the GitHub CLI with a login (`gh auth login`).

## Video tours

The tours show the real windows of the checkout as it is now. They are recorded offscreen, so nothing shows on the
screen while they record. The videos go to your Videos folder. Music plays under them and fades out over the last
two seconds. For a video without sound, uncheck **Music under the video, faded out over the last two seconds**.

**Size** is 1080p (1920 × 1080) by default, the size the wiki uses. Choose 2160p (4K, 3840 × 2160) for a video for
YouTube. YouTube shows a 4K upload far sharper than a 1080p one. A 4K video is the same tour, drawn at twice the
scale, so the text stays crisp. It takes about four times as long to record. Its name has `-2160p` before `.mp4`. The
1440p size is the step between.

A recording runs in the background, and its output shows in the dialog. **Stop** ends it. **Play** opens the video
in your video player.

- **Portal video tour** records the portal's tour, about four minutes long. The video is
  `bc250-portal-tour-v<portal version>.mp4`. The dialog checks **A voice reads the captions out, with Nexus
  TTS's speech engine** at first. Uncheck it for a tour without the voice. Check **Also write the copy on the wiki's
  Portal Tour page** to also write `docs/videos/portal-tour.mp4` and its poster in the checkout. You review and commit them.
- **Apps video tour** lists every app of the suite. An app with two programs has a row for each program. Check the
  apps (**All**, **None**), set the **Length** (40 seconds by default) and choose **Record**. Each tour takes a few
  seconds. Its video is `bc250-<app>-tour-v<version>.mp4`. Double-click an app to play its video. What an app reads from the
  board is real, so watch a video before you publish it.

The dialogs run `tools/record-tour.sh` and `tools/record-app-tour.sh` with the checkout's development environment.
They need ffmpeg. The scripts are bash scripts, so the tour tiles are off on Windows. The same scripts run from a terminal.
[The wiki's pictures and tours](index.md#the-wikis-pictures-and-tours) says how. The music under every tour is in
`tools/sounds/`.

## Convert icons

**Convert icons** makes a category's icons from your images. Every app in a category shares the category's icon.
The icon is kept in `icons/<category>/` at 1024, 512, 256 and 128 px. You give one image for every size, or an image
for a single size. Images must be square.

The images are scaled and saved under the category's names as WebP. The 128 px icon is saved as PNG. Then they are
copied to every app of the category, the portal's tiles and the wiki, as `icons/categories.toml` says.

The dialog shows the current icons of the chosen category. **Convert and copy to the apps** runs
`tools/sync_icons.py`, and its output shows in the dialog. The icons and their copies change in the checkout, for
you to review and commit.

## Installer tests

**Nexus Installer Tests** (`dev/itests/`) runs the suite's installer tests, `tools/installer-tests/*.sh`, one at a
time. They run in bash, with fakeroot. Their live output shows on the right, and each test's result shows at the end
of its row. Check the tests and choose **Run selected**, or choose **Run all**. **Stop** ends the test that runs and
skips the rest.

Each test installs an app from the checkout as its installer does on a board. Then it removes the app again. This
happens in a temporary home, so nothing of yours is touched. The tests use fixed temporary folders under `/tmp`. So
the same test never runs twice at once. `dev/itests/run.sh` and `dev/itests/install.sh` start and install the app
on their own.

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
A window that plays such sounds needs the same loop while it is open. `dev/sounds/run.sh` and
`dev/sounds/install.sh` start and install the app on their own. The dashboard's tile does the same. On Windows,
`dev\sounds\run.ps1` starts it, and the dashboard's tile uses that script. Its settings are
`%APPDATA%\bc250-windows-suite\nexus-sound-lab.ini` there.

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
each step. The download is about 350 MB, and it goes to `~/.local/share/nexus-text-to-speech/`. After that, the
window opens on the text.

The setup needs one of these:

- [uv](https://docs.astral.sh/uv/), which brings the right Python by itself. Install it with `brew install uv`.
- A Python from 3.10 to 3.13 on the PATH

The engine has its own Python because onnxruntime, one of its packages, has no build for the Python of the
checkout's venv. The app checks each model file against its SHA-256 before it keeps the file. When a step fails, the
window says so. Click **Set up the speech engine** again to retry.

The app uses the half-precision model, `kokoro-v1.0.fp16.onnx`, a file of 164 MB. On a BC-250 it makes speech about
three times faster than the voice speaks it. It is as fast as the full model, at half the download. The engine
starts with the window and stays, so the model loads once. When the engine stops by itself, the window says so.
**Speak** starts it again. The engine's own messages are in the app's log. The dashboard names that log when it
starts the app.

`dev/text/run.sh` starts the app without the dashboard, and `dev/text/install.sh` gives it a menu entry.
`dev/text/install.sh --uninstall --purge` removes the speech engine and the settings.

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

`dev/studio/run.sh` starts the app without the dashboard, and `dev/studio/install.sh` gives it a menu entry.

## Dependencies {#deps}

**Nexus Dependencies for Windows** (`dev/deps/`) shows what the suite's apps need on this machine, and what is missing or outdated. It
lists the Python packages and external tools of the suite's apps installed here. For each one, it shows which apps
and features use it, and whether it is missing or must be updated. **Fix** installs what is needed.

On top, it shows whether a Bazzite update waits for you. It also shows every update the machine has:

- Bazzite's image
- the Flatpaks
- Homebrew
- Rust
- the development venv
- Prime95's mprime, when it is in `~/mprime`
- Xtreme Download Manager, when it is in `~/.local/opt/xdm-app`

It runs from the checkout, like every development app. Its catalog of the suite is
`dev/deps/nexus_deps/catalogs/bc250-windows.toml`. The catalog lists the programs that the portal, the apps and
core run on Windows. Every app carries core, so core's programs count while any app is installed.

A program that is on no `PATH` is found the way the apps find it:

- `probe = "app-paths"` reads the App Paths entry of the program's file name in the registry
- `probe = "steam"` looks in the folder that Steam's own registry key names
- `locations` name a file, and may use `%SystemRoot%` and other variables of Windows

The registry is only read.

```bash
dev/deps/run.sh                             # open it
dev/deps/run.sh --fix                       # open it and offer Fix as soon as the check is done
dev/deps/run.sh --remind                    # no window: the hourly check once, from a terminal
dev/deps/run.sh --sync-upstreams            # the list of firmware and emulators in line with the apps again
dev/deps/install.sh                         # app menu entry, Desktop icon and the hourly reminder
dev/deps/install.sh --no-desktop-shortcut   # the same without the Desktop icon
dev/deps/install.sh --uninstall             # remove them and the reminder; --purge also the settings
```

Nexus Dependencies takes the place of two older tools. Installing it removes an installed Dependency Checker of the suite.
That means its copy, launcher, menu entry, Desktop icon and its weekly timer, `bc250-bazzite-update-reminder.timer`.
It also removes the development machine's hourly `nexus-dev-updates.timer`.

**Bazzite**, the first card, shows the Bazzite image the machine runs, with its version and build date. It shows
whether a newer image is installed and waits for a restart. It also shows when Bazzite's updater last ran.

That updater, `uupd`, runs every night by itself. It updates the image, Flatpaks, Homebrew and distroboxes. A new
image takes effect at the next boot, so an update can wait unnoticed for days. The card then turns to **Restart to
update**. It also warns when the updater failed on its last run, or has not run for over a week. This card only
reads, from `rpm-ostree status` and `systemctl`. It needs no root and no network.

A flattened image is one that does not boot from ostree, such as a PS5 image. There, `rpm-ostree` refuses with "not
booted via libostree". On such an image, the card shows the version from `/etc/os-release` and the running kernel
instead. Nothing waits for a restart there. Dnf updates the packages in place, in the System packages card below.
The updater line stays, since `uupd` still updates the Flatpaks, Homebrew and distroboxes.

**The machine's updates** follow, with a card per source the machine has. Each card shows what is newer, as
installed → new.

| Card | Asked with | Update runs |
|---|---|---|
| Bazzite image | `rpm-ostree upgrade --check` | `rpm-ostree upgrade`. The new image is used after a restart. |
| System packages (dnf), on a flattened image instead of Bazzite image | `dnf -q check-update` | `pkexec dnf upgrade -y` with the packages checked in its question. A new kernel is used after a restart. |
| Flatpak | `flatpak remote-ls --updates` | `flatpak update -y --noninteractive` |
| Homebrew | `brew update`, then `brew outdated` (formulae and casks) | `brew upgrade` |
| Rust | `rustup check` (the toolchains and rustup) | `rustup update` |
| Python venv (.venv-linux) | `pip list --outdated` and a dry run of `requirements-dev.txt` | `pip install --upgrade` of the outdated packages within `requirements-dev.txt` |
| Prime95 (mprime), when it is in `~/mprime` | mersenne.org's download page, against `~/mprime/.release` | Board Test's `install-requirements.sh --mprime` |
| Xtreme Download Manager, when it is in `~/.local/opt/xdm-app` | GitHub's latest release of `subhra74/xdm`, against the version in `lib/app/xdm-app.cfg` | `xdm_update.sh`: the release's Linux x64 archive, checked against GitHub's SHA-256, in place of the folder |

Xtreme Download Manager (XDM) is no package. Its Linux release is one folder. Unpack the whole folder into
`~/.local/opt/xdm-app` and link `~/.local/bin/xdm-app` to its `bin/xdm-app`. The card shows up when that folder is
there. Quit XDM before **Update**, from its tray icon too. Update stops while XDM runs. XDM keeps its settings in
`~/.local/share/xdm-app`, which Update leaves alone.

**Update** on a card asks first with its command. Then it runs the command in a window with its output. **Fix**
runs every card's command, with the packages' and tools' fixes. A source whose tool is missing has no card. A card
that could not be checked, for example offline, says why.

The venv card lists the packages that `requirements-dev.txt` holds back, such as MkDocs below 2. No Update installs
those. The card also lists the packages missing from the venv. The venv's `python` links to Bazzite's
`/usr/bin/python3`. So a Bazzite image with a newer Python leaves the venv without its packages, and the card says
so.

Bazzite's updater still installs the image, the Flatpaks and Homebrew's packages every night by itself. Update only
does it sooner. **Updates** in the header counts the updates, with the firmware's and the emulators' below.

The **i** beside each card's name says what its Update does. It also says how to handle what goes wrong, such as
going back to the version before, or keeping one package where it is. What needs care is said on the card itself,
in orange:

- a new **major** version, marked on its row, because it can change how a tool behaves
- a Bazzite image that is used after a restart
- a venv left on an older Python

An update that should not be installed by a click has no Update and shows **By hand**. An example is a Bazzite image
of a new Fedora release, such as 44 → 45. It changes the kernel, Mesa and the system's Python at once. So its i gives
the steps instead:

- read its release notes
- run `ujust update` in a terminal
- restart
- open Nexus Dependencies again for what the new Python left without packages
- how to roll back

**Firmware** follows. This is the firmware the suite's apps work with. Each is on a card with the latest version
and an i that says how to handle it. None of it is installed from here.

| Card | Asked | What an update means |
|---|---|---|
| DualSense firmware (and the Edge's) | Sony's firmware list | A new version since the last look. Connect the controller with a USB cable and update it in BC-250 Controller Manager. |
| PS4 system software | Sony's PS4 update list | A new version since the last look. Update it on the console. |
| PS5 system software | Sony's PS5 system software page | A new version since the last look. Update it on the console. |
| PlayStation Portal | Sony's PlayStation Portal system software page | A new version since the last look. The Portal updates itself when it is online. |

Sony's versions are news once. The first look learns them, and a later one shows what changed.

Each card's i links to Sony's pages for it. For the controllers, these are Sony's steps to update them on a PC.

**Emulators** follow. Each emulator manager installs the build it was tested with on a board. Its card shows
that build and the latest release on GitHub.

| Card | Asked | What an update means |
|---|---|---|
| PCSX2, PPSSPP, RPCS3, shadPS4 | the latest stable release on GitHub | A newer release. It comes with a release of the manager, after a test on a board. |
| KytyPS5, Vita3K, Xenia | the latest build on GitHub | These publish builds only, with no stable releases. A newer build comes with a release of the manager, after a test on a board. |

Nothing is installed from here. The card shows a newer build until the manager's release has it. The hourly
reminder names it once. Each card's i links to the release on GitHub.

GitHub answers 60 requests an hour without a sign-in. Signed in with `gh auth login`, it answers 5,000. Nexus
Dependencies sends the token of that sign-in to GitHub's API only and stores none of it.

The list is `dev/deps/nexus_deps/catalogs/upstreams.json`. It is written by hand. The names and launchers of the apps
in it are read from the portal's `apps.toml`. An emulator's repository and tested build are read from its
manager's `emulator.py`. After an app is renamed or a pin changes, `dev/deps/run.sh --sync-upstreams` brings
the list in line. CI fails until it is.

**Python packages** are checked where each app runs. Nexus Dependencies finds every installed app by its launcher. It reads
the package versions in that app's Python environment, the suite's shared one or the app's own. A card shows the
version in each environment, and whether it meets the app's requirement. It also shows the latest version on PyPI.
A package that no installed app uses is shown as **Not needed**.

Each installed version is also looked up in [OSV.dev](https://osv.dev), which collects the GitHub, PyPA and NVD
advisories:

- A green **✓ CVE** means no known vulnerability.
- A red **✗ CVE** lists each vulnerability by its CVE ID, with the release that fixes it. Each ID links to
  [Snyk's vulnerability database](https://security.snyk.io/).
- **CVE ?** means the check could not run, because there is no network or no installed app has the package.

**External tools** are checked for availability on your PATH, in `~/.local/bin` and in Homebrew, where the apps
also look. Each app says whether it needs the tool (required) or uses it when it is there (optional). The links
open the app's chapter in the wiki. Tools that do their work only as root are marked **Needs root.**, and the apps
run them through sudo or pkexec. Where a tool has two forms, one is enough, such as Ookla's `speedtest` or
`speedtest-cli`. PS Remote Play's FFmpeg sits inside its native core. Nexus Dependencies asks it for its version through the
app's own Python.

### Fix

**Fix** sits beside the check button. It is on when something can be fixed, and its tooltip says what. A click
lists every command it will run and asks first. **No** changes nothing. **Yes** runs the commands one after the
other, in a window that shows their output. It stops at the first that fails. Then the check runs again.

- A Python package that is **Missing**, at a **Wrong version** or that **Needs update** is installed with pip. It
  goes into the environment of the app that needs it, at the version the apps in that environment allow. For a
  known vulnerability, it is at least the release that fixes it. Fix runs one command per environment.
- A missing tool an installed app **needs** is installed with Homebrew when Homebrew has it, with no restart.
  Otherwise, it is layered into the Bazzite image with `rpm-ostree install`, which may ask for your password. A
  layered package is there after a restart. The window says so and gives the command (`systemctl reboot`). Nexus
  Dependencies never restarts by itself. On a flattened image, the same package is installed with
  `pkexec dnf install -y`, and it is there at once.
- The machine's updates come after the packages and the tools. Fix runs each card's **Update** command, described
  above.
- A dnf step lists each of its packages with a checkbox in the question, all checked. Only the checked ones are
  installed or updated. **All of …** checks them all, or clears them when all were checked. **Yes** is off when
  nothing is left to run. Uncheck the kernel (`kernel`) to keep the one you have.
- Optional tools are left out, because the apps work without them. Some tools are in neither Homebrew nor Fedora,
  such as `ujust`, Steam or a tool an app brings itself. The app's chapter says how to get those.

The catalog says how each tool is installed, with `brew` (the Homebrew formula) and `rpm` (the Fedora package).

### The hourly reminder

The hourly reminder tells you when something needs you, even with the window closed. Every hour, Nexus Dependencies runs its
check without a window. When the machine was off at that hour, it runs at the next login. When something needs you,
a desktop notification says so. It names any of these:

- a Bazzite update waiting for a restart
- Bazzite's updater failing or not running
- the machine's updates, per source, with how many
- a venv left on an older Python
- the firmware with news, each piece of news once
- a newer emulator build on GitHub, once
- Python packages missing or to update
- tools an installed app needs

**Fix…** opens the window and asks to fix it, with the same question as the button. **Open Nexus Dependencies** opens the
window. When all is well, the reminder says nothing. It is a systemd user timer, `nexus-deps-reminder.timer`.
`install.sh` adds it, and `--uninstall` removes it. `systemctl --user disable --now nexus-deps-reminder.timer`
switches it off.

### What the statuses mean

Each card has one status, the most urgent that applies. The boxes at the top count them.

| Status | For | Meaning |
|---|---|---|
| **Up to date** | package | Installed where the apps need it, at PyPI's latest version, no known vulnerability. |
| **Update available** | package | PyPI has a newer version. Nothing is wrong. Newer versions come with an app release, after a test. Fix leaves it. |
| **Needs update** | package | An installed app needs a newer version, or a newer release fixes a known vulnerability. Fix updates it. |
| **Vulnerable** | package | An installed version has a known vulnerability that no release fixes yet. |
| **Wrong version** | package | An installed version does not meet an app's requirement. Fix installs one that does. |
| **Missing** | package | Not in the Python environment of an installed app that uses it. Fix installs it. |
| **Missing** | tool | Not found, and an installed app needs it. Fix installs it when the catalog says how. |
| **Not installed** | tool | Not found, but the installed apps only use it when it is there. |
| **Available** | tool | Found. The card shows where, and the version where the check can read one. |
| **Unsupported build** | tool | Found, but in a form the app cannot use, for example a flashrom without the internal programmer. |
| **Not needed** | both | No installed app uses it. |
| **Check failed** | package | The check could not reach PyPI (no network). |

The check sends the names and versions of the Python packages to PyPI and OSV.dev, nothing else.

## Flight Recorder

**Nexus Flight Recorder** (`dev/flight/`) writes down what the board does, one line per second. After a crash or a
freeze, the minutes before it are on the disk. A test afterward often cannot bring a fault back, and the recording
shows what the board was doing when it happened.

A system service does the recording, `nexus-flight-recorder.service`. It also runs before you log in. Its files are
in `/var/log/nexus-flight-recorder`, one per day, and the newest 7 days are kept. A day is about 13 MB. A line
reaches the disk within 2 seconds. Each line holds:

- the time, the boot it belongs to and the threads online
- the CPU load and temperature
- the GPU load, clock, voltage and temperature
- both power rails with their current and temperature, the 12 V input and the chip's power
- the memory, the GPU memory and the swap in use, and the memory pressure
- the name of the program that used the most CPU in that second

The window shows the service's state in its header. **Recording since** is the time it started. **Today's file** is
its size, and **Days kept** counts the days on the disk. Three pills follow:

- **Install**, **Start** or **Stop** does that with the recorder. It asks for your password.
- **At boot** turns starting with the board on or off. It asks for your password.
- **Open** opens the folder with the files.

Type a time after **Show the minutes around**, such as `00:46`, and pick the day. The table then shows each value's
last, lowest and highest between 5 minutes before and 5 minutes after that time. Without a time it shows the last
10 minutes and follows the recording. The line under the table names the programs that were busiest in those
minutes, and says when the board restarted in them.

The recorder reads the board's own sensors and files in `/proc`. It writes nowhere but its folder. It uses about
2 percent of one thread. `dev/flight/install.sh --uninstall` removes the menu entry and says how to remove the
service.

## Garbage Remover

**Nexus Garbage Remover** (`dev/garbage/`) shows the garbage on this machine and deletes what you check. Garbage is
files nobody needs again, which fill up a disk over time. Our tools' own leftovers are not in it.
`tools/clean_caches.py` removes those before every local CI run.

The table lists each place that holds 1 MB of garbage or more, the largest first. The Trash shows whenever it holds
a file, however small:

| What | Where | Removed with |
|---|---|---|
| **Crash dumps** | `/var/lib/systemd/coredump` | `sudo find /var/lib/systemd/coredump -mindepth 1 -delete` |
| **Steam's crash reports** | `config/htmlcache/BrowserMetrics` in Steam's folder | `find <that folder> -mindepth 1 -delete` |
| **Trash** | `~/.local/share/Trash` | `find ~/.local/share/Trash -mindepth 1 -not -path ~/.local/share/Trash/files -not -path ~/.local/share/Trash/info -delete` |
| **Picture previews** | `~/.cache/thumbnails` | `find ~/.cache/thumbnails -mindepth 1 -delete` |
| **pip's download cache** | `~/.cache/pip` | `find ~/.cache/pip -mindepth 1 -delete` |
| **Homebrew's downloads** | `~/.cache/Homebrew` | `brew cleanup --prune=all` |

The size of Homebrew's row leaves out three folders, `api`, `bootsnap` and `tool-selection`. `brew cleanup` keeps
them, because Homebrew needs them to run.

Each row shows its size, and its tooltip says what the files are. Every row is checked at first. Uncheck a row to
keep that place. **Can be removed** shows the total, and **Checked** shows what **Delete** would remove. **Delete**
asks first and lists each place with its size. The crash dumps belong to the system, so for them the app asks for
your password once. The folders themselves stay, and only their content goes. The round symbol at the right of the
title looks again.

Every hour, or at the next login when the machine was off, the app measures the garbage without a window. From
1 GB on, a desktop notification says how much there is, with the largest places. It says so once a day, or sooner
when the garbage grew by another GB. **Open** opens the window. The notification deletes nothing. It is a systemd
user timer, `nexus-garbage-remover-reminder.timer`, that `install.sh` adds and `--uninstall` removes.
`systemctl --user disable --now nexus-garbage-remover-reminder.timer` switches it off.

## Marketing

**Nexus Marketing for Windows** (`dev/marketing/`) writes an article that presents the portal and every app in it.
The article is a web page to share, in the suite's own design. It covers the portal and its apps only, never the
development apps. It has these parts:

- a hero with the headline and the buttons
- the board's numbers, when `copy.md` has them
- the number of apps, categories and quickfixes
- the portal, with a picture of its Settings page
- each category with a picture of its tab and a card per app
- **And more...**, the small touches of the portal and the apps
- the Portal Tour, the four steps to get it, and the links
- the license and the disclaimer from the suite's README, then the notes on the board's numbers

The board's numbers come from the **Specs** part of `copy.md`. Each line is a number, a space and its label.
A label that ends in `*` or `**` gets a small mark. Its note under **Spec notes** starts with the same mark.
The notes show at the bottom of the page.

The links go to the latest release, the wiki, the Portal Tour and the repository on GitHub. **Watch the tour**
and the video's picture play the video itself. Only the footer's link opens the Portal Tour page. Each app's card
opens its chapter of the wiki. An app that changes the board carries **Changes the board** on its card, in the portal's orange.

The article keeps up with the suite by itself. The apps, their order, their categories and their marks come from
`portal/apps.toml`. The words come from `dev/marketing/nexus_marketing/copy.md`, with a line for each category and
each app. The window lists every app of the portal with its line. **Apps with a line** turns red when an app has
none. The app's tests fail then too. The pencil after the line under the table opens `copy.md` in your
text editor. Write the new line there, then click the round symbol to read it again.

The pictures of the portal are stills of the real portal from this checkout, in `dev/marketing/images/shots/`.
`tools/portal_shots.py` takes them offscreen, the way `tools/portal_tour.py` records the Portal Tour. **Screenshots** shows whether they
are **Current**. It says **Out of date** when the portal changed since. Then the **Screenshots** pill takes them
again. For the hero's background, put a picture named `hero.webp` in the app's `images` folder. Without one, the
article draws a purple placeholder.

The pills:

- **Preview** opens the article in the browser. It is one file with the pictures and fonts inside, so a browser
  in a Flatpak shows it whole.
- **Export** writes the article to a new folder in the folder you choose. The folder holds `index.html` with its
  pictures and fonts. An export never writes over a folder that is there already.
  A git checkout, such as the website's folder, is the exception. There, Export writes the files straight into it,
  over the old ones. It removes nothing. Publish then commits and pushes them.
- **Screenshots** takes the stills of the portal again.
- **Text check** runs `tools/text_check.py` on `copy.md`. Its output shows below the table.
- **Publish** sends the article to the website. Its caption counts the files that GitHub doesn't have yet,
  or says **Up to date**. These are files that differ from the website's folder. Files written there but not
  committed or pushed yet count too. The first click asks for the website's folder, the checkout of its repository. The app
  takes only a checkout of `RobertoTorino/windows-suite`, this suite's website, and remembers it.
  Then Publish asks first. It writes the article into the folder and removes the pictures it no
  longer has. It commits only the article's files as "see the changelog" and pushes to GitHub. When the
  commit is there already, it only pushes. The website shows
  the new article a minute or two later. Other files in the folder, such as `.nojekyll`, stay as they are.
  **Other folder…** in the question takes another folder. The pill is off while the website is up to date.

The globe beside the round **i** opens the website in the browser. Its address comes from the website's folder. A
`CNAME` file there gives a domain of your own. Without one, the address is GitHub Pages' address of the repository,
such as `https://robertotorino.github.io/windows-suite/`. The globe is off until Publish knows the folder.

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
| **No podman** | The text check needs podman, so every pill is off. Install podman, then click the round symbol. |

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
