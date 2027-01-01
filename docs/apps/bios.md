<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win BIOS Reader](../assets/bios/win-bios-reader.webp){ .app-logo }

# Win BIOS Reader

Win BIOS Reader shows the BIOS settings of the **AMD BC-250** on **Windows**. The layout is like the BIOS setup
screen, hidden menus included. The app only reads. Nothing on the board or in the BIOS changes.

It also tells a stock BIOS from a modded one and says what gave it away.

## Using it

The window opens on **This board**. It shows the setup screens of the board's BIOS release. The values show `[?]`
until you choose **Read values**.

- **The top row:** The app's own tabs. The row below it holds the BIOS's tabs.
- **About:** Shows the app's name and version. When the board is shown, it also says whether you have read the
  values. After a read, it names the variables the BIOS does not let Windows read.
- **BIOS:** Shows the BIOS version and date, and whether the BIOS is stock or modded, with the reasons. It also
  says whether you see the board or a dump. A tab of the BIOS, or Esc, goes back to the setup screens.
- **Tabs:** The BIOS's tabs are Main, Advanced, Security, Boot and Save & Exit. After them come the pages other BIOS
  modules add, such as AMD CBS, network and recovery. Left and Right switch tabs. A narrow window cuts off
  the last tabs at the edge. Left and Right bring them into view.
- **Items:** Up and Down select an item. Enter opens a submenu. Esc goes back. The right side shows the item's
  help, its value and default, and its options. It also shows where the BIOS stores it, for example
  `AmdSetup + 0x25F (4 bytes)`.
- **Lines without a name:** The BIOS names some lines only while it runs, such as a boot device in Boot Override.
  Such a line has no name in the file. A link shows the name of the menu it opens. The app leaves out any other
  line without a name. A blank spacer stays blank, as on the BIOS's own screen. The BIOS's own text between the
  settings wraps to the list's width.
- **Show hidden items** (or H): The tab shows `[On]` or `[Off]`. On also lists what the BIOS does not show, in
  gray italics. The extra **Not linked** tab opens the menus that no menu links to. Each hidden item gives its
  reason, one of these:
    - hidden always
    - hidden by the value of another setting
    - a menu behind a hidden link
    - a menu no link leads to
- **Read values:** Reads the values of the settings from the board. See below.
- **Open dump:** Opens a BIOS image made earlier. **This board** goes back to the running board.

### Read values

Windows lets only an administrator read the BIOS's UEFI variables. When you choose **Read values**, the app asks
first. Then Windows asks for an administrator's approval, for this read only.

- The app starts itself again as administrator, with no window.
- That copy reads only the variables the setup screens keep their settings in.
- It never reads a variable that may hold personal data, such as Wi-Fi networks, boot entries, keys or passwords.
- It writes no variable and ends right after the read.

The two files of the read sit in `%LOCALAPPDATA%\bc250-windows-suite\win-bios-reader` while it runs. The app
removes them afterward. The values stay in the window until it closes.

### What this board shows without a dump

The BIOS's version, vendor and date come from Windows' record of the BIOS, with no administrator. The setup screens
come from a table built into the app, one per known BIOS release (P5.00). For another release, open a dump. The app
then reads the screens from the dump.

A BIOS keeps some variables to itself once the system runs. The About page names each variable the BIOS did not let
Windows read. Their options show `[?]`, and their help shows the default. A dump of the flash chip has every
variable.

## Where the settings come from

The BC-250 runs an AMI Aptio BIOS. It keeps its settings as UEFI variables in the NVRAM part of the BIOS flash
chip.

| Variable | What it holds |
|---|---|
| `AmdSetup` | the AMD CBS options (CPU, memory, GPU) |
| `Setup` | the main Aptio options (Advanced, Chipset, Boot) |
| `StdDefaults` | the default values, only in a flash dump |
| `AMITSESetup` | settings of the setup screen itself |

A variable is just bytes. The BIOS image holds the names, allowed values and menus of the options as forms
(HII/IFR). These forms map each byte in `Setup` or `AmdSetup` to an option such as "UMA Frame Buffer Size". They
also hold the conditions under which the setup screen hides an option or a menu. That is how the app knows what the
BIOS hides.

## A dump of the BIOS flash chip

