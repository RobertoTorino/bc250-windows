<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Core Unlock](../assets/cores/win-core-unlock.webp){ .app-logo }

# Win Core Unlock

!!! warning "Changes the board"
    The app creates or deletes the file cores.on in the folder \EFI\bc250 on the EFI partition. It writes nothing else
    there. EFI Bootloader's program, bc250acpi.efi, reads that file at every start. When the file is there, the program
    asks the CPU to turn on the two cores the BIOS leaves off. While those cores are still off, the program restarts
    the board once by itself. For that restart it stores one byte in the firmware's variables, the guard. It removes
    the guard when the cores are up. If they don't come up, the guard stays and the board starts with 6 cores. During
    the test the app deletes the file again after the next sign-in, so a power off brings back 6 cores. Install keeps
    the file, and then the cores come on at every start. Nothing is written to the BIOS or the CMOS. Uninstall deletes
    the file. The two cores then stay on until the board has been without power. The app restarts the board after the
    core unlock. It also does that between the test's attempts when Same boot is off. It counts down 15 seconds first,
    and Stop pauses it.

Win Core Unlock tells **bad CPU cores** apart from an **unstable core unlock** on the **AMD BC-250**, on
**Windows**. Use it *before* you trust or keep the 8-core unlock.

The BC-250 ships with 6 of its 8 Zen 2 cores on. Its core presence mask is `0x77`. Core 3 of each CCX (core
complex) is switched off, the same in both.

The program `bc250acpi.efi` does the core unlock itself. [EFI Bootloader](bootloader.md) installs it, and it runs
before Windows starts. When the file `cores.on` is on the EFI partition, it sends the core unlock and restarts the
board once.

**The catch:** the core unlock is all-or-nothing. Unlike a GPU CU unlock there is no mask per core, so you can't
leave one bad core off. If *either* extra core is bad, you can't use the core unlock on your board. You want to know
that before you keep it and let a flaky core corrupt data.

| | BIOS | With the core unlock |
|---|---|---|
| Cores | 6 | 8 |
| Threads | 12 | 16 |

> **Warning:** the test runs heavy CPU load. A bad core can freeze the system or corrupt data. Save your work
> first. Use at your own risk.

## How it works

You can't turn on the cores one at a time. So the isolation happens **after** the core unlock. The test pins the
load to exactly the threads under test, with Windows' processor affinity.

| Item | When | Pinned to | Separates |
|---|---|---|---|
| `control` | before the core unlock | all stock cores, 6 cores and 12 threads | board, power, heat or load tool problems |
| `post-control` | after the core unlock | one stock core, 2 threads | "the core unlock destabilizes the chip" from bad cores |
| `coreN` | after the core unlock | one new core on its own | which new core, if any, is bad |
| `combined` | after the core unlock | both new cores together | cores that pass alone but fail together |

The test prints this map of the physical cores:

```
=== Core map of the physical cores, 2 threads each ===
         core0  core1  core2  core4  core5  core6  core3  core7
           ##     ##     ##     ##     ##     ##     ..     ..

Legend: ## stock core  >> testing now  ok passed every round so far  xx failed every round so far  ?? random  .. not tested yet
```

The order isn't a typo. The map shows the stock cores first and the unlocked ones last, where their verdicts are.

Why cores 3 and 7? The mask `0x77` is binary `0111 0111`, one half for each CCX of 4 cores. In *each* CCX it's
core 3 that is switched off. CCX0 keeps cores 0, 1 and 2, and CCX1 keeps 4, 5 and 6. The core unlock adds core 3 of
CCX0 and core 7, which is the "core 3" of CCX1.

Windows numbers the threads, not the cores. The test reads each thread's core from the processor itself. On a
BC-250, threads 6 and 7 are core 3, and threads 14 and 15 are core 7.

The test finds failures in four ways:

- **Hardware error events.** Windows logs them as WHEA events in the System log. They are the classic symptom of
  marginal cores.
- **Wrong results, not only crashes.** `stress-ng --verify` checks every result of its load.
- **Full crashes.** Before every attempt the test saves what it's doing. After a freeze, start the board again and
  open the window. When the test goes on, it shows the hardware error events since that attempt started. Then it asks
  what happened, and records a crash when the board went down by itself.
