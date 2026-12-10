<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# The compute unit unlock on Windows 11

The GPU of the BC-250 has 40 compute units (CUs) and the firmware switches 24 on. Never switch all 40 on without a
test of the board. A unit that does not work makes the system very unstable. The CU unlock has never run on the
test board under Windows.

## The board's tested result

The test board was tested on Bazzite with the suite's CU Unlock (`bc250-bazzite`, `apps/compute`), 27 November 2026,
three rounds for every pair. The results file is in the owner's backup of the board.

- The GPU has four shader arrays with five WGPs each. One WGP is two CUs. The firmware leaves WGP 3 and WGP 4 of
  every array off. Each array's mask is `0x07`.
- Seven of the eight extra WGPs passed. **SE1.SH0 WGP4 failed in every round.** It gave memory test errors, then
  a GPU fault.
- The result is 38 CUs. SE0.SH0, SE0.SH1, SE1.SH0 and SE1.SH1 get the masks `0x1f, 0x1f, 0x0f, 0x1f`. A control
  run with that setting passed.

## The suite's logic

The owner wants the suite's own logic on Windows, the one that was tested. The bc250-bazzite wiki describes it in
`docs/apps/compute.md`, and `bc250-cu-unlock.sh` holds it. It writes three GPU registers at every boot. It does
that while the system runs, after the GPU driver started, with the GPU idle.

| Register | What it gets |
|---|---|
| `CC_GC_SHADER_ARRAY_CONFIG` | `0x0`, once for all arrays and once per array |
| `SPI_PG_ENABLE_STATIC_WGP_MASK` | the array's mask |
| `RLC_PG_ALWAYS_ON_WGP_MASK` | the union of the four masks |

It reads the SPI masks back, and again every 10 s under load in the test.

On Windows this needs a way to write three GPU registers while Windows runs. An ordinary program cannot. These are
the ways, and none exists yet:

- A small kernel driver of our own writes the three registers. The hardware monitor asks the same question
  (`ACTIONS.md` 8a). This one is more delicate, because the GPU already has a driver.
- `bc250acpi.efi` writes them before Windows starts. Not tried. The GPU driver's start may set these registers
  again.

The owner never uses the CU setting of upstream's GPU driver. It turns on the units a person picks, without a
test of the board.

## Open

- The CU unlock with the suite's logic on Windows (`ACTIONS.md` 11 and 11a).
