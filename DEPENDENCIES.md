<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Dependencies

What every app of the BC250 Bazzite Suite uses on Bazzite, and what takes its place on Windows 11.
The Bazzite columns come from the Bazzite suite's catalog, `dev/deps/nexus_deps/catalogs/bc250-bazzite.toml`.
An app's Python and the packages in its own environment come with the app and are in the second table.

## How to read it

- **Required** under Bazzite is the catalog's own word. A required program stops the app without it. An optional one
  only takes a feature away.
- **Required** under Windows is the same answer carried over, because the port keeps every feature. It is "no"
  where Windows needs nothing in its place.
- **Basis** says where the Windows answer comes from. The first three come from this repository.

| Basis | Meaning |
|---|---|
| Our code | This repository's code does it this way on Windows already |
| Issue n | Issue n of Nexus Improvements decides it or keeps it open |
| Notes | `notes/` records it from the test board |
| Windows Portable | Windows Portable does it this way. It is a comparison, not a decision |
| Windows 11 | It is part of Windows 11. It is not tried on the board for this use |
| Lead | Its project publishes a Windows build, looked up on 3 December 2026. We have not tested it |
| PyPI | The package has a Windows wheel on PyPI. It is not installed on the board yet |
| Not needed | Windows has no such part, so nothing takes its place |
| Open | Nothing is chosen yet |

## Programs

