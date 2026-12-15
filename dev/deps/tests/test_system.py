# SPDX-License-Identifier: GPL-3.0-or-later
"""The machine's updates (system.py) from each tool's answers (winget, rustup, the venv's pip), and the steps that
install them."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from nexus_deps import system
from nexus_deps.system import Update

RUSTUP = """\
stable-x86_64-pc-windows-msvc - update available : 1.99.1 (58cf8f9c3 2026-10-13) -> 1.100.0 (1a2b3c4d5 2026-11-06)
rustup - update available : 1.29.2 -> 1.29.3
"""
OUTDATED = [{"name": "pytest", "version": "8.4.2", "latest_version": "9.2.0"},
            {"name": "mkdocs", "version": "1.6.1", "latest_version": "2.0.1"}]          # kept below 2
INSTALLED = [{"name": "pytest", "version": "8.4.2"}, {"name": "mkdocs", "version": "1.6.1"},
             {"name": "PyYAML", "version": "6.0.3"}]
REPORT = {"install": [{"metadata": {"name": "pytest", "version": "9.2.0"}},
                      {"metadata": {"name": "mkdocs", "version": "1.6.1"}},
                      {"metadata": {"name": "PyYAML", "version": "6.0.3"}},
                      {"metadata": {"name": "paramiko", "version": "5.1.0"}}]}               # missing
RUSTUP_EXE = r"C:\Users\me\.cargo\bin\rustup.exe"
WINGET_EXE = r"C:\Users\me\AppData\Local\Microsoft\WindowsApps\winget.exe"
# winget upgrade --output-locale en-US as this machine printed it on 07-12-2026, shortened: a spinner, the table, the
# summary, and the second table of pinned packages, which upgrade --all leaves alone
WINGET = """\
   -\x20
Name                            Id                        Version        Available       Source
-----------------------------------------------------------------------------------------------
7-Zip 25.01 (x64)               7zip.7zip                 25.01          26.06           winget
Notepad++ (64-bit x64)          Notepad++.Notepad++       8.9.8.1        8.9.9.1         winget
Some Tool                       Vendor.SomeTool           < 2.0          2.1.0           winget
foobar2000 v2.25.3 (x64)        PeterPawlowski.foobar2000 2.25.3         2.26.3          winget
Python Launcher                 Python.Launcher           3.15.2         3.15.3          winget
5 upgrades available.

