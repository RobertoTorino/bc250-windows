# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QEventLoop, Qt, QTimer
from PyQt6.QtWidgets import QDialogButtonBox, QLabel

from nexus_deps.dependencies import (
    CheckResult, DependencyStatus, EnvironmentVersion, ToolStatus, Vulnerability, load_apps, load_catalog,
    load_tools, venv_python,
)
from nexus_deps.fixes import Plan, Step
from nexus_deps.main_window import (
    ConfirmDialog, DependencyWindow, FixDialog, SystemCard, about_text, confirm_text, tool_advice,
)

SAMPLE = Path(__file__).with_name("sample_catalog.toml")       # more in it than the suite's own catalog
SHARED = r"C:\Suite\bc250-windows-suite\venv"
OWN = r"C:\Suite\bc250-windows-suite\win-shadps4\venv"         # an app with a venv of its own
POWERSHELL = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"


def _wait_for(predicate, ms=3000):
    loop = QEventLoop()
    timer = QTimer()
    timer.timeout.connect(lambda: predicate() and loop.quit())
    timer.start(10)
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    timer.stop()
    return predicate()


def _window(result: CheckResult, system=(), **kwargs) -> DependencyWindow:
    """The window on *result*, and the machine's updates from *system* (the
    board's own are never read here). Fix's question is answered No unless a test passes its own *ask*."""
    kwargs.setdefault("ask", lambda plan: None)
    window = DependencyWindow(load_catalog(SAMPLE), load_tools(SAMPLE), load_apps(SAMPLE), check=lambda: result,
                              system=lambda: tuple(system), **kwargs)
    assert _wait_for(lambda: window.check_button.isEnabled())
    return window


def _catalog():
    return ({d.name: d for d in load_catalog(SAMPLE)}, {t.name: t for t in load_tools(SAMPLE)})


def _python(code: str) -> tuple[str, ...]:
    """A command that runs on any machine the tests run on: this Python."""
    return (sys.executable, "-c", code)


def test_window_displays_package_and_tool_results(qapp):
    dependencies, tools = _catalog()
    result = CheckResult(
        [DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(SHARED, ("portal", "xenia"), "6.11.0"),
                                                  EnvironmentVersion(OWN, ("shadps4",), "6.11.0")), "6.12.0"),
         DependencyStatus(dependencies["cryptography"], (EnvironmentVersion(OWN, ("shadps4",), "46.0.0"),),
                          "46.0.0"),
         DependencyStatus(dependencies["tzdata"], (), "2025.2")],
        [ToolStatus(tools["PowerShell"], POWERSHELL),
         ToolStatus(tools["Steam"], r"C:\Program Files (x86)\Steam\steam.exe"),
         ToolStatus(tools["Brave Browser"]),
         ToolStatus(tools["Visual C++ Redistributable"])],
        frozenset({"portal", "xenia", "shadps4"}),
    )
    window = _window(result)
    try:
        pyqt = window.cards["PyQt6"]
        assert pyqt.status.text() == "Update available"
        assert pyqt.latest.text() == "Latest on PyPI: 6.12.0"
        assert "Win Xenia Manager" in pyqt.installed.text() and "Win shadPS4 Manager" in pyqt.installed.text()
        assert window.cards["cryptography"].status.text() == "Up to date"
        assert window.cards["tzdata"].status.text() == "Not needed"
        assert window.tool_cards["PowerShell"].status.text() == "Available"
        assert window.tool_cards["PowerShell"].location.text().endswith(r"\powershell.exe")
        assert window.tool_cards["Steam"].status.text() == "Available"
        assert window.tool_cards["Brave Browser"].status.text() == "Not installed"
        assert window.tool_cards["Visual C++ Redistributable"].status.text() == "Missing"
        text = window.result_label.text()
        assert "Missing and needed:</b> Visual C++ Redistributable" in text
        assert "Optional, not installed: Brave Browser" in text
        assert window.box_missing.value.text() == "1"
        assert window.box_updates.value.text() == "1"
    finally:
        window.close()


