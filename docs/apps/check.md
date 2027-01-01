<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Board Test](../assets/check/win-check.webp){ .app-logo }

# Win Board Test

Checks your BC-250. Most of its tests only read. Always installed.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To install it on its own, download `win-check-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-check-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-check-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-check-v<x.y.z>\install.ps1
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
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\app\` | The program, `Win-Board-Test.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\win-check.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-check.ini` | The settings, with the options of tests 41 to 43 |
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\reports\` | The reports, one per run, and the files the tests save |
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\history.db` | The test history |
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\games.ini` | The settings of each recorded game |
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\game-logs\` | The recorded game sessions |
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\gamemon.log` | The log of the game monitor |

## The window

The window fills the screen and works with a controller, the keyboard and the mouse. The line under the title shows
the load and the temperature of the CPU and the GPU, and the free memory. The buttons at the right open the pages:

| Page | What it holds |
|---|---|
| **Overview** | The counts, the scores and the tests that load the board |
| **Tests** | A box per category. Choose one to see its tests |
| **Result** | What a run prints, with its advice |
| **History** | The earlier runs |
| **Games** | The games you recorded |

The symbols at the left run the tests, stop them and read the stored reports again. The **i** says what the app does.

- On **Overview** and on the categories, **Play** runs every test that only reads.
- In a category, **Play** runs the tests of that category.
- On **Result**, **Play** runs the same tests again.
- A test's button runs that test alone.

The edge of a button shows the newest result. Green is passed, orange is a warning or an error. Its tip says what the
test checks and when it last ran. **Back**, B or Esc goes from a category to all categories.

A run opens the **Result** page. It shows the test that runs, the time, the warnings and the errors. Under them are
the output and, at the right, the advice. **Stop** ends a run before its next test. Tests 41 and 43 also stop between
samples.

Tests 41 to 44 are the buttons **Stress**, **Benchmark**, **Disk speed** and **Internet speed** on the Overview. They
are in their category as well. Each one asks first. Tests 41 to 43 show their options in that question. Test 41 also
runs with every other test when **Also when Play runs all tests** is checked. **Save as baseline** of test 42 holds for
one run. The app keeps the other options.

A button in the accent color means that Windows asks for an administrator. Every button that
starts a run has that color. These are the four buttons above, **Play** and each test on the Tests page. The color goes
away when you turn off **Run the tests as administrator** in Settings.

**Reports** on the Overview shows the report of every earlier run, colored as the output.

### The boxes

The first row of the Overview counts each test's newest result in the stored reports:

| Box | What it counts |
|---|---|
| **Passed** | Tests that passed, or only gave information |
| **Warnings** | Tests with a warning |
| **Errors** | Tests with an error |
| **Hints** | The advice in those results |
| **Not run** | Tests without a stored result. A test that was skipped counts here |

Choose **Warnings**, **Errors** or **Hints** to see what is behind the number. The list shows the lines and hints of
each test it counts. Choose a test's name to go to that test.

The second row holds the scores:

- **Health score** counts a passed test and an information as 100%, a warning as 50% and an error as 0%. It is the
  average over the tests that ran. It shows green from 90%.
- **CPU score** and **GPU score** show the newest benchmark, test 42. 100 is the baseline.
- **Base System** and **Extended System** rate the hardware and its setup. Choose either one for the breakdown.

### System score

A stock BC-250 on BIOS 5.00, set up as recommended, scores exactly **100**. That board has:

- 24 CUs
- 6 cores and 12 threads
- an NVMe drive of 512 GB that reads 850 MB/s
- a wired link of 1 Gbit/s
- the ACPI fix
- the CPU mitigations off
- the IOMMU off
- a page file
- a health score of 100%

An item below its default costs points. An item above it only raises the Extended score. So the Base score is
never above 100.

