#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Starts the application in QEMU with OVMF and checks what it does. dump.efi stands in for the next boot loader.
#   case emu:   the emulator build with a board's BIOS idle table injected: both tables installed, broken one removed
#               (the table is SSDT1 of test/board/ or BOARD_TABLES, see test/run.sh; it is not in the repository)
#   case real:  the real build on an emulated CPU that is no BC-250: nothing changed, boot loader still started
#   case twice: the application started by itself a second time: tables are not installed twice
#   cases unlock-*: the core unlock (file EFI\bc250\cores.on) against the emulator build's stand-in SMU, through real
#               restarts of the virtual machine: it works, the cores never come up, the restart loses the mask, and
#               switching it off and on again. In every case the machine must restart at most once and then boot.
# usage: test/qemu.sh     QEMU=<prefix that holds usr/bin, usr/lib and usr/share of QEMU and OVMF> (default: /)
#                         GNUEFI=<prefix> is passed on to make
set -eu
cd "$(dirname "$0")/.."
Q=${QEMU:-}
export LD_LIBRARY_PATH="$Q/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
T=${BOARD_TABLES:-test/board}
[ -f "$T/SSDT1" ] || { echo "no board tables: $T/SSDT1 is missing. See the top of test/run.sh for how to get them."; exit 2; }
make -s emu ${GNUEFI:+GNUEFI=$GNUEFI} >/dev/null
# run name application [twice]
#   SMP=<n>         processors of the virtual machine (default 12)
#   FILES="a b"     empty files to create in EFI\bc250 on the virtual EFI partition (the unlock's switches)
#   VARS=<case>     start with the UEFI variables that an earlier case left (default: fresh ones)
#   RESTARTS=1      let the machine restart (default: a restart ends the run)
#   VGA=1           give the virtual machine a graphics card (default: none). No option ROM: OVMF has its own driver
run() {
  local d=build/qemu/$1 f; rm -rf "$d"; mkdir -p "$d/esp/EFI/BOOT" "$d/esp/EFI/fedora" "$d/esp/EFI/bc250"
  cp "$2" "$d/esp/EFI/BOOT/BOOTX64.EFI"
  if [ "${3:-}" = twice ]; then cp "$2" "$d/esp/EFI/Microsoft.efi"; mkdir -p "$d/esp/EFI/Microsoft/Boot"; cp "$2" "$d/esp/EFI/Microsoft/Boot/bootmgfw.efi"; fi
  cp build/dump.efi "$d/esp/EFI/fedora/shimx64.efi"
  for f in ${FILES:-}; do : >"$d/esp/EFI/bc250/$f"; done
  if [ -n "${VARS:-}" ]; then cp "build/qemu/$VARS/vars.fd" "$d/vars.fd"; else cp "$Q/usr/share/OVMF/OVMF_VARS_4M.fd" "$d/vars.fd"; fi
  local noreboot=-no-reboot; [ -n "${RESTARTS:-}" ] && noreboot=
  timeout 90 "$Q/usr/bin/qemu-system-x86_64" -machine q35 -accel tcg -smp "${SMP:-12}" -m 512 -display none -vga none ${VGA:+-device VGA,romfile=} -serial stdio -monitor none $noreboot -net none \
    -L "$Q/usr/share/qemu" -L "$Q/usr/share/seabios" \
    -drive if=pflash,format=raw,readonly=on,file="$Q/usr/share/OVMF/OVMF_CODE_4M.fd" -drive if=pflash,format=raw,file="$d/vars.fd" \
    -acpitable file="$T/SSDT1" -drive format=raw,file=fat:rw:"$d/esp" >"$d/out.txt" 2>&1 || true
  sed 's/\x1b\[[0-9;?=]*[a-zA-Z]//g' "$d/out.txt" | tr -d '\r' | grep -a -E "^(bc250acpi|DUMP)" >"$d/log.txt" || true
}
check() { grep -a -q -- "$2" "build/qemu/$1/log.txt" && echo "  ok   $1: $2" || { echo "  FAIL $1: $2"; cat "build/qemu/$1/log.txt"; exit 1; }; }
absent() { ! grep -a -q -- "$2" "build/qemu/$1/log.txt" && echo "  ok   $1: no $2" || { echo "  FAIL $1: unexpected $2"; cat "build/qemu/$1/log.txt"; exit 1; }; }

run emu build/main-emu.efi
check emu "8 P-states (800..3200 MHz), C2 port 0x414, broken tables removed: 1"
check emu "starting .EFI.fedora.shimx64.efi"
check emu "table SSDT \[BC250PM \] 2935 bytes checksum ok"
check emu "table SSDT \[BC250STB\] 60 bytes checksum ok"
absent emu "\[AMD CPU"
check emu "XSDT checksum ok"
absent emu "checksum BAD"
check emu "variable version=.* pm=1 stub=1 dropped=1 pstates=8 .* c2=0x414 err=0x0"

run real build/bc250acpi.efi
check real "not a BC-250, nothing changed"
check real "table SSDT \[AMD CPU"
absent real "BC250PM"
check real "variable version=.* bc250=0 already=0 pm=0"
check real "DUMP: started"

