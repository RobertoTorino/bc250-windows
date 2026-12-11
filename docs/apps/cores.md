<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Core Unlock](../assets/cores/win-core-unlock.webp){ .app-logo }

# Win Core Unlock

!!! warning "Changes the board"
    The app creates or deletes the file cores.on in the folder \EFI\bc250 on the EFI partition. It writes nothing
    else there. Win Persistent ACPI's program, bc250acpi.efi, reads that file at every start. When the file is there,
    the program asks the CPU to switch on the two cores the BIOS leaves off. While the cores are not unlocked, a start
    restarts the board once by itself. For that restart the program stores one byte in the firmware's variables, the
    guard, and removes it when the cores are up. If they don't come up, the guard stays and the board starts with 6
    cores. During the test the app deletes the file again after the next sign-in, so a power off brings back 6 cores.
    Install keeps the file, and then the cores come on at every start. Nothing is written to the BIOS or the CMOS.
    Uninstall deletes the file. The two cores then stay on until the board has been without power. The app restarts
    the board after the unlock, and between the test's attempts when Same boot is off. It counts down 15 seconds
    first, and Pause stops it.

Win Core Unlock tells **bad CPU cores** apart from an **unstable core unlock** on the **AMD BC-250**, on
**Windows**. Use it *before* you trust or keep the 8-core unlock.

The BC-250 ships with 6 of its 8 Zen 2 cores on. Its core presence mask is `0x77`. Core 3 of each CCX (core
complex) is switched off, the same in both.

The unlock itself is done by `bc250acpi.efi`, the program [Win Persistent ACPI](acpi.md) installs. It runs before
Windows starts. When the file `cores.on` is on the EFI partition, it sends the unlock and restarts the board once.

**The catch:** that unlock is all-or-nothing. Unlike a GPU CU unlock there is no mask per core, so you can't leave
one bad core off. If *either* extra core is bad, you can't use the core unlock on your board. You want to know that
before you keep it and let a flaky core corrupt data.

| | BIOS | With the unlock |
|---|---|---|
| Cores | 6 | 8 |
| Threads | 12 | 16 |

> **Warning:** the test runs heavy CPU load. A bad core can freeze the system or corrupt data. Save your work
> first. Use at your own risk.

## How it works

You can't turn on the cores one at a time. So the isolation happens **after** the unlock. The test pins the load to
exactly the threads under test, with Windows' processor affinity.

| Item | When | Pinned to | Separates |
|---|---|---|---|
| `control` | before the unlock | all stock cores, 6 cores and 12 threads | board, power, heat or load tool problems |
| `post-control` | after the unlock | one stock core, 2 threads | "the unlock destabilizes the chip" from bad cores |
| `coreN` | after the unlock | one new core on its own | which new core, if any, is bad |
| `combined` | after the unlock | both new cores together | cores that pass alone but fail together |

The test prints this map of the physical cores:

```
=== Core map of the physical cores, 2 threads each ===
         core0  core1  core2  core4  core5  core6  core3  core7
           ##     ##     ##     ##     ##     ##     ..     ..

Legend: ## stock core  >> testing now  ok passed every round  xx fails every time  ?? random  .. not tested yet
```

The order isn't a typo. The map shows the stock cores first and the unlocked ones last, where their verdicts are.

Why cores 3 and 7? The mask `0x77` is binary `0111 0111`, one half for each CCX of 4 cores. In *each* CCX it's
core 3 that is switched off. CCX0 keeps cores 0, 1 and 2, and CCX1 keeps 4, 5 and 6. The unlock adds core 3 of
CCX0 and core 7, which is the "core 3" of CCX1.

Windows numbers the threads, not the cores. The test reads each thread's core from the processor itself. On a
BC-250, threads 6 and 7 are core 3, and threads 14 and 15 are core 7.

The test finds failures in four ways:

- **Hardware error events.** Windows logs them as WHEA events in the System log. They are the classic symptom of
  marginal cores.
- **Wrong results, not only crashes.** `stress-ng --verify` checks every result of its load.
- **Full crashes.** Before every attempt the test saves what it's doing. After a freeze, start the board again and
  open the window. It then records the crash and shows the hardware error events since that attempt started.
- **Prime95's torture test**, an optional extra. See [Longer burn-in](#longer-burn-in-prime95).

The test plan:

- **Control first.** The window only offers the unlock after the stock cores pass every control round. With a
  failing control, the results say nothing about the new cores.
- **Rounds.** Every item runs 3 times by default. The rounds are interleaved, so heat and time favor no item.
- **One attempt per start**, when **Same boot** is off. A warm restart keeps the unlock, so that costs nothing.
- **Steps across starts.** The steps are control, unlock, a check that the cores came up, the new cores and the
  verdict. The test notices when a full power off turned the new cores off during the test.