- **Prime95's torture test**, an optional extra. See [Longer burn-in](#longer-burn-in-prime95).

The test plan:

- **Control first.** The window only offers the core unlock after the stock cores pass every control round. With a
  failing control, the results say nothing about the new cores.
- **Rounds.** Every item runs 3 times by default. The rounds are interleaved, so heat and time favor no item.
- **One attempt per start**, when **Same boot** is off. A warm restart keeps the core unlock, so that costs nothing.
- **Steps across starts.** The steps are control, unlock, a check that the cores came up, the new cores and the
  verdict. The test notices when a full power off turned the new cores off during the test.
- **Mask check.** The test refuses boards whose stock mask isn't `0x77`. A different mask strongly suggests cores
  that were switched off for a real defect.

## The verdict and the decision

- **`control` fails:** the board, power, heat or the load tool. Fix that first.
- **`post-control` fails:** the core unlock destabilizes even the stock cores on your board. Turn the board fully
  off to revert, and don't keep it.
- **A core FAILS EVERY TIME:** likely bad silicon. The core unlock is all-or-nothing, so **don't use it at all.** A
  full power off reverts everything.
- **RANDOM failures:** points to power or heat, not silicon. Improve cooling and retest.
- **Everything GOOD, alone and combined:** the core unlock looks safe. Keep it with **Install**.

## Before you start

- [EFI Bootloader](bootloader.md) with its program **kept**. Its boot entry is then first, so every start goes
  through it.
- A `bc250acpi.efi` that reads the core presence mask also while `cores.on` is off. The scan says when yours
  doesn't. EFI Bootloader installs the program.
- `stress-ng`, the load. [Win Quickfix](quickfix.md) installs it. Prime95 is optional, and Win Quickfix installs it
  too.
- An account that can approve Windows' administrator prompt. The scan, the core unlock, Install, Uninstall and
  Status each ask once. Windows also asks when the app deletes `cores.on` after the core unlock. The test itself
  asks for nothing.
- Start from a full power off. That makes sure the board runs its 6 stock cores.
- Close other programs. The load must land only on the pinned cores.

The test finds `stress-ng.exe` and `prime95.exe` on the `PATH`, or in `%LOCALAPPDATA%\bc250-windows-suite\tools`,
where Win Quickfix puts them.

## The window

The window runs the core test for you, step by step. You see which cores are on, which test runs now and what comes
next. It runs the test inside the window. No terminal opens. It opens full screen and works with a mouse, the
keyboard and a controller. LB and RB go from page to page.

Three symbols stand on every page. **Stop** ends the running attempt, or pauses a countdown. **Refresh** reads the
results, the cores and the core unlock again. **Info** says what the app does. The menu, ☰, has **Help**, the test's
own help as a page.

**Steps** is the first page. Its top row is the 8 physical cores. Each box shows its state in words and with a
frame:

- green, **On**: a stock core, or a healthy core that the installed core unlock has turned on
- no color, **Off**: the core is switched off
- no color, **Wait**: a new core without a result yet
- amber, **Testing**: the core under test now
- green, **Healthy**: it passed every round so far and is not kept on at every start yet
- orange, **Fails**: it failed every round so far
- orange, **Random**: it failed in some rounds only
- **—**: the window could not read which cores are on

Under the cores are the five steps. You can only choose the current step. It is amber and has the focus. A finished
step has a green frame and says what came out of it, for example "3 of 3 passed". A step that failed has an orange
frame. The line at the bottom says what to do now, or which round runs.

The last row has four actions. An action you can't use now is gray. A button in the accent color changes the board
or asks for an administrator.

- **Stay at 6** ends the test. Nothing is installed.
- **Status** says what `bc250acpi.efi` did at this start. Windows asks for an administrator's approval.
- **Uninstall** goes back to 6 cores, after the next full power off.
- **Start over** deletes the results after a question, so you can test again.

