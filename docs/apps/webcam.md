<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Webcam Manager](../assets/webcam/win-webcam.webp){ .app-logo }

# Win Webcam Manager

Win Webcam Manager makes the **PS5 HD Camera (CFI-ZEY1)** a webcam on **Windows**. After that, OBS, a browser, Discord
or any other app can use it like any USB camera. The app does not change the board's settings.
**Allow access** gives the camera a driver that ships with Windows.

## How the camera works

The camera has no memory of its own. When you plug it in, it is only a bootloader. A bootloader is a small program
that waits for the real firmware. Windows lists it as **USB Boot**, with USB ID `05a9:0580`:

```powershell
Get-PnpDevice -PresentOnly | Where-Object InstanceId -like 'USB\VID_05A9*'
```

A PlayStation sends the firmware each time you plug in the camera, and this app does the same. Then the camera
leaves the bus. It comes back as a USB video camera, with USB ID `05a9:058c`. From there on, Windows' own webcam
driver drives it. Every app lists it as **USB Camera-OV580**.

The camera needs a **USB 3 port** (5 Gbit/s). These ports are usually blue. The bootloader also starts on a USB 2
port, but the video does not fit through it. The **USB speed** box shows the port's speed. It turns orange on a port
that is too slow.

## The window

The window fills the screen. It works with a mouse, a keyboard or a controller. The settings symbol at the top right
switches the full screen off. The window has two pages:

