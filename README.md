# bc250-windows

Running Windows 11 on an AMD BC-250 board.

**Status: early work.** So far this repository holds one part:

- **[bc250-acpi-efi](bc250-acpi-efi)**: a small UEFI program that runs before the operating system and gives the
  BC-250's CPU its frequency steps and idle states, without flashing the BIOS. Tested under Linux. Not yet tested
  with Windows.

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
