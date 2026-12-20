# SPDX-License-Identifier: GPL-3.0-or-later
"""The quickfixes' windows, as BC-250 Quickfix has them. Each is the suite's window without an icon: the quickfix's
name with the version, its state, the refresh symbol and the info symbol at the right end; its status boxes and pills
on the rows under the title, five on a row at most (core's card.py: the card)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QMessageBox

from bc250_core import dualsense, window_title
from bc250_core.card import CardWindow
from bc250_core.platform import launch_in_terminal, open_path, private
from bc250_core.symbols import StateInfo, install
from bc250_core.theme import GREEN, GREY, ORANGE
from bc250_core.widgets import ActionPill, MetricBox, hint_label, same_width

from . import __version__, perflog, rescue, state
from .catalog import BY_KEY, Quickfix


class QuickfixWindow(CardWindow):
    """One quickfix's window, a card (core's card.py): the header, then the page the quickfix fills (self.page)."""

    def __init__(self, quickfix: Quickfix, info: str) -> None:
        # install: core's symbol for a window that installs; the header holds no words beside the name
        super().__init__(quickfix.name, __version__, info, state=StateInfo(quickfix.name, install, GREEN, ORANGE))
        self.quickfix = quickfix


# ------------------------------------------------------------------------------------------------- Quickfix
TOOLS_INFO = ("<b>Quickfix</b> shows the optional tools Win Board Test's tests use, whether each one is there, and "
              "which tests use it. Board Test runs without them. A test whose tool is missing says so.<br><br>"
              "A group's pill (<b>Install</b>) runs <code>install-tools.ps1</code> for that group in a terminal. It "
              "puts each tool in <code>%LOCALAPPDATA%\\bc250-windows-suite\\tools</code> and skips what is there "
              "already. It needs no administrator. <b>Install all</b> installs every group.<br><br>"
              "memtest_vulkan and vkpeak come from their latest GitHub release, checked against the SHA-256 GitHub "
              "lists. Running Ookla's speedtest accepts Ookla's license and privacy terms.<br><br>"
              "<b>stress-ng</b> and <b>Prime95</b> are Win Core Unlock's load tools, which no test uses. stress-ng "
              "is Cygwin's build. Its pill takes only its 12 files from Cygwin's packages, each checked against the "
              "SHA-512 Cygwin lists. Prime95's pill downloads the latest release from mersenne.org and checks it "
              "against the SHA-256 listed there. A run when a newer release is listed installs it.<br><br>"
              "vkcube comes with LunarG's Vulkan SDK, which has an installer and a license of its own. Its pill opens "
              "LunarG's download page. vulkaninfo comes with the GPU driver.")


class ToolsWindow(QuickfixWindow):
    def __init__(self, launch: Callable[[str], None] = launch_in_terminal, script: Path | None = None,
                 folder: Path | None = None, opener: Callable[[str], bool] = open_path) -> None:
        super().__init__(BY_KEY["tools"], TOOLS_INFO)
        self.launch, self.script, self.folder, self.opener = launch, script, folder, opener
        self.found_box = MetricBox("Tools found")
        self.all_button = ActionPill("Install all", "Every missing tool")
        self.all_button.setToolTip("Every group, in a terminal (-All)")
        self.all_button.clicked.connect(lambda: self.install("-All"))
        self.set_rows([self.found_box, self.all_button])
        self.grid = QGridLayout()
        self.grid.setColumnStretch(3, 1)
        self.grid.setHorizontalSpacing(10)
        self.page.addLayout(self.grid)
        self.page.addStretch(1)
        self.rows: dict[str, QLabel] = {}
        self.buttons: dict[str, ActionPill] = {}
        row = 0
        for group in state.GROUPS:
            # The group's heading is its Install pill, as in BC-250 Quickfix: the name, and what a click does under it.
            button = ActionPill(group.name, "Install")
            button.clicked.connect(lambda _=False, o=group.option: self.install(o))
            self.buttons[group.option] = button
            row = self._group(button, group.tools, row)
        self.sdk_button = ActionPill("Vulkan SDK", "Open its page")
        self.sdk_button.setToolTip(state.VULKAN_SDK_URL)
        self.sdk_button.clicked.connect(lambda: self.opener(state.VULKAN_SDK_URL))
        row = self._group(self.sdk_button, (state.VULKAN_SDK,), row)
        self.built_in = ActionPill("With the driver", "Included")
        self.built_in.setToolTip("Comes with the GPU driver: nothing to install.")
        self.built_in.setEnabled(False)
        self._group(self.built_in, state.BUILT_IN, row)
        same_width([self.found_box, self.all_button, *self.buttons.values(), self.sdk_button, self.built_in])
        self.resize(900, 520)
        self.refresh()

    def _group(self, pill: ActionPill, tools, row: int) -> int:
        """A group: its pill on the left, its tools beside it. The row after the tools takes the height the pill has
        left."""
        self.grid.addWidget(pill, row, 0, len(tools) + 1, 1, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        for tool in tools:
            row = self._tool_row(tool, row)
        self.grid.setRowStretch(row, 1)
        self.grid.setRowMinimumHeight(row, 6)
        return row + 1

    def _tool_row(self, tool: state.Tool, row: int) -> int:
        mark = QLabel()
        self.rows[tool.command] = mark
        self.grid.addWidget(mark, row, 1)
        self.grid.addWidget(QLabel(tool.package), row, 2)
        self.grid.addWidget(hint_label(f"Tests {tool.used_by}" if tool.used_by[0].isdigit() else tool.used_by),
                            row, 3)
        return row + 1

    def where(self, command: str) -> str:
        return state.find_tool(command, self.folder)

    def refresh(self) -> None:
        tools = [t for g in state.GROUPS for t in g.tools] + [state.VULKAN_SDK, *state.BUILT_IN]
        found = 0
        for tool in tools:
            where = self.where(tool.command)
            found += bool(where)
            self.rows[tool.command].setText(f"<span style='color:{GREEN if where else GREY};'>"
                                            f"{'●' if where else '○'}</span>")
            self.rows[tool.command].setToolTip(private(where) if where else f"{tool.command}.exe is not found")
        self.found_box.set_value(f"{found}/{len(tools)}", "The tools the tests can find now.")
        self.found_box.set_colour(GREEN if found == len(tools) else ORANGE)
        script = self.script or state.script()
        for button in (*self.buttons.values(), self.all_button):
            button.setEnabled(script is not None)
        missing = 0
        for group in state.GROUPS:
            button = self.buttons[group.option]
            complete = all(self.where(t.command) for t in group.tools)
            missing += not complete
            button.caption.setText("Installed" if complete else "Install")
            button.setToolTip("Everything in this group is there." if complete else f"{group.what} ({group.option})")
            if complete:
                button.setEnabled(False)
        if not missing:
            self.all_button.setEnabled(False)
        if script is None:
            self.state.set_status("Installer not found", "warn", f"{state.SCRIPT} is not beside the program.")
        else:
            self.state.set_status("Ready", "ok")

    def install(self, option: str) -> None:
        script = self.script or state.script()
        if script is None:
            return
        try:
            self.launch(f"& '{str(script).replace(chr(39), chr(39) * 2)}' {option}")
        except (OSError, RuntimeError) as exc:
            QMessageBox.warning(self, window_title("Install"), str(exc))


# ------------------------------------------------------------------------------------- Performance Log Users
PERFLOG_INFO = ("<b>Performance Log Users</b> is a group of Windows. Its members may start event traces. PresentMon "
                "records a game's frames with such a trace. Without an administrator, it needs you in this group. "
                "Board Test's Game details then shows a game's frame rate.<br><br>"
                "<b>Turn on</b> adds your account to the group. <b>Turn off</b> removes it again. Each asks Windows "
                "for an administrator's approval once. Windows reads your groups when you sign in, so a change "
                "counts from your next sign-in.<br><br>"
                "Turn off only removes a membership this quickfix added. Nothing else changes.")


class PerfLogWindow(QuickfixWindow):
    BOXES = ("Group", "This sign-in", "Added by")

    def __init__(self, folder: Path | None = None, read: Callable[..., perflog.Access] = perflog.read,
                 run: Callable[[list[str]], int] = perflog.run_elevated, ask: Callable[[str, str], bool] | None = None
                 ) -> None:
        super().__init__(BY_KEY["perflog"], PERFLOG_INFO)
        self.folder, self.reader, self.run = folder, read, run
        self.ask = ask or self._ask
        self.boxes = {caption: MetricBox(caption) for caption in self.BOXES}
        self.on_button = ActionPill("Turn on", "Click to apply")
        self.on_button.clicked.connect(lambda: self.turn(True))
        self.off_button = ActionPill("Turn off", "Click to undo")
        self.off_button.clicked.connect(lambda: self.turn(False))
        self.set_rows([*self.boxes.values(), self.on_button, self.off_button])
        self.note = hint_label("")
        self.page.addWidget(self.note)
        self.page.addStretch(1)
        self.resize(900, 320)
        self.refresh()

    def _box(self, caption: str, value: str, tooltip: str, good: bool | None) -> None:
        box = self.boxes[caption]
        box.set_value(value, tooltip)
        box.set_colour(GREY if good is None else GREEN if good else ORANGE)

    def refresh(self) -> None:
        a = self.access = self.reader(self.folder)
        self._box("Group", "Member" if a.member else "Not a member", "Your account in Performance Log Users",
                  True if a.member else None)
        self._box("This sign-in", "Active" if a.active else "Next sign-in" if a.member else "—",
                  "PresentMon can trace now" if a.active else "Sign out and in again" if a.member
                  else "Not in the group", True if a.active else False if a.member else None)
        self._box("Added by", "This quickfix" if a.ours else "Someone else" if a.member else "—",
                  "Turn off removes it" if a.ours else "Turn off leaves it" if a.member else "",
                  True if a.member else None)
        self.on_button.setEnabled(bool(a.user) and not a.member)
        self.off_button.setEnabled(a.ours and a.member)
        if not a.user:
            self.state.set_status("Unknown", "warn", "Your account's SID could not be read.")
            self.note.setText("Your account could not be read, so nothing can change here.")
        elif a.member and not a.active:
            self.state.set_status("Sign in again", "warn", "The change counts from your next sign-in.")
            self.note.setText("Sign out and in again. Then PresentMon can record frames.")
        else:
            self.state.set_status("On" if a.member else "Off", "ok" if a.member else "info")
            self.note.setText("")

    def _ask(self, title: str, text: str) -> bool:
        return QMessageBox.question(self, window_title(title), text) == QMessageBox.StandardButton.Yes

    def turn(self, on: bool) -> str:
        """Turn on or Turn off after the question; "" when it went through, else what the window said."""
        question = ("Add your account to Performance Log Users?\n\nPresentMon can then record a game's frame rate.\n"
                    "The change counts from your next sign-in.\nWindows asks for an administrator's approval."
                    if on else
                    "Remove your account from Performance Log Users?\n\nPresentMon then needs an administrator to "
                    "record frames.\nThe change counts from your next sign-in.\n"
                    "Windows asks for an administrator's approval.")
        if not self.ask("Turn on" if on else "Turn off", question):
            return "asked"
        try:
            said = perflog.change(on, self.access.user, self.folder, self.run)
        except (OSError, ValueError) as exc:
            said = str(exc)
        if said:
            QMessageBox.warning(self, window_title("Performance Log Users"), said)
        self.refresh()
        return said


# ---------------------------------------------------------------------------------------------------- Rescue
RESCUE_INFO = ("<b>Rescue</b> gets the board back when a game or the screen freezes, without the power button.<br><br>"
               "Hold <b>PS</b> and <b>Create</b> on the controller for 5 seconds to end the running game by force. The "
               "controller rumbles once. Hold them for 15 seconds to restart the board. The controller rumbles twice, "
               "and Windows' last events go to a file first. What is not saved is lost. Letting go for less than a "
               "second does not start the count over.<br><br>"
               "It works with a DualSense and a DualSense Edge. When Windows itself stops, nothing can read the "
               "controller. Then only the power button helps.<br><br>"
               "Turn on starts a small program without a window, now and after every sign-in. Turn off stops it.")


class RescueWindow(QuickfixWindow):
    BOXES = ("Watchdog", "Controller service", "Controllers")

    def __init__(self, on: Callable[[], bool] = rescue.turn_on, off: Callable[[], bool] = rescue.turn_off,
                 running: Callable[[], bool] = rescue.running, armed: Callable[[], bool] | None = None,
                 find: Callable[[], list] = dualsense.find, warn: Callable[[str], None] | None = None) -> None:
        super().__init__(BY_KEY["rescue"], RESCUE_INFO)
        self.switch, self.running, self.find = {True: on, False: off}, running, find
        self.armed = armed or (lambda: rescue.link().is_file())
        self.warn = warn or (lambda text: QMessageBox.warning(self, window_title("Rescue"), text))
        self.boxes = {caption: MetricBox(caption) for caption in self.BOXES}
        self.on_button = ActionPill("Turn on", "Click to apply")
        self.on_button.clicked.connect(lambda: self.turn(True))
        self.off_button = ActionPill("Turn off", "Click to undo")
        self.off_button.clicked.connect(lambda: self.turn(False))
        self.set_rows([*self.boxes.values(), self.on_button, self.off_button])
        self.page.addWidget(hint_label("Hold PS and Create: 5 seconds ends the game, 15 seconds restarts the board."))
        self.note = hint_label("")
        self.page.addWidget(self.note)
        self.page.addStretch(1)
        self.resize(900, 320)
        self.refresh()

    def _box(self, caption: str, value: str, tooltip: str, good: bool | None) -> None:
        box = self.boxes[caption]
        box.set_value(value, tooltip)
        box.set_colour(GREY if good is None else GREEN if good else ORANGE)

    def refresh(self) -> None:
        armed, runs, found = self.armed(), self.running(), self.find()
        self._box("Watchdog", "None", "Windows uses no hardware watchdog on this board", None)
        self._box("Controller service", "Runs" if runs else "Stopped" if armed else "Off",
                  "Started at every sign-in" if armed else "Not started at sign-in", runs if armed or runs else None)
        self._box("Controllers", str(len(found)), "DualSense and DualSense Edge, on USB or Bluetooth",
                  True if found else None)
        self.on_button.setEnabled(not (armed and runs))
        self.off_button.setEnabled(armed or runs)
        self.state.set_status("On" if armed and runs else "Stopped" if armed else "Off",
                              "ok" if armed and runs else "warn" if armed or runs else "info")
        self.note.setText("Connect a controller to use the buttons." if armed and not found else "")

    def turn(self, on: bool) -> None:
        try:
            said = "" if self.switch[on]() else ("The controller service did not start." if on else
                                                 "The controller service still runs.")
        except (OSError, RuntimeError) as error:
            said = str(error)
        if said:
            self.warn(said)
        self.refresh()


WINDOWS: dict[str, Callable[[], QuickfixWindow]] = {"tools": ToolsWindow, "perflog": PerfLogWindow,
                                                    "rescue": RescueWindow}
