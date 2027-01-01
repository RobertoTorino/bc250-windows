# SPDX-License-Identifier: GPL-3.0-or-later
"""The pages of the window, one per quickfix, from the boxes and buttons of core's template (full/pages.py). A page
reads when it opens, when the window has the focus again and with the refresh symbol, never on a timer."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtWidgets import QVBoxLayout, QWidget

from bc250_core import applog, dualsense
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import launch_in_terminal, open_path, private
from bc250_core.theme import STATE_COLORS
from bc250_core.widgets import about

from . import APP_NAME, __version__, perflog, rescue, state, vc
from .catalog import BY_KEY

WIKI_URL = f"{SUITE_MANUAL_URL}apps/quickfix/"
OK, WARN = STATE_COLORS["ok"], STATE_COLORS["warn"]


class QuickfixPage:
    """One quickfix's symbols, contents and hint. The window gives it say(), the line over the keys."""

    contents: QWidget

    def __init__(self, key: str, info: str) -> None:
        self.quickfix = BY_KEY[key]
        self.hint = ""
        self.say: Callable[..., None] = lambda _text, _level=logging.INFO: None
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: read everything on this page again")
        self.symbols = (self.refresh_button, InfoSymbol(about(
            APP_NAME, __version__, f'{info}<br><br><a href="{WIKI_URL}#{key_anchor(key)}">More in the wiki</a>.')))

    def refresh(self) -> None:
        """Reads what the page shows."""


def key_anchor(key: str) -> str:
    """The section of a quickfix in the app's wiki chapter."""
    return BY_KEY[key].name.lower().replace(" ", "-")


# ---------------------------------------------------------------------------------------------------- Tools
TOOLS_INFO = ("Shows the optional tools Win Board Test's tests use. Board Test runs without them. Point at a box to see "
              "which tests use the tool.<br><br>"
              "<b>Install</b> gets a group's tools in a terminal, without an administrator. They come from their makers. "
              "It compares the checksum of every download except Ookla's speedtest. Running speedtest accepts Ookla's "
              "license and privacy terms.<br><br>"
              "<b>stress-ng</b> and <b>Prime95</b> are Win Core Unlock's load tools. The Vulkan SDK has an installer of its "
              "own, so its button opens LunarG's page.")
TOOLS_HINT = "The tools Board Test and Core Unlock use. Board Test runs without them."


class ToolsPage(QuickfixPage):
    def __init__(self, launch: Callable[[str], None] = launch_in_terminal, script: Path | None = None,
                 folder: Path | None = None, opener: Callable[[str], bool] = open_path) -> None:
        super().__init__("tools", TOOLS_INFO)
        self.launch, self.script, self.folder, self.opener = launch, script, folder, opener
        self.tools = [*(tool for group in state.GROUPS for tool in group.tools), state.VULKAN_SDK]
        self.boxes = {tool.command: ValueBox(tool.command) for tool in self.tools}
        self.all_button = ActionButton("Install all", "Every missing tool", "Installs every group, in a terminal")
        self.all_button.clicked.connect(lambda _checked=False: self.install("-All"))
        self.buttons: dict[str, ActionButton] = {}
        for group in state.GROUPS:
            button = ActionButton("Install", group.name, group.what)
            button.clicked.connect(lambda _checked=False, option=group.option: self.install(option))
            self.buttons[group.option] = button
        self.sdk_button = ActionButton("Open page", "Vulkan SDK", state.VULKAN_SDK_URL)
        self.sdk_button.clicked.connect(lambda _checked=False: self.open_sdk())
        self.missing: list[str] | None = None       # as the app's log has it
        boxes = list(self.boxes.values())
        self.contents = QWidget()
        whole = QVBoxLayout(self.contents)
        whole.addWidget(rows(boxes[:4], boxes[4:]))
        whole.addWidget(rows([self.all_button, *self.buttons.values(), self.sdk_button]))
        whole.addStretch(1)

    def refresh(self) -> None:
        found = {tool.command: state.find_tool(tool.command, self.folder) for tool in self.tools}
        for tool in self.tools:
            where = found[tool.command]
            used = f"Tests {tool.used_by}" if tool.used_by[0].isdigit() else tool.used_by
            self.boxes[tool.command].set_value("Installed" if where else "Missing",
                                               f"{used}\n{private(where) if where else 'Not found'}", OK if where else WARN)
        gone = [tool.command for tool in self.tools if not found[tool.command]]
        if gone != self.missing:
            self.missing = gone
            applog.result(f"Tools that are missing: {', '.join(gone) or 'none'}")
        script, missing = self.script or state.script(), False
        for group in state.GROUPS:
            complete = all(found[tool.command] for tool in group.tools)
            missing = missing or not complete
            self.buttons[group.option].setText("Installed" if complete else "Install")
            self.buttons[group.option].setEnabled(script is not None and not complete)
        self.all_button.setEnabled(script is not None and missing)
        self.hint = TOOLS_HINT if script is not None else f"{state.SCRIPT} is not beside the program, so the app cannot install anything."

    def install(self, option: str) -> None:
        script = self.script or state.script()
        if script is None:
            return
        applog.action(f"Install tools in a terminal: {option}")
        try:
            self.launch(f"& '{str(script).replace(chr(39), chr(39) * 2)}' {option}")
        except (OSError, RuntimeError) as exc:
            self.say(str(exc), logging.ERROR)

    def open_sdk(self) -> None:
        applog.action("Open the page of the Vulkan SDK")
        if not self.opener(state.VULKAN_SDK_URL):
            applog.result("Windows could not open the page of the Vulkan SDK.", logging.ERROR)


