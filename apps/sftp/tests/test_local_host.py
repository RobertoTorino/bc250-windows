# SPDX-License-Identifier: GPL-3.0-or-later

import base64
import subprocess

import pytest

from sftp_tools.common import default_profile_store
from sftp_tools.connection_page import ConnectionPage
from sftp_tools import local_host, server_tab
from sftp_tools.local_host import LocalSshd


def script(argv: list[str]) -> str:
    """The PowerShell script an encoded command line runs."""
    return base64.b64decode(argv[argv.index("-EncodedCommand") + 1]).decode("utf-16-le")


def test_status_reads_the_service_and_the_firewall_rule() -> None:
    state = local_host.parse_status("status=1\nstart=3\nrule=True\n")       # as read on the owner's PC, 08-12-2026
    assert state == LocalSshd(installed=True, active=False, enabled=False, firewall_open=True)
    assert local_host.describe(state) == "sshd is stopped. It does not start with Windows."

    state = local_host.parse_status("status=4\r\nstart=2\r\nrule=False\r\n")
    assert state == LocalSshd(installed=True, active=True, enabled=True, firewall_open=False)
    assert local_host.describe(state) == "sshd is running. It starts with Windows. The firewall is closed for ssh."

    assert local_host.parse_status("status=4\nstart=2\nrule=missing\n").firewall_open is False
    assert local_host.parse_status("status=4\nstart=2\n").firewall_open is None     # the rules were not read


def test_status_without_openssh_server() -> None:
    for output in ("missing\n", ""):
        state = local_host.parse_status(output)
        assert not state.installed and state.firewall_open is None
        assert local_host.INSTALL_HINT in local_host.describe(state)


def test_the_state_is_asked_of_the_service_by_its_name(monkeypatch) -> None:
    calls: list[list[str]] = []

    def run(argv, timeout=local_host.TIMEOUT_S):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "status=4\nstart=2\nrule=True\n", "")
    monkeypatch.setattr(local_host, "_run", run)

    assert local_host.local_status() == LocalSshd(True, True, True, True)
    asked = script(calls[0])
    assert "Get-Service -Name sshd" in asked and "Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP'" in asked
    assert "RunAs" not in asked                                 # reading needs no administrator


def test_start_and_stop_run_as_an_administrator(tmp_path) -> None:
    problem = tmp_path / "it's" / "problem.txt"
    outer = script(local_host.command(True, problem))
    assert "-Verb RunAs" in outer and "-Wait" in outer and f"exit {local_host.CANCELED}" in outer
    encoded = outer.split("'-EncodedCommand', '")[1].split("'")[0]
    inner = base64.b64decode(encoded).decode("utf-16-le")
    assert "Set-Service -Name sshd -StartupType Automatic" in inner and "Start-Service -Name sshd" in inner
    assert "New-NetFirewallRule -Name 'OpenSSH-Server-In-TCP'" in inner and "-Profile Private" in inner
    assert "Enable-NetFirewallRule -Name 'OpenSSH-Server-In-TCP'" in inner
    assert str(problem).replace("'", "''") in inner             # a quote in the path stays inside the string

    outer = script(local_host.command(False, problem))
    inner = base64.b64decode(outer.split("'-EncodedCommand', '")[1].split("'")[0]).decode("utf-16-le")
    assert "Stop-Service -Name sshd -Force" in inner and "Set-Service -Name sshd -StartupType Manual" in inner
    assert "Firewall" not in inner                              # Stop leaves the firewall as it is


def test_set_reads_the_state_again_or_says_why_it_failed(monkeypatch) -> None:
    calls: list[list[str]] = []
    code = [0]

    def run(argv, timeout=local_host.TIMEOUT_S):
        calls.append(argv)
        if "RunAs" in script(argv):
            if code[0] == 1:
                inner = base64.b64decode(script(argv).split("'-EncodedCommand', '")[1].split("'")[0])
                path = inner.decode("utf-16-le").split("-LiteralPath '")[1].split("'")[0]
                with open(path, "w", encoding="utf-8-sig") as file:
                    file.write("Service 'sshd' cannot be started.\n")
            return subprocess.CompletedProcess(argv, code[0], "", "")
        return subprocess.CompletedProcess(argv, 0, "status=4\nstart=2\nrule=True\n", "")
    monkeypatch.setattr(local_host, "_run", run)

    assert local_host.set_local_sshd(True).active
    assert "RunAs" in script(calls[0]) and "Get-Service" in script(calls[1])

    code[0] = local_host.CANCELED
    with pytest.raises(RuntimeError, match="Not authorized"):
        local_host.set_local_sshd(True)
    code[0] = 1
    with pytest.raises(RuntimeError, match="Service 'sshd' cannot be started."):
        local_host.set_local_sshd(True)


def test_the_tab_shows_the_local_state_and_its_button(qapp, monkeypatch) -> None:
    monkeypatch.setattr(server_tab, "supported", lambda: False)
    tab = server_tab.ServerManagerTab(ConnectionPage(default_profile_store()))

    tab._show_local(LocalSshd(installed=True, active=True, enabled=True, firewall_open=True))
    assert tab.local_button.text() == "Stop here" and tab.local_button.isEnabled() and tab.local_button.colored
    assert tab.local_box.value == "Runs" and tab.local_box.toolTip() == "sshd is running. It starts with Windows."

    tab._show_local(LocalSshd(installed=False, active=False, enabled=False, firewall_open=None))
    assert not tab.local_button.isEnabled()