- **Picture** shows what the camera sees. Its buttons are under [The picture](#the-picture).
- **Camera** shows the state of the camera, and its text says what to do next.

Three symbols stand at the left. The refresh symbol looks for the camera again, and retries what failed. The
camera symbol saves the picture. The info symbol says what the app does. The app also looks for the camera by itself.
It does so every second, and every 3 seconds while you use another window.

Five boxes stand on the **Camera** page. A box with an orange frame needs your attention.

| Box | What it shows |
|---|---|
| **PS5 HD Camera** | The camera's state, such as **Not found**, **No access**, **No firmware** or **Ready** |
| **USB speed** | The speed of the camera's port |
| **Driver** | **None**, **WinUSB** for the bootloader, or **Webcam** once Windows' webcam driver has the camera |
| **Firmware** | The firmware file the app has. Hover it for the file's SHA-256 and its path. |
| **Exposure** | **Auto** while the app keeps the camera's exposure on automatic |

The buttons under the boxes are the actions. A button is gray when its action does not apply now.

## Allow access

Windows gives the bootloader no driver by itself. **Allow access** gives it Microsoft's own WinUSB driver. That
driver ships with Windows. The app asks first, and then Windows asks for an administrator's approval. This is the
app's only administrator step.

Windows keeps a device for each USB port. So you press **Allow access** once for each port you plug the camera into.
The button has the accent color, because Windows asks for an administrator. On a port that has the driver, the button
is gray. The driver stays on that port when you remove the app.

## The firmware

The firmware is Sony's, so the suite does not include it. Two buttons get it:

- **Download** gets the firmware from a project that publishes it. The app downloads one fixed version of the file
  and checks its SHA-256. So it uses the file it was tested with, or nothing. The button is gray when the app has
  that file already.

    | Camera | Firmware | From |
    |---|---|---|
    | PS5 HD Camera | 21.01-03.20.00.04 (67 KB) | [prosperodev/hdcamera](https://github.com/prosperodev/hdcamera) |

- **Use a file** takes a firmware file you have.

The app checks the SHA-256 of the file it has, and it names the files it knows. For a known file, the
**Firmware** box shows its version. For a file of your own, it shows **Own file** and gets an orange frame. The
projects that publish the files quote the SHA-1.

| Firmware | SHA-256 | SHA-1 |
|---|---|---|
| PS5 HD Camera 21.01-03.20.00.04, the download | `10af1aee76fe0057a88db7ebf5f3ebf32430633effb93722be4cd0a9ed4fce54` | `0fa4da31a12b662a9a80abc8b84932770df8f7e1` |
| The same with the Discord and gamma fix | `42ce5f7033a1115988cada3ebb8e0a143e8b241661f203a12275354dd2ba0bf6` | `a5d8aadab91d78e33f4c038798c047066e6713d7` |

Any other file of a sensible size is your choice, and the app calls it an own file. The app refuses a file larger
than 1 MB, and a file it knows to be the PS4 Camera's firmware. It keeps the file as
`%LOCALAPPDATA%\bc250-windows-suite\win-webcam\firmware\cfi-zey1.bin`.

## Loading the firmware

**Load firmware** sends the firmware to the camera now. The camera comes back as a webcam within 10 seconds, or the
app says what went wrong.

With **Load by itself** on, the app sends the firmware without a click. It does so once for each time you plug in the
camera, and only while the app is open. After a load that failed, the state is **Not loaded**, and the text says why.
Unplug the camera and plug it in again to try once more.

## USB bandwidth

The firmware asks for the largest video stream USB 3 has. That is about 3 Gbit/s, reserved in every mode. Some USB
controllers cannot give that. Then the largest modes give no picture. The **USB bandwidth** button chooses what the
camera asks for:

| Setting | What it asks for |
|---|---|
| **Reduced** (the default) | Two thirds, about 2 Gbit/s |
| **Full** | The firmware as it is |

The app changes only the copy of the firmware that it sends. It changes 2 bytes of the camera's USB description.
The file itself stays as it is. A change takes effect the next time the app sends the firmware. So unplug the camera
and plug it in again.

## The exposure

Left to itself, the camera keeps a short exposure, and its picture is close to black. So the app sets the camera's
exposure to automatic once the camera is a webcam.

Windows switches off a camera that no program uses. The camera has no memory, so it wakes with its own dark exposure
again. To prevent that, the app keeps the camera open while it runs, without taking its picture. **Leave the app open
while you use the camera in another app.** The **Exposure** box shows **Auto** while the app does this.

When the box shows **Own**, the app could not set the exposure. Hover the box for the reason. The refresh symbol
tries again.

## The picture

Once the camera is a webcam, the third button on the **Picture** page offers every mode the camera reports, each frame
size at each of its rates. The camera has two image sensors, and its modes are of these kinds:

| Kind | Frame sizes |
|---|---|
| One camera | 1920 × 1080, 1280 × 800, 960 × 520, 640 × 376, 448 × 256, 320 × 184 |
| Both cameras, side by side | 3840 × 1080, 2560 × 800, 1920 × 520, 1280 × 376, 896 × 256, 640 × 184 |
| Both cameras and smaller copies of them | 5148 × 1088 |

The list shows what your camera reports, with the largest one-camera mode first. A size with more than one rate opens
a list of its rates. **Start** shows the picture in the window.

Not every mode gives a picture. When the camera sends nothing for 4 seconds, at the start or later, the window says so
and stops the preview. Then choose another mode or rate.

For a side-by-side mode, the fourth button picks the whole frame or either half. Each half is the lens on that side as
you face the camera. So the left half is the lens on your left.

### Picture settings

The fifth button, **Picture settings**, opens the settings beside the picture. So you see each change right away. The
button is gray until the camera is a webcam.

| Setting | What it does |
|---|---|
| **Brightness** | Makes the whole picture lighter or darker |
| **Contrast** | Makes the difference between light and dark larger or smaller |
| **Gain** | Amplifies the picture. More gain helps in a dark room, but gives more noise. |
| **White balance** | Makes the colors cooler or warmer. **Automatic** leaves it to the camera. |
| **Against flicker** | Fits the camera to the lamps: 50 Hz in Europe, 60 Hz in North America |

- **−** and **+** change a value. The camera itself reports the lowest and the highest. A setting that it does not
  report is gray.
- The value between them is a button too. It puts that one setting back to the camera's own.
- **Defaults** puts them all back.
- **Back** returns to the other buttons. The values stay.

The settings count for every app that shows the camera. The camera forgets them when you unplug it. So the app keeps
your values, and sets them again each time the camera is ready. When the **Exposure** box shows **Own**, the button is
gray. The refresh symbol tries again.

### Saving a picture

The camera symbol saves what the preview shows as a PNG, at the camera's own size. The preview shows up to 30
frames a second. Other apps can show the camera while the preview runs.

### Full screen

**Full screen** shows the picture over the whole screen. It starts the preview if the preview is not running. The row at
the bottom holds its buttons. The line above the row shows the mode and the zoom. While it records, the line also
shows the recording's time.

| Button | What it does |
|---|---|
| **Screenshot** (S) | Saves what the screen shows as a PNG in your **Pictures** folder |
| **Record**, **Stop** (R) | Starts a recording of what the screen shows, and stops it. The recording goes to your **Videos** folder. |
| **Gray**, **Color** (G) | Switches to black and white, or back to color. The app remembers your choice. |
| **Zoom −**, **Zoom +** (−, +, mouse wheel) | Zooms out or in. The steps are 1x, 1.5x, 2x, 3x and 4x. |
| the arrow keys | Go from button to button. While the picture is zoomed in, they move it. |
| a drag with the mouse | Moves the zoomed picture |
| **Mode −**, **Mode +** (PageUp, PageDown) | Goes to the mode before or the next one. The picture starts again in that mode. |
| **Close** (Esc) | Goes back to the window. A recording stops, and the app keeps it. |

Screenshots and recordings show what you see, also zoomed in and in black and white. Each goes in a **Win Webcam
Manager** folder. Its name holds the date and the time (`Win Webcam Manager 2026-11-01 21-04-09.png`). After a
screenshot, Explorer opens on that folder with the new file selected.

A recording is an MP4 at the mode's size, or the size of the half you chose. It has at most 30 frames a
second. The app writes it with Windows' own H.264 encoder. Without one, the app says so and records nothing.

The mode does not change while the app records. Stop the recording first. If the camera stops sending, the screen
says so and stays open. Then choose another mode with **Mode −** or **Mode +**. When you close the app while it
records, it stops the recording and writes its file first.

## Using it in other apps

Any app that uses a webcam finds the camera as **USB Camera-OV580**. A one-camera mode such as 1920 × 1080 gives an
ordinary webcam picture. Choose the resolution in the app if it offers one.

## PS4 Camera

A PS4 Camera on Sony's PlayStation Camera Adapter (CFI-ZAA1) starts as the same bootloader. The app knows it by the
adapter between them and shows **Not usable**. The app has no firmware for it and does not load it.

## Install

Install it from the portal, on the **Management** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\webcam\run.ps1
```

A release of the app is `win-webcam-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings, log and firmware
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, log and firmware
```

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-webcam\app`: the program, `Win-Webcam-Manager.exe`.
- A Start-menu entry named Win Webcam Manager, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-webcam\app\` | The program, `Win-Webcam-Manager.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-webcam\firmware\cfi-zey1.bin` | The camera's firmware |
| `%LOCALAPPDATA%\bc250-windows-suite\win-webcam\win-webcam.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-webcam.ini` | The settings |
| `Pictures\Win Webcam Manager\` and `Videos\Win Webcam Manager\` | The full screen's screenshots and recordings |

## Privacy

The app uses the network for one thing. **Download** gets the firmware file from GitHub, after it asked you. It
sends nothing about you or the camera. See [Privacy](../privacy.md).

## When something does not work

- **The state says Not found:** Windows lists no USB device with vendor ID `05a9`. Try another USB 3 port or cable.
  The PowerShell line under [How the camera works](#how-the-camera-works) shows what Windows sees.
- **Allow access says Windows did not install the driver:** the app's log has Windows' reason. Unplug the camera,
  plug it in again and try once more.
- **The app sent the firmware, but the camera did not come back:** unplug the camera and plug it in again. With **Full**
  bandwidth, try **Reduced**.
- **The upload failed halfway:** unplug the camera and plug it in again. That starts the bootloader clean.
- **The picture is dark in another app:** open this app and leave it open. See [The exposure](#the-exposure).
- **A mode gives no picture:** choose another mode or rate. With **Full** bandwidth, try **Reduced** and plug the
  camera in again.

## Development

The app is `apps/webcam/` in the repository:

- `webcam/`, the Python package
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

| File | What it does |
|---|---|
| `devices.py` | Reads Windows' USB devices, their drivers and their port speed |
| `camera.py` | Finds the camera among them and names its state |
| `driver.py` | Gives the bootloader the WinUSB driver, in an elevated copy of the app |
| `winusb.py` | Opens the bootloader through `winusb.dll` |
| `firmware.py` | Downloads, checks and keeps the firmware file |
| `loader.py` | Sends the firmware and waits for the webcam |
| `picture.py` | Sets Auto Exposure and keeps the webcam's driver open |
| `controls.py`, `settings_side.py` | The picture settings, and their buttons beside the picture |
| `modes.py`, `preview.py` | The camera's modes and its picture, through Qt Multimedia |
| `full_picture.py`, `record.py` | The full screen, its screenshots and its recordings |
| `settings.py` | The app's settings |
| `main_window.py` | The window |

The code for USB, the driver, the exposure and the picture settings uses Windows' own libraries through Python's
`ctypes`. The picture and the recordings go through Qt Multimedia. The app brings no USB library and no driver. The
tests give the window a fake camera, so they run on any computer. The window is tested offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\webcam\tests     # this app's tests only
```

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- The elevated copy does one thing. It installs Microsoft's WinUSB driver on a device with USB ID `05a9:0580`, and
  refuses every other device.
- The firmware download is one fixed file. The app uses it only when its size and SHA-256 are the expected ones.
- The dependencies are PyQt6 and pygame-ce. pygame-ce reads the controller. The requirements pin PyQt6 to a major
  version (`PyQt6>=6.11,<7`). The release's program carries the PyQt6 and the `bc250_core` it was tested with.
  [Nexus Dependencies](../development/dashboard.md#deps) lists the version and its known vulnerabilities, from a
  checkout.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## Credits

The PS4EYECam driver by Antonio Jose Ramos Marquez found the upload protocol. [PS Move
API](https://github.com/thp/psmoveapi) uses it, and this app follows its camera firmware loader. The firmware file
and the camera's USB description come from [prosperodev/hdcamera](https://github.com/prosperodev/hdcamera).

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License. The camera's firmware is
Sony's and is not part of the app.