# ----------------------------------------------------------------------------------------------- Frame rate
PERFLOG_INFO = ("Lets PresentMon record a game's frame rate without an administrator. Board Test's Games page then shows the "
                "frame rate. Your account must be in <b>Performance Log Users</b>, a group of Windows.<br><br>"
                "<b>Turn on</b> adds your account to the group. <b>Turn off</b> removes it again, but only when this app "
                "added it. Windows asks for an administrator each time. A change counts from your next sign-in.")
PERFLOG_HINT = "Lets PresentMon record a game's frame rate. A change counts from your next sign-in."


class FrameRatePage(QuickfixPage):
    BOXES = ("Performance Log Users", "This sign-in", "Added by")

    def __init__(self, folder: Path | None = None, read: Callable[..., perflog.Access] = perflog.read,
                 run: Callable[[list[str]], int] = perflog.run_elevated,
                 ask: Callable[[str, str, str], bool] | None = None) -> None:
        super().__init__("perflog", PERFLOG_INFO)
        self.folder, self.reader, self.run, self.ask = folder, read, run, ask or self._ask
        self.boxes = {caption: ValueBox(caption) for caption in self.BOXES}
        self.on_button = ActionButton("Turn on", "Performance Log Users", "Adds your account to the group", colored=True)
        self.off_button = ActionButton("Turn off", "Performance Log Users", "Removes your account from the group", colored=True)
        self.on_button.clicked.connect(lambda _checked=False: self.turn(True))
        self.off_button.clicked.connect(lambda _checked=False: self.turn(False))
        self.contents = rows(list(self.boxes.values()), [self.on_button, self.off_button])

    def refresh(self) -> None:
        a = self.access = self.reader(self.folder)
        if not a.user:
            applog.once("The account that Performance Log Users needs could not be read.")
        group, now, by = (self.boxes[caption] for caption in self.BOXES)
        group.set_value("Member" if a.member else "Not a member", "Whether your account is in the group",
                        OK if a.member else None)
        now.set_value("Active" if a.active else "Next sign-in" if a.member else "—",
                      "PresentMon can record now" if a.active else "Sign out and in again" if a.member
                      else "Not in the group", OK if a.active else WARN if a.member else None)
        by.set_value("This app" if a.ours else "Someone else" if a.member else "—",
                     "Turn off removes it" if a.ours else "Turn off leaves it" if a.member else "",
                     OK if a.member else None)
        self.on_button.setEnabled(bool(a.user) and not a.member)
        self.off_button.setEnabled(a.ours and a.member)
        self.hint = ("Your account could not be read, so nothing can change here." if not a.user
                     else "Sign out and in again. Then PresentMon can record frames." if a.member and not a.active
                     else PERFLOG_HINT)

    def _ask(self, question: str, facts: str, yes: str) -> bool:
        return popups.confirm(self.contents.window(), question, facts, yes)

    def turn(self, on: bool) -> str:
        """Turn on or Turn off after the question; "" when it went through, else what the window said."""
        question = ("Add your account to Performance Log Users?" if on
                    else "Remove your account from Performance Log Users?")
        facts = (("PresentMon can then record a game's frame rate." if on
                  else "PresentMon then needs an administrator to record frames.")
                 + "\nThe change counts from your next sign-in.\nWindows asks for an administrator's approval.")
        if not self.ask(question, facts, "Turn on" if on else "Turn off"):
            return "asked"
        try:
            said = perflog.change(on, self.access.user, self.folder, self.run)
        except (OSError, ValueError) as exc:
            said = str(exc)
        if not said:
            applog.change(f"Performance Log Users: {'your account is added' if on else 'your account is removed'}")
        self.refresh()
        self.say(said, logging.WARNING if "declined" in said else logging.ERROR)
        return said


