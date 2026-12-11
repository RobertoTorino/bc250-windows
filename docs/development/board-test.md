<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-clipboard-check-outline:</span>

# Board Test: the script

`board-test.ps1` is Win Board Test's engine. It checks an **AMD BC-250** board running **Windows** and writes a
report. It has the line format and the test numbers of the Bazzite suite's `test-board.sh`. Numbers 70 and up exist on
Windows only.

The engine only reads. Tests 41 to 44 are the exception, and only when you give their options. They put the board
under load, write a temporary file or use the network.

The engine runs in Windows PowerShell 5.1, which reads a file without a byte order mark as ANSI. So the file is ASCII
only, and `apps/check/tests/test_engine.py` keeps it so.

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
| `-LogFile FILE` | The report itself. The window gives it, because an elevated run under another account has another `%LOCALAPPDATA%`. |
| `-StopFile FILE` | The run stops before the next test once this file exists. Tests 41 and 43 also stop between samples. |
| `-Stress [SECONDS]` | Test 41. Loads the CPU and the GPU and samples the readings. The default is 120 seconds, and it takes at least 10. |
| `-Interval SECONDS` | The time between test 41's samples. The default is 2, and it takes at least 1. |
| `-Bench [SECONDS]` | Test 42. SECONDS is the length of each CPU phase. The default is 20, and it takes at least 5. |
| `-SaveBaseline` | With `-Bench`, saves this run as `bench-baseline.json`. That run is the 100 mark. |
| `-DiskBench` | Test 43. Reads the partition that holds the temporary folder, in order and at random in 4K blocks. Needs an administrator's rights. |
| `-DiskWrite GiB` | Test 43. Also writes 1 to 256 GiB to a temporary file in the temporary folder, and removes it afterward. |
| `-SpeedTest` | Test 44, with Ookla `speedtest` or `speedtest-cli`. |
| `-NoDesktop` | Leaves out the copy on the Desktop. |
| `-Gui` | Words the lines on how to run a test for the window. The window gives it. |

A wrong option stops the engine before the first test. It names the option and exits with code 1. Errors on the
board don't change the exit code, which stays 0. The summary line gives the verdict.