| Item | Points | Default | Above the default |
|---|---|---|---|
| **Hardware** | **55** | | |
| GPU compute units | 20 | 24 CUs, spread evenly | In proportion: 32 CUs score 26.7 |
| CPU cores / threads | 15 | 6 cores and 12 threads. Cores count 75%, threads 25% | In proportion |
| NVMe read speed | 10 | 850 MB/s, from test 43 | A quarter of the points more per doubling |
| NVMe capacity | 5 | 512 GB. A drive from 480 GB counts | A quarter of the points more per doubling |
| Network link | 5 | 1000 Mbit/s, wired | A quarter of the points more per doubling |
| **Configuration** | **35** | | |
| BIOS | 5 | 5.00. An older stock BIOS scores its share. A modded BIOS counts as current | None |
| ACPI fix | 10 | Applied, from test 70 or test 26 | None |
| CPU mitigations | 5 | Off, from test 24 | None |
| IOMMU | 5 | Off, from test 23 | None |
| Page file | 5 | Active, from test 14 | None |
| Health score | 5 | 100% | None |

The items add up to 90 points. The score is the share of those points, so a stock board scores 100. Bazzite's score
also counts the VRAM split. Its default of 6 GB is a setting for Linux, so Windows leaves it out.

- **Base System Score** is rounded down. A board on an older BIOS never reaches 100.
- **Extended System Score** is the Base score plus what goes beyond the defaults.
- An item that is not measured yet scores 0. The breakdown names the test to run for it.

The CUs sit in 4 shader arrays. The array with the fewest CUs sets the pace. An uneven unlock counts as the even
count below it, which is 4 times the smallest array. Without the count per array, the total is rounded down to a
multiple of 8.

### History

Every run goes into a small database, `history.db`. It holds the date and the scope of each run, each test's
result and the numbers worth comparing. Those are the benchmark scores, the stress clocks, temperatures and power,
and the disk and internet speeds. The paths in it name no user.

The **History** page lists the runs, the newest first.

- Choose a run and press Enter or A to see its results and its numbers. **Report** reads its report.
- **Compare** puts another run beside the chosen one. The older run is on the left. With the mouse you can also choose
  two runs, with Ctrl-click or Shift-click.
- **Differences** sets whether a comparison shows every test or only what differs.
- **Dates** shows the runs of the last 7, 30 or 90 days, between two dates, or all of them.

A typical use is to run all tests and the benchmark, then change something. Run them again and compare the two runs.

When the window starts, it imports the reports that are not in the history yet.

### Integrity of the tests

The tests run as administrator, from the app's folder. Your own programs can change that folder without a prompt.
So before every run the app checks the test engine, `board-test.ps1`. It must be the file that came with this
version.

When the check fails, no tests run. A message and the line at the bottom of the Overview say so. Reinstall the app
then.

The check finds a damaged or changed engine. A program with your rights could also change the app itself, so it is
no guard against such a program.

### Graphs

A category with one of the tests 41 to 44 has a **Graphs** button:

| Test | Graphs |
|---|---|
| 41 | The readings of the newest stress run. Pick older runs in the **File** list |
| 42 | Every benchmark run, as bar charts |
| 43 | The write speed and the drive's temperature of the newest write test |
| 44 | Every speed test, as bar charts |

A clock that drops while the temperature climbs is thermal throttling. A line that stops is the moment the board
froze. **Save as PNG…** saves all panels as one picture. **Open CSV** opens the file in the program Windows has for
CSV files.

### Games

The **Games** page shows what the app recorded while you played. To record a game:

1. Choose **Copy** to copy the launch line.
2. In Steam, open the game's **Properties** and paste the line under **Launch options**.
3. Play the game.

In a release the line is `"<app folder>\Win-Board-Test.exe" --gamemon %command%`. The game starts unchanged. Each
session becomes a CSV of samples in `game-logs`. A problem of the game monitor never stops the game.

A session records:

- the share of the CPU and the GPU the game uses
- the CPU's load and clock, and the free memory
- the GPU's load, clock, temperature, power and voltage
- the fan, the TSI and board temperatures and the GPU's memory in use
- the frame rate, when PresentMon is installed

