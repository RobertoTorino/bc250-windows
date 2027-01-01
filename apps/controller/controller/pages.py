# SPDX-License-Identifier: GPL-3.0-or-later
"""What the window's pages say about a profile, and what opens over the window: the introduction of three steps, shown
once after the first controller connects, the controller's specifications, and a message."""

from __future__ import annotations

import html
from dataclasses import dataclass

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from bc250_core.full import design, popups
from bc250_core.theme import muted
from bc250_core.widgets import current_theme

from . import profiles, specs, style
from .drawing import ControllerView

SYMBOLS = {"Triangle": "△", "Square": "□", "Cross": "✕", "Circle": "○"}
CONNECT = ("Connect your controller.\n\n"
           "Plug a DualSense or DualSense Edge into a USB port, with a USB-C cable. The app finds it by itself.\n\n"
           "A controller paired over Bluetooth shows up too. You need the cable only to update the "
           "firmware and to change the profiles.")


# ---------------------------------------------------------------- a profile in words
def profile_word(profile: profiles.Profile) -> str:
    return f"Fn + {SYMBOLS[profile.slot]}  {profile.name}".rstrip()


def profile_caption(profile: profiles.Profile, active: bool) -> str:
    """The line under a profile's name: whether it is in use, else what sets it apart."""
    if active:
        return "In use now"
    if profile.empty:
        return "Empty"
    if not profile.crc_ok:
        return "Checksum does not match"
    if profile.slot not in profiles.WRITE_REPORTS:
        return "Can't be changed"
    if (profile.left_curve, profile.right_curve) != ("Default", "Default"):
        same = profile.left_curve == profile.right_curve
        return f"{profile.left_curve} sticks" if same else "Its own sticks"
    if profile.triggers != profiles.FULL_RANGE:
        return "Shorter triggers"
    count = len(profile.remapped)
    return f"{count} button{'s' if count != 1 else ''} changed" if count else "As the default"


def profile_text(profile: profiles.Profile) -> str:
    """All the profile sets, a line each."""
    if profile.empty:
        return (f"The slot Fn + {profile.slot} is empty.\n\n"
                "Create makes a profile in it. It starts from the default profile.")
    settings = profiles.settings_of(profile)

    def stick(curve: str, level: int | None) -> str:
        return curve if level is None else f"{curve}, level {level}"
    l_start, l_end, r_start, r_end = profile.triggers
    lines = [("Left stick", stick(profile.left_curve, settings.left_level)),
             ("Right stick", stick(profile.right_curve, settings.right_level)),
             ("L2", profiles.trigger_text(l_start, l_end)), ("R2", profiles.trigger_text(r_start, r_end)),
             *((source, f"sends {target}") for source, target in profile.remapped)]
    if not profile.remapped:
        lines.append(("Buttons", "Each its own"))
    wide = max(len(name) for name, _value in lines) + 3
    text = "\n".join([profile.name, "", *(f"{name:<{wide}}{value}" for name, value in lines)])
    if not profile.crc_ok:
        text += "\n\nThe profile's checksum does not match."
    if profile.slot not in profiles.WRITE_REPORTS:
        text += "\n\nThis is the default profile. The app does not change it."
    elif profiles.changed_parts(profile):
        text += "\n\nThe drawing lights what this profile changes."
    return text


# ---------------------------------------------------------------- the dialogs
def message(title: str, text: str, parent: QWidget) -> QDialog:
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.accept)
    layout = QVBoxLayout(dialog)
    layout.addWidget(label)
    layout.addWidget(buttons)
    return dialog


@dataclass(frozen=True)
class IntroStep:
    title: str
    text: str
    parts: tuple[str, ...]


def intro_steps(edge: bool) -> list[IntroStep]:
    """Three pages, for someone who has never looked after a controller: what the app is, the firmware, and the
    Edge's profiles (or, on a DualSense, its battery)."""
    steps = [
        IntroStep("Your controller on the PC",
                  "Windows already lets you play with your controller. This app looks after the controller itself. It "
                  "shows its battery and its firmware, and keeps the firmware up to date. On a DualSense Edge, it "
                  "also shows its profiles.", ("ps", "touchpad", "lightbar")),
        IntroStep("Up-to-date firmware",
                  "Firmware updates make controllers better. Officially, you get them only on a PS5 and in an app for "
                  "Windows. This app gets the same firmware from the official update server. It sends it to the "
                  "controller over the USB cable, in about half a minute. Leave the cable in until the update ends.",
                  ("usb",)),
    ]
    if edge:
        steps.append(IntroStep(
            "Four profiles",
            "The DualSense Edge keeps four profiles. Hold Fn, below a stick, and press Triangle, Square, Cross or "
            "Circle to switch. A profile sets how the sticks respond, each trigger's range and what each "
            "button sends, the back buttons too. The app shows each profile and keeps a backup of them. It can create "
            "and edit the other three, but not the default one, Triangle.",
            ("fn", "back", "sticks", "triggers")))
    else:
        steps.append(IntroStep(
            "The battery",
            "The Battery box shows how full the battery is, in steps of 10 %. The controller charges while the USB "
            "cable is in, also from the PC.", ("lightbar",)))
    return steps


