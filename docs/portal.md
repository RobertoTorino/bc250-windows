<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![BC250 Windows Suite](assets/portal/bc250-windows-suite.webp){ .app-logo }

# Portal

The portal is the BC250 Windows Suite's front door. It is one fullscreen view that installs, opens, updates and
removes the suite's apps. It suits a TV and a controller as much as a desk, as Steam's Big Picture does for Steam. It
works with the keyboard, the mouse or a controller. The [Portal Tour](portal-tour.md) shows it in a video of about six
minutes.

The portal opens with a short animated intro of about three seconds, with its own sound. The intro shows the suite's
icon and its name, **BC250 WINDOWS SUITE**, before the view appears. To skip it, press any key, click, or press any
button on the controller. When the intro has played to its end, a short welcome sound follows. A skipped intro gets
none.

**The header** holds these parts:

- The suite's name at the left edge.
- Two white boxes beside the name, the **i** and the number of installed apps. They are described below.
- The orange notice of updates, after the boxes. It shows only when an app has an update or needs a reinstall.
- A line that says in a few words what the open category is for.
- **☰ Settings** at the top right, then **– Minimize** and **✕ Exit** in the corner. **– Minimize** hides the
  portal in the system tray. **✕ Exit** closes the portal.
- A battery for each connected device with one, left of **☰ Settings**. Examples are a controller, a mouse, a
  keyboard and a headset. The level is under it, and the fill turns orange at 20 % or less. A yellow bolt means the
  device is charging. Windows does not report whether a device is charging, so the bolt does not show. Hover over a
  battery to see the device's name. Without such a device, no battery shows.

Under them is the status, one line:

- The weather in the place you chose on the Settings page, after its symbol, as in **Brăila 8°C Partly cloudy**
- The CPU's and the GPU's load and temperature, as in **CPU 12% 54°C | GPU 3% 61°C**
- The date and the time, as in **Thursday 11/5/26 | 07:44 PM CEST**

At the right end of that line stands **Powered by** with the logo of Nagi, the graphics driver for Windows on the
BC-250. In the light theme Silver, the logo has a dark ground. In a window too narrow for both, only the status shows.

Under the status is a row of nineteen big symbols. It starts with **Wiki**, **Portal Tour** and **Website** and ends
with **Changelog**. You can read about these four below. Four act on the apps:

- **Refresh**, two circling arrows, checks again which apps you have
- **Sys info**, a chip
- **Install all apps**, a grid of apps with an arrow down
- **Install all updates**, a circular arrow around an arrow down

Eleven are shortcuts to what is outside the suite:

- **Files**, a folder
- **Steam**
- **Discord**, a round face with two eyes
- **YouTube**, a screen with a play triangle
- **Twitch**, a speech bubble with two eyes
- **GitHub**, a cat in a disc
- **Bluetooth**
- **Network**
- **Volume**, a loudspeaker
- **Screen**, a screen on its foot
- **Screenshot**, a camera

The sections below describe each one. Hover over a symbol to see what it does. The symbol with the focus has a silver
frame, as a tile does. A symbol that has nothing to do is gray. On a screen 1280 pixels wide, the portal draws the
symbols smaller when the row would not fit otherwise. A thin white line runs under the row.

The line at the bottom says what the keys and the controller's buttons do.

**Beside the name** are two white boxes:

- **i** opens the facts about the portal:

    - its version, with the date and time of its release
    - the version of the core
    - that the suite is in active development
    - where the apps install from

- The number of installed apps, for example **12/27 installed**

**In the row of symbols**, four open something to read or watch:

- **Wiki**, a book, is the first symbol. It opens this wiki in the browser.
- **Portal Tour**, a play symbol in a circle, is the second symbol. It plays the [Portal Tour](portal-tour.md) over
  the whole screen. **A** or Space pauses the tour, and **B** or Esc closes it. Without a connection, the tour opens
  in the browser.
- **Website**, a globe, is the third symbol. It opens the suite's website in the browser.
- **Changelog**, an orange clock, is the last symbol. It opens the changelog window.

The changelog window lists what changed in the portal and in each installed app. It shows the entries that start
with Added, Fixed or Breaking. The portal comes first. The apps follow, the one with the newest change first. An app
shows its changes when the portal installed it from a release.

**Board Test** and **Quickfix** always come with the portal. Every other app is optional. Below the header is a strip
with a name for each [category](apps/categories.md). The categories are Sustainable, Graphics, System, Management and
Gaming. The Development tab comes last. The open category's name has a white frame with 4 rounded corners.

Each app is a large tile under its category. The tiles run left to right in the order of `apps.toml`, as many to a
row as the screen fits. Board Test is always the first tile on Sustainable, and the quickfixes come first on System.
The tile with the focus has a silver frame. Move the focus with the arrow keys, the d-pad or the joystick, or point at
a tile with the mouse. A tile has these parts:

- **The icon** is its category's. The portal draws it from a 512 px picture, so it stays sharp on a 4K screen. The
  icon is gray while the app is not installed. Hover over the tile to see what the app does, its state and the
  release this portal pins.
- **The name** shows without the suite's "BC-250" prefix.
- **Press the tile** to open the app. Click it, press Enter, or press A on the controller. An app with more than one
  window asks which one. Pressing a tile that is not installed offers to install it. An app that is open already
  comes to the front instead. This also works for an app behind the portal or minimized. When the portal itself opened
  the app, it does not show the board warning again.
- **Update** installs the tile's update or reinstall at once. Press Y on the controller, or U on the keyboard. An
  app that changes the board asks first. While a newer portal is out, Y updates the portal instead, as
  **Updates** below describes.
- **The tile's menu** holds every action. It is black, as the window is. Right-click the tile, or press the Menu key
  or M. On the controller, press the left button of the four. That is X on an XBOX controller and Square on a
  PlayStation one. What you cannot do now is gray, such as a shortcut that is on the Desktop already. The menu has
  these entries:
    - **Open**, or the names of the app's two windows
    - **Install**, an arrow into a tray. It reads **Update**, in orange, when an update is waiting. It reads
      **Reinstall** for an installed app. Reinstall is orange with a circular arrow when the app's version is unknown.
    - **Uninstall**, a bin. Board Test and the quickfixes do not have it. The portal's own uninstall removes them.
    - **Shortcut to Desktop**, which puts this one app's icon on the Desktop