| App | Bazzite | Required | Windows | Required | Basis |
|---|---|---|---|---|---|
| Portal | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| Portal | `xdg-open` | no | Windows' default program for a file, folder or link (`os.startfile`) | no | Our code |
| Portal | `flatpak` | no | Brave Browser, found by the App Paths entry of `brave.exe` | no | Our code |
| Portal | Terminal | yes | A PowerShell window (`powershell.exe`) | yes | Our code |
| Portal | `xdg-settings` | no | None. Windows opens the address in its default browser | no | Our code |
| Portal | System Settings | no | Windows' Settings pages (`ms-settings` addresses) | no | Our code |
| Shared core | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| Shared core | `xdg-open` | no | Windows' default program for a file, folder or link (`os.startfile`) | no | Our code |
| GPU driver | None. The catalog has no entry | no | LunarG's Vulkan Runtime 1.4.363.0 or newer: `vulkan-1.dll` in `System32` and `SysWOW64`, winget `KhronosGroup.VulkanRT` | yes | Notes |
| Shared core | Terminal | no | A PowerShell window (`powershell.exe`) | no | Our code |
| Shared core | `gdbus` | no | Explorer (`explorer /select`) | no | Our code |
| Shared core | `pactl` | no | Windows' sound interface for each program (Core Audio) | no | Windows 11 |
| Shared core | `iw` | no | `netsh wlan show interfaces` | no | Windows 11 |
| BC-250 Board Test | `umr` | no | The log of upstream's driver counts the compute units (`bc250kmd_cli log`). `umr` runs on Linux only | no | Notes |
| BC-250 Board Test | `memtest_vulkan` | no | memtest_vulkan's Windows build (`memtest_vulkan-<version>.exe`) | no | Lead |
| BC-250 Board Test | `stress-ng` | no | Not chosen. stress-ng runs on Windows only inside the Windows Subsystem for Linux. Prime95 is a candidate | no | Open |
| BC-250 Board Test | `stress` | no | Not chosen. It is only the fallback for stress-ng | no | Open |
| BC-250 Board Test | `vkpeak` | no | vkpeak's Windows build (`vkpeak-<date>-windows.zip`) | no | Lead |
| BC-250 Board Test | `vkmark` | no | Not chosen. Its project names no Windows build | no | Open |
| BC-250 Board Test | `glmark2` | no | Not chosen. Its project names no Windows build | no | Open |
| BC-250 Board Test | `vkcube` | no | `vkcube.exe` of the Vulkan SDK for Windows | no | Lead |
| BC-250 Board Test | `sensors` | no | Upstream's driver reads the temperatures and the fan (`bc250kmd_cli fan`, `telemetry`). A module of our own goes between | no | Notes |
| BC-250 Board Test | `vulkaninfo` | no | `vulkaninfo.exe` of the Vulkan SDK for Windows | no | Lead |
| BC-250 Board Test | `glxinfo` | no | Not chosen | no | Open |
| BC-250 Board Test | `vainfo` | no | Not chosen. Windows decodes video through Direct3D 11, as Windows Portable's Remote Play does | no | Windows Portable |
| BC-250 Board Test | `clinfo` | no | clinfo's Windows build, from its project's CI or MSYS2 | no | Lead |
| BC-250 Board Test | `rocminfo` | no | Not chosen | no | Open |
| BC-250 Board Test | `mangohud` | no | PresentMon (`PresentMon-<version>-x64.exe`). MangoHud has no Windows build | no | Lead |
| BC-250 Board Test | `nvme` | no | Windows' storage interface (`MSFT_PhysicalDisk`, `IOCTL_STORAGE_QUERY_PROPERTY`) | no | Windows Portable |
| BC-250 Board Test | `smartctl` | no | Windows' storage interface (`MSFT_PhysicalDisk`, `IOCTL_STORAGE_QUERY_PROPERTY`) | no | Windows Portable |
| BC-250 Board Test | `fio` | no | fio's Windows installer (`fio-<version>-x64.msi`) | no | Lead |
| BC-250 Board Test | `speedtest` | no | Ookla's Speedtest CLI for Windows (`ookla-speedtest-<version>-win64.zip`) | no | Lead |
| BC-250 Board Test | `sudo` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 Board Test | `journalctl` | no | Windows' event log (`Get-WinEvent`) | no | Our code |
| BC-250 Board Test | `podman` | no | None. Windows has no distrobox | no | Not needed |
| BC-250 Board Test | `cec-ctl` | no | libCEC for Windows (`libcec-x64-<version>.exe`), for a USB CEC adapter. CEC through the board's own output is not found | no | Lead |
| BC-250 Board Test | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 Board Test | `firewall-cmd` | no | Windows Defender Firewall (`Get-NetFirewallRule`) | no | Windows 11 |
| BC-250 Board Test | `rpm` | no | Windows' list of installed programs (`Get-Package`) | no | Windows 11 |
| BC-250 Board Test | `rpm-ostree` | no | None. Windows has no deployments | no | Not needed |
| BC-250 Board Test | `lscpu` | no | `Win32_Processor` (`Get-CimInstance`) | no | Our code |
| BC-250 Board Test | `systemd-inhibit` | no | Windows' `SetThreadExecutionState` | no | Windows 11 |
| BC-250 Board Test | `dig` | no | `Resolve-DnsName` | no | Windows 11 |
| BC-250 Board Test | `coredumpctl` | no | Windows' event log (`Get-WinEvent`) | no | Windows 11 |
| BC-250 Board Test | `getenforce` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Board Test | `zramctl` | no | None. Windows has no zram | no | Not needed |
| BC-250 Board Test | `wpctl` | no | Windows' default sound output (Core Audio) | no | Windows 11 |
| BC-250 Board Test | `kde-inhibit` | no | Windows' `SetThreadExecutionState` | no | Windows 11 |
| BC-250 Board Test | `lsblk` | no | `Get-PhysicalDisk` | no | Our code |
| BC-250 Board Test | `flatpak` | no | None. Windows has no Flatpak | no | Not needed |
| BC-250 Board Test | `kdeconnect-cli` | no | Not chosen. KDE Connect has a Windows build. Its command line there is not confirmed | no | Open |
| BC-250 Board Test | `xdg-email` | no | Windows' Simple MAPI, which opens a new mail with a file attached | no | Windows 11 |
| BC-250 Board Test | Screenshot tool | no | Not chosen | no | Open |
| BC-250 GPU Manager | `pkexec` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 GPU Manager | `memtest_vulkan` | no | memtest_vulkan's Windows build (`memtest_vulkan-<version>.exe`) | no | Lead |
| BC-250 GPU Manager | `vkpeak` | no | vkpeak's Windows build (`vkpeak-<date>-windows.zip`) | no | Lead |
| BC-250 GPU Manager | `vkmark` | no | Not chosen. Its project names no Windows build | no | Open |
| BC-250 GPU Manager | `glmark2` | no | Not chosen. Its project names no Windows build | no | Open |
| BC-250 GPU Manager | `glmark2-wayland` | no | Not chosen. Its project names no Windows build | no | Open |
| BC-250 GPU Manager | `vkcube` | no | `vkcube.exe` of the Vulkan SDK for Windows | no | Lead |
| BC-250 GPU Manager | `glxgears` | no | Not chosen | no | Open |
| BC-250 GPU Manager | `lspci` | no | `Get-PnpDevice` and `Win32_VideoController` | no | Our code |
| BC-250 GPU Manager | `sudo` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 GPU Manager | `systemctl` | yes | `bc250kmd_cli`, the tool of upstream's driver | yes | Notes |
| BC-250 GPU Manager | `journalctl` | yes | The log of upstream's driver (`bc250kmd_cli log`) | yes | Notes |
| BC-250 GPU Manager | `cyan-skillfish-governor-smu` | yes | Upstream's driver controls the GPU's clock. `bc250kmd_cli` reads it and has commands that set it. The setting commands are not run yet | yes | Notes |
| BC-250 GPU Manager | `busctl` | yes | `bc250kmd_cli`, the tool of upstream's driver | yes | Notes |
| BC-250 GPU Manager | `radeontop` | no | Not chosen. Windows has GPU load counters (`Get-Counter`). Upstream's driver has `bc250kmd_cli telemetry` | no | Open |
| BC-250 GPU Manager | `rpm` | no | Not chosen. It follows the GPU Manager for Windows | no | Issue 111 |
| BC-250 GPU Manager | `rpm-ostree` | no | None. Windows has no deployments | no | Not needed |
| BC-250 GPU Manager | `lscpu` | no | `Win32_Processor` (`Get-CimInstance`) | no | Our code |
| BC-250 GPU Manager | `findmnt` | no | None. Windows has no `gpu_metrics` file | no | Not needed |
| BC-250 GPU Manager | `free` | no | `Win32_OperatingSystem` (`Get-CimInstance`) | no | Our code |
| BC-250 GPU Manager | `systemd-inhibit` | no | Windows' `SetThreadExecutionState` | no | Windows 11 |
| BC-250 Upscaler Manager | `xdg-open` | no | Windows' default program for a file, folder or link (`os.startfile`) | no | Our code |
| BC-250 CU Unlock | `umr` | yes | Upstream's driver switches the compute units on (`bc250kmd_cli state set CuMode`). It ran on the test board with 38 units. The suite's own logic is issue 134 of Nexus Improvements | yes | Notes |
| BC-250 CU Unlock | `memtest_vulkan` | no | memtest_vulkan's Windows build (`memtest_vulkan-<version>.exe`) | no | Lead |
| BC-250 CU Unlock | `vkpeak` | no | vkpeak's Windows build (`vkpeak-<date>-windows.zip`) | no | Lead |
| BC-250 CU Unlock | `vkmark` | no | Not chosen. Its project names no Windows build | no | Open |
| BC-250 CU Unlock | `glmark2` | no | Not chosen. Its project names no Windows build | no | Open |
| BC-250 CU Unlock | `sudo` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 CU Unlock | `systemctl` | yes | None. Upstream's driver applies the setting at its own start | no | Notes |
| BC-250 CU Unlock | `journalctl` | yes | Windows' event log (`Get-WinEvent`) | yes | Our code |
| BC-250 CU Unlock | `systemd-inhibit` | no | Windows' `SetThreadExecutionState` | no | Windows 11 |
| BC-250 Core Unlock | `stress-ng` | yes | stress-ng from Cygwin, as 12 files: `stress-ng.exe` and the Cygwin libraries it needs. Win Quickfix installs them | yes | Issue 141 |
| BC-250 Core Unlock | `setpci` | yes | `bc250acpi.efi` unlocks the cores before Windows starts. The app makes and deletes `cores.on` | yes | Issue 141 |
| BC-250 Core Unlock | `lspci` | yes | None. `bc250acpi.efi` does the unlock | no | Issue 141 |
| BC-250 Core Unlock | `taskset` | yes | Windows' processor affinity of a process, set before it runs, with its children in a job object | yes | Our code |
| BC-250 Core Unlock | `mprime` | no | Prime95 for Windows (`p95v<version>.win64.zip`). Win Quickfix installs it | no | Issue 141 |
| BC-250 Core Unlock | `ras-mc-ctl` | no | Windows' hardware error events (WHEA) in the System log, read with `wevtutil` | no | Our code |
| BC-250 Core Unlock | `sudo` | yes | Windows' administrator prompt, once for the scan, the unlock, Install and Uninstall each | yes | Our code |
| BC-250 Core Unlock | `systemctl` | yes | The boot entry of `bc250acpi.efi` (`bcdedit`) | yes | Our code |
| BC-250 Core Unlock | `journalctl` | yes | Windows' event log (`wevtutil`) | yes | Our code |
| BC-250 Core Unlock | `systemd-inhibit` | no | Windows' `SetThreadExecutionState` | no | Our code |
| BC-250 Persistent ACPI | `sudo` | yes | Windows' administrator prompt, for the boot entry of `bc250acpi.efi` (`bcdedit`) | yes | Our code |
| BC-250 Persistent ACPI | `ujust` | no | None. `ujust` is Bazzite's own | no | Not needed |
| BC-250 Persistent ACPI | `grub2-mkconfig` | no | None. Windows has no GRUB | no | Not needed |
| BC-250 System Overlay | None | no | None | no | Not needed |
| BC-250 Screen Manager | `pkexec` | yes | None. Windows makes the screen a COM port any user can open | no | Windows Portable |
| BC-250 Screen Manager | `restorecon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Screen Manager | `udevadm` | yes | None. Windows makes the screen a COM port any user can open | no | Windows Portable |
| BC-250 Webcam Manager | `pkexec` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 Webcam Manager | `systemctl` | yes | A scheduled task or a service of Windows. Which one is not chosen | yes | Windows 11 |
| BC-250 Webcam Manager | `restorecon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Webcam Manager | `udevadm` | yes | None. Windows has no udev rules | no | Not needed |
| BC-250 Controller Manager | `bluetoothctl` | no | Windows' Bluetooth interface (`Windows.Devices.Bluetooth`) | no | Windows 11 |
| BC-250 Controller Manager | `systemctl` | yes | A scheduled task or a service of Windows. Which one is not chosen | yes | Windows 11 |
| BC-250 Controller Manager | `notify-send` | no | A Windows notification | no | Windows 11 |
| BC-250 BIOS Reader | `flashrom` | no | Not chosen. flashrom builds on Windows without its internal programmer, which the app needs | no | Open |
| BC-250 BIOS Reader | `pkexec` | no | Windows' administrator prompt, one per action | no | Windows Portable |
| BC-250 ACE Queues | `pkexec` | yes | Not chosen. Upstream's driver brings its own RADV for Vulkan. A patched build of it is not looked at | yes | Notes |
| BC-250 ACE Queues | `systemctl` | yes | Not chosen. Upstream's driver brings its own RADV for Vulkan. A patched build of it is not looked at | yes | Notes |
| BC-250 ACE Queues | `curl` | yes | Not chosen. Upstream's driver brings its own RADV for Vulkan. A patched build of it is not looked at | yes | Notes |
| BC-250 ACE Queues | `podman` | yes | Not chosen. Upstream's driver brings its own RADV for Vulkan. A patched build of it is not looked at | yes | Notes |
| BC-250 ACE Queues | `restorecon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Mesh Shaders | `pkexec` | yes | Not chosen. Upstream's driver brings its own RADV for Vulkan. A patched build of it is not looked at | yes | Notes |
| BC-250 Mesh Shaders | `curl` | yes | Not chosen. Upstream's driver brings its own RADV for Vulkan. A patched build of it is not looked at | yes | Notes |
| BC-250 Mesh Shaders | `podman` | yes | Not chosen. Upstream's driver brings its own RADV for Vulkan. A patched build of it is not looked at | yes | Notes |
| BC-250 Mesh Shaders | `restorecon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Memory Manager | `pkexec` | yes | Not chosen. No ordinary program may reach the CMOS ports. `bc250acpi.efi` writes the split before Windows starts | yes | Issue 135 |
| BC-250 Memory Manager | `btrfs` | no | None. Windows manages its own page file | no | Not needed |
| BC-250 Memory Manager | `fallocate` | no | None. Windows manages its own page file | no | Not needed |
| BC-250 Memory Manager | `mkswap` | no | None. Windows manages its own page file | no | Not needed |
| BC-250 Memory Manager | `selinuxenabled` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Memory Manager | `semanage` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Memory Manager | `chcon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Fan Control | `pkexec` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 Fan Control | `systemctl` | yes | A Windows service for the thermal guard | yes | Issue 110 |
| BC-250 Fan Control | `busctl` | no | `bc250kmd_cli`, the tool of upstream's driver | no | Notes |
| BC-250 Fan Control | `notify-send` | no | A Windows notification | no | Windows 11 |
| BC-250 Fan Control | `restorecon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Fan Control | `runuser` | no | Windows' `WTSSendMessage`, which shows a service's message in a user's session | no | Windows 11 |
| BC-250 CEC Manager | `pkexec` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 CEC Manager | `ujust` | no | None. `ujust` is Bazzite's own | no | Not needed |
| BC-250 CEC Manager | `systemctl` | yes | A scheduled task or a service of Windows. Which one is not chosen | yes | Windows 11 |
| BC-250 CEC Manager | `busctl` | no | Windows' media interface (`Windows.Media.Control`) | no | Windows 11 |
| BC-250 CEC Manager | `cec-ctl` | yes | libCEC for Windows (`libcec-x64-<version>.exe`), for a USB CEC adapter. CEC through the board's own output is not found | yes | Lead |
| BC-250 CEC Manager | `cecd` | no | Not chosen | no | Open |
| BC-250 CEC Manager | `restorecon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 CEC Manager | `kscreen-doctor` | no | Windows' display settings interface (`ChangeDisplaySettingsEx`) | no | Windows 11 |
| BC-250 CEC Manager | `udevadm` | yes | None. Windows has no udev rules | no | Not needed |
| BC-250 SFTP Manager | `pkexec` | no | Windows' administrator prompt, one per action | no | Windows Portable |
| BC-250 SFTP Manager | `systemctl` | no | The `sshd` service of Windows' OpenSSH Server | no | Notes |
| BC-250 SFTP Manager | `paplay` | no | Qt's `QSoundEffect`, as the portal plays its sounds | no | Our code |
| BC-250 SFTP Manager | `firewall-cmd` | no | Windows Defender Firewall (`Get-NetFirewallRule`) | no | Windows 11 |
| BC-250 SFTP Manager | `rpm` | no | Windows' OpenSSH Server, an optional feature of Windows | no | Notes |
| BC-250 PS Remote Play | SDL3 | no | `SDL3.dll`, SDL's Windows build | no | Windows Portable |
| BC-250 PS Remote Play | FFmpeg | yes | The app's own FFmpeg decoders, built for Windows. Not built yet | yes | Open |
| BC-250 PS Remote Play | `libva` | yes | Direct3D 11 video decoding (D3D11VA or DXVA2), as Windows Portable's Remote Play uses | yes | Windows Portable |
| BC-250 PS Remote Play | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 PS Remote Play | Rust | no | Rust for Windows (`rustup-init.exe`) | no | Lead |
| BC-250 XB Remote Play | None | no | None | no | Not needed |
| BC-250 shadPS4 Manager | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 shadPS4 Manager | FUSE 2 | no | None. The emulator's Windows build is no AppImage | no | Windows Portable |
| BC-250 RPCS3 Manager | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 RPCS3 Manager | `fusermount` | no | None. The emulator's Windows build is no AppImage | no | Windows Portable |
| BC-250 PPSSPP Manager | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 PPSSPP Manager | `fusermount` | no | None. The emulator's Windows build is no AppImage | no | Windows Portable |
| BC-250 PCSX2 Manager | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 PCSX2 Manager | `fusermount` | no | None. The emulator's Windows build is no AppImage | no | Windows Portable |
| BC-250 Vita3K Manager | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 Vita3K Manager | `fusermount` | no | None. The emulator's Windows build is no AppImage | no | Windows Portable |
| BC-250 Xenia Manager | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 Xenia Manager | `fusermount` | no | None. The emulator's Windows build is no AppImage | no | Windows Portable |
| Bazzite DatStation | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |
| BC-250 SSD Check | `busctl` | yes | Windows' storage interface (`MSFT_PhysicalDisk`, `IOCTL_STORAGE_QUERY_PROPERTY`) | yes | Windows Portable |
| BC-250 Bluetooth Manager | `bluetoothctl` | yes | Windows' Bluetooth interface (`Windows.Devices.Bluetooth`) | yes | Windows 11 |
| BC-250 Bluetooth Manager | `pkexec` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 Bluetooth Manager | `busctl` | yes | Windows' Bluetooth interface (`Windows.Devices.Bluetooth`) | yes | Windows 11 |
| BC-250 Bluetooth Manager | `dbus-python` | no | Not chosen | no | Open |
| BC-250 Bluetooth Manager | PyGObject | no | Not chosen | no | Open |
| BC-250 Bluetooth Manager | `kwriteconfig6` | no | Windows' radio interface (`Windows.Devices.Radios`) | no | Windows 11 |
| BC-250 Bluetooth Manager | `restorecon` | no | None. Windows has no SELinux | no | Not needed |
| BC-250 Bluetooth Manager | `kreadconfig6` | no | Windows' radio interface (`Windows.Devices.Radios`) | no | Windows 11 |
| BC-250 Quickfix | `pkexec` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 Quickfix | `systemctl` | no | A scheduled task or a service of Windows. Which one is not chosen | no | Windows 11 |
| BC-250 Quickfix | `journalctl` | no | None. Windows' event log is on the disk already | no | Not needed |
| BC-250 Quickfix | `make` | no | Not chosen. A Windows kernel driver is built with the Windows Driver Kit and must be signed | no | Open |
| BC-250 Quickfix | `gcc` | no | Not chosen. A Windows kernel driver is built with the Windows Driver Kit and must be signed | no | Open |
| BC-250 Quickfix | `rpm-ostree` | no | Not chosen. Windows keeps its boot options in `bcdedit` | no | Open |
| BC-250 Quickfix | `modprobe` | no | Windows loads a kernel driver as a service (`sc.exe`) | no | Windows 11 |
| BC-250 Quickfix | `insmod` | no | Windows loads a kernel driver as a service (`sc.exe`) | no | Windows 11 |
| BC-250 Quickfix | `sysctl` | no | None. Windows has no `vm.max_map_count` | no | Not needed |
| Win Quickfix | None. The Virtual Controller is on Windows only | no | ViGEmBus (`ViGEmBus.sys`). Its maker's setup comes with the app | no | Our code |
| BC-250 Quickfix | `systemd-tmpfiles` | no | None. Windows' event log is on the disk already | no | Not needed |
| BC-250 Password Manager | None | no | None | no | Not needed |
| BC-250 KytyPS5 Manager | `pkexec` | yes | Windows' administrator prompt, one per action | yes | Windows Portable |
| BC-250 KytyPS5 Manager | `xdg-open` | no | Windows' default program for a file, folder or link (`os.startfile`) | no | Our code |
| BC-250 PlayStation Quiz | Steam | no | `steam.exe`, in the folder Steam's registry key names | no | Our code |

## Python packages

| App | Bazzite | Required | Windows | Required | Basis |
|---|---|---|---|---|---|
| Every app, the portal and core | PyQt6 | yes | PyQt6 | yes | Our code |
| Portal, BC-250 XB Remote Play | pygame-ce | yes | pygame-ce | yes | Our code |
| BC-250 Board Test, BC-250 GPU Manager | PyQt6-Charts | yes | PyQt6-Charts | yes | PyPI |
| BC-250 SFTP Manager | paramiko | yes | paramiko | yes | Windows Portable |
| BC-250 XB Remote Play, BC-250 PS Remote Play, BC-250 shadPS4 Manager | cryptography | yes | cryptography | yes | Windows Portable |
| BC-250 XB Remote Play | aiortc | yes | aiortc, with its packages av and pylibsrtp | yes | PyPI |
| Portal | None | no | tzdata | yes | Our code |
