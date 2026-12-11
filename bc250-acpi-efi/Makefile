# SPDX-License-Identifier: GPL-3.0-or-later
# Builds build/bc250acpi.efi with gcc, GNU ld and gnu-efi.
#   make            the EFI application
#   make test       the host test against the board's ACPI tables (needs ACPICA: iasl, acpiexec)
#   make board     copies the application and its checksum into board/, ready to copy to a BC-250
#   make emu        the emulator builds for test/qemu.sh
# GNUEFI is the prefix that holds include/efi and lib/. The distribution package gnu-efi uses /usr. Without root:
#   apt download gnu-efi && dpkg -x gnu-efi_*.deb gnu-efi && make GNUEFI=gnu-efi/usr
GNUEFI ?= /usr
INC := $(GNUEFI)/include/efi
LIB := $(GNUEFI)/lib
CFLAGS := -I$(INC) -I$(INC)/x86_64 -Isrc -O2 -Wall -Wextra -Werror -fpic -ffreestanding -fno-stack-protector \
          -fno-stack-check -fshort-wchar -mno-red-zone -maccumulate-outgoing-args -fno-strict-aliasing \
          -DGNU_EFI_USE_MS_ABI -DEFI_FUNCTION_WRAPPER
SECTIONS := -j .text -j .sdata -j .data -j .rodata -j .dynamic -j .dynsym -j .rel -j .rela -j '.rel.*' -j '.rela.*' -j .reloc

all: build/bc250acpi.efi
	@sha256sum build/bc250acpi.efi

build/main.o: src/main.c src/bc250_aml.h src/bc250_cores.h src/bc250_cmos.h src/bc250_startlog.h
	@mkdir -p build
	gcc $(CFLAGS) -c -o $@ $<

# Emulator builds: main-emu.o takes the CPU registers from the board survey instead of reading them (BC250_EMULATOR),
# dump.o is the stand-in boot loader of test/qemu.sh. Neither is ever installed on a board.
build/main-emu.o: src/main.c src/bc250_aml.h src/bc250_cores.h src/bc250_cmos.h src/bc250_startlog.h
	@mkdir -p build
	gcc $(CFLAGS) -DBC250_EMULATOR -c -o $@ $<

build/dump.o: test/dump.c
	@mkdir -p build
	gcc $(CFLAGS) -c -o $@ $<

build/%.so: build/%.o
	ld -nostdlib -znocombreloc -shared -Bsymbolic -T $(LIB)/elf_x86_64_efi.lds $(LIB)/crt0-efi-x86_64.o $< \
	   -L$(LIB) -lefi -lgnuefi -o $@

build/%.efi: build/%.so
	objcopy $(SECTIONS) -O efi-app-x86_64 --subsystem=10 $< $@

build/bc250acpi.so: build/main.o
	ld -nostdlib -znocombreloc -shared -Bsymbolic -T $(LIB)/elf_x86_64_efi.lds $(LIB)/crt0-efi-x86_64.o $< \
	   -L$(LIB) -lefi -lgnuefi -o $@

emu: build/main-emu.efi build/dump.efi build/bc250acpi.efi

board: build/bc250acpi.efi
	cp build/bc250acpi.efi board/
	cd board && sha256sum bc250acpi.efi > bc250acpi.efi.sha256

test:
	test/run.sh

clean:
	rm -rf build

.PHONY: all board test emu clean
.SECONDARY:
