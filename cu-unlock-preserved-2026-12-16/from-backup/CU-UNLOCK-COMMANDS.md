# BC-250 CU unlock on Windows: the manual commands

Source: the backup of 10 December 2026, repository Projects\bc250-windows, commit b60fa8a, notes/cu-unlock.md.
The full original note is beside this file: cu-unlock-original-2026-12-08.md.
The note records this run on the test board (bc250-2) on 1 December 2026, with D-Ogi's amdgpu-wddm driver.

WARNING: only for the board bc250-2. Its bad pair is SE1.SH0 WGP4. Another board can have other bad pairs.
Keep the order: the first command keeps the bad pair off, before the last one switches the rest on.

## Unlock: 38 CUs

PowerShell as administrator, on the BC-250:

```powershell
$cli = 'C:\Program Files\amdgpu-wddm\tools\bc250kmd_cli.exe'
& $cli state set CuDisableWgp 16384
& $cli state set CuModeChosen 4194344
& $cli state set CuMode 40
```

Then restart Windows.

| Setting | Value | Meaning |
|---|---|---|
| CuDisableWgp | 16384 (0x4000) | bit 14 = array 2 * 5 + WGP 4: SE1.SH0 WGP4 stays off |
| CuModeChosen | 4194344 (0x400028) | mode 40 with that pair off, so a later driver install keeps it |
| CuMode | 40 | switches on every other pair |

Resulting masks: 0x1f, 0x1f, 0x0f, 0x1f for SE0.SH0, SE0.SH1, SE1.SH0, SE1.SH1.

## Check after the restart

```powershell
& $cli log | Select-String 'cumode'
```

The note records these lines:

```
cumode: CuMode 40 disable 0x04000 -> mode 40 reason 0, pending
cumode: applied 40 CUs (38 counted), reason 0, consistent 1, wrote 1
cumode: SA0-3 CC 0xFFE00000 0xFFE00000 0xFFF00000 0xFFE00000 SPI 0x1F 0x1F 0xF 0x1F
cumode: 40 CU request 0x00400028 confirmed by start-health
```

## Back to 24 CUs

```powershell
$cli = 'C:\Program Files\amdgpu-wddm\tools\bc250kmd_cli.exe'
& $cli state set CuMode 24
& $cli state clear CuDisableWgp
& $cli state set CuModeChosen 24
```

Then restart Windows.

## Not certain

- The backup's CHANGELOG of 10 December 2026 says the owner never ran this. The note and its log lines say it ran.
- The `$cli` path and the log filter were added when this file was made. The state commands and values are from the note.
