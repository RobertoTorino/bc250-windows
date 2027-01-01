<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-clipboard-check-outline:</span>

# Board Test: the script

`board-test.ps1` is Win Board Test's engine. It checks an **AMD BC-250** board running **Windows** and writes a
report. It has the line format and the test numbers of the Bazzite suite's `test-board.sh`. Numbers 70 and up exist on
Windows only.

The engine only reads. Tests 41 to 44 are the exception, and only when you give their options. They put the board
under load, write a temporary file or use the network.

The engine runs in Windows PowerShell 5.1, which reads a file without a byte order mark as ANSI. So the file holds
only ASCII. The test `apps/check/tests/test_engine.py` checks that.

---

## Usage

```powershell
powershell -ExecutionPolicy Bypass -File board-test.ps1                       # every test that only reads
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 04,05,17         # only tests 04, 05 and 17
powershell -ExecutionPolicy Bypass -File board-test.ps1 -List                  # the tests, one per line
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 41 -Stress       # a 120 s stress run
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 41 -Stress 300 -Interval 5   # 300 s, a sample every 5 s
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 42 -Bench -SaveBaseline   # a STOCK board, once
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 42 -Bench        # after an unlock: the scores
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 43 -DiskBench    # read speed, nothing is written
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 43 -DiskWrite 16 # also write 16 GiB
powershell -ExecutionPolicy Bypass -File board-test.ps1 -Only 44 -SpeedTest    # about 1 GB of data
```

| Option | Description |
|---|---|
| `-Only LIST` | Runs only the listed tests, for example `-Only 04,05,17`. |
| `-List` | Lists the tests with their numbers and names, and exits. |
| `-LogDir FOLDER` | The folder of the report. The default is `%LOCALAPPDATA%\bc250-windows-suite\win-check\reports`. |
| `-LogFile FILE` | The report itself. The window always gives it, because a run as administrator under another account has another `%LOCALAPPDATA%`. |
| `-StopFile FILE` | The run stops before the next test once this file exists. Tests 41 and 43 also stop between samples. |
| `-Stress [SECONDS]` | Test 41. Loads the CPU and the GPU and samples the readings. The default is 120 seconds, and it takes at least 10. |
| `-Interval SECONDS` | The time between test 41's samples. The default is 2, and it takes at least 1. |
| `-Bench [SECONDS]` | Test 42. SECONDS is the length of each CPU phase. The default is 20, and it takes at least 5. |
| `-SaveBaseline` | With `-Bench`, saves this run as `bench-baseline.json`. That run is the 100 mark. |
| `-DiskBench` | Test 43. Reads the partition that holds the temporary folder, in order and at random in 4K blocks. Needs an administrator's rights. |
| `-DiskWrite GiB` | Test 43. Also writes 1 to 256 GiB to a temporary file in the temporary folder, and removes it afterward. |
| `-SpeedTest` | Test 44, with Ookla `speedtest` or `speedtest-cli`. |
| `-NoDesktop` | Leaves out the copy on the Desktop. The window gives it, unless **Copy the reports to the Desktop** is on. |
| `-Gui` | Words the lines on how to run a test for the window. The window gives it. |

A wrong option stops the engine before the first test. It names the option and exits with code 1. Errors on the
board don't change the exit code, which stays 0. The summary line gives the verdict.