The following packages have an upgrade available, but require explicit targeting for upgrade:
Name                            Id                        Version        Available       Source
-----------------------------------------------------------------------------------------------
Pinned App                      Vendor.Pinned             1.0            2.0             winget
"""


def done(argv, code=0, out="", err=""):
    return subprocess.CompletedProcess(argv, code, out, err)


class Machine:
    """subprocess.run for the tools, answering as a development machine would; records every command."""

    def __init__(self, python="3.14", **answers):
        self.python = python
        self.answers = answers
        self.calls: list[list[str]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        tool, args = Path(argv[0]).stem, argv[1:]
        if tool == "winget":
            assert "--all" not in args, "a check upgrades nothing"
            answer = self.answers.get("winget")
            return done(argv, 0, answer) if answer else done(argv, 0x8A150014, "No installed package found.\n")
        if tool == "rustup":
            return done(argv, 100 if self.answers.get("rustup") else 0, self.answers.get("rustup", ""))
        if tool == "python" and args[0] == "-c":
            return done(argv, 0, self.python + "\n")
        if tool == "python" and "list" in args:
            data = self.answers.get("outdated", []) if "--outdated" in args else self.answers.get("installed", [])
            return done(argv, 0, json.dumps(data))
        if tool == "python" and "--dry-run" in args:
            return done(argv, 0, json.dumps(self.answers.get("report", {"install": []})))
        raise AssertionError(argv)


def checkout(tmp_path: Path, made="3.14") -> Path:
    (tmp_path / ".venv-windows" / "Scripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".venv-windows" / "Scripts" / "python.exe").write_text("")
    (tmp_path / ".venv-windows" / "pyvenv.cfg").write_text(f"home = C:\\Python314\nversion = {made}.8\n")
    return tmp_path


def which(name):
    return RUSTUP_EXE if name == "rustup" else None


def test_every_source_with_its_updates_and_its_step(tmp_path):
    run = Machine(rustup=RUSTUP, outdated=OUTDATED, installed=INSTALLED, report=REPORT)
    sources = {source.key: source for source in system.read_sources(run, which, checkout(tmp_path))}
    assert list(sources) == ["rust", "venv"]

    assert sources["rust"].updates == (Update("stable-x86_64-pc-windows-msvc", "1.99.1", "1.100.0"),
                                       Update("rustup", "1.29.2", "1.29.3"))
    assert sources["rust"].step.command == (RUSTUP_EXE, "update")

    venv = sources["venv"]
    assert venv.updates == (Update("paramiko", "", "5.1.0"), Update("pytest", "8.4.2", "9.2.0"))
    assert venv.held == (Update("mkdocs", "1.6.1", "2.0.1"),)                 # requirements-dev.txt keeps it
    command = venv.step.command
    assert command[0] == str(tmp_path / ".venv-windows" / "Scripts" / "python.exe")
    assert command[-5:] == ("--upgrade", "mkdocs", "pytest", "-r", str(tmp_path / "requirements-dev.txt"))
    assert "--dry-run" not in command and venv.step.title == "2 package(s) into .venv-windows, 1 of them missing"
    assert venv.note.startswith("New major version: pytest 9.") and venv.held[0].major

    assert [step.kind for step in system.steps(tuple(sources.values()))] == ["rustup", "pip"]
    assert system.summary(tuple(sources.values())) == "Rust (2), Python venv (.venv-windows) (2)"


def test_everything_current(tmp_path):
    run = Machine(installed=INSTALLED, report={"install": [{"metadata": {"name": "pytest", "version": "8.4.2"}}]})
    sources = system.read_sources(run, which, checkout(tmp_path))
    assert all(not source.updates and source.step is None and not source.error for source in sources)
    assert system.steps(sources) == () and system.summary(sources) == ""
    for argv in run.calls:                                                          # nothing is installed
        assert "install" not in argv or "--dry-run" in argv                          # pip only resolves
        assert "update" not in argv                                                  # rustup only checks


def test_a_venv_left_on_an_older_python_says_so(tmp_path):
    """A newer Python replaced the venv's base: the venv runs it without the packages it had for the older."""
    run = Machine(python="3.15", installed=[{"name": "pip", "version": "26.1.2"}], report=REPORT)
    venv = system.check_venv(run, checkout(tmp_path, made="3.14"))
    assert "made with Python 3.14. It runs Python 3.15" in venv.note
    assert venv.step.title == "4 package(s) into .venv-windows, 4 of them missing"
    # Once they are installed again, pyvenv.cfg still names 3.14: no note then
    again = Machine(python="3.15", installed=INSTALLED, report={"install": []})
    assert system.check_venv(again, checkout(tmp_path, made="3.14")).note == ""


def test_sources_this_machine_lacks_are_left_out(tmp_path):
    assert system.read_sources(Machine(), lambda name: None, tmp_path) == ()


def test_a_source_that_fails_says_why_and_offers_nothing(tmp_path):
    def run(argv, **kwargs):
        if Path(argv[0]).stem == "rustup":
            raise subprocess.TimeoutExpired(argv, 1)
        if "--outdated" in argv:
            return done(argv, 1, "", "ERROR: Could not fetch URL https://pypi.org/simple/pip/")
        return Machine()(argv, **kwargs)
    sources = {source.key: source for source in system.read_sources(run, which, checkout(tmp_path))}
    assert sources["rust"].error == "it took too long (offline?)"
    assert sources["venv"].error.startswith("pip list --outdated failed: ERROR: Could not fetch URL")
    assert system.steps(tuple(sources.values())) == ()