- **A quickfix** is a tile of its own on System, such as Quickfix, Logging and Rescue. Several small quickfixes, each
  for one job, make up one app. Pressing a quickfix's tile opens the app on that quickfix's page. A quickfix that
  changes the board has the orange triangle and asks first. Reinstall in its menu reinstalls the whole app, since
  every quickfix's tile shows the app's state.
- **The marks** in the icon's lower corners are all orange. A tile has no text for them. Hover over the tile to read
  what its mark means.
- **An orange triangle** with an exclamation mark, at the lower left, marks an app that changes how the board runs.
  Hover over the tile to read its popup. The popup says what the app touches and what stays after a restart or a power
  off. It also says what the app never touches and how you undo the change. It is the same text that opens the app's
  chapter of this wiki.
- **An orange shield** at the lower left marks an app with a button that asks Windows for an administrator. An app that
  also changes the board has only the triangle.
- **An orange dot** at the lower right means that an update is available.
- **A symbol** at the lower right shows what runs on the app. It takes the dot's place until that is done:
    - an arrow into a tray while the app installs
    - an arrow down in a circular arrow while it updates
    - a bin while it is removed
- **An orange circular arrow** at the lower right means that you should reinstall the app. This portal did not install
  it. You installed it by hand, or under an earlier name of the app. So the portal does not know its version.
  Reinstall in its menu installs the version this portal pins.
- **App not available** has a gray icon without a mark. It means that this app's release was withdrawn because of a
  problem. The problem may be privacy, security or another reason. Hover over the tile to read which. You cannot
  install or open the app. When it is installed, the portal says so at start. Then the portal removes the app with the
  app's own uninstaller. If that fails, Uninstall stays in its menu, so you can try again.
- **Installing…**, **Removing…** or **Downloading…** shows in the popup while that runs on the app. A download counts
  its megabytes as they come in, as in **Downloading… 40 MB**.

**The Development tab** is the last one in the strip. Its line under the title reads **Dashboard for development
only.** It holds one tile, **Development Board**, with the Nexus icon. The tile is not an app. It has no menu, no
Update and no state. Press it to open [Nexus Dashboard for Windows](development/dashboard.md). The portal opens the
dashboard's Start-menu entry, which `dev\dash\install.ps1` writes. Without it, the icon is gray. Then a press says to
run `dev\dash\install.ps1` in a checkout of the suite.

**The categories.** The line under the title says what the open category is for. The page [The apps](apps/index.md)
has every app, by category. To change the category, click a name in the strip. You can also press LB or RB on the
controller, or Page Up and Page Down on the keyboard. The portal always opens on the first one, Sustainable.

| Keyboard | Controller | Mouse | Does |
|---|---|---|---|
| Arrow keys | D-pad or left joystick | Point | Move the focus between the tiles, the symbols and the notice |
| Enter | A | Click | Open the app, press a symbol, open the notice |
| U | Y | | Update or reinstall the tile's app. While a newer portal is out, update the portal |
| Menu key, M | X, or Square on a PlayStation controller | Right click | The tile's menu with Open, Install, Update, Reinstall, Uninstall and Shortcut to Desktop |
| Page Up, Page Down (or Q, E) | LB, RB | Click a name | The category before and after |
| S | ☰ (Start) | Click ☰ | The Settings page, and back from it |
| K | R3 (the right joystick pressed) | | Show or hide Windows' touch keyboard. R3 also works in a question or the file dialog |
| Escape | B | Click ✕ | Close a menu or a question. On the Settings page, go back to the apps. Else, exit the portal |

**The TV remote.** Your TV's remote moves the focus in the portal too, over HDMI, with no setup. Its arrows work as
the arrow keys do.

**Exiting.** The **✕** symbol in the top right corner closes the portal. B and Escape do so too, when no menu,
question or Settings page is open. The portal closes at once, without a question. Only while a download or an install
runs, it first asks *Exit the portal?* It also says what exiting does to the job. A download stops. An installer
finishes, but the portal does not record it. **Stay** has the focus there. To exit, move to **Exit** with the arrow
keys, the d-pad or the joystick, and press Enter or A. B or Escape keeps the portal open.

Win Game Benchmark may ask the portal to close before a series. The portal then closes as **✕** does, without a
question. While a download or an install runs, it stays open.

**Questions.** A question stands in large text on black, and the window behind it goes darker. Its button names what
it does, such as **Install**, with **Cancel** beside it. The arrow keys, the d-pad and the joystick move between the
buttons. Press Enter or A for the button with the focus. The menus and the hover text have the same large text.

**The on-screen keyboard.** R3 shows Windows' touch keyboard, so you can type with the controller. You need it for
a file name when you choose a wallpaper, for example. R3 again hides it. The first R3 may take a few seconds, while
Windows starts the keyboard. When Windows cannot open it, the portal says why. The portal changes no keyboard
setting of Windows.

