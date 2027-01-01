---
template: home.html
hide:
  - navigation
  - toc
---
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<section class="home-hero" markdown>
<div class="home-hero__pictures" markdown>
![A BC-250 board](images/home/bc250-board.webp){ .home-hero__board }
![A brushed titanium controller](images/home/controllers/titanium-brushed.webp){ .home-hero__controller }
</div>
<div class="home-hero__text" markdown>
# Tools for every part of the board. { .home-hero__lead }
<p class="home-hero__claim">Get the most out of your BC-250.</p>
<p class="home-hero__stage"><strong>Beta</strong> The suite is in active development. Features and layout may still change between releases.</p>
</div>
</section>

<section class="home-section home-section--dark" markdown>
<div class="home-section__inner" markdown>
## What's in the suite?

<div class="home-grid" markdown>
<div class="home-card" markdown>
#### :material-stethoscope: Diagnostics

[Win Board Test](apps/check.md) checks the board, read-only, and is always installed.
[Win Quickfix](apps/quickfix.md) installs the optional tools Board Test's tests use. Its Rescue ends a frozen game
or restarts the board from the controller. Its Virtual Controller lets games use your DualSense.
[Win BIOS Reader](apps/bios.md) shows the BIOS settings, hidden menus included.
[Win SSD Check](apps/ssd.md) shows the health of the NVMe drives.
[Win System Overlay](apps/overlay.md) shows CPU, GPU, memory and temperatures in a window that stays on top.
[Win Screen Manager](apps/turing.md) shows them on a small USB screen.
</div>
<div class="home-card" markdown>
#### :material-speedometer: Tuning

[EFI Bootloader](apps/bootloader.md) gives the CPU its frequency steps and idle states.
[Win Core Unlock](apps/cores.md) tells bad CPU cores apart from an unstable 8-core unlock.
[Win CU Unlock](apps/compute.md) shows which Compute Units of the GPU are on and which are bad.
[Win Memory Manager](apps/vram.md) shows and changes how the board divides its memory between the GPU and Windows.
[Win Upscaler Manager](apps/upscaler.md) puts an FSR 3.1 drop-in upscaler into games.
[Win GPU Driver](apps/driver.md) shows whether the GPU runs the suite's driver, changes its GPU clock, CUs and fan, and turns its logs on and off.
</div>
<div class="home-card" markdown>
#### :material-toolbox-outline: Everyday

[Win Password Manager](apps/password.md) makes a random password and keeps it nowhere.
[Win SFTP Manager](apps/sftp.md) moves files between computers over SFTP.
[Win Controller Manager](apps/controller.md) shows the DualSense's battery and updates its firmware.
[Win Webcam Manager](apps/webcam.md) makes the PS5 HD Camera a webcam.
[Win CEC Manager](apps/cec.md) turns the TV on and off, switches it to the board and sets its volume.
</div>
<div class="home-card" markdown>
#### :material-gamepad-variant: Emulators

[Win shadPS4 Manager](apps/shadps4.md), [Win KytyPS5 Manager](apps/kytyps5.md),
[Win RPCS3 Manager](apps/rpcs3.md), [Win PCSX2 Manager](apps/pcsx2.md), [Win PPSSPP Manager](apps/ppsspp.md) and
[Win Vita3K Manager](apps/vita3k.md) play PS4, PS5, PS3, PS2, PSP and PS Vita games.
[Win Xenia Manager](apps/xenia.md) plays XBOX 360 games. Each installs its emulator and finds your games. Win Game
Loader starts the PS5, PS4, PS3, PS2, PSP, PS Vita and XBOX 360 games.
</div>
<div class="home-card" markdown>
#### :material-cast: Remote Play

[Win PS Remote Play](apps/consoles.md) streams your PS4 or PS5 to the board over your home network.
[Win XB Remote Play](apps/clb.md) streams your XBOX, or games from XBOX Cloud Gaming.
</div>
<div class="home-card" markdown>
#### :material-trophy-outline: PlayStation extras

[Win PlayStation Quiz](apps/quiz.md) is a quiz against the clock, with scores and trophies.
[Win DatStation](apps/datstation.md) has PlayStation console history, system versions, region codes and user
guides.

