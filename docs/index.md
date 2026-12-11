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
![A steel gray controller](images/home/controllers/ds4.webp){ .home-hero__controller }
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
#### :material-leaf: Sustainable

The board itself: test it, tune it, unlock it, cool it, and keep it running well for a long time.

[Win Board Test](apps/check.md): Read-only diagnostics of the board. Always installed.

[Win SSD Check](apps/ssd.md): The health, power cycles and power-on hours of the NVMe drives.

[Win System Overlay](apps/overlay.md): A small always-on-top window with the live system values: CPU, GPU, memory, temperatures, network and disk.

[Win Persistent ACPI](apps/acpi.md): Gives the CPU its frequency steps and idle states, with a small program that runs before Windows starts.

[Win Core Unlock](apps/cores.md): Tells bad CPU cores apart from an unstable core unlock, before you keep the 8-core unlock.
</div>
<div class="home-card" markdown>
#### :material-expansion-card: Graphics

Graphics features for games on the board's GPU.

[Win Upscaler Manager](apps/upscaler.md) puts an FSR 3.1 drop-in upscaler into games.
</div>
<div class="home-card" markdown>
#### :material-cog-outline: System

Handy tools around the board.

[Win BIOS Reader](apps/bios.md): The BIOS settings as the setup screen shows them, hidden menus included. Stock or modded BIOS. Read-only.

[Win Quickfix](apps/quickfix.md): Shows the optional tools Board Test's tests use and which of them are there. It installs the missing ones.
</div>
<div class="home-card" markdown>
#### :material-tune-variant: Management

Manage what goes with the board.

[Win Password Manager](apps/password.md): Makes a random password of 8 or 15 characters, with a capital letter, a small letter, a number and a special character. It keeps the password nowhere.

[Win SFTP Manager](apps/sftp.md): Moves files between this computer and another one over SFTP, and manages the SSH server of a Linux host.

[Win Controller Manager](apps/controller.md): The DualSense and DualSense Edge. It shows the battery and installs firmware updates from the official server over USB. It also handles the Edge's profiles, with a backup.

[Win Screen Manager](apps/turing.md): CPU, GPU, memory and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"), with the time, the date and the weather, in your own theme and colors.
</div>
<div class="home-card" markdown>
#### :material-gamepad-variant: Gaming

Apps for playing games.

[Win Xenia Manager](apps/xenia.md): Plays XBOX 360 games with Xenia Canary. It installs a pinned build, finds your games and adds them to Steam.

[Win shadPS4 Manager](apps/shadps4.md): Plays PS4 games with the shadPS4 emulator. It installs the newest nightly, finds your games or unpacks them from .pkg files, and adds them to Steam.

[Win PCSX2 Manager](apps/pcsx2.md): Plays PS2 games with PCSX2. It installs a pinned build, takes your PS2 BIOS, finds your games and adds them to Steam.

[Win PPSSPP Manager](apps/ppsspp.md): Plays PSP games with PPSSPP. It installs a pinned release, finds your games and adds them to Steam.

[Win RPCS3 Manager](apps/rpcs3.md): Plays PS3 games with RPCS3. It installs a pinned build and your PS3 firmware, finds your games and adds them to Steam.

[Win Vita3K Manager](apps/vita3k.md): Plays PS Vita games with Vita3K. It installs a pinned build, installs your PS Vita firmware and games through it and adds them to Steam.

[Win PlayStation Quiz](apps/quiz.md): Play a PlayStation quiz against the clock, and keep your scores and trophies.

[Win DatStation](apps/datstation.md): PlayStation console history, system versions, region codes, user guides and news.

[Win XB Remote Play](apps/clb.md): Stream your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board, signed in with your Microsoft account.

[Win PS Remote Play](apps/consoles.md): Stream your PS4 or PS5 (Remote Play) to the board over your home network, with the board's controllers.

[Win KytyPS5 Manager](apps/kytyps5.md): Plays PS5 games with the KytyPS5 emulator. It installs a pinned build, finds your games and adds them to Steam.

[Win Webcam Manager](apps/webcam.md): The PS5 HD Camera (CFI-ZEY1) as a webcam. It gives the camera its driver once, loads its firmware and shows its picture.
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
app. An orange dot shows an update. The portal marks the apps that **change the board**. It asks before it installs or
opens them.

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

Only the apps marked **changes the board** do. These changes are all software-only, and you can undo them. The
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

Yes. The code of every app is on [GitHub](https://github.com/RobertoTorino/bc250-windows), under the licenses
below.

### What does the suite know about me?

Nothing that it sends anywhere. It has no accounts, statistics or crash reports. What goes over the network, and
when, is on the [Privacy](privacy.md) page.

### Where do I get help?

Open an issue on [GitHub](https://github.com/RobertoTorino/bc250-windows/issues). For a security problem,
use **Security → Report a vulnerability** instead, as the [security policy](SECURITY.md) says.

## License

The suite is under GPL-3.0-or-later. Each app has its own `LICENSE`.

Generative AI tools made the icons, and they were then edited by hand in Photoshop. Generative AI tools also made the
music of the video tours. The portal's welcome sound comes from Nexus Remix Studio, with a voice that Nexus TTS
generated. The other sounds were made without AI:

- the portal's intro sound, which its own code makes from arithmetic alone
- the portal's sound on a controller action, made by hand in Audacity
- Win PlayStation Quiz's music, made by hand in Audacity

They are all under the license of the app or tool they come with, like its code.

</div>
</section>