**Results** shows a table with every test, what it tells, its rounds and its result. Hold the mouse on a failed test
to see its outcomes. **Share**, **Load** and **Report** are on this page too.

**Output** shows what the test and `install.ps1` print. **Settings** has the test's options.

### Share, Load and Report

**Share** is gray until there are results. It writes them to one file and offers three ways to send it:

- **Google Drive** opens Google Drive in the browser, and Explorer with the file selected. Drag the file into
  Google Drive, then share it there.
- **Copy the file** copies it. Paste it where you want it, for example in a folder or a chat.
- **Bluetooth** opens Windows' own Bluetooth file transfer, and Explorer with the file selected. Choose **Send
  files**, then the file. The entry is missing when Windows has no Bluetooth file transfer.

The window writes the file in `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\share\`. The file is
`win-core-unlock-results-<computer name>.json`, for example `win-core-unlock-results-bc250-1.json`. The whole file
is plain text. It holds every result file and one sha256 of them all. The logs and the files tied to one start stay
out.

**Load** loads such a file back, for example after a fresh install of Windows. It works only while there are no
results. A question names the file and this board's computer name. Results are only valid on the board that ran the
test. Load only this board's own file. The window checks the sha256 first. A damaged or changed file loads nothing.
Then the window goes on where the test stood, often at **Install**. What the window knew of `cores.on` stays with
the Windows that ran the test.

**Report** writes the results so far to a folder on your Desktop, see [The report](#the-report).

### The steps

**Step 1, Scan.** **Scan** reads the status of `bc250acpi.efi` with `install.ps1 status`, for the core presence
mask. Windows asks for an administrator's approval, because that status is on the EFI partition. Then the test's own
scan reads the cores and looks for the load tools. The scan changes nothing on the board. When the board is ready,
step 2 is next, and the line at the bottom says how long it takes. These block the test:

- A core unlock is active, so all 8 cores are on already. Switch the board fully off once, then scan again.
- The mask isn't the usual `0x77`. Your switched-off cores are then very likely defective.
- The mask was not read. The window names the reason, for example a start that did not go through
  `bc250acpi.efi`.
- `stress-ng` isn't found, while the load tool needs it. The same goes for Prime95.

**Step 2, Stock cores.** This is the control. It asks once, then starts. The 6 stock cores run the load together,
before anything is unlocked. When a round fails, the window stops here. The board itself, its power or its heat is
then at fault. The window names the round's outcome. Choose **Stay at 6** to end the test, or **Start over** to test
again.

**Step 3, Unlock.** When every round of the stock cores passed, a notification says so. **Unlock** asks
first. Then it creates `cores.on`, after Windows' administrator prompt. The board restarts by itself 15 seconds
later. Choose the step again to restart now. **Stop** pauses the countdown. After a pause, the step restarts the
board.

Restart the board, but don't switch it off. When the new cores didn't come up, the window says so. Then choose
**Unlock** again.

**Step 4, New cores.** After the restart, the window opens by itself after the sign-in. It then deletes
`cores.on` again, after Windows' administrator prompt. A warm restart keeps the cores on, and a power off brings
back the 6 stock cores. When you decline the prompt, step 4 says **Switch cores.on off** and deletes the file
when you choose it.

Step 4 then asks once and runs the test of the new cores:

- **post-control**, a stock core, for comparison
- each new core on its own, for example **core3** and **core7**
- **combined**, both new cores together

During an attempt, the line at the bottom shows the round, the core, the load time, the temperature and the clock.
**Stop** stops the attempt. The attempt then runs again later.

The clock is the one Windows reports for the thread under test. The temperature is the CPU's highest in the attempt,
as the board's GPU driver reads it. The app asks the driver itself. Without the driver the line leaves it out, and
the report has 0.

When the board was switched fully off during the test, the new cores are off. Step 4 then says **Unlock again**.
That creates `cores.on` again, and the board restarts by itself. The test goes on after the sign-in.

**Step 5, Install.** When every new core passed every round, alone and together, a notification says so.
**Install** asks first. Then it creates `cores.on` for good, after Windows' administrator prompt. The cores are on
already, so you don't need a restart. The window then says that you're finished. From then on, `bc250acpi.efi` turns
all 8 cores on at every start, also after a full power off.

When a core failed, step 5 advises you to stay at 6 cores. The core unlock turns on all cores or none, so it can't
keep only the healthy one. **Stay at 6** ends the test. Then switch the board fully off once, to put back the stock
cores.

**Uninstall** deletes `cores.on`. The cores stay on until the next full power off. Then the board is back at the
stock cores. **Status** runs `install.ps1 status` and says what `bc250acpi.efi` did at this start.

| Status says | What it means |
|---|---|
| Unlocked | All 8 cores were up. The program had nothing to do. |
| Switch off | The file `cores.on` was not there at this start, so the program sent nothing. |
| Restarting | The program sent the core unlock and restarts the board once. |
| Stopped | The start before restarted for the core unlock, and the cores were still not up. The board runs 6 cores. |
| Refused | The core mask was neither 6 nor 8 cores, or the CPU answered the core unlock with an error. |
| Not read | The program could not read the core mask. |
| No answer | The CPU did not answer the core unlock within 5 seconds. |
| Not taken | The CPU accepted the core unlock, but the core mask did not change. |

### Restarts and sleep

**One start or restarts.** By default, **Same boot** is on, and every attempt of a step runs in one start. Between
attempts, the test lets the cores cool down for 30 seconds. You can leave the board alone until the step ends.
The downside is that each attempt inherits the board's state from the attempt before.

Turn **Same boot** off on the page **Settings** to give each attempt a fresh start. A warm restart keeps the core
unlock. After an attempt, a countdown of 15 seconds runs. Choose the step to restart now, or **Stop** to pause.
While the test runs, a shortcut in your Startup folder opens the window after each sign-in. That shortcut is
`Win Core Unlock - going on with the core test.lnk`. The window then counts down 20 seconds and runs the next
attempt.

A pause removes the shortcut, and going on adds it again. The shortcut also goes by itself when the test is done.

**No sleep during a test.** While the test runs, Windows doesn't put the board to sleep. The screen may still turn
off or lock, and the test goes on. The block ends when the test ends, so nothing stays behind.

### Notifications and questions

**When a step ends.** You don't have to watch the window. When a step ends, a Windows notification appears:

- **Stock cores passed** says that step 3 is next.
- **Core test passed** says that the new cores passed and that step 5 is next.
- **Core test done** names the items that fail every time or at random.
- **Core test stopped** says that the stock cores failed, or why the test stopped.

No notification comes when you press **Stop** yourself. A frozen board can't send anything, so its
screen stays as it was.

**After a freeze.** Switch the board off and on. A power off also undoes the core unlock, so step 4 says **Unlock
again** first. After that restart, the window asks whether the board froze, crashed or restarted by itself. **Yes,
by itself** records a crash of that attempt. **I restarted it** runs the attempt again.

**The test's questions.** The test can warn before an attempt, for example about a busy system. The window then
shows the warnings and asks once for the whole test. When you change the options during a test, the window asks
whether to go on with the new settings.

### Settings

Choose these before the test starts. A test that has started keeps its own options, and the page shows them:

- **Load per attempt** (`-t`), from 1 to 60 minutes
- **Rounds** (`-r`), for every item
- **Load tool** (`--load`), with the choices stress-ng, prime95 and both
- **Same boot** (`--same-boot`), on by default, with no restarts between attempts

See [Longer burn-in](#longer-burn-in-prime95) for the load tools. The window remembers the options.

## How long does it take?

A full test is `5 × rounds` attempts. The items are control, then post-control, core3, core7 and combined. Each
attempt runs the load for **Load per attempt**. Add one restart for the core unlock.

With **Same boot** off, add a restart and a sign-in for each attempt. With **Same boot** on there are only 2 or 3
restarts in total, plus 30 seconds to cool down between attempts. The window shows its estimate at each step.

You don't have to do it in one sitting. The results stay across restarts. Open the window at any time, and it goes
on where it left off.

## Longer burn-in: Prime95

`stress-ng --verify` is the default load and is enough for most boards. For a harder, longer burn-in before you
trust the core unlock, choose another **Load tool** on the page **Settings**:

- **prime95** runs Prime95's torture test instead of stress-ng, without PrimeNet. It is pinned to exactly the same
  threads as stress-ng. It runs from a working folder of its own, under the test's folder in `prime95\<item>\`. The
  load is AVX and FMA heavy, with small FFTs that fit in the cache. It catches another kind of marginal silicon
  than stress-ng's mix. A torture error gives the attempt the outcome **`PRIME95-FAIL`**.
- **both** runs stress-ng first, then Prime95, never at the same time. Each attempt then takes twice the load
  time.

Like the load time and the rounds, pick these before you start. The test keeps them in its `config`.

## The report

**Report**, and the end of a test, copy everything to `win-core-unlock` on your Desktop. That makes it easy to
share.

| File | Contents |
|---|---|
| `win-core-unlock-results-<date>.txt` | The report: core map, verdicts, decision, every attempt. |
| `runs.tsv` | The raw results table, one line per attempt. |
| `config` | The test's settings and the cores it found. |
| `logs\<date>-r<round>-<item>.log` | stress-ng's output of each attempt, with verification failures. |
| `logs\<date>-r<round>-<item>-prime95.log` | Prime95's results, when Prime95 is part of the load. |

The working copies are in `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\test\`. **Start over** deletes
those, not the Desktop folder.

Pick the options before you start and keep them. You *can* change them during a test. The test then keeps the
results so far and asks you to confirm. The evidence is then mixed. The report lists the load of every attempt.
A control that finished with fewer rounds keeps them. For a uniform result, use **Start over**.

## What goes where

| Where | What |
|---|---|
| `\EFI\bc250\cores.on` on the EFI partition | the switch, an empty file, from **Unlock** until the app deletes it, and after **Install** |
| The firmware's variables | the guard, `Bc250CoresGuard`, while a start waits for the core unlock, and the start log, `Bc250StartLog`, of the last 16 starts |
| `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\test\` | the test's results and logs |
| `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\share\` | the results file to share |
| Your Startup folder | `Win Core Unlock - going on with the core test.lnk`, while a test runs |
| `win-core-unlock` on your Desktop | the report |
| `C:\bc250\logs` | a log of every `install.ps1` action, with its errors |

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To install it on its own, download `win-cores-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-cores-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-cores-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-cores-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and its Startup shortcut. Keeps the settings, the results and the log. |
| `--uninstall --purge` | Also removes the settings, the results and the log |