# --------------------------------------------------------------------------------------------------- Rescue
RESCUE_INFO = ("<b>Rescue</b> gets the board back when a game or the screen freezes, without the power button.<br><br>"
               "Hold <b>PS</b> and <b>Create</b> on the controller for 5 seconds to end the running game by force. The "
               "controller rumbles once. Hold them for 15 seconds to restart the board. The controller rumbles twice. "
               "What is not saved is lost.<br><br>"
               "It works with a DualSense and a DualSense Edge. When Windows itself stops, only the power button "
               "helps.<br><br>"
               "Turn on starts a small program without a window, now and after every sign-in. Turn off stops it.")
RESCUE_HINT = "Hold PS and Create for 5 seconds to end the game, or for 15 seconds to restart the board."


class RescuePage(QuickfixPage):
    BOXES = ("Watchdog", "Controller service", "Controllers")

    def __init__(self, on: Callable[[], bool] = rescue.turn_on, off: Callable[[], bool] = rescue.turn_off,
                 running: Callable[[], bool] = rescue.running, armed: Callable[[], bool] | None = None,
                 find: Callable[[], list] = dualsense.find, trouble: Callable[[], str] = rescue.problem) -> None:
        super().__init__("rescue", RESCUE_INFO)
        self.switch, self.running, self.find, self.trouble = {True: on, False: off}, running, find, trouble
        self.armed = armed or (lambda: rescue.link().is_file())
        self.boxes = {caption: ValueBox(caption) for caption in self.BOXES}
        self.on_button = ActionButton("Turn on", "Rescue", "Starts Rescue, now and after every sign-in", colored=True)
        self.off_button = ActionButton("Turn off", "Rescue", "Stops Rescue and the Virtual Controller. They no longer start at sign-in", colored=True)
        self.on_button.clicked.connect(lambda _checked=False: self.turn(True))
        self.off_button.clicked.connect(lambda _checked=False: self.turn(False))
        self.contents = rows(list(self.boxes.values()), [self.on_button, self.off_button])

    def refresh(self) -> None:
        armed, runs, found = self.armed(), self.running(), self.find()
        trouble = self.trouble() if armed else ""
        watchdog, service, pads = (self.boxes[caption] for caption in self.BOXES)
        watchdog.set_value("None", "Windows uses no hardware watchdog on this board")
        service.set_value("Runs" if runs else "Stopped" if armed else "Off",
                          "Its shortcut needs Turn on" if trouble else
                          "Started at every sign-in" if armed else "Not started at sign-in",
                          WARN if trouble else OK if runs else WARN if armed else None)
        pads.set_value(str(len(found)), "DualSense and DualSense Edge, on USB or Bluetooth", OK if found else None)
        self.on_button.setEnabled(bool(trouble) or not (armed and runs))
        self.off_button.setEnabled(armed or runs)
        self.hint = trouble or ("Connect a controller to use the buttons." if armed and not found else RESCUE_HINT)
        if trouble:
            applog.once(trouble)

    def turn(self, on: bool) -> None:
        applog.action(f"Turn Rescue {'on' if on else 'off'}")
        try:
            said = "" if self.switch[on]() else ("The controller service did not start." if on else
                                                 "The controller service still runs.")
        except (OSError, RuntimeError) as error:
            said = str(error)
        if not said:
            applog.change(f"Rescue: {'on' if on else 'off'}")
        self.refresh()
        self.say(said, logging.ERROR)


