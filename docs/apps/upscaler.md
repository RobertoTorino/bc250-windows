<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Upscaler Manager](../assets/upscaler/win-upscaler.webp){ .app-logo }

# Win Upscaler Manager

Win Upscaler Manager puts **[HelixSR](https://github.com/lonewolf0622/HelixSR)** into games on an **AMD BC-250**
board running **Windows**. It also keeps track of where it put HelixSR. HelixSR is an FSR 3.1 drop-in upscaler with
DLSS-style neural networks. It runs NVIDIA's DLSS Model E network as plain compute shaders on an AMD GPU. Games talk
to it as FSR 3.1. The app is a PyQt6 front-end.

The app sets up the latest HelixSR only, version 3. What goes into a game with FSR 3.1 is **HLX FSR 4**, HelixSR's
FSR 4-class upscaler. It is one DLL from the release's `HLX-FSR4` folder, and it comes built with its network inside.
Nothing is built on the PC for it.

HLX FSR 4 is not an injector. It replaces the `amd_fidelityfx_upscaler_dx12.dll` / `amd_fidelityfx_dx12.dll` that a
game ships with. To deploy it, the app renames the game's DLL to `*.original.dll`. Then it puts HLX FSR 4 in its
place, under the same name. The `*.original.dll` is the backup, and HLX FSR 4 still uses it. It lists the game's own
FSR after its own upscalers.

The app does exactly that, and you can undo it. It touches nothing else on the system. You need no launch options.
Windows loads the DLLs in a game's folder by itself. In the game, pick **AMD FSR**. Games without FSR 3.1 get
**HelixSR Scaler**, with HLX DLSS, as described below.

---

## What it manages

- **Setup in one click.** *Download and build* gets the latest HelixSR release from
  [GitHub](https://github.com/lonewolf0622/HelixSR/releases). The release is about 280 MB. It checks the release
  against the SHA-256 that GitHub publishes for it. It imports HLX FSR 4 from the release's `HLX-FSR4` folder, which
  comes built.

    Then it builds HLX DLSS's network into the release's `HelixSR\helixsr.dll`, for HelixSR Scaler. For that, it
    reads the exact URLs and SHA-256 sums that the release's setup scripts pin. It downloads what the PC still needs
    **in parallel**, and it verifies each file:

    - NVIDIA's DLSS 310.7.0 DLL, 59 MB, from NVIDIA's GitHub under NVIDIA's license
    - Microsoft's DirectX Shader Compiler, 42 MB
    - Python's embeddable package from python.org, 13 MB
    - numpy for it from PyPI, 13 MB

    It builds the network with live output and imports the result as the payload. The payload is your copy of a
    HelixSR release, described below. The app deletes the DLSS DLL afterward. The release downloads go into
    `%LOCALAPPDATA%\bc250-windows-suite\win-upscaler\work`. Python, numpy and the shader compiler go into
    `%LOCALAPPDATA%\bc250-windows-suite\win-upscaler\HelixSR`, and the setup uses them again next time.

    You can use a DLSS 310.7.0 DLL from a game you own instead. Check **Use a nvngx_dlss.dll already on this PC**
    and let *Find in Steam* find it. It compares checksums and offers only the exact build HelixSR pins. That skips
    NVIDIA's download.

    The build itself is HelixSR's own builder, `setup/helixsr_setup.py`, unchanged. The app runs it as the release's
    `helixsr-setup.ps1` runs it, with the same Python, numpy and shader compiler. It does not run that script
    itself. The script keeps its downloads in `%LOCALAPPDATA%\HelixSR` and ends with its own game installer. The
    build compiles the network's shaders and takes minutes. The Setup page shows the elapsed time.

    The builder can also build frame generation for HelixSR Scaler, about 400 MB from NVIDIA. The app does not
    deploy that, so it skips this step (`--no-fg`). Then the app checks that `helixsr.dll` carries the network. When
    the build fails, HLX FSR 4 is ready all the same, and the Setup page says why.

    *Native Vulkan kernels for HLX DLSS* is off by default. It builds the network for Vulkan too. Vulkan games then
    run HLX DLSS in Vulkan instead of through HelixSR Scaler's DirectX 12 bridge. The build then takes longer. It
    uses the same shader compiler. If you turn it on later, *Download and build* builds again. The Overview says
    whether the payload has them. Deploy again per game afterward.

    The whole release stays in the payload, because HelixSR Scaler and HelixSR's installer run from it. It is kept
    as hard links where it can, so it takes no second copy. Only the Deploy and Games pages change your games.
    When a later major version is out that the app does not support yet, the Setup page says so. The app then keeps
    getting the newest release it supports.

- **Update checks.** The app compares the payload with the latest HelixSR release on GitHub. It does that at start,
  with one small request, or when you click **Check now**. You can turn off the check at start. The app itself is
  updated through the BC250 Windows Suite portal.

    The Overview flags a newer HelixSR. Building again updates the payload, and deployed games then show *Older
    build*. After a build the app offers to update them. *Update older games* on the Overview does the same, for
    older builds and for games whose own DLL is back. *Download and build* needs about 1.5 GB free where it
    downloads and builds. It does not start with less.

    When the latest release does not work for a game, please open an issue at
    [HelixSR](https://github.com/lonewolf0622/HelixSR/issues). HLX FSR 4 writes its log, `HLX_FSR.log`, next to its
    DLL in the game folder.

- **Games.** The Games page lists every Steam game. It looks through each one in the background for an AMD FSR
  3.1 DLL. The games that have one come first, with HelixSR's state in each:

    - *Not installed*
    - *HelixSR x.y.z installed*
    - *Another HelixSR build installed. HelixSR a.b.c is available.*, when the payload has another build
    - *The game put its own DLL back*

    The others are grayed out. Games that only offer DLSS, XeSS or FSR 2 can still use HelixSR through HelixSR
    Scaler. *Open on Deploy page* takes them there.

    *Run with HelixSR*, or a double click, puts HelixSR in when it is missing or older. It does the same when a
    game update put the game's own DLL back. Then it starts the game through Steam
    (`steam://rungameid/<AppID>`). It asks before the first install into a game. It does nothing while the game
    runs, because HelixSR goes in before the game starts. A game runs while a program from its folder runs. Choose
    **AMD FSR** in the game.

- **Payload.** The payload is one imported HelixSR release, kept under
  `%LOCALAPPDATA%\bc250-windows-suite\win-upscaler\payload`. It holds HLX FSR 4, the release's notices and the
  whole release. The Setup page fills it. You can also fill it by hand. *Import release folder…* takes a release you
  extracted yourself, and *Import release zip…* takes the download as is. HLX FSR 4 works from either.

    HelixSR Scaler needs HLX DLSS's network. The Setup page builds it. You can also run the release's
    `helixsr-setup.bat` yourself in the extracted folder, then import that folder. The network is built from
    NVIDIA's DLSS DLL. It is NVIDIA's property, so this app never ships it. It is for your own PC and is never part
    of this app or its releases. The app takes HelixSR 3 releases only. The payload survives updates and
    `install.ps1 --uninstall`.

- **Deployments.** The app lists every place it put HelixSR in
  `%APPDATA%\bc250-windows-suite\win-upscaler\deployments.json`. Each one has a live state:

    - *In place*
    - *Older build* or *Newer build*. The payload has changed since, so deploy again to update the game.
    - *Network files missing*, when HelixSR Scaler's HLX DLSS has no network
    - *Original restored*, when a game update or Steam put the game's own DLL back
    - *Removed*, or *Folder gone*

    *Forget entry* drops a line without touching the game. *Update older games* puts the payload's HelixSR into
    every deployment marked *Older build* or *Original restored*. It keeps the game's backup. It leaves a game that
    is running alone. It does not touch deployments of a newer build.

- **Two deploy modes.** The **How** box on the Deploy page offers them.

    - *Replace the selected DLL* is for games with native FSR 3.1. It is the way HelixSR is meant to go in. Pick
      the game folder. The app looks in `steamapps\common` of Steam's folder and of every Steam library in its
      `libraryfolders.vdf`. Steam's folder is the one its registry key names, else where Steam installs itself.
      The app finds every upscaler DLL, backs it up and puts HLX FSR 4 in. Unreal games bury the DLL under
      `Engine\Plugins\...\ThirdParty\Win64`. *Remove* deletes HLX FSR 4's files and gives the `.original.dll` its
      name back. Deploying again over an existing deployment updates HLX FSR 4. A newer build never overwrites the
      real original. HLX FSR 4 uses the game's FSR when it cannot start itself.

    - *HelixSR Scaler* is for games without FSR 3.1. These are games with DLSS, XeSS or FSR 2, also DirectX 11 and
      Vulkan games. HelixSR Scaler is OptiScaler with HelixSR, and it runs HLX DLSS, the network the setup builds.
      Pick the game's folder. The app then has HelixSR's own installer put HelixSR Scaler next to the game's
      `.exe`. That installer is the bridge HelixSR Desktop uses. It runs with the setup's Python.

        It goes in as `dxgi.dll`. When the game has its own `dxgi.dll`, it goes in under another name. The game's
        files it replaces are kept in `HelixSR-Scaler-backup`. `HelixSR-Scaler.files` lists what it put in. So
        HelixSR's own setup and HelixSR Desktop can update or remove it too, and the other way round.

        Pick **DLSS** in the game. **Insert** opens its menu. HelixSR's frame generation is not installed. *Remove*
        puts the game's files back. *Update older games* brings a newer HelixSR in and keeps the game's
        `OptiScaler.ini`.

## Privilege model

Everything runs as your own user, without administrator rights. The game folders under Steam are yours. The payload,
the downloads and the deployment list live in the suite's folders under `%LOCALAPPDATA%` and `%APPDATA%`. The app
only copies, renames and deletes files inside the game folders you point it at and inside its own folders. It
changes no Steam settings and writes nothing in the registry.

## Requirements

```text
PyQt6>=6.11,<7
```

The release's program carries Python and Qt. HLX FSR 4 needs a game with an FSR 3.1 DX12 upscaler. HelixSR Scaler
needs the network that the setup builds. For the game side, see the
[HelixSR README](https://github.com/lonewolf0622/HelixSR#readme).

HelixSR is for RDNA 1 and newer. The DLL that takes the place of a game's FSR 3.1 works in Direct3D 12 games.
DirectX 11 and Vulkan games use HelixSR Scaler.

## Install

Install it from the portal, on the **Graphics** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\upscaler\run.ps1
```

A release of the app is `win-upscaler-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its payload and settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its payload and settings
```

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-upscaler\app`: the program, `Win-Upscaler-Manager.exe`.
- A Start-menu entry named Win Upscaler Manager, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update. `--uninstall` leaves the imported payload and the deployed games alone. `--purge` also
removes the payload, the downloads and the settings. It removes the setup's Python and shader compiler too. The list
of deployed games stays. So a reinstalled app can still restore them.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-upscaler\app\Win-Upscaler-Manager.exe"              # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-upscaler\app\Win-Upscaler-Manager.exe" --version    # the app's version
```

For development on a computer without Steam, three options point the app at other places:

- `--payload DIR` sets the payload folder
- `--deployments FILE` sets the deployment list
- `--work DIR` sets the download folder

`--no-update-check` skips the release lookup at start. The window opens once. A second launch brings the open window
to the front.

## Pages

- **Overview** shows the payload status, with the version from the release's README and HLX FSR 4's DLL. It says
  whether HelixSR Scaler is ready. Its buttons are *Import release folder…*, *Import release zip…* and *Open payload
  folder*. The deployment table has *Open folder*, *Remove HelixSR from game*, *Forget entry* and *Update older
  games*. *Remove HelixSR from game* restores the game's own files.
- **Setup** shows the release status for HelixSR, with *Check now*. You can pick *Native Vulkan kernels for HLX
  DLSS*. *Download and build* shows its progress and the builder's output. The page also has *Cancel*, *Import built
  release*, *Open work folder* and the optional local `nvngx_dlss.dll`.
- **Games** lists every Steam game with its FSR 3.1 DLL and HelixSR's state. Its buttons are *Run with HelixSR*,
  *Open on Deploy page* and *Rescan*.
- **Deploy** lets you choose a Steam game, or **Browse…** to any folder, such as a game from another store. It scans
  the folder for FSR 3.1 upscaler DLLs. Each one shows whether it is the game's own file or HelixSR. Select the one
  the game loads, usually the only one. Then pick the mode. Deploy or remove.
- **Help** says what the app does, links to this chapter and shows where the app's files are.

The info symbol beside a page's title, the payload's buttons or a mode on the Deploy page opens what it does. The
text has a link to this chapter.

The header shows four things. It refreshes every 5 seconds.

- the payload version
- whether HLX DLSS's network for HelixSR Scaler is built
- the deployments (ok / total)
- the number of Steam games found

## Files

- `%APPDATA%\bc250-windows-suite\win-upscaler.ini`: the settings, with the window's size and page.
- `%APPDATA%\bc250-windows-suite\win-upscaler\deployments.json`: the list of deployed games.
- `%LOCALAPPDATA%\bc250-windows-suite\win-upscaler\payload`: the imported HelixSR release.
- `%LOCALAPPDATA%\bc250-windows-suite\win-upscaler\work`: the downloaded releases.
- `%LOCALAPPDATA%\bc250-windows-suite\win-upscaler\HelixSR`: the setup's Python, numpy and shader compiler.

## Privacy

The app collects no personal data and sends none. It goes over the network for these downloads only:

- GitHub's API and HelixSR's releases, for the update check and *Download and build*
- NVIDIA's DLSS DLL from NVIDIA's GitHub, unless you use one already on this PC
- Microsoft's DirectX Shader Compiler from Microsoft's GitHub
- Python's embeddable package from python.org
- numpy from PyPI (`files.pythonhosted.org`)

You can turn off the update check at start. The other downloads start only with *Download and build*.

## Good to know

- Steam verifies game files on updates and may put the game's own DLL back. The Overview then shows *Original
  restored*, and the backup stays. *Run with HelixSR* or *Update older games* puts HelixSR back.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `upscaler/` at the app root
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

```
upscaler/
  __init__.py       app name, version, the suite's folders
  __main__.py       entry point (python -m upscaler)
  backend.py        pure file logic: payload import, DLL discovery, deploy/remove, HelixSR Scaler through
                    HelixSR's bridge, deployment store, Steam library discovery
  acquire.py        GitHub release lookup, pinned-source parsing, verified parallel downloads,
                    the build (QThread: HelixSR's builder with the embeddable Python) and the update checker
  setup_page.py     Setup page
  main_window.py    header, navigation, polling, confirmations, wiring of page signals to the backend
  pages.py          Overview and Deploy pages
  games_page.py     Games page
  help.py           Help page
  widgets.py        status pills, metric boxes, rounded tooltip
```

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\upscaler\tests     # this app's tests only
```

The tests cover:

- the payload import from folders and zips
- the DLL discovery
- deploy and remove, including deploying over an older build and refusing foreign DLLs
- HelixSR Scaler through a fake bridge
- the deployment store and the Steam library parsing
- the release lookup
- the whole Setup run, with downloads over `file://` URLs and a fake builder
- checksum and builder failures, and a local DLSS DLL
- the main window, driven through its page signals

The backend has no Qt dependency, so you can run it from the command line or reuse it.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License. HelixSR is a separate project
under its own license, the HelixSR Freeware License. This app ships none of it. HelixSR's network files are derived
from NVIDIA's DLSS, and this app never distributes them.