def test_a_path_in_the_home_folder_shows_no_user_name(qapp):
    """No user name on screen (workspace rule 52): a path in the home folder starts with %USERPROFILE%."""
    _dependencies, tools = _catalog()
    found = Path.home() / "AppData" / "Local" / "bc250-windows-suite" / "win-xenia" / "xenia" / "xenia_canary.exe"
    window = _window(CheckResult([], [ToolStatus(tools["Xenia"], str(found))], frozenset({"xenia"})))
    try:
        location = window.tool_cards["Xenia"].location.text()
        assert location == r"Detected: %USERPROFILE%\AppData\Local\bc250-windows-suite\win-xenia\xenia\xenia_canary.exe"
        assert str(Path.home()) not in location
    finally:
        window.close()


def test_missing_package_in_an_app_environment_is_reported(qapp):
    dependencies, _tools = _catalog()
    result = CheckResult(
        [DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(OWN, ("shadps4",), ""),), "2.5.8")],
        [], frozenset({"shadps4"}))
    window = _window(result)
    try:
        assert window.cards["pygame-ce"].status.text() == "Missing"
        assert "missing" in window.cards["pygame-ce"].installed.text()
        assert "Packages missing or at a wrong version:</b> pygame-ce" in window.result_label.text()
    finally:
        window.close()


def test_tools_that_need_root_say_so(qapp):
    _dependencies, tools = _catalog()
    window = _window(CheckResult([], [], frozenset()))
    try:
        def says_root(name):
            return any("Needs an administrator." in label.text() for label in window.tool_cards[name].findChildren(QLabel))
        assert says_root("pnputil")
        assert not says_root("PowerShell") and not says_root("Steam")
        assert window.tool_cards["pnputil"].status.text() == "Not checked"
    finally:
        window.close()


def test_about_popup_describes_the_purpose(qapp):
    _dependencies, tools = _catalog()
    apps = load_apps(SAMPLE)
    text = about_text(tools["Visual C++ Redistributable"], apps)
    assert "C++ runtime" in text and "Win Xenia Manager" in text and "(required)" in text
    assert "Looked for: %SystemRoot%/System32/vcruntime140.dll" in text
    assert "Needs an administrator." in about_text(tools["pnputil"], apps)
    window = _window(CheckResult([], [], frozenset()))
    try:
        card = window.cards["cryptography"]
        card.about_button.click()
        assert card.about_box is not None and card.about_box.isVisible()
        assert "AES" in card.about_box.text() and "Win shadPS4 Manager" in card.about_box.text()
        card.about_box.close()
    finally:
        window.close()


def test_cve_marks(qapp):
    dependencies, _tools = _catalog()
    cve = Vulnerability("CVE-2099-1234", "Leaks a header", "6.12.1",
                        "https://security.snyk.io/vuln/?search=CVE-2099-1234")
    result = CheckResult(
        [DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(SHARED, ("portal",), "6.11.0", (), (cve,)),),
                          "6.12.1"),
         DependencyStatus(dependencies["cryptography"], (EnvironmentVersion(OWN, ("shadps4",), "46.0.0"),), "46.0.0"),
         DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(OWN, ("shadps4",), "2.5.8"),), "2.5.8",
                          cve_error="offline")],
        [], frozenset({"portal", "shadps4"}))
    window = _window(result)
    try:
        pyqt = window.cards["PyQt6"]
        assert "✗ CVE" in pyqt.cve.text() and pyqt.status.text() == "Needs update"     # a release fixes it
        assert "href='https://security.snyk.io/vuln/?search=CVE-2099-1234'>CVE-2099-1234</a> in 6.11.0" in \
            pyqt.vulnerabilities.text()
        assert "fixed in 6.12.1" in pyqt.vulnerabilities.text()
        assert "Update PyQt6 6.11.0 to 6.12.1 or newer for Portal" in pyqt.advice.text()
        assert "✓ CVE" in window.cards["cryptography"].cve.text()
        assert window.cards["cryptography"].advice.isHidden()
        assert "CVE ?" in window.cards["pygame-ce"].cve.text()
        assert window.box_cves.value.text() == "1"
        assert "Known vulnerabilities:</b> PyQt6 6.11.0 (CVE-2099-1234)" in window.result_label.text()
        assert "Vulnerability check failed: pygame-ce" in window.result_label.text()
    finally:
        window.close()