Win BIOS Reader cannot read the flash chip itself. flashrom reads the board's own chip with its `internal`
programmer, and flashrom builds that programmer for Linux and the BSDs only. Make the dump there, for example with
BC-250 BIOS Reader on Bazzite. Then open it here with **Open dump**.

The BC-250's BIOS sits on a **Winbond W25Q128.V** (16 MiB, SPI) behind the AMD FCH.

A dump is your board's own firmware, with its settings. Keep it to yourself.

## Unpacking a dump

The app unpacks a dump itself. You can also look inside one by hand. A dump is a 16 MiB image, and about 80 % of it
is empty (`0xFF`). [UEFITool](https://github.com/LongSoft/UEFITool) opens it. Its command-line tool UEFIExtract
unpacks it:

```powershell
UEFIExtract.exe bios.bin report     # bios.bin.report.txt: a list of everything in the image
UEFIExtract.exe bios.bin all        # bios.bin.dump\: every volume, file and section as a folder
```

What is inside:

- **The NVRAM store** (the first volume): Every UEFI variable, `Setup`, `AmdSetup`, `StdDefaults` and
  `AMITSESetup` among them. A variable saved more than once is a chain of entries, and the last one is current.
- **The firmware volumes:** The BIOS code. The main volume is LZMA-compressed, so its text is not readable in the
  raw dump.
- **The setup modules** in the firmware volumes hold the forms (IFR) and their strings. The strings are the option
  names in `en-US`. On the BC-250 these are `Setup` (the main menus) and `CbsSetupDxe` (AMD CBS), plus small ones
  for the network card, HTTP boot, NVMe, the Super I/O and recovery.
  [IFRExtractor-RS](https://github.com/LongSoft/IFRExtractor-RS) turns them into readable text.
- **The SMBIOS data:** The BIOS vendor, version and release date (`American Megatrends Inc.`, `P5.00`,
  `05/03/2022`).

## Stock or modded

- **With a dump** (certain): The app compares the setup screens in the dump with those of the stock release of the
  same version, byte for byte. A modded BIOS changes them to show hidden menus. The **BIOS** tab then lists the
  changed screens. It also lists the menus that stock hides and this BIOS shows.
- **Without a dump** (a strong hint): The app looks at the version string and, after **Read values**, at the size
  of the `AmdSetup` variable. A modded BIOS often names itself in the version string. The size changes when the AMD
  CBS screens change. Many modded BIOSes keep the stock version string, so only a dump proves a BIOS is stock.

## Install

Install it from the portal, on the **System** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\bios\run.ps1
```

A release of the app is `win-bios-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

`--purge` also removes the app's log.

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-bios-reader\app`: the program, `Win-BIOS-Reader.exe`.
- A Start-menu entry named Win BIOS Reader, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-bios-reader\app\Win-BIOS-Reader.exe"                     # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-bios-reader\app\Win-BIOS-Reader.exe" --dump bios.bin     # open a dump
& "$env:LOCALAPPDATA\bc250-windows-suite\win-bios-reader\app\Win-BIOS-Reader.exe" --version           # the app's and core's version
```

`--build-table DUMP` makes the built-in table of a stock release from a dump of it.

## Files

- `%APPDATA%\bc250-windows-suite\win-bios-reader.ini`: the settings. The app keeps no values of the BIOS.
- `%LOCALAPPDATA%\bc250-windows-suite\win-bios-reader`: the two files of a read of the values, while it runs, and
  the app's log, `win-bios-reader.log`. The log says what you opened or read, and why it failed. It has no values.

## Privacy

The app collects no personal data and sends none. It makes no network requests. A read of the values never
touches a variable that may hold personal data. The values go from the read to the window in a file, which the app
then removes. They never leave your computer.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `bios_reader/` at the app root, with the built-in tables in `bios_reader/tables/`
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

`device.py` asks Windows, through the registry and kernel32. `firmware.py` and `hii.py` read a BIOS image. `bios.py`
turns them into setup screens. The tests use a synthetic BIOS image (`tests/fake_bios.py`) and a fake board. So
they run on any computer and never ask for an administrator. `BC250_BIOS_DUMP` names a real dump for one more test.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\bios\tests     # this app's tests only
```

## License

GPL-3.0-or-later. See [LICENSE](https://github.com/RobertoTorino/bc250-windows/blob/main/apps/bios/LICENSE).
