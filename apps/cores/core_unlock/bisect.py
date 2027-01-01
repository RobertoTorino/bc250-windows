# SPDX-License-Identifier: GPL-3.0-or-later
"""win-core-unlock test - finds out whether the BC-250's 2 switched-off CPU cores are healthy before you trust or keep
the 8-core unlock.

The core unlock can only turn on all 8 cores or none. So unlike a test of the GPU's compute units, the test can't turn
on one core at a time. It isolates the cores under test after the core unlock instead.

  control       before the core unlock, on the 6 stock cores. A load that checks its own results on all stock cores. If
                the control fails, the board, power, heat or the load tool is at fault, and the new cores' verdicts
                can't blame your cores.
  post-control  after the core unlock. The same pinned load on a stock core. It separates "the core unlock
                destabilizes the whole chip" from "a new core is bad".
  coreN         each new core on its own. The load is pinned to only its 2 threads.
  combined      both new cores together. They draw more power at the same voltage.

Every item runs several rounds, and the rounds are interleaved. By default each attempt gets a start of its own. Warm
restarts keep the core unlock, so that costs nothing. The test finds failures in three ways. It reads Windows'
hardware error events (WHEA). stress-ng --verify reports wrong results, so not only crashes count. After a full crash,
the next run asks what happened and records it.

For a longer, harsher burn-in there is an optional extra, off by default:
  --load prime95|both  also run Prime95's self-checking torture test, or run it instead. Small in-place FFTs are the
                       heaviest AVX/FMA load this chip will ever see. Prime95 checks every result, so it catches
                       silent miscalculation that stress-ng misses.

Each core gets a verdict. "Fails every time" means that the core is likely bad. "Random" points more to power, heat or
the core unlock itself. The core unlock is all-or-nothing. So with ONE bad core, don't use it at all. Turn the board
fully off once to revert, and don't install it.

The test refuses boards whose presence mask isn't the usual 0x77. A different mask suggests that the cores were
switched off for a real defect.

Run it from Win Core Unlock's window, which turns the core unlock on and off. The window asks Windows for an
administrator only for that and for the status of bc250acpi.efi.

Usage: python -m core_unlock --bisect [options]
  -t, --time SECS       CPU load per attempt (default 600, minimum 60)
  -r, --rounds N        attempts per item (default 3, 1-9)
      --load TOOL       load tool: stress-ng (default), prime95, or both
      --same-boot       don't restart between attempts (faster, less isolation)
      --auto            don't ask anything, and restart after each attempt by itself
      --only ITEM       run only the attempts of one item, for example post-control
      --scan            read the cores and what a run needs, then exit. It changes nothing.
      --mask MASK       the presence mask bc250acpi.efi read at this start, for --scan and the control
      --unlocked        record that the window turned on the core unlock. The next start brings the new cores up.
      --status          show the results so far and write the report, then exit
      --reset           delete the results and start over
  -V, --version         show the version
  -h, --help            show this help

https://robertotorino.github.io/bc250-windows/apps/cores/
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from bc250_core.platform import private

from . import APP_NAME, __version__, cpu, progress

FAIL_RE = progress.FAIL_RE
PRIME95_FAIL_RE = re.compile(r"FATAL ERROR|TORTURE TEST FAILED|Hardware failure detected|ILLEGAL SUMOUT|"
                             r"Rounding was [0-9.]+, expected|Torture Test completed.*[1-9][0-9]* error")
LOAD_TOOLS = ("stress-ng", "prime95", "both")
STOCK_MASK = "0x77"
UNLOCKED_MASK = "0xff"
COOL_DOWN = 30                                  # seconds between attempts in one start
TOOLS_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "bc250-windows-suite" / "tools"


class Stop(Exception):
    """The script ends here, with this exit code."""

    def __init__(self, code: int):
        super().__init__(code)
        self.code = code


@dataclass
class Run:
    """The script's settings and state, read from the command line and the files."""
    time_secs: int = 600
    rounds: int = 3
    load_tool: str = "stress-ng"
    same_boot: bool = False
    auto: bool = False
    only: str = ""
    mode: str = "run"
    scan_mask: str = ""
    gui: bool = False
    folder: Path = field(default_factory=progress.state_dir)
    # what the command line gave, "" when it gave nothing: the files keep the run's own
    opt_time: str = ""
    opt_rounds: str = ""
    opt_load: str = ""


# --- Output -------------------------------------------------------------------------------------------------------

def say(text: str = "") -> None:
    print(text, flush=True)