def test_the_parsers_keep_to_what_the_tools_print():
    assert system.parse_rustup("stable-x86_64-pc-windows-msvc - up to date: 1.99.1 (58cf8f9c3 2026-10-13)\n") == ()


def test_major_versions_are_named():
    updates = (Update("node", "26.13.0_1", "27.0.0"), Update("lz4", "1.10.0", "1.11.0"),
               Update("ca-certificates", "2026-10-20", "2026-11-05"), Update("paramiko", "", "5.1.0"))
    assert [update.major for update in updates] == [True, False, False, False]
    assert system.majors(updates).startswith("New major version: node 27.")
    assert system.majors(updates[1:]) == ""


def test_every_source_says_what_update_does(tmp_path):
    run = Machine(rustup=RUSTUP, outdated=OUTDATED, installed=INSTALLED, report=REPORT)
    assert all(source.about for source in system.read_sources(run, which, checkout(tmp_path)))
    assert "Remove-Item -Recurse .venv-windows" in system.VENV_ABOUT


def test_winget_lists_the_suites_upgrades_and_upgrades_those(tmp_path):
    """winget answers in English whatever Windows' language, so its table reads the same everywhere. The card keeps
    what the suite names (the Development chapter's tools here, and Python), not the machine's other programs."""
    run = Machine(winget=WINGET, rustup=RUSTUP, outdated=OUTDATED, installed=INSTALLED, report=REPORT)
    tools = {"winget": WINGET_EXE, "rustup": RUSTUP_EXE}
    folder = checkout(tmp_path)
    (folder / system.DEVELOPMENT).parent.mkdir(parents=True)
    (folder / system.DEVELOPMENT).write_text("| 7-Zip | `winget install --id 7zip.7zip` |\n"
                                             "| Some Tool | `winget install --id vendor.sometool --scope user` |\n")
    sources = {source.key: source for source in system.read_sources(run, tools.get, folder)}
    assert list(sources) == ["winget", "rust", "venv"]
    winget = sources["winget"]
    assert winget.updates == (Update("7zip.7zip", "25.01", "26.06"), Update("Vendor.SomeTool", "< 2.0", "2.1.0"),
                              Update("Python.Launcher", "3.15.2", "3.15.3"))  # not foobar2000, Notepad++ or the pinned one
    ids = ("7zip.7zip", "Vendor.SomeTool", "Python.Launcher")
    assert winget.step.command == (WINGET_EXE, "upgrade", "--exact", "--accept-source-agreements",
                                   "--accept-package-agreements", "--disable-interactivity", *ids)
    assert winget.step.packages == ids and winget.step.choose(("Python.Launcher",)).command[-1:] == ("Python.Launcher",)
    assert winget.note.startswith("New major version: 7zip.7zip 26.")
    assert "--output-locale" in run.calls[0] and "en-US" in run.calls[0]
    assert "administrator" in winget.about
    assert system.summary((winget,)) == "winget (3)"


def test_the_suites_packages_come_from_the_catalog_and_the_development_chapter():
    known = system.suite_packages()
    assert {"valve.steam", "gyan.ffmpeg", "git.git", "github.cli", "python.python.3.12"} <= known
    assert "peterpawlowski.foobar2000" not in known and "nefarius.hidhide" not in known


def test_winget_without_upgrades_or_packages(tmp_path):
    """Nothing to upgrade, or no package winget knows (its own exit code for that): a current card, no step."""
    nothing = Machine(winget="Name  Id  Version  Available  Source\n-----\nNo available upgrade found.\n")
    assert system.check_winget(nothing, WINGET_EXE).updates == ()
    unknown = system.check_winget(Machine(), WINGET_EXE)
    assert unknown.updates == () and unknown.step is None and not unknown.error


def test_winget_that_fails_says_why(tmp_path):
    def run(argv, **kwargs):
        return done(argv, 1, "", "Failed in attempting to update the source: winget")
    source = system.check_winget(run, WINGET_EXE)
    assert source.error == "winget upgrade failed: Failed in attempting to update the source: winget"
    assert source.step is None
