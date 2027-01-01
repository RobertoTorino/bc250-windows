# SPDX-License-Identifier: GPL-3.0-or-later
"""Fix's plan: pip into the app's venv, and the manual for a missing tool an installed app needs."""

from __future__ import annotations

import sys
from pathlib import Path

from nexus_deps.dependencies import (
    CheckResult, Dependency, DependencySource, DependencyStatus, EnvironmentVersion, ToolStatus, Vulnerability,
    load_apps, load_catalog, load_tools, refused_fix, venv_python,
)
from nexus_deps.fixes import Plan, Step, cap_step, plan, requirement
from nexus_deps.main_window import package_advice

SAMPLE = Path(__file__).with_name("sample_catalog.toml")       # more in it than the suite's own catalog
VENV = r"C:\Users\test\AppData\Local\bc250-windows-suite\venv"
OWN = r"C:\Users\test\AppData\Local\bc250-windows-suite\win-shadps4\venv"


def dependencies():
    return {d.name: d for d in load_catalog(SAMPLE)}


def tools():
    return {t.name: t for t in load_tools(SAMPLE)}


def result(packages=(), tool_results=(), installed=("xenia", "shadps4", "portal")):
    return CheckResult(list(packages), list(tool_results), frozenset(installed))


def test_nothing_broken_needs_no_fix():
    pyqt = dependencies()["PyQt6"]
    fine = DependencyStatus(pyqt, (EnvironmentVersion(VENV, ("portal", "xenia"), "6.11.0"),))
    found = ToolStatus(tools()["PowerShell"], r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
    fixed = plan(result([fine], [found]))
    assert not fixed and fixed.manual == ()


def test_missing_and_outdated_packages_go_into_their_own_venv():
    deps = dependencies()
    crypto = deps["cryptography"]
    pyqt = deps["PyQt6"]
    vuln = Vulnerability("CVE-1", fixed="46.0.1")
    statuses = [
        DependencyStatus(pyqt, (EnvironmentVersion(VENV, ("portal", "xenia"), ""),)),             # missing
        DependencyStatus(crypto, (EnvironmentVersion(OWN, ("shadps4",), "46.0.0", vulnerabilities=(vuln,)),)),
    ]
    steps = plan(result(statuses)).steps
    assert [step.kind for step in steps] == ["pip", "pip"]
    assert steps[0].command[:6] == (str(venv_python(VENV)), "-m", "pip", "install", "--disable-pip-version-check",
                                    "--upgrade")
    assert steps[0].command[0].endswith(r"\venv\Scripts\python.exe")
    assert steps[0].command[6:] == ("PyQt6>=6.11,<7",)                  # the apps' one specifier, once
    assert steps[1].command[6:] == (requirement(statuses[1], statuses[1].environments[0]),)
    assert steps[1].command[6] == "cryptography>=42,<52,>=46.0.1"


def test_a_fix_the_app_does_not_accept_is_not_for_fix():
    """A vulnerability fixed only in a release above the app's specifier: pip cannot meet both (owner, 20-11-2026:
    "paramiko>=3.4,<5,>=5.0.0", no version found), so Fix leaves it and the card says the app comes first."""
    capped = Dependency("cryptography", (DependencySource("shadps4", ">=42,<46"),))
    vuln = Vulnerability("CVE-1", fixed="46.0.0")
    env = EnvironmentVersion(OWN, ("shadps4",), "45.0.0", vulnerabilities=(vuln,))
    status = DependencyStatus(capped, (env,))
    assert refused_fix(capped, env) == ("46.0.0", ("shadps4",))
    assert requirement(status, env) == "cryptography>=42,<46"
    assert not plan(result([status]))
    advice = package_advice(status, load_apps(SAMPLE))
    assert ("46.0.0 fixes the known vulnerabilities of cryptography 45.0.0, but Win shadPS4 Manager accepts only "
            "&gt;=42,&lt;46.") in advice
    assert "Fix cannot install it" in advice and "Update cryptography" not in advice
    older = EnvironmentVersion(OWN, ("shadps4",), "41.0.0", ("shadps4",), (vuln,), ("shadps4",))   # too old as well
    assert plan(result([DependencyStatus(capped, (older,))])).steps[0].command[6:] == ("cryptography>=42,<46",)
    inside = EnvironmentVersion(OWN, ("shadps4",), "45.0.0", vulnerabilities=(Vulnerability("CVE-2", fixed="45.0.1"),))
    assert refused_fix(capped, inside) == ("45.0.1", ())
    assert requirement(DependencyStatus(capped, (inside,)), inside) == "cryptography>=42,<46,>=45.0.1"


def test_a_package_an_installed_program_carries_is_no_step_and_its_app_release_brings_it(tmp_path):
    """An installed Windows app carries its packages in its program: no pip reaches them, a release of the app does."""
    program = tmp_path / "win-shadps4" / "app"
    program.mkdir(parents=True)
    (program / "THIRD-PARTY-NOTICES.txt").write_text("", encoding="utf-8")
    crypto = dependencies()["cryptography"]
    vuln = Vulnerability("CVE-1", fixed="46.0.1")
    status = DependencyStatus(crypto, (EnvironmentVersion(str(program), ("shadps4",), "46.0.0",
                                                          vulnerabilities=(vuln,)),))
    assert not plan(result([status]))
    advice = package_advice(status, load_apps(SAMPLE))
    assert ("Win shadPS4 Manager carries cryptography in its program. A release of Win shadPS4 Manager from the portal "
            "with 46.0.1 or newer brings the fix.") in advice
    assert "Update cryptography" not in advice
    missing = DependencyStatus(crypto, (EnvironmentVersion(str(program), ("shadps4",), ""),))
    assert not plan(result([missing]))
    assert "A release of Win shadPS4 Manager from the portal brings the cryptography it needs." in package_advice(
        missing, load_apps(SAMPLE))


def test_a_missing_tool_an_installed_app_needs_comes_from_winget_or_the_manual():
    """Fix installs a required tool with winget when the catalog names its package; else the app's manual says how."""
    t = tools()
    missing = [ToolStatus(t["Visual C++ Redistributable"]), ToolStatus(t["PowerShell"])]   # Xenia's, the portal's
    fixed = plan(result(tool_results=missing))
    assert [step.kind for step in fixed.steps] == ["winget"] and fixed
    assert fixed.steps[0].command == ("winget", "install", "--id", "Microsoft.VCRedist.2015+.x64", "--exact",
                                      "--accept-source-agreements", "--accept-package-agreements",
                                      "--disable-interactivity")
    assert fixed.steps[0].title == "Visual C++ Redistributable with winget"
    assert fixed.manual == ("PowerShell",)


def test_optional_tools_and_tools_of_apps_not_installed_stay_out():
    t = tools()
    optional = ToolStatus(t["Visual C++ Redistributable"])                       # optional for shadps4 alone
    assert plan(result(tool_results=[optional], installed=("shadps4",))) == Plan()
    xenia = ToolStatus(t["Xenia"])                                               # required by Win Xenia Manager
    assert plan(result(tool_results=[xenia], installed=("portal",))).manual == ()
    assert plan(result(tool_results=[xenia], installed=("xenia",))).manual == ("Xenia",)
    found = ToolStatus(t["Xenia"], r"C:\Xenia\xenia.exe")
    assert plan(result(tool_results=[found], installed=("xenia",))).manual == ()


def test_an_empty_plan_is_false():
    assert not Plan() and not Plan(manual=("Steam",))


def test_chosen_keeps_the_checked_packages():
    python = str(venv_python(VENV))
    step = Step("pip", "3 package(s)", (python, "-m", "pip", "install", "--upgrade", "mkdocs", "pytest", "PyYAML"),
                packages=("mkdocs", "pytest", "PyYAML"))
    pytest_alone = step.choose(("pytest",))
    assert pytest_alone.command == (python, "-m", "pip", "install", "--upgrade", "pytest")
    assert pytest_alone.packages == ("pytest",)
    assert step.choose(("PyYAML", "mkdocs")).packages == ("mkdocs", "PyYAML")       # in the step's order
    assert step.choose(()) is None and step.choose(step.packages) is step
    pip = Step("pip", "a", (python, "-m", "pip", "install", "a"))
    whole = Plan((pip, step), ("Xenia",))
    assert whole.chosen({1: ("pytest",)}) == Plan((pip, pytest_alone), ("Xenia",))
    assert whole.chosen({}).steps == (pip,)                          # none checked: the step goes


def test_move_cap_runs_the_checkouts_tool_for_a_package_above_a_cap(tmp_path):
    """Move cap (owner, 04-12-2026): the checkout's tools/move_requirement.py, when a cap leaves the release out."""
    crypto = Dependency("cryptography", (DependencySource("shadps4", ">=44,<51"), DependencySource("xenia", ">=42,<52")))
    tool = tmp_path / "tools" / "move_requirement.py"
    above = DependencyStatus(crypto, (), "51.0.1")
    assert cap_step(above, checkout=tmp_path) is None                         # a checkout without the tool
    tool.parent.mkdir()
    tool.write_text("", encoding="utf-8")
    step = cap_step(above, {"shadps4": "Win shadPS4 Manager"}.get, checkout=tmp_path)
    assert step == Step("cap", "The cap of Win shadPS4 Manager on cryptography, to take 51.0.1, in this checkout",
                        (sys.executable, str(tool), "cryptography"))
    assert cap_step(DependencyStatus(crypto, (), "50.0.2"), checkout=tmp_path) is None


def test_the_hourly_check_says_what_needs_the_user():
    """The note of the hourly check (core's hourly.py): a line each, and a click opens the window, with Fix when Fix
    can help."""
    from bc250_core.hourly import Note
    from nexus_deps.fixes import reminder
    from nexus_deps.system import Source, Update
    assert reminder(result()) == Note()
    t = tools()
    missing = ToolStatus(t["PowerShell"])                                             # the portal's, by hand
    note = reminder(result(tool_results=[missing]))
    assert note == Note("Tools that are needed: PowerShell. Click to open Nexus Dependencies.", False)
    winget = Source("winget", "winget", (Update("7zip.7zip", "25.01", "26.06"),),
                    step=Step("winget", "1 winget upgrade(s)", ("winget", "upgrade", "--all")),
                    note="New major version: 7zip.7zip 26.")
    note = reminder(None, (winget, Source("rust", "Rust")))                          # the check failed: updates alone
    assert note == Note("Updates: winget (1). New major version: 7zip.7zip 26. Click to fix it.", True)