[Win Game Benchmark](apps/benchmark.md): Runs a game's own benchmark six times on Windows and compares its frame rate with Bazzite's.

[Win Game Loader](apps/loader.md) starts PS5, PS4, PS3, PS2, PSP, PS Vita, XBOX 360 and GOG games and other Windows games without Steam or GOG Galaxy open.

[Win Settings Manager](apps/settings.md) turns off parts of Windows that a game does not need, and puts them back.

[Logwatch Manager](apps/logwatch.md) keeps the logs of the driver, Windows, the apps and the games, and searches them at once.

[Win Garbage Remover](apps/garbage.md) finds crash dumps, old temporary files, caches and the Recycle Bin, and deletes what you check.


</div>
</div>

[All the apps](apps/index.md){ .md-button }
</div>
</section>

<section class="home-section home-section--light" markdown>
<div class="home-section__inner home-split" markdown>
<div markdown>
## One dashboard for all the apps

The portal installs, opens, updates and removes the apps. It runs fullscreen, and you use it with the keyboard,
the mouse or a controller. Each app is a tile. Press a tile to open its app. The tile's menu installs or removes the
app. An orange dot shows an update. An orange triangle marks an app that **changes the board**. The portal asks
before it installs or opens such an app.

[About the portal](portal.md){ .md-button }
</div>
![The portal with its app tiles](images/home/portal.webp){ .home-split__picture }
</div>
</section>

<section class="home-section home-section--accent" markdown>
<div class="home-section__inner" markdown>
## Get started

Ready to set up your BC-250 board? Download the newest portal on the board.
It is the latest release on GitHub.

[:material-download: Download](https://github.com/RobertoTorino/bc250-windows/releases/latest){ .md-button .md-button--primary }
[Install steps](install.md){ .md-button }
</div>
</section>

<section class="home-section home-faq" markdown>
<div class="home-section__inner" markdown>
## FAQ

### Do the apps change my board?

Only the apps with an orange triangle on their tile do. These changes are all software-only, and you can undo them. The
portal asks before it installs or opens such an app. The chapter of each such app opens with a **Changes the board**
box. It says what the app touches and what stays after a restart or a power off. It says what the app never touches,
such as the BIOS or the firmware. It also says how you undo the change. The portal shows the same text when you
hover over the tile.

### How do I undo a change?

You undo it in the app that made it. Removing an app does not undo what it changed on the board. So undo the change
first.

### Do I have to install the apps one by one?

No. You install the portal, and the portal installs, updates and removes the apps. It takes each app from a tested
release. It checks that release before it unpacks it. See [Install](install.md).

### Does it work on other boards or systems?

The suite is made for the AMD BC-250 running Windows 11, and tested on it.

### How do I check a download?

Every release comes with a `SHA256SUMS` file. See the [security policy](SECURITY.md#verifying-a-download).

### Is it open source?

Yes. The code of every app is on [GitHub](https://github.com/RobertoTorino/bc250-windows), licensed under the terms
below.

### What does the suite know about me?

Nothing that it sends anywhere. It has no accounts, statistics or crash reports. What goes over the network, and
when, is on the [Privacy](privacy.md) page.

### Where do I get help?

Open an issue on [GitHub](https://github.com/RobertoTorino/bc250-windows/issues). For a security problem,
use **Security → Report a vulnerability** instead, as the [security policy](SECURITY.md) says.

## License

The suite is licensed under GPL-3.0-or-later. Each application retains its own individual license.

The icons were generated using AI tools and subsequently refined by hand in Photoshop. The music used in the video
tours was also generated using AI tools.

The portal's welcome sound was produced using Nexus Remix Studio, with a voice generated through Nexus TTS. All other
sounds were created without AI assistance.

The portal's intro sound is generated entirely through arithmetic operations in its own code
(`tools/make_portal_sounds.py`). The portal's controller-action sound and the music for Win PlayStation Quiz were
manually created in Audacity.

All assets are distributed under the license applicable to their respective folders, in the same manner as the
accompanying code.

</div>
</section>