Removing the app leaves `cores.on` as it is. Uninstall in the window first when the board should run 6 cores again.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\app\` | The program, `Win-Core-Unlock.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\win-core-unlock.log` | The app's log: each step, each attempt before its load starts, and each restart. After a freeze, its last line says which cores ran. |
| `%APPDATA%\bc250-windows-suite\win-core-unlock.ini` | The settings |

## From a terminal

The window runs the test with `--bisect`. From a checkout, `run.ps1` runs it in PowerShell:

```powershell
apps\cores\run.ps1 --bisect --help        # the test's options
apps\cores\run.ps1 --bisect --status      # the results so far, and the report on the Desktop
apps\cores\run.ps1 --bisect --scan        # read the cores and what a test needs, change nothing
```

The core unlock goes through the `install.ps1` the app carries. In a checkout that is
`apps\cores\core_unlock\board\install.ps1`, a copy of the script of `bc250-acpi-efi`. To do the same steps by hand,
run these in an administrator PowerShell in that folder:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 status      # changes nothing
powershell -ExecutionPolicy Bypass -File install.ps1 cores-on    # the switch on
powershell -ExecutionPolicy Bypass -File install.ps1 cores-off   # the switch off
```

## Credits

[rw-r-r-0644/bc250-core-unlock](https://github.com/rw-r-r-0644/bc250-core-unlock) (MIT) discovered and documented a
quirk of the SMU, the chip's own controller. `bc250acpi.efi` uses that quirk. The quirk is queue-3 message `0x98`,
which writes `0xFF` at SMN `0x5A870`. This app is an independent implementation built around those hardware facts.