def test_missing_tools_advise_what_they_are_needed_for(qapp):
    dependencies, tools = _catalog()
    installed = frozenset({"xenia", "shadps4"})
    advice = tool_advice(tools["Visual C++ Redistributable"], installed, load_apps(SAMPLE))
    assert advice.startswith("<b>Advice:</b> Install Visual C++ Redistributable to use:")
    assert "Win Xenia Manager</a>: The emulator does not start without it. <b>(required)</b>" in advice
    assert "Win shadPS4 Manager</a>: The package tools load it.</li>" in advice
    assert advice.endswith("</ul>winget installs it: <code>winget install --id Microsoft.VCRedist.2015+.x64</code>.")
    xenia = tool_advice(tools["Xenia"], installed, load_apps(SAMPLE))
    assert "Install xenia_canary.exe or xenia.exe" in xenia and "winget" not in xenia      # no winget package named
    assert "The build found does not start. Install a Xenia that has it" in tool_advice(
        tools["Xenia"], installed, load_apps(SAMPLE), "The build found does not start.")
    assert tool_advice(tools["Brave Browser"], installed, load_apps(SAMPLE)) == ""   # the portal is not installed
    window = _window(CheckResult(
        [DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(OWN, ("shadps4",), ""),), "2.5.8")],
        [ToolStatus(tools["Brave Browser"]), ToolStatus(tools["pnputil"], r"C:\Windows\System32\pnputil.exe")],
        installed | {"portal"}))
    try:
        assert "Install Brave Browser to use <a href=" in window.tool_cards["Brave Browser"].advice.text()
        assert "The YouTube, Discord, Twitch and weather shortcuts" in window.tool_cards["Brave Browser"].advice.text()
        assert window.tool_cards["pnputil"].advice.isHidden()
        assert f"Fix installs pygame-ce in {OWN}, which Win shadPS4 Manager needs" in \
            window.cards["pygame-ce"].advice.text()
    finally:
        window.close()


def test_a_tool_the_tour_needs_names_it_and_links_its_page(qapp):
    """Owner, 13-12-2026: recording the Portal Tour needs the speech engine, so Dependencies marks it missing."""
    from nexus_deps import CATALOG
    from nexus_deps.main_window import ExternalToolCard
    apps, tools = load_apps(CATALOG), {tool.name: tool for tool in load_tools(CATALOG)}
    card = ExternalToolCard(tools["Speech engine"], apps)
    card.show_result(ToolStatus(tools["Speech engine"]), frozenset({"tour"}))
    assert card.status.text() == "Missing"
    assert "Portal Tour recording needs it." in card.status.toolTip()
    assert "development/dashboard/#nexus-tts'>Portal Tour recording</a>" in card.advice.text()
    assert "apps/tour/" not in card.advice.text()


def test_needs_update_when_an_app_wants_newer_or_a_release_fixes_a_vulnerability(qapp):
    dependencies, _tools = _catalog()
    xenia = r"C:\Suite\bc250-windows-suite\win-xenia\venv"
    fixed = Vulnerability("CVE-2026-1", "a hole", "2.5.1")
    unfixed = Vulnerability("CVE-2026-2", "another hole")
    result = CheckResult(
        [DependencyStatus(dependencies["cryptography"],
                          (EnvironmentVersion(OWN, ("shadps4",), "41.0.0", ("shadps4",), (),
                                              ("shadps4",)),), "46.0.0"),
         DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(xenia, ("xenia",), "2.5.0", (),
                                                                         (fixed,)),), "2.5.8"),
         DependencyStatus(dependencies["tzdata"], (EnvironmentVersion(SHARED, ("portal",), "2025.2", (),
                                                                      (unfixed,)),), "2025.2"),
         DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(xenia, ("xenia",), "7.0.0",
                                                                     ("xenia",)),), "7.0.0")],
        [], frozenset({"shadps4", "xenia", "portal"}))
    window = _window(result)
    try:
        crypto, pygame = window.cards["cryptography"], window.cards["pygame-ce"]
        assert crypto.status.text() == "Needs update"
        assert "Win shadPS4 Manager needs >=42,<52. Installed is 41.0.0." in crypto.status.toolTip()
        assert pygame.status.text() == "Needs update"
        assert "2.5.1 fixes known vulnerabilities in 2.5.0." in pygame.status.toolTip()
        assert window.cards["tzdata"].status.text() == "Vulnerable"           # no release fixes it yet
        assert window.cards["PyQt6"].status.text() == "Wrong version"          # too new: no update helps
        assert window.box_needs_update.value.text() == "2"
        text = window.result_label.text()
        assert "Needs update:</b> cryptography, pygame-ce" in text
        assert "wrong version:</b> PyQt6." in text                              # cryptography is under Needs update
    finally:
        window.close()