- **Mask check.** The test refuses boards whose stock mask isn't `0x77`. A different mask strongly suggests cores
  that were switched off for a real defect.

## The verdict and the decision

- **`control` fails:** the board, power, heat or the load tool. Fix that first.
- **`post-control` fails:** the unlock destabilizes even the stock cores on your board. Turn the board fully off
  to revert, and don't keep it.
- **A core FAILS EVERY TIME:** likely bad silicon. The unlock is all-or-nothing, so **don't use it at all.** A full
  power off reverts everything.
- **RANDOM failures:** points to power or heat, not silicon. Improve cooling and retest.
- **Everything GOOD, alone and combined:** the unlock looks safe. Keep it with **Install**.

## Before you start

- [Win Persistent ACPI](acpi.md) with its program **kept**. Its boot entry is then first, so every start goes
  through it.
- A `bc250acpi.efi` that reads the core presence mask also while `cores.on` is off. The scan says when yours
  doesn't. Win Persistent ACPI installs the program.
- `stress-ng`, the load. [Win Quickfix](quickfix.md) installs it. Prime95 is optional, and Win Quickfix installs it
  too.
- An account that can approve Windows' administrator prompt. The scan, the unlock, Install and Uninstall each ask
  once. The test itself asks for nothing.
- Start from a full power off. That makes sure the board runs its 6 stock cores.
- Close other programs. The load must land only on the pinned cores.

The test finds `stress-ng.exe` and `prime95.exe` on the `PATH`, or in `%LOCALAPPDATA%\bc250-windows-suite\tools`,
where Win Quickfix puts them.

## The window

The window runs the core test for you, step by step. You see which cores are on, what is tested now and what comes
next. It runs the test inside the window. No terminal opens.

Four boxes under the title show where you are:

- **Cores on now** shows how many of the 8 cores are on, for example **6 of 8**.
- **Boot unlock** says whether the unlock is **Installed**.
- **Attempts done** shows how far the test is.
- **Test** says whether the test is ready, running, paused, stopped or done.

The info symbol says what the app does. The round symbol at the right end of the title row reads the results, the
cores and the start unlock again.

The share symbol beside it shares the test's results as one file. It stays gray until there are results. A click
opens the share window. It stays above the other windows and has no button in the taskbar. It offers three ways:

- **Google Drive** opens Google Drive in the browser, and Explorer with the file selected. Drag the file into
  Google Drive, then share it there.
- **Copy** copies the file. Paste it where you want it, for example in a folder or a chat.
- **Bluetooth** opens Windows' own Bluetooth file transfer, and Explorer with the file selected. Choose **Send
  files**, then the file. The pill is off when Windows has no Bluetooth file transfer.

After Google Drive and Copy, the window says what was done and closes after a few seconds. After Bluetooth,
Bluetooth's own window shows how it goes.