# --------------------------------------------------------------------------------------- Virtual Controller
VC_INFO = ("The <b>Virtual Controller</b> lets games that don't know the DualSense use it. Windows gets a second controller "
           "that those games do know. Your DualSense or DualSense Edge works it, and a game's rumble comes back to "
           "your hands.<br><br>"
           "It needs the driver <b>ViGEmBus</b>, which comes with this app. <b>Install</b> starts its setup. Windows asks "
           "for an administrator.<br><br>"
           "<b>Turn on</b> plugs it in, now and after every sign-in. It is part of Rescue's program, so Rescue turns "
           "on too. <b>Turn off</b> unplugs it, and Rescue goes on.")
VC_HINT = "Games get a controller they know, and your DualSense works it."


class VirtualControllerPage(QuickfixPage):
    BOXES = ("ViGEmBus", "Virtual Controller", "Controllers")

    def __init__(self, on: Callable[[], str] = vc.turn_on, off: Callable[[], str] = vc.turn_off,
                 bus: Callable[[], str] = vc.bus_path, wanted: Callable[[], bool] = vc.wanted,
                 plugged: Callable[[], bool] = vc.plugged, running: Callable[[], bool] = rescue.running,
                 find: Callable[[], list] = dualsense.find, launch: Callable[[str], None] = launch_in_terminal,
                 script: Path | None = None) -> None:
        super().__init__("vc", VC_INFO)
        self.switch, self.bus, self.wanted, self.plugged = {True: on, False: off}, bus, wanted, plugged
        self.running, self.find, self.launch, self.script = running, find, launch, script
        self.boxes = {caption: ValueBox(caption) for caption in self.BOXES}
        self.on_button = ActionButton("Turn on", "Virtual Controller", "Plugs it in, now and after every sign-in", colored=True)
        self.off_button = ActionButton("Turn off", "Virtual Controller", "Unplugs it. Rescue goes on", colored=True)
        self.install_button = ActionButton("Install", "ViGEmBus", "Installs the driver that comes with this app, in a terminal")
        self.on_button.clicked.connect(lambda _checked=False: self.turn(True))
        self.off_button.clicked.connect(lambda _checked=False: self.turn(False))
        self.install_button.clicked.connect(lambda _checked=False: self.install())
        self.contents = rows(list(self.boxes.values()), [self.on_button, self.off_button, self.install_button])

    def refresh(self) -> None:
        there, wanted, plugged, found = bool(self.bus()), self.wanted(), self.plugged(), self.find()
        runs, script = self.running(), self.script or state.script(name=state.VIGEMBUS)
        driver, virtual, pads = (self.boxes[caption] for caption in self.BOXES)
        driver.set_value("Installed" if there else "Missing", "The driver that plugs in the Virtual Controller",
                         OK if there else WARN)
        virtual.set_value("Plugged in" if plugged else "Off" if not wanted else "Waiting" if runs and not found
                          else "Stopped",
                          "Games can use it" if plugged else "Games see only your own controller" if not wanted
                          else "For a controller" if runs and not found else "Turned on, but not plugged in",
                          OK if plugged else WARN if wanted else None)
        pads.set_value(str(len(found)), "DualSense and DualSense Edge, on USB or Bluetooth", OK if found else None)
        self.on_button.setEnabled(there and not (wanted and runs and (plugged or not found)))
        self.off_button.setEnabled(wanted or plugged)
        self.install_button.setText("Installed" if there else "Install")
        self.install_button.setEnabled(script is not None and not there)
        self.hint = ("Install ViGEmBus first. Windows asks for an administrator." if not there
                     else "Connect a controller to use it." if wanted and runs and not found else VC_HINT)

    def turn(self, on: bool) -> None:
        applog.action(f"Turn the Virtual Controller {'on' if on else 'off'}")
        try:
            said = self.switch[on]()
        except (OSError, RuntimeError) as error:
            said = str(error)
        if not said:
            applog.change(f"Virtual Controller: {'on' if on else 'off'}")
        self.refresh()
        self.say(said, logging.ERROR)

    def install(self) -> None:
        script = self.script or state.script(name=state.VIGEMBUS)
        if script is None:
            return
        applog.action("Install ViGEmBus in a terminal")
        try:
            self.launch(f"& '{str(script).replace(chr(39), chr(39) * 2)}'")
        except (OSError, RuntimeError) as exc:
            self.say(str(exc), logging.ERROR)


PAGES: dict[str, Callable[[], QuickfixPage]] = {"tools": ToolsPage, "perflog": FrameRatePage, "rescue": RescuePage,
                                               "vc": VirtualControllerPage}