def _broken() -> CheckResult:
    dependencies, tools = _catalog()
    return CheckResult(
        [DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(OWN, ("shadps4",), ""),))],
        [ToolStatus(tools["Visual C++ Redistributable"])], frozenset({"shadps4", "xenia"}))


def test_fix_is_off_until_there_is_something_to_fix(qapp):
    dependencies, _tools = _catalog()
    fine = CheckResult([DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(SHARED, ("portal",), "6.11.0"),),
                                         latest="6.11.0")], [], frozenset({"portal"}))
    window = _window(fine)
    try:
        assert not window.fix_button.isEnabled() and window.fix_button.toolTip() == "Nothing to fix."
    finally:
        window.close()
    window = _window(_broken())
    try:
        assert window.fix_button.isEnabled() and "pygame-ce into" in window.fix_button.toolTip()
        assert window.plan.steps[0].command[0] == str(venv_python(OWN))
        assert window.plan.steps[-1].kind == "winget" and window.plan.manual == ()     # Visual C++ comes from winget
    finally:
        window.close()


def test_fix_with_only_a_tool_to_install_by_hand_stays_off(qapp):
    _dependencies, tools = _catalog()
    window = _window(CheckResult([], [ToolStatus(tools["Xenia"])], frozenset({"xenia"})))         # no winget package
    try:
        assert not window.fix_button.isEnabled()
        assert window.fix_button.toolTip() == "Fix can install nothing here. Install these by hand: Xenia."
    finally:
        window.close()