The window runs the engine with one administrator prompt per run. Without an administrator's rights some tests read
less and say so. [Win Board Test](../apps/check.md#the-tests) lists them.

### Output

All files go beside the report, except `bench-baseline.json`. It stays in
`%LOCALAPPDATA%\bc250-windows-suite\win-check\reports`, so `-LogDir` and `-LogFile` don't change it.

After the summary the engine copies the report and the files of this run to `bc250-board-test` on the Desktop.
`-NoDesktop` leaves that out, and the window gives it.

| File | Contents |
|---|---|
| `bc250-test-results-<YYYYmmdd-HHMMSS>.log` | The full report |
| `bc250-stress-<YYYYmmdd-HHMMSS>.csv` | Test 41's readings, one row per sample. Each row is on the disk before the next sample, so a lockup keeps it. |
| `bc250-gpuload-<YYYYmmdd-HHMMSS>.log` | The output of test 41's GPU load tool |
| `bc250-memtest-<YYYYmmdd-HHMMSS>.log` | memtest_vulkan's own log, when it was the GPU load tool |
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
| `cpu_temp_c` | The CPU temperature, from the driver's `cpu readback`. It stays empty without an administrator's rights. While the GPU load runs, the driver is often busy and refuses the readback, and the cell stays empty too. |
| `cpu_queue` | The threads waiting for a processor |

## Requirements

The engine never installs anything. It finds a tool on the `PATH` or anywhere under
`%LOCALAPPDATA%\bc250-windows-suite\tools`. Win Quickfix's **Quickfix** window shows which tools are there and installs
the missing ones into that folder. Its script also runs by itself:

```powershell
powershell -ExecutionPolicy Bypass -File install-tools.ps1            # asks for each group
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Bins      # memtest_vulkan, vkpeak and PresentMon
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -SpeedTest # Ookla's speedtest CLI
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -StressNg  # stress-ng, Win Core Unlock's load
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -Prime95   # Prime95, Win Core Unlock's longer burn-in
powershell -ExecutionPolicy Bypass -File install-tools.ps1 -All       # every group, no questions
```

`install-tools.ps1` takes memtest_vulkan, vkpeak and PresentMon from their latest GitHub release. It compares each download with
the SHA-256 GitHub lists, and refuses a download without one. Ookla's CLI comes from Ookla's own address. No test uses
stress-ng or Prime95. [Win Quickfix](../apps/quickfix.md#quickfix) says where they come from.

| Tool | Used by | Without it |
|---|---|---|
| `bc250kmd_cli.exe` | Tests 18, 19, 21, 22, 37, 40, 41, 42 and 46 | Those tests say the driver's tool is missing |
| `memtest_vulkan.exe` or `vkpeak.exe` | Test 41, the GPU load | vkcube, which is much lighter, or a stress run on the CPU only with a warning |
| `vkpeak.exe` | Test 42, the GPU score | No GPU score, with a warning |
| `speedtest.exe` or `speedtest-cli.exe` | Test 44 | Test 44 warns and is skipped |
| `vkcube.exe` | Test 60 | Test 60 says vkcube is missing |
| `vulkaninfo.exe` | Test 47 | Test 47 warns |
| `PresentMon.exe` | Game details, a game's frame rate | The session is recorded without a frame rate |

`bc250kmd_cli.exe` and `vulkaninfo.exe` come with the GPU driver, in `C:\Program Files\amdgpu-wddm\tools`. vkcube
comes with LunarG's Vulkan SDK.

The engine does the rest itself, in place of `stress-ng` and `fio` on Bazzite:

- the CPU load of test 41, at the lowest thread priority, so the GPU load is not starved
- the CPU score of test 42, a 64x64 matrix product on 1 thread and on every thread
- the memory bandwidth of test 49, a copy between two 64 MiB buffers per thread
- the disk speed of test 43, unbuffered reads from the partition and unbuffered writes to a file of its own

These figures are not comparable with the Bazzite suite's, which come from `stress-ng`.

* The order of preference for the GPU load is memtest_vulkan, then vkpeak, then vkcube.
* **memtest_vulkan is recommended.** It keeps the GPU fully busy and checks the VRAM for errors. Test 41 reports
  any error it finds as an ERROR.
* memtest_vulkan is limited to 3/4 of the VRAM and at most half of the available RAM.
* A memory guard stops the run when the free RAM drops below 5%, at least 512 MiB. A thermal guard stops it at 95 C.
* The tools run with the engine's rights. The window starts the engine as administrator.

## Watching the board from another PC

A test that may freeze the board needs a record that survives the freeze. `gpu-driver/freeze-watch.ps1` runs on
another PC and watches the board over the network. Copy it there and run it in Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File freeze-watch.ps1 -Board <address> -User <account>
```

It writes two files in the current folder, or in the folder `-Folder` names:

| File | What it holds |
|---|---|
| `freeze-watch-<time>-port.log` | Each second, whether the board's SSH port 22 answered |
| `freeze-watch-<time>-driver.log` | Each second, the board's time and the GPU driver's readings from `bc250kmd_cli telemetry` |

The driver's readings are the GPU clock, load, temperature and power, the fan and the VRAM in use. Each line is on
the disk at once. The script checks port 22 and not a ping, because the board's firewall answers no ping. A frozen
board ends the SSH session within about 6 seconds. The script then writes that down and connects again every 5
seconds, so the start after the freeze is recorded too. Ctrl+C stops it.

The board needs its SSH server and the GPU driver. The readings need no administrator rights. With a password, the
script asks for it at each connection. With an SSH key, it runs unattended.

## Saving the GPU driver's log at each restart

The GPU driver keeps its log in memory. A start loses the lines of the run before it. So a crash during a restart
leaves nothing behind. The script `gpu-driver/restart-log.ps1` saves the log to disk with a scheduled task,
`bc250 restart log`. Run it once in an administrator PowerShell on the board:

```powershell
powershell -ExecutionPolicy Bypass -File restart-log.ps1 install
```

The task runs as SYSTEM at two moments:

- when a restart or shutdown begins, through event 1074 in Windows' System log
- 90 seconds after each start

Each run writes one file to `C:\ProgramData\bc250-windows\restart-log`. Its name holds the time and the moment,
`restart` or `after-start`. The file holds the output of `bc250kmd_cli health read`, `log summary` and `log`. The
file after a start shows the driver's `previous-end` value, which tells how the run before it ended.

A restart within about 35 seconds of a start can leave no file. On the test board two such restarts left none.

`restart-log.ps1 status` shows the task, its last run and the saved files. `restart-log.ps1 remove` removes the task
and its script. The saved files stay until you delete them.