[Win Quickfix](quickfix.md) installs PresentMon with its binaries. Without it the session is recorded without a
frame rate. PresentMon also needs an administrator, or you in Windows' Performance Log Users group. Win Quickfix's
[Logging](quickfix.md#logging) adds you to that group.

The list holds every session, the newest first. The boxes show the numbers of the chosen one. These buttons work on it:

| Button | What it does |
|---|---|
| **Record** | Turns the recording of that game on or off |
| **Every 2 s** | Sets the time between two samples of that game, from 1 to 60 seconds |
| **Graph** | Shows the session as graphs |
| **Checks** | Shows what the session says about the board |
| **Folder** | Opens the folder of the sessions |

The checks say:

- whether the frame times are even, from the 1% low
- whether the game was held back by the GPU
- whether the GPU's memory, the shared memory or the system memory ran low
- whether the GPU ran hot or its clock dropped over the session
- what Windows' event logs recorded while the game ran

A launch line in Steam whose program or folder is gone stops the game from starting. The line at the bottom of the page
says so, and **Copy** then also offers the fixed line. Copy the launch line from the installed app. A line from a
checkout stops working when the checkout moves.

### The menu

The menu symbol at the top right holds:

| Entry | What it does |
|---|---|
| **Settings** | The app's own settings |
| **System overview** | The BIOS version, the CUs, cores and threads, the speed test, the drive, the free space and the installed programs. Choose a box for its details |
| **Print results** | The results card |
| **Clean up logs** | Removes old reports |
| **Help** | This chapter |

In **Help**, **Back** returns to the page before, after you followed a link. **Wiki** opens the page in your browser. A
release reads the chapter from `MANUAL.md` beside the program, so Help works without a network.

### Settings

A change is kept at once.

| Setting | Default |
|---|---|
| **Keep a test history** | On |
| **Run the tests as administrator** | On |
| **Store system details in the history** | Off |
| **Notify me after a long run** | On |
| **Mask personal data in the saved reports** | On |
| **Copy the reports to the Desktop** | Off |

**Store system details** keeps the Windows build, the driver, the BIOS and the state of the CPU mitigations with each
run. Off, it also removes them from earlier runs. **Privacy** says what the app keeps and which tests use the internet.

**Run the tests as administrator** asks Windows for approval once per run. Off, it asks nothing, and some tests read
less. The app started with `--no-admin` keeps it off.

**Mask personal data** replaces personal data in the saved reports. The window and the copies on the Desktop
still show everything. The masked data is:

- the names of the computer and the user
- your folders
- the serial numbers of the drives, the volumes and the firmware
- MAC and IP addresses
- the firmware's system ID
- the speed test's ISP and result URL

A notice comes when a run of a minute or more finishes while you are in another window.

The Desktop copy goes to the folder `bc250-board-test` on your Desktop. It holds the report and the CSV and JSON
files of the run's tests.

**Clean up logs** removes the reports older than the days you choose, 30 by default. Their results stay in the history.
**Remove all logs and the test history** removes every report and empties the history. A list shows each day's files
with their size, all marked Delete. A row turned to Keep stays. `bench-baseline.json` and the benchmark and speed test
history CSVs always stay.

Choose **Print results** to see the results card, with the boxes and the scores. **Save** saves it as a PNG where you
choose. **Copy** puts it on the clipboard. **Show in folder** saves the card and shows it in Explorer. There, Windows'
own **Share** is on its right-click menu.

## The tests

Every test only reads, except tests 41 to 44 when you ask for them. The tests have the numbers of BC-250 Board Test's
tests, so a report of one reads like the other. Numbers 70 and up exist on Windows only.

The window runs the tests with one administrator prompt per run. Without an administrator's rights, these tests read
less and say so:

| Test | What it cannot read without the rights |
|---|---|
| 10 NVMe Devices | The wear and the temperature of a drive that gives no health log |
| 12 Boot Time | The boot performance log |
| 21 Compute Unit Count | The CUs per shader array, from the driver's log |
| 31 File and Directory Integrity | The health of the system files |
| 41 CPU + GPU Stress and Telemetry | The CPU temperature |
| 43 Disk Speed | The read speeds, and the temperature of a drive that is not NVMe |
| 46 CPU Voltage | The CPU voltage, its temperature and the clock of each core |
| 70 Pre-boot Program | The firmware variables of `bc250acpi.efi` |
| 72 Desktop Size | The boot option `highestmode` |
| 75 AMD Software | The driver packages in Windows' driver store |

Tests 15 and 16 leave out events that are harmless on a healthy Windows. These are Windows Firewall 2042 and DCOM
10001, 10010 and 10016. After the list comes advice for each kind of event that Windows or Microsoft explains, and for
each service that failed. An event without a known explanation gets a line that says so. Test 07 names the ports and
who may connect to them, never an address of your network.

Test 24 reads the registry values that turn off the CPU mitigations. It also lists the state of each vulnerability
as Windows runs it, the way Microsoft's SpeculationControl module reads it.

### System

| Test | What it checks |
|---|---|
| 00 Platform Identification | Confirms the board really is a BC-250 and reports the BIOS and the Windows build. It says whether the BIOS is stock or modded. |
| 01 Running Services | Lists every service that runs. |
| 02 Failed Units | Warns on each service that failed since this start. |
| 03 System Uptime | Time since the last start, and whether Fast Startup keeps the kernel. |
| 11 Resource Consumption | The memory in use, and the processes with the most processor time and memory. |
| 31 File and Directory Integrity | The event logs, and the health of the system files. The health needs an administrator's rights. |
| 12 Boot Time | How long the last start took, and what slowed it. Needs an administrator's rights. |
| 74 Device Problems | Devices Windows could not start. |
| 75 AMD Software | What AMD's installers put on the board, and the AMD drivers its devices use. |

### Network

| Test | What it checks |
|---|---|
| 04 Network Connectivity | Pings an external host. |
| 05 DNS Resolution | Resolves a known hostname. |
| 06 Public Internet Access | Fetches a URL over HTTPS. |
| 07 Open Ports | Lists the ports that listen, and who may connect to them. |
| 08 NTP Synchronization | Whether Windows synchronizes the clock, and when it last did. |
| 30 SSH Service | Whether the OpenSSH server runs, and whether its port answers on this board. Windows does not install it by default. |
| 44 Internet Speed | Opt-in, with -SpeedTest. Download and upload speed and the latency under load, with Ookla speedtest. |

### Storage and memory

| Test | What it checks |
|---|---|
| 09 Disk Configuration | Drives and volumes, with their free space. |
| 10 NVMe Devices | Each NVMe drive's PCIe link, health, wear and temperature. |
| 14 Memory and Swap | The memory and the page file. |
| 37 Unified Memory and VRAM Pressure | The VRAM split and its use, and times Windows ran out of memory. |
| 49 CPU Memory Bandwidth | A memory copy on 1 thread and on all threads. Shows the GDDR6 latency cost the CPU pays. |
| 43 Disk Speed (read, write, SLC cache) | Opt-in, with -DiskBench. Read speed of the drive that holds the temporary folder, and with -DiskWrite its write speed and SLC cache. Reading needs an administrator's rights. |

### System logs

| Test | What it checks |
|---|---|
| 15 Boot Logs | Errors in the System log since this start, with known harmless events left out. |
| 16 System Journal | Errors and warnings in the System log of the last 7 days, the same way. |

### GPU and graphics

| Test | What it checks |
|---|---|
| 17 GPU Driver | The graphics driver of the BC-250 and the state of its device. |
| 18 GPU Governor | Verifies the driver's clock governor runs. Without it the GPU runs at a fixed clock. |
| 19 GPU Frequency Scaling | Reads the GPU clock to confirm the governor sets it. |
| 20 Vulkan | The Vulkan device programs get. |
| 21 Compute Unit Count | The CUs the driver applied. With an administrator's rights also the CUs per shader array. |
| 72 Desktop Size | The desktop size, the sizes the driver offers, and the boot option for the firmware's largest picture mode. |
| 29 Display Session, DisplayPort and HDMI | The screens, how they are connected, and the desktop. |
| 47 Vulkan Futureproof Matrix | The Vulkan API level, ray tracing, mesh shaders and the other features modern games need, and the VRAM. |
| 50 Video Decode and Encode (VCN) | Which of H.264, HEVC, VP9 and AV1 the GPU decodes and encodes. |

### CPU and firmware

| Test | What it checks |
|---|---|
| 23 IOMMU Disabled | Passes when Windows reports no DMA protection, which needs an active IOMMU. |
| 24 CPU Mitigations | Passes when the registry values turn off the CPU mitigations, unless Windows still reports one as active. |
| 25 CPU Core and Thread Count | Six cores are stock, eight are unlocked. |
| 26 CPU Power Management | Frequency steps and idle states. Both need the ACPI fix (bc250acpi.efi). |
| 46 CPU Voltage | The CPU voltage, its temperature and the clock of each core. Needs an administrator's rights. |
| 70 Pre-boot Program (bc250acpi.efi) | Whether this start went through bc250acpi.efi, and what it did. Needs an administrator's rights. |

### Stability and thermals

| Test | What it checks |
|---|---|
| 73 Background Load | A program that keeps a processor thread busy while the board should idle. |
| 22 Hardware Sensors | The fan and the GPU temperature, from the board's hardware monitor. |
| 28 Suspend Targets | Which sleep states the board offers. |
| 40 Power Delivery and Throttling | The power, the governor's ceiling, and throttling. |
| 41 CPU + GPU Stress and Telemetry | Opt-in, with -Stress. Loads the board and records clocks, temperatures, power and fans throughout. |

### Crash forensics

| Test | What it checks |
|---|---|
| 34 Previous Boot Shutdown Integrity | Starts that followed a loss of power or a hang. |
| 35 GPU Hang and Reset History | Times Windows had to reset the graphics driver. |
| 36 Kernel Panic, Lockup and Crash Dump | Stop errors (blue screens) and their dumps. |

### Gaming

| Test | What it checks |
|---|---|
| 38 Steam and Gaming Stack | Steam, its libraries with their free space, the overlay and the test tools. |
| 39 Audio Stack | The audio services of Windows and the sound devices. |
| 48 Real-Game Frametime (PresentMon logs) | FPS, 1% and 0.1% lows and stutter of the last PresentMon captures. |

### Performance

| Test | What it checks |
|---|---|
| 42 Performance Benchmark (CPU / GPU score) | Opt-in, with -Bench. CPU single and multi-thread and GPU FP32 compute (vkpeak), scored against a stock BC-250 baseline. |
| 60 VKCube (Vulkan on the screen) | Draws the Vulkan cube in a window for five seconds. |

### Updates

| Test | What it checks |
|---|---|
| 13 Security Configuration | The firewall and Microsoft Defender. |
| 32 OSTree Deployment | A staged change of Windows that waits for a restart. |
| 33 Update and Patch | Updates that wait for a restart, and the ones Windows Update offers. |
| 45 Installed Packages | Installed programs per source, with their names and versions. |

### Tests that load the board

Tests 41 to 44 load the board, write to the drive or use the network. The window gives the engine their options. The
engine runs them only with these options:

| Test | Option | What it does |
|---|---|---|
| 41 CPU + GPU Stress and Telemetry | `-Stress [<seconds>]` | Loads the CPU and the GPU for 120 seconds or the time you give, and records the readings every 2 seconds |
| 42 Performance Benchmark | `-Bench [<seconds>]` | Measures the CPU and the GPU, and scores them against a baseline |
| 43 Disk Speed | `-DiskBench` | Reads from the partition that holds the temporary folder |
| 43 Disk Speed | `-DiskWrite <GiB>` | Also writes a temporary file of 1 to 256 GiB, and removes it afterward |
| 44 Internet Speed | `-SpeedTest` | Measures the download, the upload and the latency under load |

Add `-SaveBaseline` to `-Bench` on a stock board. Later runs score against that run, which counts as 100.
`-Interval <seconds>` changes the time between the samples of test 41.

Test 41 records the GPU clock, voltage, load, temperature and power, the memory in use, the fan, and the CPU's load,
clock and temperature. After the run it looks for driver resets, recovered GPU hangs and a CPU slowed down by the
firmware.

The baseline is `bench-baseline.json` in `%LOCALAPPDATA%\bc250-windows-suite\win-check\reports`, wherever the
report goes. The tests save their measurements beside the report:

- `bc250-stress-<date>.csv`
- `bc250-bench-history.csv`
- `bc250-disk-<date>.csv`
- `bc250-speedtest-history.csv`

Win Board Test measures the CPU load, the CPU benchmark and the memory bandwidth (test 49) itself. These tests use
programs from elsewhere:

| Program | Used by | Where to get it |
|---|---|---|
| `memtest_vulkan.exe` | 41, the GPU load | [memtest_vulkan releases](https://github.com/GpuZelenograd/memtest_vulkan/releases) |
| `vkpeak.exe` | 41 without memtest_vulkan, and 42 | [vkpeak releases](https://github.com/nihui/vkpeak/releases) |
| `vkcube.exe` | 60, and 41 as a light load | The Vulkan SDK |
| `PresentMon.exe` | Games, a game's frame rate | [PresentMon releases](https://github.com/GameTechDev/PresentMon/releases) |
| `speedtest.exe` | 44 | [Ookla Speedtest CLI](https://www.speedtest.net/apps/cli) |
| `vulkaninfo.exe` | 20 and 47 | [LunarG's Vulkan Runtime](https://vulkan.lunarg.com/sdk/home#windows). A GPU driver with Vulkan installs it too |

Win Board Test finds a program on the `PATH` or anywhere under `%LOCALAPPDATA%\bc250-windows-suite\tools`.

## Comparing CU and core unlocks

Test 42 runs fixed workloads and scores them against a baseline. The baseline is your own board in its stock
configuration, which counts as 100. A score of 132 means 32% faster than stock.

| Score | Workload | Changes with |
|---|---|---|
| CPU score | A matrix product on every thread | A core unlock, the mitigations, the CPU clock |
| CPU 1T | The same on one thread, in the report and the history | The mitigations, the CPU clock |
| GPU score | `vkpeak`'s FP32 result, the best of fp32-scalar and fp32-vec4 | A CU unlock, the GPU clock |

The report also gives the theoretical FP32 peak for the CUs and the clock. A result far below it means unlocked CUs
do no work, or the clock dropped. `vkpeak`'s copy-d2d result, the memory bandwidth, is recorded too.

1. Put the board in its stock configuration, with 24 CUs. Close games, start **Benchmark** on the Overview and
   check **Save as baseline (stock board only)** in its question.
2. Unlock more CUs or cores and run **Benchmark** again, with that box unchecked. The **CPU score** and **GPU score**
   boxes show the result.
3. Compare the runs with **Graphs** in the category **Performance**, or on the **History** page.

Keep the CPU time per phase the same between runs you compare.

## Diagnosing a hard lockup

A board that freezes under load leaves little behind. Test 41 writes each sample to its CSV the moment it takes it.
So after a freeze, the CSV's last row is the board's final operating point.

1. Start **Stress** on the Overview, with 1 second between two samples.
2. After the restart, open **Graphs** in the category **Stability and thermals** and look where the lines stop.
3. Run the category **Crash forensics**. Test 34 lists the starts without a clean shutdown, with the last events
   before the newest three. Test 35 lists the driver resets, and test 36 the stop errors and their dumps.

## Privacy

These tests go over the network:

- Test 04 pings `google.com`.
- Test 05 asks your DNS server for `google.com`.
- Test 06 asks `www.example.com` for a page header.
- Test 08 asks the server Windows takes its time from. A clock more than 1 second off is a warning.
- Test 33 asks Windows Update which updates are available. Windows Update asks Microsoft's servers.
- Test 44, when you ask for it, runs Ookla's speed test against Ookla's servers. By running it you accept Ookla's
  license and privacy terms. It uses about 1 GB of data on a fast connection.

Nothing else goes over the network. The app has no telemetry, no account and no update check. The recorded games, the
history and the scores stay on this computer.