class Script:
    """One run of the script: the port of its functions, over the files in its folder."""

    def __init__(self, run: Run, answers=None, out=say):
        self.run = run
        self.say = out
        self.answers = answers                  # the answers to questions, from the window; None reads stdin
        self.folder = run.folder
        self.config = self.folder / "config"
        self.runs = self.folder / "runs.tsv"
        self.pending = self.folder / "pending"
        self.lastboot = self.folder / "lastboot"
        self.logs = self.folder / "logs"
        self.boot = cpu.boot_id()
        self.stop_file = self.folder / "stop"
        self.items: list[str] = []
        self.item_threads: dict[str, list[int]] = {}
        self.cores: list[int] = []
        self.stress_bin = ""
        self.prime95_bin = ""

    # ---- small helpers
    def hdr(self, text: str) -> None:
        self.say(f"\n=== {text} ===")

    def ev(self, *words) -> None:
        """A line for the window (BC250_GUI=1), not for people."""
        if self.run.gui:
            self.say("@@ " + " ".join(str(w) for w in words))

    def die(self, text: str) -> None:
        self.say(f"ERROR: {text}")
        raise Stop(1)

    def ask(self, prompt: str, default: str, name: str) -> str:
        if self.run.auto:
            self.say(f"{prompt} -> auto: {default or '(none)'}")
            return default
        self.say(prompt)
        self.ev("ask", name)
        if self.answers is not None:
            return self.answers(name)
        line = sys.stdin.readline()
        return line.strip()

    def cfg_get(self, key: str) -> str:
        return progress.read_config(self.config).get(key, "")

    def cfg_set(self, key: str, value: str) -> None:
        lines = []
        try:
            lines = [line for line in self.config.read_text().splitlines() if not line.startswith(f"{key}=")]
        except OSError:
            pass
        lines.append(f"{key}={value}")
        tmp = self.config.with_suffix(".tmp")
        tmp.write_text("".join(f"{line}\n" for line in lines))
        tmp.replace(self.config)

    def attempts(self) -> list[progress.Attempt]:
        return progress.read_runs(self.runs)

    def rows(self) -> list[list[str]]:
        try:
            return [line.split("\t") for line in self.runs.read_text(errors="replace").splitlines()
                    if len(line.split("\t")) >= 6]
        except OSError:
            return []

    def record(self, rnd, item, threads, outcome, whea="-", verrs="-", maxt="-", maxf="-", note="-", secs="-",
               tool="-") -> None:
        """One line of runs.tsv: time, start, round, item, threads, outcome, WHEA events, verify errors, max temp,
        max MHz, note, load secs, load tool, a column kept empty (14 columns, as the results files are)."""
        fields = [time.strftime("%Y-%m-%d %H:%M:%S"), self.boot[:8], str(rnd), item, threads, outcome, str(whea),
                  str(verrs), str(maxt), str(maxf), note, str(secs), tool, "-"]
        with self.runs.open("a", encoding="utf-8", newline="\n") as f:
            f.write("\t".join(fields) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.ev("result", rnd, item, outcome)

    def load_desc(self) -> str:
        secs = self.run.time_secs
        return {"prime95": f"Prime95 torture, {secs}s",
                "both": f"stress-ng --verify + Prime95 torture, {secs}s each"}.get(
            self.run.load_tool, f"stress-ng --verify, {secs}s")

    # ---- the plan
    def build_plan(self, phase: str, base: list[int], new: list[int]) -> None:
        self.items, self.item_threads = [], {}
        if phase == "control":
            self.items = ["control"]
            self.item_threads["control"] = list(range(len(self.cores)))
            return
        self.items = ["post-control"]
        self.item_threads["post-control"] = cpu.core_threads(self.cores, base[0]) if base else []
        every = []
        for core in new:
            threads = cpu.core_threads(self.cores, core)
            self.items.append(f"core{core}")
            self.item_threads[f"core{core}"] = threads
            every += threads
        if len(new) > 1:
            self.items.append("combined")
            self.item_threads["combined"] = every

    def next_attempt(self) -> tuple[int, str] | None:
        attempts = self.attempts()
        for rnd in range(1, self.run.rounds + 1):
            for item in self.items:
                if self.run.only and item != self.run.only:
                    continue
                if not progress.attempt_done(attempts, rnd, item):
                    return rnd, item
        return None

    # ---- the core map
    def draw_core_map(self, base: list[int], new: list[int], current: str = "") -> None:
        self.hdr("Core map of the physical cores, 2 threads each")
        if not new:
            new = [c for c in range(cpu.CORE_COUNT) if c not in base]
        order = [*base, *new]
        self.say(" " * 8 + "".join(f" {'core' + str(c):<6}" for c in order))
        cells = ["  ##  " for _ in base]
        attempts = self.attempts()
        for c in new:
            if current == f"core{c}":
                cells.append("  >>  ")
            else:
                cells.append({"good": "  ok  ", "bad": "  xx  ", "random": "  ??  "}.get(
                    progress.verdict(attempts, f"core{c}"), "  ..  "))
        self.say(" " * 8 + "".join(f" {cell}" for cell in cells))
        self.say("")
        self.say("Legend: ## stock core  >> testing now  ok passed every round so far  "
                 "xx failed every round so far  ?? random  .. not tested yet")

    # ---- the summary
    def item_loads(self, item: str) -> str:
        seen: dict[str, int] = {}
        for cols in self.rows():
            if cols[3] != item or cols[5] == "ABORTED":
                continue
            secs = cols[11] if len(cols) > 11 else "-"
            label = "unknown" if secs in ("", "-") else f"{secs}s"
            tool = cols[12] if len(cols) > 12 else "-"
            if tool not in ("", "-", "stress-ng"):
                label += f" {tool}"
            seen[label] = seen.get(label, 0) + 1
        return ", ".join(f"{label} x{count}" for label, count in seen.items())

    def summary(self, phase: str, base: list[int], new: list[int]) -> None:
        total = done_n = ctrl_tries = 0
        ctrl_fail = postctrl_fail = False
        consistent, random, mixed = [], [], []
        shown = list(self.items) if phase == "control" else ["control", *self.items]
        self.hdr("Results")
        self.say(f"Phase: {phase}   Rounds: {self.run.rounds}   Load: {self.load_desc()} per attempt")
        if base:
            self.draw_core_map(base, new)
        self.say(f"{'Item':<14} {'Tries':<6} Verdict and outcomes")
        rows = self.rows()
        for item in shown:
            outs = [cols[5] for cols in rows if cols[3] == item and cols[5] != "ABORTED"]
            tries = len(outs)
            fails = sum(1 for o in outs if FAIL_RE.match(o))
            wheas = sum(1 for o in outs if o == "WHEA")
            prime_fails = sum(1 for o in outs if o == "PRIME95-FAIL")
            want = self.run.rounds
            if item == "control" and phase != "control":
                want = ctrl_tries = tries
            else:
                total += self.run.rounds
                done_n += tries
            if tries == 0:
                verdict = "not tested yet"
            elif fails == 0:
                verdict = "GOOD"
            elif fails == tries and tries >= 2:
                verdict = "FAILS EVERY TIME"
                if wheas:
                    verdict += " (hardware error events)"
                elif prime_fails:
                    verdict += " (Prime95 miscalculations)"
                if item.startswith("core") or item == "combined":
                    consistent.append(item)
            elif fails == tries:
                verdict = "failed, only 1 try so far"
            else:
                verdict = f"RANDOM ({fails} of {tries} failed)"
                if item.startswith("core") or item == "combined":
                    random.append(item)
            if item == "control" and fails:
                ctrl_fail = True
            if item == "post-control" and fails:
                postctrl_fail = True
            self.say(f"{item:<14} {tries}/{want:<4} {verdict}   {' '.join(outs)}")
            loads = self.item_loads(item)
            if loads and loads not in (f"{self.run.time_secs}s x{tries}", f"unknown x{tries}"):
                self.say(f"{'':<14} {'':<6} load per attempt: {loads}")
            for cols in rows:
                if cols[3] != item or cols[5] == "ABORTED":
                    continue
                secs = cols[11] if len(cols) > 11 else "-"
                tool = cols[12] if len(cols) > 12 else "-"
                if (secs.isdigit() and secs != str(self.run.time_secs)) or tool not in ("", "-", self.run.load_tool):
                    mixed.append(item)
                    break
        self.say("")
        self.say("What this means:")
        if mixed:
            self.say(f"- Not every attempt ran the current load, {self.load_desc()}. See 'load per attempt' for "
                     f"{' '.join(mixed)}.")
            self.say("  The settings changed during the run. Shorter or lighter attempts still count, but they are "
                     "weaker evidence. Use --reset for a uniform result.")
        if ctrl_tries and ctrl_tries < self.run.rounds:
            self.say(f"- The control ran {ctrl_tries} round(s), fewer than the current {self.run.rounds}. It finished "
                     "before you raised the rounds. It still passed, but with less evidence than the other items.")
        if ctrl_fail:
            self.say("- The CONTROL failed on the 6 stock cores, before any core unlock. The board, power, heat or the "
                     "load tool is at fault. Fix that first. Until then the results say nothing about the new cores.")
        if postctrl_fail:
            self.say("- POST-CONTROL failed. A stock core fails after the core unlock. It destabilizes the whole "
                     "chip on this board, or power or heat changed. Turn the board fully off to revert, and don't "
                     "keep it.")
        if consistent and not ctrl_fail and not postctrl_fail:
            self.say(f"- Fail every time: {' '.join(consistent)}. This looks like genuinely bad silicon. The core "
                     "unlock can only turn on ALL cores. So with a single bad core, don't use it at all. Turn the "
                     "board fully off to revert, and don't install it.")
        if random:
            self.say(f"- Fail at random: {' '.join(random)}. A bad core normally fails every time, so this points to "
                     "power or heat. Improve cooling, close background load, and retest.")
        if any(cols[5] == "PRIME95-FAIL" for cols in rows):
            self.say("- PRIME95-FAIL means Prime95 computed a wrong result without Windows noticing anything. That is "
                     "silent data corruption. Treat it exactly like a hardware error event.")
        if done_n < total:
            self.say(f"- {done_n} of {total} attempts done. Run the test again to continue.")
        elif phase == "bisect" and not (ctrl_fail or postctrl_fail or consistent or random):
            self.say("- Every new core passed every round, alone and combined. The core unlock looks safe on this "
                     "board. To keep it, choose Install in the window. bc250acpi.efi then turns all 8 cores on "
                     "at every start.")

    def write_report(self, phase: str, base: list[int], new: list[int]) -> None:
        """The report and every raw file of the run in a folder on the Desktop, for easy sharing."""
        desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
        if not desktop.is_dir():
            return
        folder = desktop / "win-core-unlock"
        (folder / "logs").mkdir(parents=True, exist_ok=True)
        path = folder / f"win-core-unlock-results-{time.strftime('%Y%m%d-%H%M%S')}.txt"
        lines: list[str] = []
        keep, self.say = self.say, lines.append
        try:
            lines.append(f"{APP_NAME} {__version__} results ({time.strftime('%Y-%m-%d %H:%M:%S')})")
            self.summary(phase, base, new)
            lines += ["", "All attempts (time, start, round, item, threads, outcome, WHEA events, verify errors,",
                      "max temp C, max MHz, note, load secs, load tool):"]
            try:
                lines += self.runs.read_text(errors="replace").splitlines()
            except OSError:
                pass
        finally:
            self.say = keep
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        for log in self.logs.glob("*.log"):
            shutil.copy2(log, folder / "logs" / log.name)
        for name in ("runs.tsv", "config"):
            if (self.folder / name).is_file():
                shutil.copy2(self.folder / name, folder / name)
        self.say("")
        self.say(f"Report written to {private(folder)}")
        self.say(f"  {path.name}")

    # ---- the load tools
    def find(self, exe: str) -> str:
        """A program on PATH, or in the suite's tools folder, where Win Quickfix puts it."""
        found = shutil.which(exe)
        if found:
            return found
        if TOOLS_DIR.is_dir():
            for path in TOOLS_DIR.rglob(exe):
                return str(path)
        return ""

    def stopped(self) -> bool:
        return self.stop_file.is_file()

    def monitor(self, load: cpu.PinnedLoad, threads: list[int], secs: int, peaks: list[int]) -> int | None:
        """Watches the load, keeps the peaks of temperature and clock, and gives its exit code. None when a Stop
        ended it, a number past the time when the time ran out first (the load was stopped there)."""
        start = time.monotonic()
        while load.poll() is None:
            for _ in range(5):
                if self.stopped():
                    load.stop()
                    load.close()
                    return None
                if time.monotonic() - start > secs + 60:
                    load.stop()                         # a load that doesn't end by itself
                    break
                if load.poll() is not None:
                    break
                time.sleep(1)
            peaks[0] = max(peaks[0], cpu.cpu_temp())
            peaks[1] = max(peaks[1], cpu.cpu_freq(threads[0]))
            elapsed = int(time.monotonic() - start)
            if self.run.gui:
                self.ev("load", elapsed, secs, peaks[0], peaks[1])
            else:
                self.say(f"  {elapsed:3d}s  {peaks[0]} C  {peaks[1]} MHz")
        return load.close()

    def prime95_dir(self, item: str, n: int) -> Path:
        work = self.folder / "prime95" / item
        work.mkdir(parents=True, exist_ok=True)
        (work / "prime.txt").write_text("StressTester=1\nUsePrimenet=0\nV24OptionsConverted=1\nWGUID_version=2\n")
        (work / "local.txt").write_text(f"TortureThreads={n}\nTortureMem=0\nTortureTime=3\nMinTortureFFT=4\n"
                                        "MaxTortureFFT=32\nTortureWeak=0\n")
        (work / "results.txt").write_text("")
        return work

    def run_prime95(self, item: str, threads: list[int], log: Path, peaks: list[int]) -> int | None:
        """Prime95's torture test for --time seconds: 0 when it ran clean, 1 when it reported an error or stopped
        early, 2 when it could not start, None after a Stop."""
        work = self.prime95_dir(item, len(threads))
        try:
            # -W before -t, or Prime95 keeps its files in its own folder
            load = cpu.PinnedLoad([self.prime95_bin, f"-W{work}", "-t"], threads, work, log)
        except OSError:
            return 2
        start = time.monotonic()
        secs = self.run.time_secs
        while time.monotonic() - start < secs and load.poll() is None:
            if self.stopped():
                load.stop()
                load.close()
                return None
            time.sleep(5)
            peaks[0] = max(peaks[0], cpu.cpu_temp())
            peaks[1] = max(peaks[1], cpu.cpu_freq(threads[0]))
            self.ev("load", int(time.monotonic() - start), secs, peaks[0], peaks[1])
        early = load.poll() is not None
        if not early:
            cpu.close_windows(load.pid())           # a closed window lets Prime95 write its results.txt
            for _ in range(15):
                if load.poll() is not None:
                    break
                time.sleep(1)
            load.stop()
        load.close()
        try:
            text = (work / "results.txt").read_text(errors="replace")
        except OSError:
            text = ""
        with log.open("a", encoding="utf-8") as f:
            f.write(text)
        return 1 if early or PRIME95_FAIL_RE.search(text) else 0

    # ---- one attempt
    def run_attempt(self, rnd: int, item: str, base: list[int], new: list[int]) -> bool:
        """Runs one attempt and records it. False when a Stop ended it."""
        threads = self.item_threads.get(item, [])
        stamp = time.strftime("%Y%m%d-%H%M%S")
        log = self.logs / f"{stamp}-r{rnd}-{item}.log"
        plog = self.logs / f"{stamp}-r{rnd}-{item}-prime95.log"
        listed = cpu.thread_list(threads) or "-"
        self.hdr(f"Round {rnd}/{self.run.rounds}: {item}  (threads {listed})")
        self.ev("attempt", rnd, item, listed)
        if base:
            self.draw_core_map(base, new, item)
        if not threads:
            self.record(rnd, item, "-", "OFFLINE", note="no threads found for this item", tool=self.run.load_tool)
            return True
        t0 = time.time()
        self.pending.write_text(f"{rnd} {item} {self.boot} {listed} {self.run.time_secs} {self.run.load_tool} "
                                f"{int(t0)}\n")
        self.lastboot.write_text(self.boot + "\n")
        peaks = [0, 0]
        rc, prime = 0, 0
        log.write_text("")
        if self.run.load_tool in ("stress-ng", "both"):
            self.ev("phase", "stress-ng")
            self.say(f"Running stress-ng --verify on threads {listed} for {self.run.time_secs}s...")
            argv = [self.stress_bin, "--cpu", str(len(threads)), "--cpu-method", "all", "--verify", "--temp-path",
                    str(self.logs), "--timeout", f"{self.run.time_secs}s", "--metrics-brief"]
            try:
                load = cpu.PinnedLoad(argv, threads, self.logs, log)
            except OSError as error:
                self.pending.unlink(missing_ok=True)
                self.record(rnd, item, listed, "LOAD-FAIL", note=f"could not start stress-ng: {error}",
                            secs=self.run.time_secs, tool=self.run.load_tool)
                return True
            code = self.monitor(load, threads, self.run.time_secs, peaks)
            if code is None:
                return False
            rc = code
        if self.run.load_tool in ("prime95", "both") and rc == 0:
            self.ev("phase", "prime95")
            self.say(f"Running Prime95's torture test on threads {listed} for {self.run.time_secs}s...")
            result = self.run_prime95(item, threads, plog, peaks)
            if result is None:
                return False
            prime = result
        events = cpu.whea_events(t0)
        try:
            verrs = sum(1 for line in log.read_text(errors="replace").splitlines() if "fail:" in line)
        except OSError:
            verrs = 0
        for line in events:
            self.say(line)
        note = "-"
        if events:
            outcome, note = "WHEA", "hardware error events in the System log"
        elif rc == 2:
            outcome, note = "VERIFY-FAIL", f"stress-ng verification failures: {verrs}"
        elif rc != 0:
            last = (log.read_text(errors="replace").strip().splitlines() or [""])[-1]
            outcome, note = "LOAD-FAIL", f"stress-ng exit {rc}: {last.replace(chr(9), ' ')[:80]}"
        elif prime == 2:
            outcome, note = "LOAD-FAIL", "could not start Prime95"
        elif prime:
            text = plog.read_text(errors="replace") if plog.is_file() else ""
            found = PRIME95_FAIL_RE.search(text)
            outcome, note = "PRIME95-FAIL", f"Prime95: {found[0][:80]}" if found else "Prime95 stopped early"
        else:
            outcome, verrs = "PASS", 0
        self.record(rnd, item, listed, outcome, len(events), verrs, peaks[0], peaks[1], note, self.run.time_secs,
                    self.run.load_tool)
        self.pending.unlink(missing_ok=True)
        self.say(f"Result: {outcome}" + (f" ({note})" if note != "-" else ""))
        return True

    # ---- the run
    def main(self) -> int:
        try:
            return self._main()
        except Stop as stop:
            return stop.code
        finally:
            cpu.keep_awake(False)

    def _main(self) -> int:
        run = self.run
        self.logs.mkdir(parents=True, exist_ok=True)
        self.runs.touch()
        if run.mode == "reset":
            if self.ask(f"Delete all results in {private(self.folder)} and start over? [y/N]", "n",
                        "reset").lower() != "y":
                return 0
            for name in ("config", "runs.tsv", "pending", "lastboot", "stop"):
                (self.folder / name).unlink(missing_ok=True)
            shutil.rmtree(self.logs, ignore_errors=True)
            shutil.rmtree(self.folder / "prime95", ignore_errors=True)
            self.say("Results deleted.")
            return 0

        cfg = progress.read_config(self.config)
        phase = cfg.get("PHASE") or "control"
        base = progress.ids(cfg.get("BASE_CORES", ""))
        new = progress.ids(cfg.get("NEW_CORES", ""))
        old_rounds, old_time, old_tool = cfg.get("ROUNDS", ""), cfg.get("TIME", ""), cfg.get("LOAD_TOOL", "")
        run.rounds = int(run.opt_rounds or old_rounds or 3)
        run.time_secs = int(run.opt_time or old_time or 600)
        run.load_tool = run.opt_load or old_tool or "stress-ng"
        self.cores = cpu.thread_cores()

        if run.mode == "status":
            if not cfg:
                self.die("no results yet.")
            self.build_plan(phase, base, new)
            self.summary(phase, base, new)
            self.write_report(phase, base, new)
            return 0

        if run.mode == "unlocked":
            # the window turned on the unlock: bc250acpi.efi sends it at the next start
            self.cfg_set("BASE_THREADS", str(len(self.cores) or os.cpu_count() or 0))
            self.cfg_set("PHASE", "unlock-pending")
            self.ev("unlocked")
            self.say("The core unlock is on. Do a warm restart to bring the cores up.")
            return 0

        # ---- preflight
        if not self.cores:
            self.die("The test could not read which core each thread is on, so it can't pin its load. The test "
                     "stops.")
        if run.load_tool in ("stress-ng", "both"):
            self.stress_bin = self.find("stress-ng.exe")
            if not self.stress_bin and run.mode != "scan":
                self.die("stress-ng not found. Win Quickfix installs it, or use --load prime95.")
        if run.load_tool in ("prime95", "both"):
            self.prime95_bin = self.find("prime95.exe")
            if not self.prime95_bin and run.mode != "scan":
                self.die("Prime95 not found. Win Quickfix installs it. It is a separate download from mersenne.org.")
        threads_now = len(self.cores)
        online = cpu.online_core_ids(self.cores)
        mask = run.scan_mask.lower()

        if run.mode == "scan":
            self.hdr("Scan (reads only, changes nothing)")
            self.say(f"Presence mask: {mask or 'not read'}   Threads online: {threads_now}   "
                     f"Cores online: {' '.join(map(str, online))}")
            self.say(f"stress-ng: {private(self.find('stress-ng.exe')) or 'not found'}")
            self.say(f"Prime95: {private(self.find('prime95.exe')) or 'not found'}")
            self.ev("scan", "mask", mask or "-")
            self.ev("scan", "threads", threads_now)
            self.ev("scan", "cores", *online)
            self.ev("scan", "stress-ng", "1" if self.find("stress-ng.exe") else "-")
            self.ev("scan", "prime95", "1" if self.find("prime95.exe") else "-")
            self.ev("scan", "load", run.load_tool)
            return 0

        # ---- a crash in the start before
        try:
            pend = self.pending.read_text().split()
        except OSError:
            pend = []
        if len(pend) >= 3:
            p_round, p_item, p_boot = pend[0], pend[1], pend[2]
            p_threads = pend[3] if len(pend) > 3 else "-"
            p_secs = pend[4] if len(pend) > 4 else "-"
            p_tool = pend[5] if len(pend) > 5 else "stress-ng"
            p_start = float(pend[6]) if len(pend) > 6 and pend[6].isdigit() else time.time() - 86400
            if p_boot != self.boot:
                self.hdr("The last attempt did not finish")
                self.say(f"Round {p_round}, {p_item} (threads {p_threads}). The system went down while the load was "
                         "running.")
                events = cpu.whea_events(p_start)[-5:]
                if events:
                    self.say("Hardware error events since that attempt started:")
                    for line in events:
                        self.say(line)
                if self.ask("Did the system freeze, crash or restart by itself? [Y/n]", "y", "crash").lower() == "n":
                    self.record(p_round, p_item, p_threads, "ABORTED", note="restarted by hand during the attempt",
                                tool=p_tool)
                    self.say("Recorded as interrupted. This attempt will run again.")
                else:
                    self.record(p_round, p_item, p_threads, "CRASH-LOAD", len(events), note="system went down",
                                secs=p_secs, tool=p_tool)
                    self.say("Recorded as CRASH-LOAD.")
            else:
                self.record(p_round, p_item, p_threads, "ABORTED", note="script stopped", tool=p_tool)
            self.pending.unlink(missing_ok=True)

        # ---- the phases
        if phase == "control":
            if mask == UNLOCKED_MASK or threads_now >= 2 * cpu.CORE_COUNT:
                self.die("all 8 cores are already on, so a core unlock is active. The control must run on the 6 stock "
                         "cores. Turn the board fully off once, then run this again.")
            if mask and mask != STOCK_MASK:
                self.die(f"the core presence mask is {mask}, not the usual 0x77. On this board the switched-off "
                         "cores were very likely fused off for real defects. The test doesn't offer the core "
                         "unlock here, so there is nothing to test.")
            if not base:
                base = online
                self.cfg_set("BASE_CORES", " ".join(map(str, base)))
                self.cfg_set("CREATED", time.strftime("%Y-%m-%d %H:%M:%S"))
        elif phase == "unlock-pending":
            base_threads = int(cfg.get("BASE_THREADS") or 12)
            if threads_now > base_threads:
                new = [c for c in online if c not in base]
                if not new:
                    self.die("more threads are online, but no new cores were found. It is unclear which cores are "
                             "new, so the test stops.")
                self.cfg_set("NEW_CORES", " ".join(map(str, new)))
                self.cfg_set("PHASE", "bisect")
                phase = "bisect"
                self.say(f"The core unlock took effect. New cores detected: {' '.join(map(str, new))} ({threads_now} "
                         "threads online).")
            else:
                self.say("The core unlock did not come up. A full power off reverts it. The window offers it again.")
                self.cfg_set("PHASE", "control")
                phase = "control"

        self.build_plan(phase, base, new)
        if run.only and run.only not in self.items:
            if phase == "bisect":
                self.die(f"--only needs an item of this run: {' '.join(self.items)}")
            run.only = ""

        self.hdr(f"{APP_NAME} test {__version__}")
        self.say(f"Phase: {phase}   Presence mask: {mask or 'not read'}   Threads online: {threads_now}")
        self.say(f"Stock cores: {' '.join(map(str, base)) or '?'}" + (f"   New cores: {' '.join(map(str, new))}"
                                                                         if new else ""))
        self.say(f"Items: {' '.join(self.items)}")
        self.say(f"Rounds: {run.rounds}   Load: {self.load_desc()}   Mode: "
                 f"{'same start' if run.same_boot else 'one attempt per start'}")
        if base:
            self.draw_core_map(base, new)
        if any(a.outcome != "ABORTED" for a in self.attempts()):
            changes = []
            if old_time and old_time != str(run.time_secs):
                changes.append(f"load {old_time}s -> {run.time_secs}s. Earlier attempts keep their {old_time}s and "
                               "still count")
            if old_rounds and old_rounds != str(run.rounds):
                changes.append(f"rounds {old_rounds} -> {run.rounds}" + (
                    ". The control is already done and keeps its rounds" if phase != "control" else ""))
            if old_tool and old_tool != run.load_tool:
                changes.append(f"load tool {old_tool} -> {run.load_tool}. Earlier attempts ran with {old_tool} and "
                               "still count")
            if changes:
                self.hdr("Settings changed during a run")
                for change in changes:
                    self.say(f"- {change}")
                self.say("The report will list the load per attempt. For a uniform result, use --reset and start "
                         "over.")
                if self.ask("Continue with the new settings? [y/N]", "y", "settings").lower() != "y":
                    return 0
        self.cfg_set("ROUNDS", str(run.rounds))
        self.cfg_set("TIME", str(run.time_secs))
        self.cfg_set("LOAD_TOOL", run.load_tool)

        nxt = self.next_attempt()
        if nxt is None:
            if phase == "control":
                return self.offer_unlock(phase, base, new)
            self.summary(phase, base, new)
            self.ev("finished")
            if not run.only:
                self.write_report(phase, base, new)
            return 0

        # ---- safety checks
        if not run.same_boot and self.lastboot.is_file() and self.lastboot.read_text().strip() == self.boot:
            self.say("")
            self.say("An attempt already ran in this start. Do a warm restart, which keeps the core unlock. Then run "
                     f"the test again, or use --same-boot. Next: round {nxt[0]}, {nxt[1]}.")
            self.ev("restart-first")
            if run.auto:
                self.say("Restarting by itself (--auto)...")
                cpu.restart()
            return 0
        if phase == "bisect" and threads_now < 2 * cpu.CORE_COUNT:
            self.die(f"the phase is 'bisect', but only {threads_now} threads are online. A full power off reverted "
                     "the core unlock. Turn it on again in the window, and restart.")
        warnings = []
        busy = cpu.busy_threads()
        if busy > 1:
            warnings.append(f"The system is busy, with {busy} threads at full load. Background work on the "
                            "tested cores muddies the result.")
        if warnings:
            self.hdr("Before you start")
            for warning in warnings:
                self.say(f"- {warning}")
            if self.ask("Continue anyway? [y/N]", "y", "warnings").lower() != "y":
                return 0
        self.say("")
        self.say("WARNING: a genuinely bad core can freeze the system or corrupt data under load.")
        self.say("Save your work. After a freeze, restart and run the test again. It then asks what happened.")
        cpu.keep_awake(True)
        self.stop_file.unlink(missing_ok=True)

        while True:
            if not self.run_attempt(nxt[0], nxt[1], base, new):
                self.record(nxt[0], nxt[1], cpu.thread_list(self.item_threads.get(nxt[1], [])) or "-", "ABORTED",
                            note="stopped", tool=run.load_tool)
                self.pending.unlink(missing_ok=True)
                self.stop_file.unlink(missing_ok=True)
                self.say("Stopped. This attempt runs again later.")
                return 130
            nxt = self.next_attempt()
            if not run.same_boot or nxt is None:
                break
            self.say(f"Cooling down {COOL_DOWN} s...")
            for _ in range(COOL_DOWN):
                if self.stopped():
                    self.stop_file.unlink(missing_ok=True)
                    return 130
                time.sleep(1)

        if phase == "control" and nxt is None:
            return self.offer_unlock(phase, base, new)
        self.summary(phase, base, new)
        if nxt is not None:
            if not run.same_boot:
                self.say("")
                self.say(f"Next: round {nxt[0]}, {nxt[1]}. Each attempt needs a start of its own.")
                self.say("Do a WARM restart and don't power off. A full power off reverts the core unlock.")
                self.ev("next", nxt[0], nxt[1])
                if run.auto:
                    self.say("Restarting by itself to continue (--auto)...")
                    cpu.restart()
                elif self.ask("Restart now? [Y/n]", "y", "restart").lower() != "n":
                    cpu.restart()
            return 0
        self.ev("finished")
        if not run.only:
            self.write_report(phase, base, new)
        self.say("Done. Until you install the core unlock, a full power off brings back the 6 stock cores.")
        return 0

    def offer_unlock(self, phase: str, base: list[int], new: list[int]) -> int:
        """The control is complete: when it passed, the window offers the unlock."""
        attempts = self.attempts()
        fails = sum(1 for a in attempts if a.item == "control" and a.outcome != "ABORTED" and FAIL_RE.match(a.outcome))
        self.summary(phase, base, new)
        if fails:
            self.say("")
            self.say("The control failed. Fix the board, power or heat first. The test doesn't offer the core unlock.")
            return 1
        self.hdr("Control passed - ready to unlock")
        self.say("The next step turns on the core unlock. It creates the file cores.on for bc250acpi.efi. The core "
                 "unlock takes effect at the next start. The window deletes the file after that start, so a full "
                 "power off reverts it.")
        self.ev("offer-unlock")
        return 0


def parse(argv: list[str]) -> Run:
    run = Run(gui=os.environ.get("BC250_GUI") == "1")
    args = list(argv)
    while args:
        word = args.pop(0)

        def value() -> str:
            return args.pop(0) if args else ""
        if word in ("-t", "--time"):
            run.opt_time = value()
        elif word in ("-r", "--rounds"):
            run.opt_rounds = value()
        elif word == "--load":
            run.opt_load = value()
        elif word == "--same-boot":
            run.same_boot = True
        elif word == "--auto":
            run.auto = True
        elif word == "--only":
            run.only = value()
        elif word == "--scan":
            run.mode = "scan"
        elif word == "--mask":
            run.scan_mask = value()
        elif word == "--unlocked":
            run.mode = "unlocked"
        elif word == "--status":
            run.mode = "status"
        elif word == "--reset":
            run.mode = "reset"
        elif word in ("-V", "--version"):
            run.mode = "version"
        elif word in ("-h", "--help"):
            run.mode = "help"
        else:
            raise ValueError(f"unknown option: {word}")
    if run.opt_time and not (run.opt_time.isdigit() and int(run.opt_time) >= 60):
        raise ValueError("--time needs a number of seconds (60 or more).")
    if run.opt_rounds and not re.fullmatch(r"[1-9]", run.opt_rounds):
        raise ValueError("--rounds needs a number from 1 to 9.")
    if run.opt_load and run.opt_load not in LOAD_TOOLS:
        raise ValueError("--load needs stress-ng, prime95 or both.")
    return run


def help_text() -> str:
    return __doc__.strip() + "\n"


def main(argv: list[str]) -> int:
    try:
        run = parse(argv)
    except ValueError as error:
        print(help_text())
        print(f"ERROR: {error}", flush=True)
        return 1
    if run.mode == "help":
        print(help_text(), flush=True)
        return 0
    if run.mode == "version":
        print(f"{APP_NAME} test {__version__}", flush=True)
        return 0
    run.folder.mkdir(parents=True, exist_ok=True)
    return Script(run).main()