The window runs the engine as administrator, with one prompt per run. It does not ask when **Run the tests as
administrator** is off. Without an administrator's rights some tests read less and say so.
[Win Board Test](../apps/check.md#the-tests) lists them.

### Output

All files go beside the report, except `bench-baseline.json`. It stays in
`%LOCALAPPDATA%\bc250-windows-suite\win-check\reports`, so `-LogDir` and `-LogFile` don't change it.

After the summary the engine copies the report and the files of this run to `bc250-board-test` on the Desktop.
`-NoDesktop` leaves that out.

| File | Contents |
|---|---|
| `bc250-test-results-<YYYYmmdd-HHMMSS>.log` | The full report |
| `bc250-stress-<YYYYmmdd-HHMMSS>.csv` | Test 41's readings, one row per sample. Each row is on the disk before the next sample, so a lockup keeps it. |
| `bc250-gpuload-<YYYYmmdd-HHMMSS>.log` | The output of test 41's GPU load tool |
| `bc250-memtest-<YYYYmmdd-HHMMSS>.log` | memtest_vulkan's own log, when test 41 used that tool |
| `bc250-bench-<YYYYmmdd-HHMMSS>.json` | Test 42's results |
| `bc250-bench-history.csv` | Every benchmark run, one row each |
| `bench-baseline.json` | The run saved with `-SaveBaseline`, in the default report folder |
| `bc250-bench-vkpeak-<YYYYmmdd-HHMMSS>.log` | The vkpeak output of the benchmark |
| `bc250-disk-<YYYYmmdd-HHMMSS>.csv` | Test 43's write speed per 256 MiB, with the drive temperature |
| `bc250-speedtest-<YYYYmmdd-HHMMSS>.json` | Test 44's result as the tool gave it |
| `bc250-speedtest-history.csv` | Every speed test, one row each |

Test 41's CSV has these columns:

| Column | Reading |
|---|---|
| `elapsed_s` | Seconds since the load started |
| `gfx_mhz`, `gpu_busy_pct` | The GPU clock and load, from the driver's telemetry |
| `vram_used_mib`, `shared_used_mib` | The VRAM and the shared memory in use |
| `gpu_temp_c`, `gpu_power_w` | The GPU temperature and the power the clock governor reads |
| `gfx_mv` | The GPU voltage, from the driver's `dpm` reading |
| `tsi_c`, `board_c`, `fan_rpm` | The fan controller's temperatures and the fan speed |
| `cpu_load_pct` | The CPU load |
| `cpu_mhz_avg` | The CPU's effective clock, from Windows' Processor Information counters |
| `cpu_temp_c` | The CPU temperature, from the driver's `cpu readback`. It stays empty without an administrator's rights. While the GPU load runs, the driver is often busy and refuses the readback. Then the cell stays empty too. |
| `cpu_queue` | The threads waiting for a processor |

## Requirements

The engine never installs anything. It finds a tool on the `PATH` or anywhere under
`%LOCALAPPDATA%\bc250-windows-suite\tools`. Win Quickfix's **Tools** page shows which tools are there and installs
the missing ones into that folder. Its script also runs by itself:

```powershell
powershell -ExecutionPolicy Bypass -File install-tools.ps1            # asks for each group
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Bins      # memtest_vulkan, vkpeak and PresentMon
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -SpeedTest # Ookla's speedtest CLI
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -StressNg  # stress-ng, Win Core Unlock's load
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Prime95   # Prime95, Win Core Unlock's longer burn-in
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Vulkaninfo # vulkaninfo, which lists the Vulkan devices
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -All       # every group, no questions
```

`install-tools.ps1` takes memtest_vulkan, vkpeak and PresentMon from their latest GitHub release. It compares each
of these downloads with the SHA-256 GitHub lists, and refuses a download without one. Ookla's CLI comes from Ookla's
own address. No test uses stress-ng or Prime95. [Win Quickfix](../apps/quickfix.md#quickfix) says where the other tools
come from.

| Tool | Used by | Without it |
|---|---|---|
| `memtest_vulkan.exe` or `vkpeak.exe` | Test 41, the GPU load | vkcube, which is much lighter, or a stress run on the CPU only with a warning |
| `vkpeak.exe` | Test 42, the GPU score | No GPU score, with a warning |
| `speedtest.exe` or `speedtest-cli.exe` | Test 44 | Test 44 warns and measures nothing |
| `vkcube.exe` | Test 60 | Test 60 says vkcube is missing |
| `vulkaninfo.exe` | Tests 20 and 47 | Test 20 lists no Vulkan devices, test 47 warns |
| `PresentMon.exe` | The **Games** page, a game's frame rate | The app records the session without a frame rate |

`vulkaninfo.exe` comes with the Vulkan Runtime, which a GPU driver with Vulkan installs. Win Quickfix installs it too.
vkcube comes with LunarG's Vulkan SDK. No test starts the driver's own tool, `bc250kmd_cli.exe`, or looks in the
driver's folder.

The readings need no tool. `board-test.ps1` gets them from three places.

It reads these from the driver's own store in the registry:

- the clock limit
- the CU mode the driver applied
- the driver's account of its last start and stop (test 17)

It asks the board's GPU driver itself for these, as core's `kmd` does:

- the GPU's clock, temperature, power and voltage
- the fan and the board's temperatures
- the driver's log
- the clock steps (test 19)
- the CPU's temperature (tests 41 and 46) and voltage (test 46)

The CPU's readings need an administrator. The driver asks the chip for them, and sets nothing.

It asks Windows for the GPU's memory.

The test `test_script_driver.py` keeps the script's offsets equal to core's.

The engine does the rest itself, in place of `stress-ng`, `dd` and `fio` on Bazzite:

- the CPU load of test 41, at the lowest thread priority, so the GPU load gets the time it needs
- the CPU score of test 42, a 64x64 matrix product on 1 thread and on every thread
- the memory bandwidth of test 49, a copy between two 64 MiB buffers per thread
- the disk speed of test 43, unbuffered reads from the partition and unbuffered writes to a file of its own

These figures are not comparable with the Bazzite suite's, which come from `stress-ng`, `dd` and `fio`.

* The order of preference for the GPU load is memtest_vulkan, then vkpeak, then vkcube.
* **Use memtest_vulkan if you can.** It keeps the GPU fully busy and checks the VRAM for errors. Test 41 reports
  any error it finds as an ERROR.
* memtest_vulkan gets at most 3/4 of the VRAM, and never more than half of the available RAM.
* A memory guard stops the run when the free RAM drops below 5%, at least 512 MiB. A thermal guard stops it at 95 C.
* The tools run with the engine's rights. The window starts the engine as administrator, unless you turned
  that off.

## Restarting when a start gives no picture

After a power cut, some starts get no display from the firmware. Then the GPU driver never reads the EDID, the TV's
description of itself. The TV gets no signal. A refresh rate switch and a restart of the GPU device do not bring it
back. A restart of Windows does.

The script `gpu-driver/picture-check.ps1` adds a scheduled task, "bc250 picture check". It runs as SYSTEM 45 seconds
after each start and reads the driver's log. It asks the GPU driver itself, without the driver's tool.

| The driver's log | What the task does |
|---|---|
| `post display: none`, without `EDID ok` | Restarts Windows, at most twice in a row |
| `EDID ok` | Sets the count of restarts in a row back to 0 |
| Neither line | Nothing |

After two restarts in a row without a picture, it stops trying. That covers a board without a TV or with the TV
off. The next start with a picture sets the count back to 0.

Run it in an administrator PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File picture-check.ps1 install
powershell -ExecutionPolicy Bypass -File picture-check.ps1 status
```

| Command | What it does |
|---|---|
| `install` | Adds the task and copies the script beside its log, then shows what it would do now |
| `status` | Shows the task, the count of restarts in a row and the last lines of the log |
| `reset` | Sets the count of restarts in a row back to 0 |
| `remove` | Removes the task, its script copy and the count of restarts. The log stays |
| `check -DryRun` | Reads the driver's log and says what the task would do |

Each start adds a line to `C:\ProgramData\bc250-windows\picture-check\picture-check.log`. Before a restart, the
task saves the driver's log beside it as `<time>-no-picture.txt`.