The portal reads the controller with [pygame-ce](https://pypi.org/project/pygame-ce/), which comes with the portal's
program. It takes any controller that SDL knows, such as XBOX, PlayStation and most others. The portal listens to the
controller only while its own window has the focus, so a game's input never moves it. Without a controller, the
keyboard and the mouse work as always.

**The touchpad as the mouse.** On a DualShock 4, a DualSense or a DualSense Edge, the touchpad moves the mouse
pointer. Steam does the same for the Steam Controller. Slide a finger to move the pointer, and press the pad to
click. Press it with two fingers on it for a right click. **Touchpad** on the Settings page sets how fast the pointer
goes. Like the rest of the controller, the touchpad works while the portal has the focus, in its menus and questions
too. In an app the portal opened, the app's own touchpad mouse takes over, at the same speed. The portal sends the
moves and the clicks to Windows as mouse input, and adds no device. A controller that Steam Input owns has the
touchpad of Steam's desktop layout instead.

**The motion sensor.** The particles of **Particles II** on the Settings page follow the controller as you move it.
The portal reads the motion sensor only while they show and the portal has the focus.

**USB or Bluetooth.** Particles II works with a PlayStation controller on a USB cable and over Bluetooth. Over
Bluetooth, such a controller first sends only its buttons and sticks. Particles II asks it for everything, and the
touchpad works from then on too. The controller keeps this until you turn it off. An older game may not see the
controller in that state. Then turn the controller off and on again. Without Particles II, the portal changes
nothing, and the touchpad needs the USB cable.

**Handhelds.** The view suits a handheld as much as a TV at 1080 p or 4K. Examples of handhelds are the Steam Deck at
1280 x 800 and the ROG XBOX Ally X. The Ally X has 1920 x 1080, shown at 1280 x 720 with the desktop's scaling. Below
1000 px of height, the portal draws the icons, the type, the header and its symbols smaller, down to about two
thirds. Then the header, two rows of icons and the line of keys fit on the screen. You can also swipe a page with a
finger on the touch screen. The built-in controls are controllers like any other. Steam Input may already turn them
into keys. The Deck's desktop layout does so, with the d-pad as the arrow keys, A as Enter and B as Escape. Then the
keyboard column above applies and works as it is.

**The Steam Controller, and any controller Steam Input owns.** While Steam runs, it takes the controllers it has
Steam Input on for. These are always the Steam Controller and a Steam Deck's own controls. Outside a game, Steam's
desktop layout turns their buttons into keys and the mouse. The portal sees only those keys. By default, that layout
gives the d-pad the arrow keys, A Enter and B Escape. LB, RB, R3, the back buttons and others have no key, so they do
nothing in the portal. You can get every button in two ways:

- **Start the portal from Steam.** In Steam, choose **Games**, **Add a Non-Steam Game to My Library**, and pick
  **BC250 Windows Suite**. You can also browse to `%LOCALAPPDATA%\bc250-windows-suite\portal\app\Windows-Suite.exe`.
  Started from Steam, the portal reads the controller as an XBOX controller, with the buttons in the table above.
  Steam's controller settings for that entry can give any button or key you like to the back buttons, the touchpads
  and the other extras.
- **Give the buttons keys in the desktop layout.** In Steam, open **Settings**, **Controller**, **Desktop Layout**
  (Edit). Then set the keys of the table's keyboard column:

    - LB to Page Up
    - RB to Page Down
    - Y to U
    - X to M
    - ☰ to S
    - R3 to K

    The back buttons can take any of these keys too. The layout is Steam's, and it applies to every program outside
    a game.

The tools for working on the suite are not portal tiles, and the portal never installs them. They are in `dev/` of
the repository. They run from a checkout and have no release. [Nexus Dashboard for Windows](development/dashboard.md)
opens them all:

- Nexus Release Tool
- Nexus Dependencies for Windows, for the suite's packages and tools on this machine
- Nexus Installer Tests, which runs the installer tests one at a time
- Nexus Sound Lab, for short sound effects for the windows
- Nexus TTS, which speaks a text aloud
- Nexus Remix Studio, which mixes a voice with a synthesized background
- the icons

Start Nexus Dashboard for Windows from the checkout, or give it a Start-menu entry with its `install.ps1`. After
that install, the Development tab's tile opens it too.

- `apps/` may also contain standalone tools with a `.standalone` marker. They do not appear in `apps.toml`, and the
  portal does not install or open them.
- Install, update and uninstall run **the app's own installer**. No terminal opens. The installer never asks for a
  password. The portal watches for the result and refreshes. When an installer fails, the portal shows the last lines
  it printed. The portal's log has them too.
- An orange triangle marks each app that changes how the board runs. The portal warns before it installs or
  opens such an app. The tile's popup says what each one changes and how you undo it.
- Each portal release pins one tested release of each app in
  [`apps.toml`](https://github.com/RobertoTorino/bc250-windows/blob/main/portal/apps.toml). The portal downloads
  exactly those zips from the suite's GitHub releases. It checks each one against the SHA-256 pinned there. Until
  one is pinned, it checks against the release's `SHA256SUMS`. Then it unpacks the zip, and it never writes
  outside its folder.
- **Small downloads:** the apps use the same Python and Qt, and the portal has them too. So the portal downloads only
  an app's own files, about 4 MB. It takes the shared files from the programs of the suite that are installed, and
  checks each one against the checksum in the release. When one is missing or different, it downloads the whole
  release, about 40 to 50 MB.
- **Shared files take their room once.** Windows shows them in the folder of every app, as hard links to one file on the
  disk. When you remove an app, the other apps keep them.
- **Updates:** an orange dot marks every app whose installed version differs from the one this portal pins. Update in
  its menu installs the pinned version. The orange notice beside the name counts these apps and the apps that need a
  reinstall, for example **● 2 updates, 1 reinstall**. Press it to list each one with its category and versions.
  Choose one to go to its tile. A category with such an app shows their number in orange after its name. So you see
  them also when their category is not open. To install an update, press Y on its tile. You can also choose **Update**
  in its menu.
- **Portal updates:** newer app versions come with a newer portal release. At start, the portal looks for one on
  GitHub. When there is one, an orange **PORTAL UPDATE AVAILABLE** shows under the name on the intro. An orange
  **UPDATE AVAILABLE, PRESS Y TO UPDATE** shows beside the category strip. Its tooltip says what the release brings,
  with each app's old and new version. An example is **Portal 0.9.1: updates ACE Queues and Memory Manager**. To update,
  press Y or click the banner. With the focus on the banner, Enter or A clicks it too. The portal downloads the
  release and checks it against the release's `SHA256SUMS`. The banner says **DOWNLOADING THE UPDATE…** meanwhile.
  Then the portal closes, because Windows does not replace a running program. The release's `install.ps1` runs without
  a terminal, so for a few seconds nothing of the portal shows. Then the new portal starts. The installed apps it
  updates then show the orange dot. When the installer fails, the portal starts again and says what happened. Y tries
  again. While an app installs, the portal does not update. It says so, and you press Y again when the installer has
  finished.

    The portal also offers a release built again under its own version. The tooltip then says **a new build of this
    version**. The installer keeps the checksum of the zip it installed from, in `build.sha256` beside the program. It
    does so when the zip is next to the unpacked folder, as the install steps and the portal's own update leave it.
    The portal compares that checksum with the newest release's. A portal started from a checkout is not offered the
    release of its own version. It is still offered a newer version. The unpacked release stays in
    `%LOCALAPPDATA%\bc250-windows-suite\portal\portal-update\` until the next one. The installer removes its zip and
    `SHA256SUMS` once the portal is installed.

- **Outside the suite:** a tile has the orange dot too when a program outside the suite has a newer release. Its popup
  names the program. Each is a program that one of your apps installs in its newest version, so the app can install it
  now. The portal shows what the app found the last time it looked, so open the app now and then. When you come back
  to the portal, the tile follows. The tile leaves out the programs an app pins, such as shadPS4 and Xenia. A newer
  one of those comes with a new version of the app, as an update above.
- **Installed apps**, in the white box beside the **i**, says how many of the portal's apps you have, for
  example **12/27 installed**. The number leaves out an app that is not available anymore.
- **The status**, the line over the symbols, has three parts:

    - The first part shows the weather's symbol, the place, the temperature and the sky. It needs a place chosen
      under **Weather** on the Settings page. Without a place, the line starts with the second part.
    - The second part shows the CPU's load and temperature and the GPU's load and temperature. The portal reads
      them every two seconds. The load is the share of the last two seconds.
    - The third part shows the day, the date (month/day/year) and the time with its time zone. The portal reads
      them every second. **Clock** on the Settings page sets how the time reads.

    The portal reads nothing while it is minimized. The GPU's load is Windows' own, as Task Manager shows it. It
    counts the busiest part of the GPU, with every program's share added up. The GPU's temperature comes from its
    driver. The CPU's temperature comes from the board's own GPU driver. With another driver, the CPU part has no
    temperature. The line leaves out a value the board does not report.

- **Install all updates**, a symbol at the top, is active when the notice names any app. It is orange then, and gray
  when there is nothing to update. An orange badge on it says how many, and its tooltip says what it does. Click it to
  install them all, updates and reinstalls, one after the other. The portal asks once, with the list. It warns when one
  of them changes the board. The next one waits until the one before has ended. While the batch runs, the badge shows
  which one of how many it is at, for example **2/5**. When one install fails, the others go on. At the end, the
  portal names those that failed, and Install in their tiles' menus tries again. When an installer does not end,
  **Refresh** can stop waiting. That stops the rest of the batch too.
- **Install all apps**, a symbol at the top, is active when the open category has apps you do not have yet. It is
  orange then, and gray when you have every app of the category. Its tooltip says how many. Click it to install them
  one after the other, the same way as **Install all updates**. You get one question with the list and the board
  warning. The badge shows which one of how many. So you can fill a category with one click after you install the portal
  for the first time. On the Development tab it is always gray, since that tab holds no apps.
- **Files**, a symbol at the top, opens Explorer on your home folder.
- **Steam**, a symbol at the top, opens Steam. Without Steam, the portal says so and opens nothing.
- **Discord**, a symbol at the top, opens Discord in a maximized window of Brave Browser. Brave Browser must be
  installed. Without it, the portal says so and opens nothing.
- **YouTube**, a symbol at the top, opens YouTube in a maximized window of Brave Browser. Brave Browser must be
  installed. Without it, the portal says so and opens nothing.
- **Twitch**, a symbol at the top, opens Twitch in a maximized window of Brave Browser. Brave Browser must be
  installed. Without it, the portal says so and opens nothing.
- **GitHub**, a symbol at the top, opens github.com in your default browser.
- **Bluetooth**, **Network**, **Volume** and **Screen** are four symbols at the top. Each opens a page of
  Windows' Settings:

    - **Bluetooth** opens the Bluetooth settings, where you pair or remove a controller or a headset
    - **Network** opens the network settings, with the connections and Wi-Fi
    - **Volume** opens the sound settings, with the volume, the output and the input
    - **Screen** opens the display settings, with the resolution, the refresh rate and the scaling

- **Screenshot**, a camera, is the last symbol before **Changelog**. It opens Windows' Snipping Tool. Without it,
  the portal says so and opens nothing.

- **✕ Exit**, the symbol in the top right corner, closes the portal, as B and Escape do. See **Exiting** above.
- **– Minimize**, left of **✕ Exit**, hides the portal in the system tray, next to the clock on the taskbar. The
  portal's icon shows there while it is hidden. Click that icon to bring the portal back. Starting the portal again
  from the menu or the Desktop brings it back too. Right-click the icon for **Show the portal** and **Exit**. While
  the portal is hidden, its music waits. It reads no status, batteries or weather until it comes back. On a desktop
  without a system tray, the portal goes to the taskbar instead.
- **☰ Settings** is the symbol at the top right. The ☰ button on the controller opens the page too. That button is
  Start, or Options on a PlayStation controller. The Settings page takes the place of the category strip and the
  tiles, under the same header. It holds the twelve settings below, as pills in rows of five. Hold the pointer over a
  pill to read what it does. On a small screen, the page scrolls and follows the focus. Move between the settings with
  the arrow keys, the d-pad or the joystick. Press A or Enter to change one. Press B, Escape or ☰ again to go back to
  the apps.
- **Icons on Desktop**, on the Settings page, says Yes or No. Click it to switch. When it is on, every installed app
  has an icon on the Desktop. When it is off, only the portal's icon is there, and you start the apps from the
  portal. The apps stay in the Start menu either way. The first time the portal starts with app icons on the
  Desktop, it asks whether to keep them. While the switch is off, the portal removes the icons that the apps'
  installers put there. It does so at start and after each install. An icon is a copy of the app's shortcut in the
  suite's folder of the Start menu. The portal only touches the icons of the suite's apps, never its own or
  anything else on the Desktop. A shortcut you put there with **Shortcut to Desktop** in a tile's menu stays, also
  while the switch is off. Windows writes that shortcut, named after the app. Removing the app removes its shortcut.
- **Sound**, on the Settings page, says Yes or No. Click it to switch. With Sound on, the intro plays its sound when
  the portal opens, and the welcome sound follows it. Every action also gives a short sound:

    - each move and button on a controller
    - each key that acts, which are the arrow keys, Enter, Space, Escape, Tab, Page Up and Page Down, Q, E, U, S, K,
      M and the Menu key
    - each click on a tile, a symbol, a pill, a button, a category or a menu entry

    Any controller works, also one that Steam turns into keys. A key held down sounds once, and typing in a text
    field stays silent. No turns both sounds off. The portal remembers the choice. When the board has no audio
    output, the pill says No and is grayed out, and the portal stays silent.

- **Music**, on the Settings page, says Yes or No. Click it to switch. With Music on, a track plays quietly, over and
  over, while the portal is in front. Music has its own switch, apart from Sound. With Sound off, the music plays
  on. With Music off, the intro and the actions keep their sound. The music waits while the intro or the Portal Tour
  plays. It also waits while the portal is minimized, and while another window such as a game or an app has the
  focus. When you are back, it plays on from where it was. The portal remembers the choice. When the board has no
  audio output, the pill says No and is grayed out.
- **Music track**, on the Settings page, sets which track the music plays. **Built-in** is the portal's own. To use
  a track of your own, click the pill, then **Choose a track…**. The pill then says **Custom**. Your track can be an
  Ogg, Opus, MP3, FLAC, WAV or M4A sound file. It plays at once, from its start. The portal refuses another file and
  says why. **The portal's track** brings the portal's own back. The portal keeps a copy of your track in
  `%LOCALAPPDATA%\bc250-windows-suite\portal\`, so you may move or delete the original.
- **Theme switcher**, on the Settings page, shows the theme, which is the look of the portal and Win BIOS Reader.
  Click it for the next one. The other apps keep their own black design.

    - **Portable**, black with the amber, the default
    - **Gunmetal**, dark and cool blue-gray on a black window
    - **Gunmetal Waves**, Gunmetal with slow purple and orange lines that glow behind the portal
    - **Silver**, light
    - **Warm**, dark warm gray with a bronze accent, on a black window

    The theme is one choice for all the apps, kept in `%APPDATA%\bc250-windows-suite\theme`. The portal shows it at
    once and stays open. Each app takes it the next time it starts.

    The lines of Gunmetal Waves show only on the portal's main view, and only when it has no wallpaper. The apps
    look as in Gunmetal. The lines move only while the portal has the focus. A game takes the focus, so they stand
    still while you play.

- **Wallpaper**, on the Settings page, sets a picture behind the portal. You see it through the pills that are not
  active. The portal starts without a wallpaper, on the theme's window color. Click the pill for these choices:

    - **Choose a wallpaper…** for a picture from your wallpaper folder, shown as **Custom**
    - **Example wallpaper** for the picture that comes with the portal
    - **No wallpaper** for none

    The portal remembers that choice. Your wallpaper folder is `Wallpapers` in your Pictures folder. The portal
    uses the Pictures folder Windows knows, also when you moved it. It makes the folder when it starts, with two
    pictures in it. They are the example and a photo of Christmas lights in Brăila. Put your own pictures there too.
    The portal never deletes or changes anything in that folder. If you delete a picture from it, that picture stays
    gone.

    **Choose a wallpaper…** opens the picker. It shows one picture of the folder at a time, with its name. Use
    **◀** and **▶** to go to the picture before or after. Left and right on the keyboard or the controller do the
    same. Click the picture, or press A, to apply it. The portal asks **Apply this wallpaper?** first. **Open
    folder** opens the wallpaper folder in Explorer.

    A wallpaper must be a PNG, JPEG or WebP of at least 1920 x 1080 pixels, in 16:9. Examples are 1920 x 1080,
    2560 x 1440 and 3840 x 2160. The picker says why it can't use a picture that breaks these rules. The picture
    fills the window, under a veil of the theme's color, so the text stays readable. **Transparency**, a slider in
    the same menu, sets that veil from 0 to 90 %. It starts at 60 %. Move it up for a dark or busy picture, so the
    icons stand out. Move it down to see more of the picture. The window changes while you move the slider, and the
    portal remembers it.

    The portal keeps a copy of your picture in `%LOCALAPPDATA%\bc250-windows-suite\portal\`, so you may move or delete
    the original. It saves that copy as WebP at quality 85 when it can, and as the file itself when it can't. It
    copies a WebP picture as it is. The portal's `--purge` removes the copy. It leaves your wallpaper folder alone.

- **Particles**, on the Settings page, says Yes or No. Click it to switch. With Particles on, small orange
  particles fall behind the portal's main view. Each one glows and pulls a tail of smoke. They move 20 times a
  second, only while the portal has the focus. A game takes the focus, so they stand still while you play. The
  portal remembers the choice. In another theme than Gunmetal, the pill says No and is gray. It is also gray while a
  wallpaper shows. Your choice comes back with Gunmetal and without a wallpaper.

- **Particles II**, on the Settings page, says Yes or No. Click it to switch. With Particles II on, glowing orange
  particles in different sizes drift behind the portal's main view. They follow the controller as you move it:

    - Turn or tilt it, and the particles go the same way.
    - Roll it, and they turn around the middle of the view.
    - Hold it still, and they glide on for a moment, then drift slowly again.

    Big particles move more than small ones. This works with a DualSense, a DualSense Edge, a DualShock 4 and any
    other controller whose motion sensor SDL can read, on a USB cable or over Bluetooth. Without a motion
    sensor, the particles only drift. They only drift too when Steam Input owns the controller.

    The particles move 30 times a second, only while the portal has the focus. A game takes the focus, so they
    stand still while you play. The portal then turns the motion sensor off too. One kind of particles shows at a
    time, so turning on Particles II turns off Particles, and the other way around. The pill follows the same rules as
    Particles. It works in the Gunmetal theme alone, without a wallpaper, and the portal remembers your choice.

- **Clock**, on the Settings page, shows **12 h** or **24 h**. It sets how the time in the status reads. Click it
  for its menu:

    - **12-hour clock (AM/PM)** or **24-hour clock**
    - **Seconds**, on or off
    - the time zone, which is **the board's own**, **CET** or **UTC**

    The board's own zone is the system's, as at first. **CET** is Central European Time, which is CEST in
    summer. The date follows the zone too. The portal remembers the choice.

- **Weather**, on the Settings page, shows the place or **None**. It puts the weather in the status at the top. The
  weather comes from [Open-Meteo](https://open-meteo.com/), free and without an account. To choose a place, follow
  these steps:

    1. Click the pill, then **Choose a place…**.
    2. Type a city or town. R3 brings the on-screen keyboard.
    3. Press **Search**.
    4. Pick the right place from the list, then press **Use this place**.

    The status then starts with the weather, before the loads. It shows a symbol, the place's name, the temperature
    and the sky. The symbol is a sun or moon, clouds, fog, rain, snow or thunder. Hover over the weather to see the
    wind and the humidity too. Click the weather to open the forecast for the place at [Yr](https://www.yr.no/en) in
    Brave Browser. Brave Browser must be installed. Without it, the portal says so. The portal gets the weather again
    every 30 minutes while it is not minimized. **Update the weather now** asks at once. When the portal cannot reach
    Open-Meteo, the last weather stays, and its tooltip says why. **No weather** removes it, and nothing goes to
    Open-Meteo anymore. Until you choose a place, the portal sends nothing. See [Privacy](privacy.md).

- **Touchpad**, on the Settings page, shows the speed. It sets how fast the touchpad of a DualShock 4 or a DualSense
  moves the mouse pointer. Click it for the next speed. The steps are 50, 75, 100, 125 and 150 %, then 50 again. At
  first, it is 100 %, the normal speed. The new speed applies at once, and the portal remembers it.
- **Start at login**, on the Settings page, says Yes or No. Click it to switch. When it is on, the portal opens
  fullscreen with its intro each time you sign in to Windows. The setting is a shortcut in your Startup folder,
  `BC250 Windows Suite.lnk`. Turning it off removes that shortcut. When the portal already runs, a second start
  brings it to the front. Windows can turn the shortcut off too, under Startup apps in Task Manager. Then turn it
  on again there.
- **Sys info**, a symbol at the top, opens a small window with what the system reports about the board. It lists
  these parts:

    - the board
    - the BIOS, with UEFI and Secure Boot
    - the CPU, with its model, the cores and threads, the top clock, the clock of the fastest core at that moment and
      the microcode
    - each GPU, with its name, chip, PCI ID, driver version, VRAM, shared memory, VBIOS and PCIe link
    - the memory Windows can use, the memory installed and the page file
    - the drives, with the free space in your home folder
    - the monitors in use, by name, each with its preferred mode
    - the resolution, refresh rate and scale of each screen in use
    - the sound cards, with the numbers of their codec
    - the network adapters and Bluetooth controllers, with their driver, and the link of each adapter
    - the USB devices, with their speed
    - the input devices, such as keyboards, mice and controllers, each with its bus, such as USB, Bluetooth or PS/2
    - the sensors, with the temperatures, the fan speeds, the chip's power and the GPU's clock and voltage at that
      moment
    - the OS, with its version

    The portal asks Windows for it all each time the window opens, which takes a few seconds. The window leaves out
    what a system does not report. **Copy** puts it all on the clipboard as text, for an issue or a forum post. It
    holds nothing personal. It has no host name or username, no serial numbers, and no MAC or IP addresses.

## Install

[Install](install.md) has the lines to paste into PowerShell. They check the portal's release, unpack it and run its
`install.ps1`, as your own user. Later versions install from the portal itself. Press Y when it says **UPDATE
AVAILABLE**, as **Portal updates** above describes.

What it installs:

| What | Where | Why there |
|---|---|---|
| The portal's program `Windows-Suite.exe`, with the Python, Qt, `apps.toml` and `bc250_core` it was tested with | `%LOCALAPPDATA%\bc250-windows-suite\portal\app` | In your own folders, since the portal needs no administrator |
| What the portal remembers, such as the apps it installed and their releases, the wallpaper, the music track and a downloaded portal update | `%LOCALAPPDATA%\bc250-windows-suite\portal` | Beside the program, so an update of the portal keeps it. Each app's matching uninstaller stays at hand |
| The portal's settings | `%APPDATA%\bc250-windows-suite\bc250-windows-suite-portal.ini` | A settings file of your own. Nothing goes in the registry |
| What the apps found outside the suite, one file per app | `%LOCALAPPDATA%\bc250-windows-suite\upstream\` | For **Outside the suite** on the tiles. The apps write it, and the portal reads it |
| Start-menu entry, Desktop shortcut | The **BC250 Windows Suite** folder in the Start menu, the Desktop | The portal's icon is the one way in. The apps' own icons are optional, with **Icons on Desktop** |
| `BC250 Windows Suite.lnk`, while **Start at login** is on | Your Startup folder | Windows starts what is there when you sign in. The uninstaller removes it |

To uninstall, run the release's `install.ps1 --uninstall`. [Install](install.md) says where it is. Close the portal
first. This removes the portal, its shortcuts, Board Test and Quickfix. It keeps the settings, the wallpaper, the
music track and the log. Add `--purge` to remove those too. First it asks about each other suite app that is installed:

- `y` uninstalls it
- `s` skips it, so it stays installed
- `c` cancels the whole uninstall before anything is removed

The list has every app this portal lists. It also has the apps an earlier portal installed that this one no longer
lists, such as an app dropped from the suite. Its own uninstaller removes each one, from the release the portal kept
for it. An app installed without the portal has no such release. When you choose `y` for it, the uninstaller says so
and the app stays. Remove it with its own `install.ps1 --uninstall`. The list leaves out an app without such a release
that this portal no longer lists. The apps you remove keep their own settings, also with `--purge`.

Without `--purge`, the portal keeps only part of what it remembers. The records of the apps you kept stay, with the
release each one's uninstaller needs. The wallpaper and the music track stay beside them. The download of the portal's last update goes. With no
other suite app left, the apps' shared cache of upstream versions goes too.

To remove the whole suite at once, use `--uninstall --all`. It first shows a warning that names every app it will
remove. Then it asks one question instead of one per app. With `--purge`, the apps' own settings, history and results
go as well. Without a console window to answer in, `--uninstall` asks nothing. The other apps stay, and the installer
names them. `--uninstall --all` then removes nothing when there are other apps.

When nothing of the suite is installed, the uninstaller says so and removes nothing. It does not ask for an
administrator. Each app's own `install.ps1 --uninstall` does the same when the app is not installed.

### The log

The portal's log is `%LOCALAPPDATA%\bc250-windows-suite\bc250-windows-suite\bc250-windows-suite.log`. It has a line for:

- each install, update, reinstall and uninstall, with how it ended
- each button you press and each menu entry you choose
- each app, shortcut and forecast you open
- each setting you change on the Settings page
- an error the portal goes around, such as a controller that does not open

It never has the place you chose for the weather. [Logwatch Manager](apps/logwatch.md) reads this log too.

### What stays after an uninstall

Uninstalling an app removes the app. Two things stay on purpose:

- **changes it made to the board**, which you undo in the app before you uninstall it. The app's chapter of this
  wiki opens with how you undo them.
- **your settings and results**, which `--purge` removes

An app keeps its settings in `%APPDATA%\bc250-windows-suite\<app>.ini`. It keeps its log and results in
`%LOCALAPPDATA%\bc250-windows-suite\<app>`. Each app's `install.ps1 --uninstall --purge` removes them. The portal's
`--purge` removes the portal's settings, what it remembers and its log.

## Development

Run the portal straight from the checkout with `run.ps1`. It uses the development venv from [Set up and
test](development/index.md#set-up-and-test):

```powershell
portal\run.ps1             # from the repository's root
```

A portal started this way installs the apps from the pinned GitHub releases, as the installed portal does. A
Windows app's installer needs the built program, which a checkout does not have. To try an app from the checkout,
start it with its own `run.ps1`.

To install the portal, build its release on Windows with `tools/build_release.py`. A portal tag needs `--bundle`
with a folder that holds the releases of Board Test and Quickfix. Then run the `install.ps1` of the unpacked zip.
It installs Board Test and Quickfix first, from the zip's `bundled` folder. When one of them is missing there, it
says so and installs nothing.

## apps.toml and releases

The comment at the top of [`apps.toml`](https://github.com/RobertoTorino/bc250-windows/blob/main/portal/apps.toml)
describes its fields. CI checks these rules with
[`tools/check_manifest.py`](https://github.com/RobertoTorino/bc250-windows/blob/main/tools/check_manifest.py):

- **Pinned tags.** Every pinned tag must exist when the portal is released. On `main`, a tag may also be the next
  release. That means its version equals that app's `VERSION`.
- **Version bumps.** A change to `apps.toml` needs a `portal/VERSION` bump at least as large as the largest app bump
  it pins. An app patch release needs at least a portal patch release. An app minor release needs at least a portal
  minor release, and so on. An added, removed or withdrawn app needs at least a minor portal release.
- **Withdrawn releases.** `withdrawn = "<reason>"` in an app's entry withdraws its pinned release, as
  [Withdrawing a release](#withdrawing-a-release) describes. It is not for Board Test and Quickfix, the required apps,
  which the portal always has.
- **Required apps.** `required = true` marks an app that the portal installs with itself and lists without
  Uninstall. These are Board Test, with the key `check`, and Win Quickfix. Board Test is always the first tile. A
  portal release bundles the pinned release of each one.
- **Quickfixes.** An app made of small quickfixes lists them as `[[apps.<key>.quickfixes]]` tables. Each table has a
  key, name, summary and launch. A quickfix that changes the board also has `changes_board` with its `board_change`.
  The portal shows a tile per quickfix and none for the app. In the app's wiki chapter, the section of each quickfix
  that changes the board opens with its `board_change`. It stands in a "Changes the board" box, and
  `tools/check_manifest.py` compares the two.

Nexus Release Tool makes a release of the suite with one action, **Start new release**, on its release tab. It
writes the versions, the CHANGELOG entries and the new tags in `apps.toml`. It commits and pushes, and starts
[`release.yml`](https://github.com/RobertoTorino/bc250-windows/blob/main/.github/workflows/release.yml) on that
commit. The run waits for CI and builds every new app release side by side. It publishes each one and pins its
checksum in a commit *Pin ...* on `main`. Then it builds the portal from that commit as a draft. The **Device test**
installs the draft on a board, as [Testing a portal release before its
tag](#testing-a-portal-release-before-its-tag) below describes. When it works, you publish it from the tool. That
makes the portal tag and GitHub's **Latest** release. [The release](development/releases.md#the-release) has the
steps one by one. The same workflow still builds a tag pushed by hand, one release at a time. That is the way below.

To release one app by hand and pin it in the portal, follow these steps:

1. Bump `apps/<app>/VERSION` and the copies that `tools/check_versions.py` lists. Update its CHANGELOG.
2. Commit and push. Then tag with `tools/tag-release.sh win-<app>-v<x.y.z>`, which waits until CI passed on that
   commit. [`release.yml`](https://github.com/RobertoTorino/bc250-windows/blob/main/.github/workflows/release.yml)
   builds `<tag>.zip` and `SHA256SUMS` with
   [`tools/build_release.py`](https://github.com/RobertoTorino/bc250-windows/blob/main/tools/build_release.py).
   The zip holds the app's program, `install.ps1`, `LICENSE`, the third-party notices and the app's wiki chapter.
   The tool builds it on Windows only.
3. Run `.venv-windows/Scripts/python.exe tools/pin_app.py <tag>`. It sets the tag and checksum in `apps.toml`.
4. Bump `portal/VERSION` as `tools/check_manifest.py` asks. List the app release in the portal CHANGELOG.
5. Test the pinned app releases together on a BC-250, as [Testing a portal release before its
   tag](#testing-a-portal-release-before-its-tag) describes. Then commit steps 3 and 4, push, and tag with
   `tools/tag-release.sh win-portal-v<x.y.z>`. That release is a zip with the portal's program `Windows-Suite.exe` and
   `install.ps1`. `tools/build_release.py` builds it on Windows only, because PyInstaller builds for the system it
   runs on.
6. Once `release.yml` has published it, it is GitHub's **Latest** release. Users download the portal there, as
   [The releases on GitHub](development/releases.md#the-releases-on-github) describes.

### The release front end

**Nexus Release Tool** is the suite's release front end. It makes the whole release with **Start new release**, and
it runs the device test below. [Releases](development/releases.md) says how to start and use it.

### Testing a portal release before its tag

A portal release promises one set of app releases, each with its checksum. Once its tag is out, every installed
portal offers those releases as updates. So before the tag, check on a BC-250 that exactly those pinned releases
install and run.

In a release made with **Start new release**, the portal is a **draft** on GitHub. The workflow builds it with the
pins already in it. You check it with the tool's **Device test** on the release tab, or by hand in PowerShell:

```powershell
tools\check-release.ps1 draft                     # the draft of portal\VERSION
tools\check-release.ps1 draft win-portal-v14.1.0
```

It downloads the draft's zip and `SHA256SUMS` with `gh`. A draft needs you to sign in with `gh auth login`. Then it
checks the checksum, installs the portal and starts it, as a user's computer will once it is published. Test it as a
user would. Then press **Publish** in the tool, or **Not OK**, which leaves it a draft. The portal tag exists only
once it is published.

For a release by hand, follow these steps before the portal tag:

1. Bump the portal (step 4) and commit. You do not need to push for this test.
2. Run `tools\check-release.ps1 local`. It starts the portal from this checkout, through `portal\run.ps1`. That is
   this portal version, with its new pins in `apps.toml`. It installs the apps from their pinned releases. It refuses
   a download unless its checksum matches the pin. A checkout has no built program, so the installed portal stays in
   its place. When the portal closes, the test cleans up as a release's test does. The board's own install comes back,
   with its Board Test and Quickfix. On a board without the suite, the apps the test installed go, with what the
   portal remembered. `--keep` keeps what it installed.
3. The apps whose pin changed show an orange dot and an orange **Update** in their menu. Update them, then open each
   one and check that it starts and works. Afterward, the header has no update count and the tiles have no orange
   dots.
4. When all is good, tag the portal (step 5). When something is wrong, fix the app and release a new patch version
   of it (steps 1 to 4). Nothing has reached users yet.

This does not test the portal zip itself, which GitHub builds from the tag. The release workflow checks it with
`tools/check_manifest.py --require-tags`. The next section tests the zip on the computer.

### Testing a portal release after its tag

Once GitHub's release workflow has built the portal release, run in PowerShell as your own user:

```powershell
tools\check-release.ps1 release                     # the release of portal\VERSION
tools\check-release.ps1 release win-portal-v0.9.2
```

It downloads the release's zip and `SHA256SUMS` into `%TEMP%\bc250-release-check\`. It checks the checksum and
installs the portal with the release's own `install.ps1`. It closes an open portal first, because Windows cannot
replace a running program. Then it starts the portal. Check that the portal starts, that its version is the new
one, and that the apps install. A portal from the checkout shows an orange banner at the top, "Local build". The
published release has none.

A test cleans up after itself. On a board without the suite, the test marks what it installs as a test's. It
removes that again when the portal closes. That covers the portal and the apps installed during the test. A
board that had the suite installed gets it back. The test saves the installed portal and puts it back when the
tested portal closes. It then installs the board's Board Test and Quickfix again, from the releases it saved.
`--keep` keeps what a test installed. Installing by hand afterward makes it the board's own.

```powershell
tools\check-release.ps1 status            # what of the suite is installed, and whether a test put it there
tools\check-release.ps1 restore           # put back the install a test went over, when the test did not
tools\check-release.ps1 remove            # remove every app, the portal, Board Test and Quickfix; settings stay
tools\check-release.ps1 remove --purge    # their settings, history and results too
```

`remove` runs each part's own installer to remove it. The portal's installer then asks nothing. With everything
removed, the apps' shared cache of upstream versions goes too, also when no portal was installed. `remove --purge`
also removes the shared settings, such as the theme. Nexus Release Tool's **Remove suite** tab runs it in a
PowerShell window. With its box **Also remove settings, history and results** checked, it runs `remove --purge`.

### Withdrawing a release

When nobody should use a release anymore, you withdraw it with Nexus Release Tool. [Withdrawing a
release](development/releases.md#withdrawing-a-release) has the steps. On a BC-250, **Test withdrawal** starts the
portal from the checkout (`check-release.ps1 local`). The portal says that the app is not available anymore and
removes it. Then it shows **App not available** on its tile.

### Checking a release

[Checking a release](development/releases.md#checking-a-release) says how to build a release's tag yourself and
compare it with the published zip.

---

### a new app gets into the portal

`tools/new_app.py` makes a new app and lists it everywhere the suite lists its apps. So a new app reaches the portal
the same way every time:

```bash
.venv-windows/Scripts/python.exe tools/new_app.py <name> "<App Name>" --category <category>
```

It writes the app's folder with `VERSION` 0.1.0, its installer test and its wiki chapter. It adds the app's
`[apps.<name>]` entry to `portal/apps.toml`. It also adds the app to `icons/categories.toml` and the wiki's lists.
[Adding a new app](development/architecture.md#adding-a-new-app) has the steps, and what to fill in after it.

Nexus Release Tool then releases the app with the portal, as [Releases](development/releases.md#the-release)
describes. It works out each version from the CHANGELOG entries. GitHub then builds and publishes the app's release.
It pins the release in `apps.toml` with its checksum and makes the portal a draft. After your device test, it
publishes the portal. You never change a `VERSION` by hand.

Users then see the new tile. An installed app whose version differs from the pinned one gets the orange update dot.