def test_fix_asks_with_every_command_and_no_changes_nothing(qapp):
    asked: list[str] = []
    window = _window(_broken(), ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        window.fix()
        assert len(asked) == 1 and "pip install" in asked[0] and "Run these commands now?" in asked[0]
        assert window.fix_dialog is None and window.fix_button.isEnabled()
    finally:
        window.close()


def test_fix_offered_at_once_with_fix(qapp):
    """--fix: Fix asks as soon as the check is done, once."""
    asked: list[str] = []
    window = _window(_broken(), ask=lambda plan: asked.append(confirm_text(plan)), offer_fix=True)
    try:
        assert len(asked) == 1 and not window.offer_fix
        window.check_updates()
        assert _wait_for(lambda: window.check_button.isEnabled()) and len(asked) == 1
    finally:
        window.close()


def test_the_question_names_every_command_and_what_fix_leaves(qapp):
    python = str(venv_python(OWN))
    steps = (Step("pip", "a into v", (python, "-m", "pip", "install", "a")),
             Step("rustup", "the Rust toolchain and rustup", ("rustup.exe", "update")))
    text = confirm_text(Plan(steps, ("Visual C++ Redistributable",)))
    assert f"<code>{python} -m pip install a</code>" in text and "<code>rustup.exe update</code>" in text
    assert ("Fix cannot install these: Visual C++ Redistributable. Each app's wiki chapter says how to install "
            "them.") in text
    assert text.startswith("<p>Run these commands now?</p>")
    assert "restart" not in text.lower() and "Fix cannot install" not in confirm_text(Plan(steps[:1]))


def test_the_fix_dialog_runs_the_steps_and_stops_at_a_failure(qapp):
    ok = Step("pip", "first", _python("print('one')"))
    bad = Step("rustup", "second", _python("import sys; print('two'); sys.exit(3)"))
    never = Step("pip", "third", _python("print('three')"))
    dialog = FixDialog(Plan((ok, bad, never)))
    dialog.start()
    assert _wait_for(lambda: dialog.buttons.isEnabled(), 10000)
    assert dialog.done == [ok] and dialog.failed == bad
    assert "one" in dialog.output and "two" in dialog.output and "three" not in dialog.output
    assert "second failed" in dialog.status.text()
    dialog.close()
    dialog = FixDialog(Plan((ok,)))
    dialog.start()
    assert _wait_for(lambda: dialog.buttons.isEnabled(), 10000)
    assert dialog.done == [ok] and "Done." in dialog.status.text()
    dialog.close()


def _sources():
    from nexus_deps.system import Source, Update
    rust = Source("rust", "Rust", tuple(Update(f"toolchain{n}", "1.0", "1.1") for n in range(14)),
                  step=Step("rustup", "the Rust toolchain and rustup", _python("")))
    venv = Source("venv", "Python venv (.venv-windows)", (Update("paramiko", "", "5.1.0"),),
                  (Update("mkdocs", "1.6.1", "2.0.1"),), step=Step("pip", "1 package(s)", _python("")),
                  note="The venv was made with Python 3.14 and runs Python 3.15 now.")
    return (rust, venv)


def test_the_machines_updates_have_a_card_each(qapp):
    """Every update on the machine is shown (09-11-2026: the hourly notice named updates the window did not)."""
    window = _window(CheckResult([], [], frozenset()), system=_sources())
    try:
        cards = window.system_cards
        assert list(cards) == ["rust", "venv"] and not window.system_waiting.isVisible()
        rust = cards["rust"]
        assert rust.status.text() == "14 updates" and not rust.update_button.isHidden()
        assert "toolchain0 1.0 → 1.1" in rust.text.text() and "And 2 more: toolchain12, toolchain13." in rust.text.text()
        venv = cards["venv"]
        assert "paramiko 5.1.0 (missing)" in venv.text.text()
        assert venv.held.text() == "Held back by requirements-dev.txt: mkdocs 1.6.1 → 2.0.1 (major)."
        assert "Python 3.15" in venv.note.text()
        assert window.box_system.value.text() == "15" and "Rust (14)" in window.box_system.toolTip()
        # Fix takes the machine's updates too; it is on with nothing else to fix
        assert window.fix_button.isEnabled() and [step.kind for step in window.plan.steps] == ["rustup", "pip"]
    finally:
        window.close()


def test_each_card_shows_as_soon_as_its_own_job_is_done(qapp, monkeypatch):
    """A slow source holds back only its own card; the cards keep the jobs' order."""
    import threading
    from nexus_deps import main_window
    from nexus_deps.system import Source, Update
    gate = threading.Event()
    rust = Source("rust", "Rust", (Update("rustup", "1", "2"),), step=Step("rustup", "1 update", _python("")))
    monkeypatch.setattr(main_window, "system_jobs", lambda: [lambda: (gate.wait(5), rust)[1:],
                                                             lambda: (Source("venv", "Python venv"),)])
    window = DependencyWindow(load_catalog(SAMPLE), load_tools(SAMPLE), load_apps(SAMPLE),
                              check=lambda: CheckResult([], [], frozenset()), ask=lambda plan: None)
    try:
        assert _wait_for(lambda: "venv" in window.system_cards)
        assert list(window.system_cards) == ["venv"] and not window.system_waiting.isHidden()
        assert window.box_system.value.text() == "…" and not window.check_button.isEnabled()
        gate.set()
        assert _wait_for(lambda: window.check_button.isEnabled())
        assert list(window.system_cards) == ["rust", "venv"] and window.system_waiting.isHidden()
        assert window.box_system.value.text() == "1" and [step.kind for step in window.plan.steps] == ["rustup"]
    finally:
        gate.set()
        window.close()


def test_fix_checks_again_as_soon_as_its_steps_are_over(qapp):
    """The cards show what an Update did while its dialog is still open; Fix is back once it closes."""
    from nexus_deps.system import Source, Update
    checks: list[int] = []
    rust = Source("rust", "Rust", (Update("rustup", "1", "2"),), step=Step("rustup", "1 update", _python("")))
    window = DependencyWindow(load_catalog(SAMPLE), load_tools(SAMPLE), load_apps(SAMPLE), system=lambda: (rust,),
                              ask=lambda plan: plan,
                              check=lambda: checks.append(1) or CheckResult([], [], frozenset()))
    try:
        assert _wait_for(lambda: window.check_button.isEnabled()) and len(checks) == 1
        window.fix()
        dialog = window.fix_dialog
        assert _wait_for(lambda: len(checks) == 2 and window.check_button.isEnabled(), 5000)
        assert dialog.isVisible() and not window.fix_button.isEnabled()
        dialog.reject()
        assert window.fix_button.isEnabled() and len(checks) == 2
    finally:
        window.close()


def test_a_missing_tool_winget_has_is_for_fix(qapp):
    _dependencies, tools = _catalog()
    missing = [ToolStatus(tools["Visual C++ Redistributable"]), ToolStatus(tools["Xenia"])]
    window = _window(CheckResult([], missing, frozenset({"xenia"})))
    try:
        assert "Fix installs it with winget." in window.tool_cards["Visual C++ Redistributable"].status.toolTip()
        assert "wiki chapter linked below" in window.tool_cards["Xenia"].status.toolTip()
    finally:
        window.close()


def test_a_machine_source_up_to_date_or_failed_has_no_update(qapp):
    from nexus_deps.system import Source
    window = _window(CheckResult([], [], frozenset()), system=(Source("rust", "Rust", error="offline"),
                                                               Source("venv", "Python venv (.venv-windows)")))
    try:
        cards = window.system_cards
        assert cards["rust"].status.text() == "Check failed" and cards["rust"].update_button.isHidden()
        assert cards["venv"].status.text() == "Up to date" and cards["venv"].update_button.isHidden()
        assert not window.fix_button.isEnabled()
    finally:
        window.close()


def test_a_cards_update_asks_for_its_own_step_alone(qapp):
    asked: list[str] = []
    window = _window(CheckResult([], [], frozenset()), system=_sources(),
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        window.system_cards["rust"].update_button.click()
        assert len(asked) == 1 and "the Rust toolchain and rustup" in asked[0] and "1 package(s)" not in asked[0]
        assert window.fix_dialog is None
    finally:
        window.close()


def test_fix_offered_for_the_machines_updates_alone(qapp):
    """--fix with only the machine's updates to install: the question comes once both checks are done."""
    asked: list[str] = []
    window = _window(CheckResult([], [], frozenset()), system=_sources(), offer_fix=True,
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        assert len(asked) == 1 and "the Rust toolchain and rustup" in asked[0]
    finally:
        window.close()


def test_the_firmware_has_a_section_of_its_own(qapp):
    from nexus_deps.system import Source, Update
    ps4 = Source("upstream-ps4", "PS4 system software", (Update("PS4", "14.02", "14.03"),), group="apps",
                 note="New from Sony: PS4 14.03.", about="<p>on the console</p>")
    pads = Source("upstream-dualsense", "DualSense firmware", group="apps", detail="Latest: DualSense Edge 0x0217.",
                  known=(("DualSense Edge (0x0044)", "0x0217"),), about="<p>USB cable</p>")
    portal = Source("upstream-psportal", "PlayStation Portal", group="apps", checked=False, detail="On the device.",
                    about="<p>Settings</p>")
    window = _window(CheckResult([], [], frozenset()), system=(Source("rust", "Rust"), ps4, pads, portal))
    try:
        assert not window.apps_heading.isHidden()
        assert window.apps_layout.indexOf(window.system_cards["upstream-ps4"]) == 0
        assert window.system_layout.indexOf(window.system_cards["rust"]) >= 0
        card = window.system_cards["upstream-ps4"]
        assert card.status.text() == "By hand" and card.update_button.isHidden()
        assert not card.info.isHidden() and "on the console" in card.info.text_    # the i gives the steps
        assert window.system_cards["upstream-dualsense"].status.text() == "Nothing new"
        assert window.system_cards["upstream-psportal"].status.text() == "On the device"
        assert not window.fix_button.isEnabled()                    # nothing here is installed by a click
    finally:
        window.close()


def test_an_emulator_cards_move_pin_asks_for_its_own_step_alone(qapp):
    from nexus_deps.system import Source, Update
    move = Step("pin", "Win Xenia Manager's pin to the newest Xenia build",
                (sys.executable, r"tools\move_pin.py", "xenia"))
    newer = Source("upstream-xenia", "Xenia", (Update("Xenia on GitHub", "078898c", "60622f4"),), group="emulators",
                   move=move)
    same = Source("upstream-vita3k", "Vita3K", group="emulators")
    asked: list[str] = []
    window = _window(CheckResult([], [], frozenset()), system=(newer, same),
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        card = window.system_cards["upstream-xenia"]
        assert card.status.text() == "By hand" and card.update_button.isHidden() and not card.move_button.isHidden()
        assert card.move_button.text() == "Move pin"
        assert card.move_button.toolTip() == "Runs, after asking: python tools/move_pin.py xenia"
        both = SystemCard(Source("pin-speedtest", "speedtest CLI", (Update("speedtest", "1.2.0", "1.3.0"),),
                                 move=Step("pin", "", ("py", "move_pin.py", "--install", "speedtest"))),
                          lambda _step: None)
        assert both.move_button.text() == "Update" and both.status.text() == "1 update"
        assert both.move_button.toolTip().endswith("move_pin.py --install speedtest")
        assert "Move pin puts the newest build in this checkout." in card.status.toolTip()
        assert window.system_cards["upstream-vita3k"].move_button.isHidden()
        assert not window.fix_button.isEnabled()                    # Fix never moves a pin
        card.move_button.click()
        assert len(asked) == 1 and r"tools\move_pin.py xenia" in asked[0]
    finally:
        window.close()


def test_the_emulators_have_a_section_of_their_own(qapp):
    from nexus_deps.system import Source, Update
    xenia = Source("upstream-xenia", "Xenia", (Update("Xenia on GitHub", "54386cb", "b85977e"),), group="emulators",
                   note="A newer build is out.", detail="Tested build: 54386cb.", about="<p>GitHub</p>")
    pcsx2 = Source("upstream-pcsx2", "PCSX2", group="emulators", detail="Latest stable on GitHub: v2.8.2.")
    window = _window(CheckResult([], [], frozenset()), system=(Source("rust", "Rust"), xenia, pcsx2))
    try:
        assert not window.emulators_heading.isHidden() and window.apps_heading.isHidden()
        assert window.emulators_layout.indexOf(window.system_cards["upstream-xenia"]) == 0
        assert window.system_cards["upstream-xenia"].status.text() == "By hand"
        assert window.system_cards["upstream-pcsx2"].status.text() == "Up to date"
        assert not window.fix_button.isEnabled()                    # nothing here is installed by a click
    finally:
        window.close()


def test_a_cards_links_are_on_the_card_and_open_in_the_browser(qapp):
    """Owner, 28-11-2026: every link clickable, Sony's pages and GitHub on the card itself."""
    from nexus_deps.system import Source
    ps5 = Source("upstream-ps5", "PS5 system software", group="apps", detail="Latest: PS5 26.08.",
                 links=(("Sony's PS5 system software page",
                         "https://www.playstation.com/en-us/support/hardware/ps5/system-software-info/"),))
    plain = Source("upstream-pcsx2", "PCSX2", group="emulators", detail="Latest stable on GitHub: v2.8.2.")
    window = _window(CheckResult([], [], frozenset()), system=(Source("rust", "Rust"), ps5, plain))
    try:
        card = window.system_cards["upstream-ps5"]
        assert not card.links.isHidden() and card.links.openExternalLinks()
        assert card.links.text() == ("<a href='https://www.playstation.com/en-us/support/hardware/ps5/"
                                     "system-software-info/'>Sony&#x27;s PS5 system software page</a>")
        assert card.links.textInteractionFlags() & Qt.TextInteractionFlag.LinksAccessibleByMouse
        assert card.text.openExternalLinks()
        assert window.system_cards["upstream-pcsx2"].links.isHidden()        # no links, no line
    finally:
        window.close()


def _packages_plan():
    python = str(venv_python(OWN))
    return Plan((Step("pip", "a into v", (python, "-m", "pip", "install", "a")),
                 Step("pip", "3 package(s) into .venv-windows", (python, "-m", "pip", "install", "--upgrade",
                                                                 "mkdocs", "pytest", "PyYAML"),
                      packages=("mkdocs", "pytest", "PyYAML"))))


def test_the_question_has_a_checkbox_per_package(qapp):
    """Only what stays checked is updated (owner, 19-11-2026: "no checkmark, no update/install")."""
    dialog = ConfirmDialog(_packages_plan())
    try:
        assert [box.text() for box in dialog.boxes[1]] == ["mkdocs", "pytest", "PyYAML"]
        assert 0 not in dialog.boxes                                  # the first step has no packages
        assert dialog.chosen() == dialog.plan                         # all checked: the plan as it was
        dialog.boxes[1][1].setChecked(False)                          # pytest unchecked
        chosen = dialog.chosen()
        assert chosen.steps[1].command == (str(venv_python(OWN)), "-m", "pip", "install", "--upgrade", "mkdocs",
                                           "PyYAML")
        assert dialog.all_boxes[1].checkState() == Qt.CheckState.PartiallyChecked
        dialog._set_all(1)                                            # All: every one checked again
        assert dialog.chosen() == dialog.plan
        dialog._set_all(1)                                            # All again: none
        assert [step.title for step in dialog.chosen().steps] == ["a into v"]
        yes = dialog.buttons.button(QDialogButtonBox.StandardButton.Yes)
        assert yes.isEnabled()                                        # the first step is still there to run
    finally:
        dialog.close()
    alone = ConfirmDialog(Plan(_packages_plan().steps[1:]))
    try:
        alone._set_all(1 - 1)
        assert not alone.buttons.button(QDialogButtonBox.StandardButton.Yes).isEnabled()   # nothing left
    finally:
        alone.close()


def test_the_question_names_a_steps_packages_below_it(qapp):
    text = confirm_text(_packages_plan())
    assert "-m pip install --upgrade</code> with the packages checked below" in text
    assert "mkdocs" not in text                                       # the checkboxes name them


def test_a_cards_update_installs_the_checked_packages_alone(qapp):
    from nexus_deps.system import Source, Update
    venv = Source("venv", "Python venv (.venv-windows)", (Update("pytest", "8.4.2", "9.2.0"),
                                                          Update("PyYAML", "6.0.2", "6.0.3")),
                  step=Step("pip", "2 package(s) into .venv-windows", (*_python(""), "pytest", "PyYAML"),
                            packages=("pytest", "PyYAML")))                     # never the real pip here
    asked: list[Plan] = []
    window = _window(CheckResult([], [], frozenset()), system=(venv,),
                     ask=lambda plan: asked.append(plan) or plan.chosen({0: ("pytest",)}))
    try:
        card = window.system_cards["venv"]
        assert card.status.text() == "2 updates" and "PyYAML 6.0.2 → 6.0.3" in card.text.text()
        window.fix_dialog = None
        card.update_button.click()
        assert asked[0].steps[0].packages == ("pytest", "PyYAML")
        assert window.fix_dialog is not None and window.fix_dialog.plan.steps[0].command[-1] == "pytest"
        assert _wait_for(lambda: not window.fix_dialog.running, 5000)
    finally:
        if window.fix_dialog is not None:
            window.fix_dialog.reject()
        window.close()


def test_a_package_above_a_cap_offers_move_cap_and_fix_never_moves_it(qapp):
    """Move cap (owner, 04-12-2026): as an emulator card's Move pin, on the card of a package whose latest release
    an app's cap leaves out. It asks for its own step alone."""
    dependencies, _tools = _catalog()
    crypto = dependencies["cryptography"]
    owners = tuple(source.owner for source in crypto.sources)
    envs = tuple(EnvironmentVersion(rf"C:\Suite\{owner}\venv", (owner,), "50.0.2") for owner in owners)
    asked: list[str] = []
    window = _window(CheckResult([DependencyStatus(crypto, envs, "999.0")], [], frozenset(owners)),
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        card = window.cards["cryptography"]
        assert card.status.text() == "Update available" and not card.move_button.isHidden()
        assert card.move_button.text() == "Move cap"
        assert card.move_button.toolTip() == "Runs, after asking: python tools/move_requirement.py cryptography"
        assert "Move cap raises the apps' cap in this checkout." in card.status.toolTip()
        assert not window.fix_button.isEnabled()                    # Fix never moves a cap
        card.move_button.click()
        assert len(asked) == 1 and r"tools\move_requirement.py cryptography" in asked[0]
    finally:
        window.close()
    window = _window(CheckResult([DependencyStatus(crypto, envs, "50.0.2")], [], frozenset(owners)))
    try:
        assert window.cards["cryptography"].move_button.isHidden()
    finally:
        window.close()
