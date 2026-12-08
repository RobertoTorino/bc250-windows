<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# The compute unit unlock on Windows 11

A record of the first run on the test board, 1 December 2026. The GPU of the BC-250 has 40 compute units (CUs) and
the firmware switches 24 on. Never switch all 40 on without a test of the board: a unit that does not work makes
the system very unstable.

## The board's tested result

The test board was tested on Bazzite with the suite's CU Unlock (`bc250-bazzite`, `apps/compute`), 27 November 2026,
three rounds for every pair. The owner keeps the results file.

- The GPU has four shader arrays with five WGPs each. One WGP is two CUs. The firmware leaves WGP 3 and WGP 4 of
  every array off: mask `0x07` per array.
- Seven of the eight extra WGPs passed. **SE1.SH0 WGP4 failed in every round** (memory test errors, then a GPU
  fault).
- The result: 38 CUs, masks `0x1f, 0x1f, 0x0f, 0x1f` for SE0.SH0, SE0.SH1, SE1.SH0, SE1.SH1. A control run with
  that setting passed.

## Carrying it over to Windows

Upstream's driver (`notes/gpu-driver-install.md`) has the same model: `CuMode` 40 switches every WGP on, and
`CuDisableWgp` names the WGPs that stay off, as bit `array * 5 + WGP`. The numbering was checked in both sources
before anything was set, because a wrong bit would switch the bad pair on:

| | Suite (`bc250-cu-bisect.sh`) | Driver (`driver/shim/bc250_cu_mode.c`) |
|---|---|---|
| Array number | row `i` is SE `i / 2`, SH `i % 2` | `k = se * 2 + sh` |
| SE1.SH0 | row 2 | array 2 |
| WGP in the mask | bit `w` of the array's mask | bit `array * 5 + w` |

SE1.SH0 WGP4 is therefore bit `2 * 5 + 4 = 14`: `CuDisableWgp = 0x4000`. It lies inside `0xC6318`, the eight WGPs
the driver lets a person name.

**The method on the board is upstream's, not the suite's.** The masks that result are the same, the way there is
not. The owner wants the suite's own logic, which is the one that was tested (`docs/apps/compute.md` in the
bc250-bazzite wiki, `bc250-cu-unlock.sh`):

| | Suite (the tested logic) | Upstream's driver (in force on the board today) |
|---|---|---|
| When | while the system runs, after the GPU driver started, with the GPU idle, at every boot | inside the driver's own start |
| `CC_GC_SHADER_ARRAY_CONFIG` | written as `0x0`, once for all arrays and once per array | the field of inactive WGPs only: `0xFFE00000`, or `0xFFF00000` for the array with one WGP off |
| `SPI_PG_ENABLE_STATIC_WGP_MASK` | the array's mask | the array's mask (the same values) |
| `RLC_PG_ALWAYS_ON_WGP_MASK` | the union of the four masks | not written, on purpose |
| Check | reads the SPI masks back, and again every 10 s under load in the test | reads both registers back at the start |

What our logic needs on Windows: a way to write three GPU registers while Windows runs. An ordinary program cannot,
and the release build of upstream's driver offers no register access from outside, only its own `CuMode`. So it
takes one of these, none of which exists yet:

- a small kernel driver of our own that writes these three registers of the GPU (the same question as for the
  hardware monitor, `ACTIONS.md` 8a, and more delicate: the GPU already has a driver),
- the writes done before Windows starts, in `bc250acpi.efi`. Not tried, and it may not hold: the firmware load at
  the driver's start is said to set these registers again.

Until then the choice on the test board is upstream's method with the tested masks, or stock (24 CUs).

## The steps

With the driver's own tool, as administrator, then a restart:

```
bc250kmd_cli state set CuDisableWgp 16384        (0x4000)
bc250kmd_cli state set CuModeChosen 4194344      (0x400028: mode 40, disable 0x4000; a later install keeps it)
bc250kmd_cli state set CuMode 40
```

## The result

From the driver's log after the restart:

```
cumode: CuMode 40 disable 0x04000 -> mode 40 reason 0, pending
cumode: applied 40 CUs (38 counted), reason 0, consistent 1, wrote 1
cumode: SA0-3 CC 0xFFE00000 0xFFE00000 0xFFF00000 0xFFE00000 SPI 0x1F 0x1F 0xF 0x1F
cumode: 40 CU request 0x00400028 confirmed by start-health
```

The masks the driver read back are the board's tested ones: `0x1F, 0x1F, 0xF, 0x1F`. 38 CUs run, the start was
confirmed (`CuModeConfirmed 0x400028`, `starts 0 unconfirmed`). Before the change the same line read
`SPI 0x7 0x7 0x7 0x7`, 24 CUs.

To go back to 24: `bc250kmd_cli state set CuMode 24`, restart.

## Back to stock

Later the same evening the owner decided that the CU unlock on Windows must use the suite's own logic, and the board
went back to 24 CUs until that exists:

```
bc250kmd_cli state set CuMode 24
bc250kmd_cli state clear CuDisableWgp
bc250kmd_cli state set CuModeChosen 24       (clearing it is refused; 24 says that nobody chose more)
```

After the restart: `cumode: applied 24 CUs (24 counted)`, `SPI 0x7 0x7 0x7 0x7`. `CuModeConfirmed` still holds
`0x400028`: it is the driver's own record of the start it confirmed, and the driver does not read it to decide.

## Open

- The CU unlock with the suite's logic on Windows (`ACTIONS.md` 11 and 11a).
