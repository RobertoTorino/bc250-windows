<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-eye-off-outline:</span>

# Privacy

The BC250 Windows Suite collects nothing about you. It has no accounts, statistics, analytics, crash reports or
advertising. We run no server that anything could go to. What the apps store stays on the board, in your home
folder. The list below names the few things that go over the network, with when and to whom.

Everything about the suite itself is public. The code, the plans and the issues are on
[GitHub](https://github.com/RobertoTorino/bc250-windows). Personal data is the exception. The apps keep it out of
what they show and save where they can.

## What goes over the network

Each request names the app and its version, for example `win-shadps4/<version>`. It says nothing about you. The
servers see your IP address, as any website you open does.

**GitHub** (`github.com`, `api.github.com`, `raw.githubusercontent.com`) serves the releases:

- The [portal](portal.md) downloads the apps you install from the suite's releases. At start, it asks whether a
  newer portal release is out.
- The shadPS4, KytyPS5, PCSX2, PPSSPP, RPCS3, Vita3K and Xenia Managers ask for the emulator's newest release when
  their window opens. They download the release you install.
- [Win Upscaler Manager](apps/upscaler.md#privacy) asks for HelixSR's newest releases when its window opens. You can
  turn this off. Its *Get HelixSR* downloads the HelixSR release you pick.
- [Win Webcam Manager](apps/webcam.md#privacy) downloads the PS5 HD Camera's firmware from a project on GitHub. It
  does this only with **Download**, after it asked you.

**Sony** (`fwupdater.dl.playstation.net`): [Win Controller Manager](apps/controller.md#the-firmware-update) asks Sony's
update server for the controllers' latest firmware when its window opens. It asks at most once a day, and you can
turn this off. It downloads the firmware when you update a controller.

**For HelixSR's build**: [Win Upscaler Manager](apps/upscaler.md#privacy) downloads what HelixSR's setup pins, only
with *Get HelixSR*. Each file is checked against the SHA-256 the setup pins:

- NVIDIA's DLSS DLL from NVIDIA's GitHub (`raw.githubusercontent.com`), unless you use one already on the board
- Microsoft's DirectX Shader Compiler from Microsoft's GitHub (`github.com`)
- Python's embeddable package from python.org (`www.python.org`)
- numpy from PyPI (`files.pythonhosted.org`)

**PyPI and OSV.dev**: [Nexus Dependencies](development/dashboard.md#deps) is a development app that you run from a checkout
of the repository. It sends the names and versions of the Python packages in the apps' environments. It learns from
them whether newer versions or known vulnerabilities exist. The rest of its cards work like this:

- Its cards of the machine's updates, and its hourly check, ask each source's own tool what is newer. These
  tools are winget, rustup and pip.
- Those tools talk to their own servers, as they do when you run them yourself.
- Its emulator and pinned-release cards ask GitHub's API (`api.github.com`) for the emulators' releases. With a
  `gh auth login`, it sends that sign-in's token to GitHub's API only.
- Its card of the PlayStation firmware asks Sony for its firmware lists and reads Sony's system software pages
  (`www.playstation.com`). It sends nothing about the board.

**Only when you ask for it:**

- [Win shadPS4 Manager](apps/shadps4.md#shadnet) lets shadPS4 sign in to the shadNet server you set, with the
  account you set. With an account set up, the app asks that server whether it answers. shadPS4 keeps the password
  unchanged, and shadNet sends it unencrypted. Use a password you use nowhere else.
- [Win RPCS3 Manager](apps/rpcs3.md#rpcn) lets RPCS3 sign in to RPCN, RPCS3's online service, with the account you
  set. The server is `np.rpcs3.net` unless you set another. With an account set up, the app asks that server
  whether it answers. **Create account** sends your email address to the server once. The app does not keep it.
- [Win Board Test](apps/check.md#privacy) pings and resolves `google.com` in its network tests. It also asks
  `www.example.com` for a page header, the server Windows takes its time from, and Windows Update which
  updates are available. Its speed test runs only when you ask for it, against Ookla's servers.
- [Win Quickfix](apps/quickfix.md#quickfix) downloads a tool only when you click **Install** on its group. The tools
  come from these servers:
    - memtest_vulkan, vkpeak and PresentMon from their GitHub releases (`api.github.com`, `github.com`)
    - Ookla's speedtest CLI from Ookla (`install.speedtest.net`)
    - stress-ng from Cygwin's mirror (`mirrors.kernel.org`)
    - Prime95 from mersenne.org (`www.mersenne.org`, `download.mersenne.ca`)
- The share window of [Win Core Unlock](apps/cores.md#the-window) opens Google Drive (`drive.google.com`) in your
  browser. The app uploads nothing. You drag the results file into Google Drive yourself.
- [Win SFTP Manager](apps/sftp.md) connects only to the host you enter. Its profiles keep the host, port, username
  and key path, never a password.
- [Win DatStation](apps/datstation.md#privacy) loads the PlayStation Blog's feed on its News page.
- [Win XB Remote Play](apps/clb.md#privacy) talks to Microsoft's XBOX services when you sign in, refresh, wake a
  console or stream. The sign-in happens in your browser. Its log masks the account's tokens, your gamertag, the
  consoles' IDs and network addresses.
- [Win PS Remote Play](apps/consoles.md#privacy) talks to your PS4 or PS5 on your own network when you search,
  register, wake or stream. **Find my account ID** sends the sign-in's one-time code to PlayStation (PSN) once. The
  sign-in happens in your browser. Its window and log mask the account ID, the online ID and the consoles' addresses.
- **Firmware page** in [Win SSD Check](apps/ssd.md#firmware-updates) opens your default browser at the drive maker's firmware page. For
  another maker it opens a Google search (`www.google.com`). The drive's model goes there.
- **Translate** in [Win PPSSPP Manager](apps/ppsspp.md#renaming-the-files) opens your default browser at Google
  Translate (`translate.google.com`). The game's title goes there.
- The [portal](portal.md) shows the weather in its status only for a place you choose on its Settings page. The
  name you search for goes to Open-Meteo (`geocoding-api.open-meteo.com`, `api.open-meteo.com`). After that, the
  place's coordinates go there every 30 minutes while the portal is not minimized. Open-Meteo needs no account.
  When you click the weather, Brave Browser opens the place's forecast at `www.yr.no`. That sends the place's
  coordinates to Yr.
- [Win Screen Manager](apps/turing.md#settings) shows the weather only for a place you choose. The name you search
  for goes to Open-Meteo (`geocoding-api.open-meteo.com`, `api.open-meteo.com`). After that, the place's
  coordinates go there every 30 minutes while the screen shows its Weather tile. Open-Meteo needs no account.

Links you click open in your browser, under that site's own privacy terms. Examples are a release page and the wiki.

## What stays on the board

Each app keeps its settings in `%APPDATA%\bc250-windows-suite\<app>.ini`. It keeps its data and logs in
`%LOCALAPPDATA%\bc250-windows-suite\<app>`. Nothing goes in the registry. Each chapter has the exact list. The apps
upload none of it. Removing an app with `--purge` removes the settings and logs too.

[Logwatch Manager](apps/logwatch.md#privacy) records more, once you turn on its service: Windows' events, the driver's log,
the logs of the apps and which program connects to which address. It records which program was busiest in each second. It
also records the titles of windows and the words of error messages. It keeps this in
`%ProgramData%\bc250-windows-suite\logwatch` for 4 weeks at most, where only you and an administrator can read it. Its
window masks names, addresses, serial numbers and keys, and leaves out titles and messages.

Some of what the apps store can identify you:

- host names and usernames
- serial numbers
- MAC and IP addresses
- account IDs

An app that shows a path on its screen or writes one in its log writes your folders as `%USERPROFILE%`,
`%LOCALAPPDATA%` and `%APPDATA%`. So your username is not in it. Before you share a log or a screenshot, for
example in an issue, look it over. Remove anything you would rather keep to yourself.

An app's log also has the name of each button you press and each menu entry you choose. That shows what happened just
before a problem. It never has what you type. A host, a user, an account ID, a PIN or a place on a button stays out.

## This wiki

GitHub Pages serves the wiki. So GitHub's
[privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)
applies to your visit, as it does on any GitHub page. The wiki itself adds no analytics and no cookies. Its fonts
and scripts come from the wiki, not from other sites. The theme keeps a little state, such as the search, in your
browser's session storage. That state stays in your browser, and your browser clears it when you close it.

## A privacy problem

We withdraw an app release with a privacy problem. The portal stops offering it and removes it from the boards, as
[the portal](portal.md) describes. To report a problem, open an issue on
[GitHub](https://github.com/RobertoTorino/bc250-windows/issues). If it should stay private until we fix it, use
**Security → Report a vulnerability** as the [security policy](SECURITY.md) says. Leave personal data out of the
report.