The window writes the file in `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\share\`. The file is
`win-core-unlock-results-<computer name>.json`, for example `win-core-unlock-results-bc250-1.json`. The whole file
is plain text. It holds every result file and one sha256 of them all. The logs and the files tied to one start stay
out.

After a fresh install, step 1 has a **Load** pill while there are no results. It loads such a file back. A question
names the file and this board's computer name. Results are only valid on the board that ran the test. Load only this
board's own file. The window checks the sha256 first. A damaged or changed file loads nothing. Then the window goes
on where the test stood, often at **Install**. What the window knew of `cores.on` stays with the Windows that ran
the test.

Under the boxes are the five steps, one row each. Each row says **Done**, **Do this now**, **Running**, **Stopped**
or **Later**. A row that is done says what came out of it, for example "Passed 3 of 3 rounds on the 6 stock cores."

The row of the step you're on says the one thing to do now, for example "Click **Start**. The test of cores 3 and 7
takes about 20 minutes." The pill it names sits on that row, with an amber border all round. The other pills sit at
the bottom left. While the test runs, the row says that there is nothing to do.

Click a row that is done to look at that step again. A click on a row only shows the step. It doesn't start
anything.

When everything is done, a green bar over the steps says so: "Finished. Your board runs all 8 cores at every start.
There is nothing left to do." The bar also shows when you chose to stay at the stock cores.

While a job runs, an orange turning symbol beside the pills says what runs and for how long. An example is
"Running: round 1, core3 · 64 s". While the window follows a test, it moves to the step that runs, attempt by
attempt.

The window opens 900 pixels wide, as wide as the map needs. It never opens higher than your screen. When the page is
higher than the window, the page scrolls. An example is with **Details** open. The **Details** and **Advanced**
pills are at the right end of the bottom row. Under the name they say **Show** or **Hide**.

The map shows the 8 physical cores. Each cell shows its state in words and in color:

- green, **On**: a stock core, or a healthy core that the installed unlock has turned on
- gray, **Not tested**: a new core without a result yet
- yellow, **Testing**: the core under test now
- blue, **Healthy**: it passed every round and is not kept on at every start yet
- orange, **Fails**: it failed every round
- orange, **Random**: it failed in some rounds only
- dark, **Not read**: the window could not read which cores are on

### The steps

**Step 1, Scan.** **Scan** reads the status of `bc250acpi.efi` with `install.ps1 status`, for the core presence
mask. Windows asks for an administrator's approval, because that status is on the EFI partition. Then the test's
own scan reads the cores and looks for the load tools. The scan writes nothing. The window then says how many cores
are on, which are switched off and what the mask is. It also says how long each part of the test takes. These block
the test:

- A core unlock is active, so all 8 cores are on already. Switch the board fully off once, then scan again.
- The mask isn't the usual `0x77`. Your switched-off cores are then very likely defective.
- The mask was not read. The window names the reason, for example a start that did not go through
  `bc250acpi.efi`.
- `stress-ng` isn't found, while the load tool needs it. The same goes for Prime95.

**Start test** asks once, then starts the test of the stock cores. **Help** shows the test's own help as a page.

**Step 2, Test the stock cores.** This is the control. The 6 stock cores run the load together, before anything is
unlocked. When a round fails, the window stops here. The board itself, its power or its heat is then at fault. The
window names the round's outcome and offers these pills:

- **Stay at 6** ends the test. Nothing is installed.
- **Start over** deletes the results after a question, so you can test again.
- **Details** shows the test's results.

**Step 3, Unlock and restart.** When every round of the stock cores passed, a notification says so. **Unlock** asks
first. Then it creates `cores.on`, after Windows' administrator prompt. The board restarts by itself 15 seconds
later. **Restart now** doesn't wait, and **Pause** stops the countdown. After a pause, **Restart** restarts the
board.

Restart the board, but don't switch it off. When the new cores didn't come up, step 3 says so and offers **Unlock**
again.

**Step 4, Test the new cores.** After the restart, the window opens by itself after the sign-in. It then deletes
`cores.on` again, after Windows' administrator prompt. A warm restart keeps the cores on, and a power off brings
back the 6 stock cores. When you decline the prompt, step 4 offers **Switch off**, which deletes the file later.

Step 4 then says what to do: "Click **Start**." **Start** asks once, then runs the test of the new cores:

- **post-control**, a stock core, for comparison
- each new core on its own, for example **core3** and **core7**
- **combined**, both new cores together

During an attempt, the line beside the pills shows the round, the item, the load time, the temperature and the
clock. **Stop** stops the attempt. The attempt then runs again later.

The temperature is the CPU's, as the GPU driver's tool `bc250kmd_cli telemetry` reads it. Without that tool it
shows 0. The clock is the one Windows reports for the thread under test.

When the board was switched fully off during the test, the new cores are off. Step 4 then offers **Unlock**. That
creates `cores.on` again, and the board restarts by itself. The test goes on after the sign-in.

**Step 5, Install.** When every new core passed every round, alone and together, a notification says so.
**Install** asks first. Then it creates `cores.on` for good, after Windows' administrator prompt. The cores are on
already, so no restart is needed. The green bar then says that you're finished. From then on, `bc250acpi.efi` turns
all 8 cores on at every start, also after a full power off.

When a core failed, step 5 advises you to stay at 6 cores. The unlock turns on all cores or none, so it can't keep
only the healthy one. **Stay at 6** ends the test. Then switch the board fully off once, to put back the stock
cores.

**Uninstall** deletes `cores.on`. The cores stay on until the next full power off. Then the board is back at the
stock cores. **Status** runs `install.ps1 status` and says what `bc250acpi.efi` did at this start. It is there when
the unlock is installed, also when not all 8 cores are on.

| Status says | What it means |
|---|---|
| Unlocked | All 8 cores were up. The program had nothing to do. |
| Switch off | There was no `cores.on` at this start, so the program sent nothing. |
| Restarting | The program sent the unlock and restarts the board once. |
| Stopped | The start before restarted for the unlock, and the cores were still not up. The board runs 6 cores. |
| Refused | The core mask was neither 6 nor 8 cores, or the CPU answered the unlock with an error. |
| Not read | The program could not read the core mask. |
| No answer | The CPU did not answer the unlock within 5 seconds. |
| Not taken | The CPU accepted the unlock, but the core mask did not change. |

### Restarts and sleep

**One start or restarts.** By default, **Same boot** is on, and every attempt of a step runs in one start. Between
attempts, the test lets the cores cool down for 30 seconds. You can leave the board alone until the step is done.
The price is that each attempt inherits the board's state from the attempt before.

Turn **Same boot** off under **Advanced** to give each attempt a fresh start. A warm restart keeps the unlock. After
an attempt, a countdown of 15 seconds runs, with **Restart now** and **Pause**. While the test runs, a shortcut in
your Startup folder opens the window after each sign-in. That shortcut is `Win Core Unlock - going on with the core
test.lnk`. The window then counts down 20 seconds, with **Go on now** and **Pause**, and runs the next attempt.

**Pause** removes the shortcut, and **Go on** adds it again. The shortcut also goes by itself when the test is done.

**No sleep during a test.** While the test runs, Windows doesn't put the board to sleep. The screen may still turn
off or lock, and the test goes on. The block ends when the test ends, so nothing stays behind.

### Notifications and questions

**When a step ends.** You don't have to watch the window. When a step ends, a Windows notification appears:

- **Stock cores passed** says that step 3 is next.
- **Core test passed** says that the new cores passed and that step 5 is next.
- **Core test done** names the items that fail every time or at random.
- **Core test stopped** says that the stock cores failed, or why the test stopped.

No notification comes when you press **Stop** or **Pause** yourself. A frozen board can't send anything, so its
screen just stays as it was.

**After a freeze.** Switch the board off and on. A power off also undoes the unlock, so step 4 offers **Unlock**
first. After that restart, the window asks whether the board froze, crashed or restarted by itself. **Yes** records
a crash of that attempt. **No** runs the attempt again.

**The test's questions.** The test can warn before an attempt, for example about a busy system. The window then
shows the warnings and asks once for the whole test. When you change the options during a test, the window asks
whether to go on with the new settings.

### Advanced, Details and Report

**Advanced** opens the test's options. A test that has started keeps its own options, and the fields show them:

- **Load per attempt** (`-t`)
- **Rounds per item** (`-r`)
- **Load tool** (`--load`), with the choices stress-ng, prime95 and both
- **Same boot** (`--same-boot`), on by default, with no restarts between attempts

Hover a choice of **Load tool** to see what it does, and see [Longer burn-in](#longer-burn-in-prime95).

**Details** opens what the test and `install.ps1` print. **Report** writes the results so far to a folder on your
Desktop. The window remembers its position and the advanced options.

## How long does it take?

A full test is `5 × rounds` attempts. The items are control, then post-control, core3, core7 and combined. Each
attempt runs the load for **Load per attempt**. Add one restart for the unlock.

With **Same boot** off, add a restart and a sign-in for each attempt. With **Same boot** on there are only 2 or 3
restarts in total, plus 30 seconds to cool down between attempts. The window shows its estimate at each step.

You don't have to do it in one sitting. The results stay across restarts. Open the window at any time, and it goes
on where it left off.

## Longer burn-in: Prime95

`stress-ng --verify` is the default load and is enough for most boards. For a harder, longer burn-in before you
trust the unlock, choose another **Load tool** under **Advanced**:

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
results so far and asks you to confirm. But the evidence is then mixed. The report lists the load of every attempt.
A control that finished with fewer rounds keeps them. For a uniform result, use **Start over**.

## What goes where

| Where | What |
|---|---|
| `\EFI\bc250\cores.on` on the EFI partition | the switch, an empty file, during the unlock's start and after **Install** |
| The firmware's variables | the guard, `Bc250CoresGuard`, while a start waits for the unlock, and the start log, `Bc250StartLog`, of the last 16 starts |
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
| `%LOCALAPPDATA%\bc250-windows-suite\win-core-unlock\win-core-unlock.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-core-unlock.ini` | The settings |

## From a terminal

The window runs the test with `--bisect`. From a checkout, `run.ps1` runs it in PowerShell:

```powershell
apps\cores\run.ps1 --bisect --help        # the test's options
apps\cores\run.ps1 --bisect --status      # the results so far, and the report on the Desktop
apps\cores\run.ps1 --bisect --scan        # read the cores and what a test needs, write nothing
```

The unlock goes through the `install.ps1` the app carries. In a checkout that is
`apps\cores\core_unlock\board\install.ps1`, a copy of the script of `bc250-acpi-efi`. The same steps by hand, in an
administrator PowerShell in that folder:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 status      # changes nothing
powershell -ExecutionPolicy Bypass -File install.ps1 cores-on    # the switch on
powershell -ExecutionPolicy Bypass -File install.ps1 cores-off   # the switch off
```

## Credits

[rw-r-r-0644/bc250-core-unlock](https://github.com/rw-r-r-0644/bc250-core-unlock) (MIT) discovered and documented
the SMU quirk that `bc250acpi.efi` uses. The quirk is queue-3 message `0x98`, which writes `0xFF` at SMN `0x5A870`.
This app is an independent implementation built around those hardware facts.
