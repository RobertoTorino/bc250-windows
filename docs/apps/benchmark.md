<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Game Benchmark](../assets/benchmark/win-game-benchmark.webp){ .app-logo }

# Win Game Benchmark

Runs a game's own benchmark six times on Windows and compares its frame rate with Bazzite's.

## Install

Install it from the portal, on the **Graphics** tab. The portal also updates and removes it.

To install it on its own, download `win-benchmark-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-benchmark-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-benchmark-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-benchmark-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark\app\` | The program, `Win-Game-Benchmark.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark\win-game-benchmark.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-game-benchmark.ini` | The settings |

## The window

The window fills the screen. You can turn that off in the menu behind ☰. A controller and the arrow keys work here as
they do in [Win Game Loader](loader.md#the-window).

Each game has a box. The chosen game counts for the pages **Benchmark**, **Previous**, **Runs**, **Compare** and
**Logs**. The page **Driver** is about the GPU driver, so it has no games to choose. LB and RB switch the page.

| Symbol | What it does |
|---|---|
| Play | Starts a series of the chosen game, or goes on with a saved one. On **Driver**, it starts the driver test |
| Stop | Ends the series or the driver test after the run that is going on, or discards a saved series |
| Add | Copies the Bazzite runs and their series from a folder |
| Refresh | Reads the runs again |
| Info | Says what the app does |
| Log | Opens `steps.log`, with every step of a series |
| Exit | Ends the game of a series, and closes the app |

Compare, Logs and Driver have symbols of their own after these.

### Benchmark

This page plays a game's own benchmark six times, with nobody at the keys. These six runs are a series. The first run
warms the game up. It does not count, and the page has no row for it. The other five count, and the result is their
average. A series from before 29-12-2026 has four runs that count.

The app knows three games: Shadow of the Tomb Raider, Cyberpunk 2077 and Far Cry 6. Before the series, the app writes
the agreed settings for the game:

- Shadow of the Tomb Raider keeps them in its key in the registry. The other two games have a settings file of their
  own.
- For the first two games, they are the same values as BC-250 Game Benchmark writes on Bazzite. That app does not know
  Far Cry 6 yet.
- For Cyberpunk 2077, they include English voices, subtitles and screen texts. For Far Cry 6, they include English
  screen texts.

Far Cry 6 runs at 1920 x 1080 with the High preset and **Resolution Scale** 2.0, so the game draws in 3840 x 2160. At
1.0 the processor holds the game back, and the GPU does not reach its full clock. The app writes these settings over
your own, and does not put yours back. To play with your own again, set them in the game, under **Options**, **Video**.

A GOG game starts directly. GOG Galaxy and Steam stay closed, so they take nothing from the game. The app skips
Cyberpunk 2077's own launcher. A game that GOG has not installed starts through Steam. Start the game once yourself
before its first series.

Far Cry 6 starts through Ubisoft Connect and does not run without it. Install the free demo there, called **Far Cry 6
Trial**. It has the benchmark too, and no end date. The app knows the demo only, not the full game. Sign in to Ubisoft
Connect before a series. Ubisoft Connect sometimes restarts itself, and the game it was starting then closes. When the
game is not there after a minute, the app asks Ubisoft Connect once more.

Play first looks at the settings of Windows and of the GPU driver. When a setting is not right, the app names it and
starts nothing. **Start anyway** is for a test of that setting. `steps.log` then keeps which ones were not right.

| Setting | What it should be | How to set it |
|---|---|---|
| Hibernation | Off | `powercfg /hibernate off`, in a terminal as administrator |
| The Windows hypervisor | Off. WSL and virtual machines do not work without it | In [Win Settings Manager](settings.md), with **Virtualization**, then restart |
| Windows Search | Off | In [Win Settings Manager](settings.md), with **Windows Search**, then restart |
| Game Bar | Closed | In [Win Settings Manager](settings.md), with **Game Bar** |
| Game Bar's recording | Off | In [Win Settings Manager](settings.md), with **Game Bar recording** |
| DS4Windows | Closed | Exit it from its icon beside the clock |
| The GPU driver's game logs | Off | In [Win GPU Driver](driver.md) |
| The desktop | 1920 x 1080 at 100%, also at a first series | In the Windows settings, under **System**, **Display** |
| The screen's refresh rate, the Windows build, Defender's real-time protection, the GPU driver and its changed settings | As in the last series | Where you changed it |
| The processor's security mitigations, as set in the registry | As in the last series | Where you changed them |
| The GPU time limit (`TdrDelay`), which says how long Windows waits for a GPU that does not answer | As in the last series | Where you changed it, in the registry |
| The GPU's speed, in GFLOPS | Within 3% of the last series | See below |
| Whether Windows Defender leaves the game's folder alone | As in the game's last series | In Windows Security, under **Exclusions** |

vkpeak, a small test program, measures the GPU's speed. It does so once after each start of Windows, in 8 seconds. [Win
Quickfix](quickfix.md) installs it, under **Binaries**. The speed is the number of Compute Units (CUs) that work, times
0.128, times the clock in MHz. It falls when a CU is off. The two halves of the GPU run in step, so 38 CUs calculate as
fast as 36.

Only an administrator sees Defender's exclusions. The app reads them with the question for the services, so you get no
second question. When they changed, the series stops before the game starts. Press Play again to go on with the change.

To turn hibernation on again, use `powercfg /hibernate on`. Win Settings Manager puts back the settings you changed in
it. Win Game Benchmark changes none of these settings itself. After the last run, it looks again and writes to
`steps.log` what changed.

Play then looks at what takes something from the game. It asks what to do about it:

| Row | What happens |
|---|---|
| A launcher, a web browser, XDM or a large program | Closes, as in [Win Game Loader](loader.md#before-a-game-starts). Steam or Ubisoft Connect is not in the list when it has to start the game. |
| BC250 Windows Suite, the portal | Closes, when it is open. Open it again after the series. While it installs or downloads, the app unchecks the row and the portal stays open. |
| WSL | Shuts down, with all that runs in it |
| The power plan | Changes to High performance |
| Transparency effects | Go off |
| Widgets | Closes. Windows can open it again. |
| Windows telemetry, print spooler, Everything (file search) | The service stops. Windows asks for an administrator once. |
| The updaters of Brave, Edge, Google and OneDrive | They do not start during the series. The same question of Windows covers them. |
| Windows Update, in the same row | Its services `UsoSvc` and `wuauserv` stop and cannot start during the series. Windows can turn them on again by itself, so the app stops them again every 10 seconds. Until the series ends, Windows finds no updates, and Windows Defender may get no new definitions. |

**Start benchmark** does the checked rows. It has the accent color while one of them needs an administrator. Uncheck a
row to leave it as it is for this one series. The next time, the app checks every row again, except WSL and large
programs that may have unsaved work. The series does not start when Windows refuses one of the checked steps.

After the series, the app puts back the power plan, the transparency effects, the services and the updaters. When the
app or the board stopped halfway, it does that at its next start. The updaters and Windows Update also come back when
Windows starts. WSL and the closed programs stay closed.

The app only asks when a row is checked. **Ask before a benchmark** in the ☰ menu turns the question off. The app then
leaves your programs open, and still does the other checked steps.

The window minimizes when the game starts, and comes back after the series. The app presses the keys that lead to the
benchmark. It waits for the right screen before each key. It looks at the screen about once a second.

For Shadow of the Tomb Raider it waits for these screens:

- the main menu, where **Enter** closes the thanks of a first start
- the main menu with **Options** chosen, which **Up** reaches
- the list of **Options**
- **Display and Graphics** with **Run benchmark**
- the results of a run

For Cyberpunk 2077 it waits for these screens:

- the intro video, which **Space** skips
- the title screen
- the main menu
- a page of **Settings**, and then the **Graphics** page
- the question **Run Benchmark**

For Far Cry 6 it waits for these screens:

- the main menu. **Space**, pressed twice, skips the film before it, and **Esc** closes a page of Ubisoft Connect
- a message of Ubisoft Connect that the GPU driver is out of date. It lies over the game's frame rates. **Shift** and
  **F2** open Ubisoft Connect, where the message has a cross. The app clicks it and closes Ubisoft Connect again
- **Options**, where the app clicks **Benchmark**
- the benchmark itself, and then its results

The app knows each screen by a spot that looks the same every time, such as a menu or a button. The pictures of these
spots come from a screen of 1920 x 1080. The app looks only between runs, never during one. Far Cry 6 is the exception.
There the app also looks at the first second of a run, to see that it began. It keeps no picture of your screen.

The app saves the series after every step. When a series stops, a run hangs or the board restarts, you don't start
over. Play then goes on with the runs that are left, after a new warm-up that does not count. The board must be the same
as at the start of the series. A series that stops because something is wrong also ends the game it started. Stop
discards the saved series. Its runs that count stay on **Logs**.

When the board restarted during a series, the line at the bottom says so at the next start of the app. What Windows
logged about it goes to `restart-<date>.txt`, in the folder with the runs. That can be:

- a start without a normal shutdown
- a blue screen
- a GPU driver that stopped
- a hardware error
- the program that asked for the restart, such as Windows Update

The app writes every step of a series to `steps.log`, with its time. The file is in the folder
`%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-runs`. It holds:

- the programs of 20 MB or more, the Windows services that run and the free memory, at the start of a series
- each key the app sends, each wait and each screen it saw or missed
- the size of the game's window before each round of keys, and whether it was minimized
- each run the game begins and ends
- why a series stopped

The app's own log is shorter. It has the start of a series, each run with its average, and why a series stopped. It also
says which logs you left out, cut or deleted. [Logwatch Manager](logwatch.md) reads this log.

Sometimes a screen does not come in time, or a run does not start within 30 seconds. The series then pauses and asks for
you. The app sends no keys, and nothing opens over the game:

- A warning sound plays every 10 seconds, until you press a key or a mouse button.
- A Windows notification says what to do. Windows can hold it back while a game runs full screen. You then find it in
  the notification center, and the same text is at the bottom of the app's window.

The text names the run and says what to press, step by step. After a run, the game usually stands on its results:

- In Shadow of the Tomb Raider, press **R** on the results.
- In Cyberpunk 2077, press **Esc** and **Enter** on the results, and **Space** on the title screen. Choose
  **Settings**, then **Graphics**, and press **B** and **Enter**.
- In Far Cry 6, press **Esc** on the results. In **Options**, choose **Benchmark**, the last row.

Click on an empty spot in the game first, so no row of a menu is chosen. The series goes on by itself once the benchmark
runs. It waits as long as you need. Stop ends a paused series at once, and the game with it.

#### The values of a run

The frame rate comes from the file the game writes itself. **1% low** is the frame rate of the slowest 1% of the frames.

Far Cry 6 writes no time for each frame, so PresentMon records them beside the game. [Win Quickfix](quickfix.md)
installs PresentMon under **Binaries**, and its **Logging** gives you the right to record. The game's report has the
frame rate of each second. The app finds the part of the recording that fits it, and keeps that part as the run. A run
without such a part does not count, and a warm-up without one stops the series. The average then comes from the recorded
frames, because the game's own report gives whole numbers only.

The app reads the GPU's load, clock, temperature and power every 5 seconds. It reads the temperatures of the CPU and the
SSD every 10 seconds, and the other values once a second. No other program records the first two games. Each value is
the mean over the benchmark itself, without the loading before it.

| Card | Values | Where they come from |
|---|---|---|
| GPU | Load, clock, temperature, memory | The GPU driver, asked by the app itself. Windows gives the memory |
| CPU | Load, temperature | Windows gives the load. The GPU driver gives the temperature |
| Power | The GPU's graphics part, and the whole chip | The GPU driver |
| Memory | RAM and swap of the whole board | Windows. Swap is its page file |
| SSD | Read, write, busy, temperature | Windows, for the drive the game is on. The temperature is that of the warmest NVMe drive |

After the warm-up, a series stops when there is no power, clock or temperature of the GPU. Each run that counts keeps
all its readings in a file with `_readings_` in its name.

A run counts only with the agreed settings. The app reads them from the game's results file.

#### The board

The row under the runs shows what the series runs on:

| Card | What it shows |
|---|---|
| Cores | The processor's cores and threads |
| GPU limit | The highest clock the GPU driver goes to |
| CPU limit | The processor's limit in the power plan |
| Memory split | The memory the GPU driver reports |
| Windows | The version |
| GPU driver | The driver's version |
| Update waiting | Whether an update waits for a restart |

The app checks the board before every run. A series stops when a value changes, and that value turns orange. A series
does not start while an update waits for a restart. Windows does not show how many CUs run. The app measures the GPU's
speed before the series, and that shows when a CU is off.

### Previous

**Previous** lists every series of the chosen game, of both systems. Choose a series to see its runs and its board
below, as **Benchmark** showed them.

| Column | What it means |
|---|---|
| Runs that count | The runs of the series whose logs are checked on **Logs** |
| Average, 1% low | The average of those runs |
| GPU limit | The GPU's highest clock at the start of the series |
| Kernel or build | The build on Windows, or the kernel on Bazzite |
| Driver | The GPU driver on Windows, or Mesa on Bazzite |

The app saves the board's settings with every series. A dash means that a value was not saved. The app puts older series
together from the times of their runs.

### Runs

**Runs** lists every run that counts, of both systems. Each run has its frame rates, what the board did, the build and
the driver.

Click a column to sort on it. Click it again to turn the order around. A dash always comes last. **Previous** sorts the
same way.

### Compare

**Compare** shows the runs of both systems side by side. The Windows runs come from your series. **Add** copies the
Bazzite runs from a folder, such as a USB stick with BC-250 Game Benchmark's runs. Copy its whole folder, so the board's
readings and the kernel of each series come along. **Save** writes the comparison as one web page. It also names the
kernels and the drivers of the runs.

The camera symbol makes a picture of the graphs. The window that **View** opens on **Logs** has one too. You see the
picture first, with three pills under it:

| Pill | What it does |
|---|---|
| Save | Saves the picture as a PNG where you choose |
| Copy | Puts it on the clipboard, to paste in a chat or a forum post |
| Share | Shows it in File Explorer, to share it from there |

The Close symbol at the top right, beside the title, closes the picture. Escape and B on the controller close it too.

### Logs

**Logs** lists every run of both systems. Uncheck a run to leave it out of Compare.

- **View** shows a run's frame times, and sets the part that counts. The file stays unchanged.
- **Edit** opens the file.
- **Delete** first asks which runs to keep.
- **Folder** opens the folder with the runs.

### Driver

**Driver** tests the GPU driver itself, and shows what a new driver made faster or slower. A game uses all parts of a
driver at once. Here, each scene keeps one part busy, so you see which part changed. The scenes don't replace the games.
Only a game shows how a game runs.

Save your work before you press Play. A driver that hangs in a scene gives a blue screen. The app names that scene at
its next start.

Close Steam and other programs too. The scene Textures needs almost all memory, and the test stops when there is too
little left. While Steam, 3DMark or Steam's service runs, Play does not start the test. It says which one it is.
3DMark's service blocks the test only when you test the parts of the driver. That service can stay after 3DMark closes.
A restart of Windows ends it.

Play asks which tests to run:

| Test | How long | What it does |
|---|---|---|
| Parts of the driver | About 16 minutes | Our own six scenes, 20 seconds each |
| 3DMark Steel Nomad | About 11 minutes | A well-known test with DirectX 12. It draws as a game does |
| Geekbench 7 | About 20 minutes | A well-known test with Vulkan. The GPU calculates in eleven tests |
| All tests | About 47 minutes | The three together |

Each test runs six times. The first run warms up and does not count. The result is the average of the other five. Point
at a part or a test to see its lowest and highest run. The page shows the newest result of each test on a driver, so you
can also run them one at a time. When you stop a test, the app does not keep it. It does keep the tests that ended
before it. The test only runs on a BC-250.

3DMark and Geekbench are not part of the app. Install them yourself first. The free versions are enough. Play names a
test that is not installed. **Leave the mouse and the keyboard alone during these two tests**, and don't put a window
over them:

- **3DMark Steel Nomad**: the app opens 3DMark, reads the screen to find its button and presses it. The score is in the
  name of the file that 3DMark saves. The app doesn't open that file. At the end the app closes 3DMark.
- **Geekbench 7**: the free version puts every result on geekbench.com, where everyone can see it. The app opens the
  result in your browser, reads the eleven scores from the screen and closes the page. The eleven scores together must
  give the total. If they don't, the app tries once more. If that fails too, it keeps only the total of that run.

The app keeps the version of both programs with their scores. An update can change a score without a new driver. So the
app doesn't compare the scores of two versions, and **Where to look** says why. An update during the test stops it.

At the start, Windows asks for your permission. The app needs it to turn on the driver's logs for each program. It does
that during the warm-up runs only, because writing the logs takes time. Without your permission the test runs as well,
but without these logs.

During the test, the top of the page says which run is going on and how many minutes are left. A block fills up for each
run. At the end, it says **Test done** in the color of the titles.

| Part | What it is like in a game | What it draws |
|---|---|---|
| Heavy pixels | Light, shadow and reflections | One picture with a long calculation for every pixel. The GPU sets the speed |
| Small draws | Many separate objects | 20,000 small triangles, each with its own data. The processor sets the speed |
| Shapes | Detailed figures and landscapes | Rows of balls, made of 150 million small triangles in all. The GPU sets the speed |
| Textures | A large world with detailed walls and ground | A wall of 256 tiles, each with its own texture. All textures are 9600 MB, more than fits in the video memory |
| Calculations | Smoke, water and cloth | Drifting smoke. For each picture, the GPU works out all points of the smoke 160 times, each time from the result before it. The GPU sets the speed |
| New effects | The short stutter when a game shows something for the first time | A wall of 64 tiles. In every picture, one tile gets an effect the driver has not seen. The driver must first translate its shader, a small program for the GPU. The processor sets the speed |

Textures needs about 4 GB of free RAM, so close your browser and other large programs too. With less, the test stops and
says so. Windows can make its page file a few GB larger during this scene. It normally becomes smaller again after a
restart.

A driver keeps the shaders it translated on the SSD, in the shader cache. The scene New effects runs without that cache,
so every run has new effects again. Your games keep their cache.

The page shows these things:

- **The sentence at the top** sums up the result. Under it are the two drivers.
- **Parts of the driver** shows a bar for each scene. To the left is slower, to the right is faster. A difference under
  1% counts as the same. For Textures that is 2%, because its runs differ more. For Small draws it is 10%, because its
  speed can change by almost that much [without a new driver](#why-small-draws-has-a-limit-of-10). Hold the mouse over a
  part for its numbers. Press it to see its line.
- **Well-known tests** shows the scores of Steel Nomad and Geekbench 7. Press one to see it in detail below.
- **Your games** shows the same bars for the games. They come from your series on the page **Benchmark**, so make a
  series on both drivers. A game counts as the same when the runs on the two drivers overlap.
- **Where to look** says whether the time went to the processor, the GPU or the wait between them. It points to a place
  in the driver. It can't say which change of the developer did it.
- **Picture by picture** is the line of one run. A flat line is smooth. A peak is a moment a game would stutter.
- **Test by test** shows a peak for each test of Geekbench that became faster, and a valley for each that became slower.
  A gray change is smaller than the limit of that test. For Steel Nomad it shows the five runs.

In the well-known tests, a difference under these limits counts as the same. The limits show how far apart five runs on
one driver were. We measured them on Windows on BC-250, on 29 December 2026:

| Test | Limit |
|---|---|
| Steel Nomad, Fluid Simulation | 1% |
| Face Tracking, Super Resolution, Photo Filter | 2% |
| Horizon Detection, Particle Physics | 3% |
| Geekbench's total, Video Filter | 4% |
| Feature Matching | 5% |
| RAW | 7% |
| Path Tracer | 10% |
| Background Blur | 18% |

The app compares the newest result with the last result of another driver. The button **Baseline** at the top keeps the
newest result as the one to compare every later driver with. The page also says when something else of the board
changed, such as Windows. Then the difference need not come from the driver.

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark\` | The settings of the last series. While a series runs, also what to put back after it |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-runs\` | The runs of the series, and the readings of each run |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-runs\history.db` | Every series, with its board and its runs |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-runs\driver\` | The results of the driver test, a file each |
| `%ProgramData%\amdgpu-wddm\logs\games\` | The driver's logs for each program. The app deletes none of them |
| `GameLogUntil` in `HKLM\SOFTWARE\amdgpu-wddm\Diagnostics` | Until when the driver writes these logs, at most 10 minutes ahead. The app removes it after each warm-up. To undo it yourself, turn off Record in Win GPU Driver |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-bazzite-logs\` | The Bazzite runs that Add copied, with their readings |

These folders stay when you remove the app. Only `--uninstall --purge` removes the first one, with the log in it.

#### Why Small draws has a limit of 10%

The speed of Small draws changed on Windows on BC-250 while the driver, the scene and its settings stayed the same. We
don't know the cause. These are the measurements of 28 and 29 December 2026, with 20,000 draws and 20 seconds a run:

| When | Five runs, in FPS |
|---|---|
| Before we installed Steam and 3DMark | 188.6 to 190.2 |
| After we installed both and ran 3DMark, without a restart | 177.8 to 180.0 |
| After a restart of Windows | 161.0 to 172.6, the middle one 171.4 |
| After the next restart, with both still installed but closed | 184.2 to 189.7, the middle one 186.7 |

These things did not explain it:

- **Our program**: the version before it was as slow at the same moment.
- **One slow processor core**: all cores were equally slow.
- **Steam's Vulkan layers**: the scene doesn't load them, and turning them off changed nothing.
- **The processor's clock and load**: both were the same before and after.
- **Steam and 3DMark on the SSD**: the speed came back with both still installed. We have not proven whether running
  them starts the slowdown.

To look into it again, run only this scene five times after each of several restarts, with Steam and 3DMark closed:

```powershell
apps\benchmark\native\bc250bench\target\Release\bc250bench.exe --scene draws --draws 20000 --seconds 20
```

Keep `avg_fps` and `cpu_ms` of each run. The limit is `clear` of the scene in `game_benchmark/driver_bench.py`. Lower it
only when we know the cause, or when the averages of several restarts stay closer together.

## Games that do not suit this benchmark

We looked at these games too. The table says why each one is not in the app. It is about our benchmark on a BC-250, not
about the games themselves. A newer GPU driver or another version of a game can change it.

| Game | Board | Why not |
|---|---|---|
| Red Dead Redemption 2 | Windows and Bazzite on BC-250 | Too heavy, and it needs changes to the system. The Steam version ran out of memory on Bazzite, with 6 GB for the GPU |
| Horizon Zero Dawn | Windows on BC-250 | It freezes during its intro, and the intro is very long |
| Detroit: Become Human | Windows on BC-250 | Too heavy, and it needs changes to the system |
| Forza Horizon 5 | Windows on BC-250 | Too heavy. It also needs the XBOX app, which leaves four services running in the background |
| GRID Legends | Bazzite on BC-250 | Too heavy. It asks for 16 GB of RAM. It also needs the EA app |
| Steep | Windows on BC-250 | It runs well, but the processor holds it back. The GPU works at about half its strength, so a faster driver hardly shows |
| Watch Dogs: Legion | Windows on BC-250, driver 39v9 | Very many errors in the picture |

What this says about a new game:

- **Memory:** with 8 GB for the GPU, about 7.6 GB is left for Windows or Bazzite and the game. Look for a game that
  asks for 8 GB of RAM or less.
- **The GPU must be the limit.** When the processor holds a game back, the benchmark says little about the GPU driver.
  A higher resolution scale can solve that, as in Far Cry 6.
- **No changes to the system.** Both systems must run the game as they are, or the comparison is not fair.
- **No extra services.** What a store or a launcher leaves running takes something from every other game too.
- **A benchmark of its own,** that keys can start and that gives the same result each time.
- **A right picture.** A frame rate says nothing when the picture has errors.