run twice build/main-emu.efi twice
check twice "tables already installed, nothing changed"
[ "$(grep -a -c 'BC250PM \]' build/qemu/twice/log.txt)" = 1 ] && echo "  ok   twice: one BC250PM table" || { echo "  FAIL twice"; cat build/qemu/twice/log.txt; exit 1; }
# without cores.on the unlock step must do nothing: no message, no guard, status "off"
for c in emu real twice; do absent $c "core unlock"; done
check emu "variable version=.* cores=off mask=0x100>0x100 smu=0x100 guard=0 found=0"

count() { local n; n=$(grep -a -c -- "$2" "build/qemu/$1/log.txt" || true); [ "$n" = "$3" ] && echo "  ok   $1: $3 x $2" || { echo "  FAIL $1: $n x $2, expected $3"; cat "build/qemu/$1/log.txt"; exit 1; }; }

# the unlock works: one message, one restart, then 16 processors and the guard gone
# (QEMU numbers its processors from 0 and the BC-250 from 1, so 17 virtual processors give the 16 that count)
SMP=17 FILES=cores.on RESTARTS=1 run unlock-works build/main-emu.efi
check unlock-works "core unlock: applied (mask 0x77, 16 processors, guard 0)"
check unlock-works "core unlock: already (mask 0xFF, 16 processors, guard 1)"
count unlock-works "restarting once" 1
check unlock-works "bc250acpi 0.2.1: 16 processors, 8 P-states"
check unlock-works "variable version=.* pm=1 stub=1 .* cpus=16 .* cores=already mask=0xFF>0x100 smu=0x100 guard=0 found=1"
check unlock-works "DUMP: started"

# the mask is set but the cores never come up: one restart, then it boots with the guard kept
FILES=cores.on RESTARTS=1 run unlock-never-up build/main-emu.efi
check unlock-never-up "core unlock: applied (mask 0x77, 11 processors, guard 0)"
check unlock-never-up "core unlock: guard (mask 0xFF, 11 processors, guard 1)"
count unlock-never-up "restarting once" 1
check unlock-never-up "variable version=.* pm=1 stub=1 .* cpus=11 .* cores=guard mask=0xFF>0x100 smu=0x100 guard=1 found=1"
check unlock-never-up "DUMP: started"

# the restart is a full reset and the mask is lost: it must not send or restart a second time
FILES="cores.on emu-loses-mask" RESTARTS=1 run unlock-loses-mask build/main-emu.efi
check unlock-loses-mask "core unlock: applied (mask 0x77, 11 processors, guard 0)"
check unlock-loses-mask "core unlock: guard (mask 0x77, 11 processors, guard 1)"
count unlock-loses-mask "restarting once" 1
check unlock-loses-mask "variable version=.* cores=guard mask=0x77>0x100 smu=0x100 guard=1 found=1"
check unlock-loses-mask "DUMP: started"

# switched off after a failed unlock (cores.on deleted): the guard goes, nothing is sent
VARS=unlock-loses-mask RESTARTS=1 run unlock-off build/main-emu.efi
check unlock-off "cores.on is absent, the guard of an earlier unlock is removed"
absent unlock-off "core unlock:"
absent unlock-off "restarting once"
check unlock-off "variable version=.* cores=off mask=0x100>0x100 smu=0x100 guard=0 found=1"

# and switched on again: with the guard gone it tries once more
VARS=unlock-off FILES="cores.on emu-loses-mask" RESTARTS=1 run unlock-on-again build/main-emu.efi
check unlock-on-again "core unlock: applied (mask 0x77, 11 processors, guard 0)"
count unlock-on-again "restarting once" 1
check unlock-on-again "DUMP: started"

# a later start with the cores up and no guard (a warm restart of a board that is already unlocked): found=0
VARS=unlock-works SMP=17 FILES=cores.on RESTARTS=1 run unlock-warm-again build/main-emu.efi
check unlock-warm-again "core unlock: already (mask 0xFF, 16 processors, guard 0)"
absent unlock-warm-again "restarting once"
check unlock-warm-again "variable version=.* cores=already mask=0xFF>0x100 smu=0x100 guard=0 found=0"

# the picture sizes the firmware offers: listed, never set. Without a graphics card "none", with one a list in
# which the size in use is one of those offered
check emu "picture sizes of the firmware: none"
VGA=1 run gop build/main-emu.efi
check gop "picture sizes of the firmware: cur=[0-9]*x[0-9]* modes=[0-9]*x[0-9]*,[0-9x,]*"
c=$(sed -n 's/.*picture sizes of the firmware: cur=\([0-9x]*\) .*/\1/p' build/qemu/gop/log.txt | head -1)
grep -a "picture sizes" build/qemu/gop/log.txt | grep -q "[=,]$c\(,\|$\)" && echo "  ok   gop: the size in use ($c) is in the list" || { echo "  FAIL gop: $c not in the list"; cat build/qemu/gop/log.txt; exit 1; }
check gop "DUMP: started"

# the real build on a machine that is no BC-250, with cores.on present: no port is touched, nothing restarts
FILES=cores.on RESTARTS=1 run unlock-not-bc250 build/bc250acpi.efi
absent unlock-not-bc250 "core unlock"
absent unlock-not-bc250 "restarting once"
check unlock-not-bc250 "variable version=.* bc250=0 .* cores=off"
check unlock-not-bc250 "DUMP: started"
echo "ALL OK"
