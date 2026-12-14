# SPDX-License-Identifier: GPL-3.0-or-later
"""The sshd of this computer: its state, and starting or stopping it, so this computer can be the host the other one
connects to. It is Windows' own OpenSSH Server: the service sshd, and the firewall rule Windows adds with it,
OpenSSH-Server-In-TCP. Reading the state needs no administrator. Starting and stopping do, so Windows asks (UAC):
Start sets the service to start with Windows and starts it, and turns the firewall rule on, or adds it for private
networks when it is not there. Stop stops the service, sets it back to a start by hand and leaves the firewall as
it is."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import NO_WINDOW, powershell_argv, powershell_env

TIMEOUT_S = 15
ADMIN_TIMEOUT_S = 300                   # Windows' question waits for the user
SERVICE = "sshd"
RULE = "OpenSSH-Server-In-TCP"          # the rule Windows adds with OpenSSH Server
RUNNING, AUTOMATIC = 4, 2               # ServiceControllerStatus.Running, ServiceStartMode.Automatic
CANCELED = 1223                         # ERROR_CANCELLED: the question was answered with No
INSTALL_HINT = "add OpenSSH Server under Optional features in Windows' Settings"

_STATUS = (
    f"$s = Get-Service -Name {SERVICE} -ErrorAction SilentlyContinue\n"
    "if (-not $s) { 'missing'; exit 0 }\n"
    "\"status=$([int]$s.Status)\"\n"
    "\"start=$([int]$s.StartType)\"\n"
    f"$r = Get-NetFirewallRule -Name '{RULE}' -ErrorAction SilentlyContinue\n"
    "if ($r) { \"rule=$($r.Enabled)\" } else { 'rule=missing' }\n"
)
_START = (
    f"Set-Service -Name {SERVICE} -StartupType Automatic\n"
    f"Start-Service -Name {SERVICE}\n"
    f"$r = Get-NetFirewallRule -Name '{RULE}' -ErrorAction SilentlyContinue\n"
    f"if (-not $r) {{ New-NetFirewallRule -Name '{RULE}' -DisplayName 'OpenSSH SSH Server (sshd)' -Enabled True "
    "-Direction Inbound -Protocol TCP -Action Allow -LocalPort 22 -Profile Private | Out-Null }\n"
    f"elseif (\"$($r.Enabled)\" -ne 'True') {{ Enable-NetFirewallRule -Name '{RULE}' }}\n"
)
_STOP = (
    f"Stop-Service -Name {SERVICE} -Force\n"
    f"Set-Service -Name {SERVICE} -StartupType Manual\n"
)


@dataclass(frozen=True)
class LocalSshd:
    installed: bool
    active: bool
    enabled: bool
    firewall_open: bool | None          # None: the firewall's rules could not be read


def _quote(text: object) -> str:
    """*text* as a PowerShell string literal."""
    return "'" + str(text).replace("'", "''") + "'"


def supported() -> bool:
    """Only Windows has the sshd service the app manages here."""
    return sys.platform == "win32"


def _run(argv: list[str], timeout: int = TIMEOUT_S) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False,
                              creationflags=NO_WINDOW, env=powershell_env())
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(argv, 127, "", str(error))


def parse_status(output: str) -> LocalSshd:
    """The state from what _STATUS printed."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines or lines[0] == "missing":
        return LocalSshd(False, False, False, None)
    values = dict(line.split("=", 1) for line in lines if "=" in line)
    rule = values.get("rule")
    return LocalSshd(True, values.get("status") == str(RUNNING), values.get("start") == str(AUTOMATIC),
                     None if rule is None else rule == "True")


def local_status() -> LocalSshd:
    return parse_status(_run(powershell_argv(_STATUS)).stdout)


def command(start: bool, problem: Path) -> list[str]:
    """The change as an administrator: a PowerShell that asks Windows for one (UAC), waits for it and gives its exit
    code. What went wrong goes to *problem*, since an administrator's process prints nowhere this one reads."""
    inner = ("$ErrorActionPreference = 'Stop'\ntry {\n" + (_START if start else _STOP)
             + f"}} catch {{ Set-Content -LiteralPath {_quote(problem)} -Value $_.Exception.Message -Encoding UTF8; "
             "exit 1 }}\n")
    arguments = ", ".join(_quote(part) for part in powershell_argv(inner)[1:])
    return powershell_argv(
        f"try {{ $p = Start-Process -FilePath powershell.exe -ArgumentList {arguments} -Verb RunAs "
        f"-WindowStyle Hidden -Wait -PassThru; exit $p.ExitCode }} catch {{ exit {CANCELED} }}\n")


def set_local_sshd(start: bool) -> LocalSshd:
    """Starts sshd here (with Windows from now on, the firewall open) or stops it, then reads the state again."""
    with tempfile.TemporaryDirectory() as folder:
        problem = Path(folder) / "problem.txt"
        result = _run(command(start, problem), ADMIN_TIMEOUT_S)
        if result.returncode == CANCELED:
            raise RuntimeError("Not authorized: Windows' question was answered with No.")
        if result.returncode:
            try:
                message = problem.read_text(encoding="utf-8-sig", errors="replace").strip()
            except OSError:
                message = (result.stderr or result.stdout).strip()
            raise RuntimeError(message or f"The command stopped with exit code {result.returncode}.")
    return local_status()


def describe(state: LocalSshd) -> str:
    if not state.installed:
        return f"OpenSSH Server is not installed: {INSTALL_HINT}."
    text = "sshd is running" if state.active else "sshd is stopped"
    text += ", starts with Windows" if state.enabled else ", does not start with Windows"
    if state.firewall_open is False:
        text += "; the firewall is closed for ssh"
    return text + "."