class IntroDialog(QDialog):
    """The three steps, with Back, Next (Start on the last) and Skip."""

    WIDTH = 1100

    def __init__(self, edge: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("What the app does")
        self.steps = intro_steps(edge)
        self.index = 0
        layout = QVBoxLayout(self)
        self.view = ControllerView(edge=edge)
        self.view.setMinimumHeight(popups.px(360))
        layout.addWidget(self.view, 1)
        self.title = QLabel()
        self.title.setStyleSheet("font-weight:800;")
        layout.addWidget(self.title)
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.text.setStyleSheet(f"font-size:{popups.px(design.POPUP_CAPTION + 4)}px;")
        self.text.setFixedWidth(popups.px(self.WIDTH))
        self.text.ensurePolished()
        heights = []
        for step in self.steps:                         # as high as the longest step, so the buttons stay in place
            self.text.setText(step.text)
            heights.append(self.text.heightForWidth(popups.px(self.WIDTH)))
        self.text.setMinimumHeight(max(heights))
        layout.addWidget(self.text)
        buttons = QHBoxLayout()
        self.skip_button, self.back_button = QPushButton("Skip"), QPushButton("Back")
        self.next_button = QPushButton("Next")
        self.skip_button.setToolTip("Goes straight to your controller. The Introduction button brings the steps back.")
        self.back_button.setToolTip("The step before")
        self.next_button.setToolTip("The next step. On the last one, Start opens your controller.")
        self.skip_button.clicked.connect(lambda: self.accept())
        self.back_button.clicked.connect(lambda: self.go(self.index - 1))
        self.next_button.clicked.connect(lambda: self.next())
        self.counter = QLabel()
        self.counter.setStyleSheet(f"color:{muted(current_theme())};")
        for button in (self.skip_button, self.back_button, self.next_button):
            button.setAutoDefault(False)
        buttons.addWidget(self.skip_button)
        buttons.addStretch(1)
        buttons.addWidget(self.counter)
        buttons.addStretch(1)
        buttons.addWidget(self.back_button)
        buttons.addWidget(self.next_button)
        layout.addLayout(buttons)
        self.next_button.setAutoDefault(True)
        self.next_button.setFocus()
        self.go(0)

    def go(self, index: int) -> None:
        self.index = max(0, min(index, len(self.steps) - 1))
        step = self.steps[self.index]
        self.title.setText(step.title)
        self.text.setText(step.text)
        self.view.lit(step.parts)
        self.counter.setText(f"{self.index + 1} of {len(self.steps)}")
        self.back_button.setEnabled(self.index > 0)
        last = self.index == len(self.steps) - 1
        self.next_button.setText("Start" if last else "Next")
        self.skip_button.setVisible(not last)

    def next(self) -> None:
        if self.index == len(self.steps) - 1:
            self.accept()
        else:
            self.go(self.index + 1)


class InfoDialog(QDialog):
    """The spec sheet (owner, 23-10-2026): this controller, read from it now; the model's facts, each with its
    source; and the parts the drawing leaves out, as the controller does not report them."""

    WIDTH, HEIGHT = 1300, 620

    def __init__(self, title: str, live: list[tuple[str, str]], product: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        layout = QVBoxLayout(self)
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setTextFormat(Qt.TextFormat.RichText)
        self.text.setOpenExternalLinks(True)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.text.setStyleSheet(f"font-size:{popups.px(design.POPUP_CAPTION + 2)}px;")
        self.text.setFixedWidth(popups.px(self.WIDTH))
        self.text.setText(info_html(live, product))
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.text)
        scroll.setMinimumHeight(popups.px(self.HEIGHT))
        layout.addWidget(scroll, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def info_html(live: list[tuple[str, str]], product: int) -> str:
    dim = muted(current_theme())

    def table(rows: list[tuple[str, str]]) -> str:
        return "<table cellspacing='0' cellpadding='3'>" + "".join(
            f"<tr><td style='color:{dim}; padding-right:14px' valign='top'>{name}</td><td>{value}</td></tr>"
            for name, value in rows) + "</table>"
    head = lambda text: f"<h3 style='color:{style.AMBER}'>{text}</h3>"  # noqa: E731
    sources: list[tuple[str, str]] = []
    rows = []
    for fact in specs.facts(product):
        if fact.source not in sources:
            sources.append(fact.source)
        rows.append((html.escape(fact.name), f"{html.escape(fact.value)} <sup>{sources.index(fact.source) + 1}</sup>"))
    parts = [(html.escape(part.name), f"{html.escape(part.what)} <span style='color:{dim}'>"
                                       f"({html.escape(part.where)})</span>") for part in specs.parts(product)]
    text = head("This controller") + table([(html.escape(n), html.escape(v)) for n, v in live])
    text += head("Specifications")
    text += table(rows) if rows else (f"<p style='color:{dim}'>The app has no specifications of this model yet. "
                                      "Only facts from an official source go in.</p>")
    text += head("Not in the drawing") + f"<p style='color:{dim}'>The controller does not report these.</p>"
    text += table(parts)
    if sources:
        text += head("Sources") + "".join(f"<p>{index}. <a href='{url}' style='color:{style.AMBER}'>"
                                          f"{html.escape(name)}</a></p>"
                                          for index, (name, url) in enumerate(sources, 1))
    return text
