<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# BC-250 pre-boot ACPI fix

`bc250acpi.efi` gives the CPU of the **AMD BC-250** its frequency steps (P-states) and idle states (C-states) on
any operating system, without flashing the BIOS. The firmware starts it in place of the boot loader. It builds
corrected ACPI tables from the CPU's own registers, installs them in memory, and then starts the normal boot
loader.

**Status: experimental.** Tested on one board with the stock BIOS P5.00 under Bazzite (kernel 7.3.5), with 6 cores
and with the 8-core unlock, and under Windows 11 (build 26320) with both.

| | Stock BIOS | With `bc250acpi.efi` |
|---|---|---|
| Frequency scaling | none, about 3.5 GHz all the time | 8 steps, 800 MHz to 3.2 GHz, boost still works |
| Idle states | none | C1 and C2 |
| ACPI errors in the Linux kernel log | 24 | 0 |

Nothing is written to the BIOS flash chip's code or to the CMOS. The tables exist for one boot. On a machine that
is not a BC-250 the program changes nothing and starts the boot loader.

## Build and test

Needs gcc, GNU binutils and gnu-efi. The tests need ACPICA (`iasl`, `acpiexec`), and QEMU with OVMF.

```bash
make            # build/bc250acpi.efi
make test       # the tables against a board's real DSDT
test/qemu.sh    # the program in an emulator
make board      # board/bc250acpi.efi and its checksum
```

The two tests need the ACPI tables of a real board as input. They are the firmware vendor's work, so they are not
in this repository. Copy them from a stock BC-250 (BIOS P5.00, 6 cores) running Linux into `test/board/`, which git
ignores, or name another folder in `BOARD_TABLES`:

```bash
sudo cp /sys/firmware/acpi/tables/{DSDT,SSDT1,SSDT2,APIC} test/board/
```

## Install on a board running Linux

Copy the folder `board/` to the BC-250 after `make board`, then:

```bash
sudo bash install.sh test --reboot   # use the fix for the next boot only
bash verify.sh                       # after the restart: what the kernel made of the tables
sudo bash install.sh persist         # once it works: make it the first boot entry
sudo bash install.sh remove          # take everything out again
```

`test` leaves the boot order alone. If the board does not come up, switch it off and on: it boots the normal way.

## Install on a board running Windows

Copy the folder `board/` to the BC-250 after `make board`, then in an administrator PowerShell in that folder:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 test -Restart   # use the fix for the next start only
powershell -ExecutionPolicy Bypass -File verify.ps1                  # after the restart: what Windows made of the tables
powershell -ExecutionPolicy Bypass -File install.ps1 persist         # once it works: make it the first boot entry
powershell -ExecutionPolicy Bypass -File install.ps1 remove          # take everything out again
```

`test` puts the program on the EFI partition under a name of its own, with a boot entry of its own. It leaves the
boot order alone. If the board does not come up, switch it off and on. The command `persist` refuses unless the
present start went through the test entry with the same file and without an error. It also turns on Windows' boot
option `highestmode`, so the desktop can use the screen's larger picture sizes. The command `remove` turns it off
again when `persist` turned it on. The command `status` shows the entries and the files. The commands `cores-on`
and `cores-off` switch the 8-core unlock below.

`install.ps1` installed the program on a BC-250 with Windows 11. That board then ran with 8 cores, 16 threads and
38 CUs unlocked. Its `highestmode` step is newer and has not run on a board yet. Its reading of `bcdedit`'s output
is tested by `test\install_test.ps1`, on any Windows. The steps by hand are in [docs/process.md](docs/process.md),
sections 10 and 12.

## The 8-core unlock

Version 0.2.0 can also unlock the two cores that the BIOS leaves off, before the operating system starts. It is off
unless the file `\EFI\bc250\cores.on` exists beside the program. Unlock only a board whose cores passed the core
test of the bc250-bazzite suite. [docs/process.md](docs/process.md), section 11, has how it works, the guard
against restart loops, what is tested, and the first run on a board under Windows 11.

## More

[docs/process.md](docs/process.md) has what is wrong in the BIOS, how the program works, how it was tested and the
measurements before and after.

## License

GPL-3.0-or-later, see [LICENSE](../LICENSE).
