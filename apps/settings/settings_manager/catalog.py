# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings the app knows. Each is one value of the registry, a package of Windows that is there (1) or not (0), or
a value of the active power plan.
A setting is off when the value is *off*, and on with any other. To add one, add it here and in the wiki's table, with what else stops working."""

from __future__ import annotations

from dataclasses import dataclass

SERVICES = r"SYSTEM\CurrentControlSet\Services"
DISABLED = 4                            # a service's Start: 2 starts with Windows, 3 when something asks for it
BUTTONS = "4f971e89-eebd-4455-a8de-9e59040e7347"    # the power plan's part "Power buttons and lid"
POWER_BUTTON = "7648efa3-dd9c-4e3e-b566-50f929386280"   # its "Power button action"
SLEEP, SHUT_DOWN = 1, 3                 # two of its actions: 0 nothing, 1 sleep, 2 hibernate, 3 shut down, 4 display off


@dataclass(frozen=True)
class Setting:
    key: str
    name: str
    loss: str                           # what the user loses, one or two short lines
    path: str                           # the registry key
    value: str                          # the value's name, a number
    off: int
    normal: int | None                  # what Windows has itself; None: the value is not there
    allowed: tuple[int | None, ...]     # what the administrator's copy of the app may write
    user: bool = False                  # in the user's own part of the registry: no administrator
    service: str = ""                   # the service that should be gone after a restart
    programs: tuple[str, ...] = ()      # the programs that should be gone after a restart
    package: str = ""                   # the package's family name: off removes it for this user
    ends: str = ""                      # a program that Windows starts all the same: a task ends it after the sign-in
    power: tuple[str, str] = ("", "")   # a value of the active power plan: its part and its setting. It counts at once
    next_game: bool = False             # Windows reads it when a game starts, so it needs no restart

    @property
    def at_once(self) -> bool:
        """Whether a change counts without a restart of Windows."""
        return self.next_game or bool(self.power[0])


def _service(key: str, name: str, loss: str, service: str, normal: int) -> Setting:
    return Setting(key, name, loss, rf"{SERVICES}\{service}", "Start", DISABLED, normal, (2, 3, DISABLED), service=service)


SETTINGS = (
    # Not the policy AllowNewsAndInterests: Windows guards its key with the driver UCPD (20-12-2026). The other two
    # programs are in packages of their own, and only this package calls them.
    Setting("widgets", "Widgets and their news", "no news and weather on the taskbar", "", "", 0, 1, (0, 1), user=True,
            package="MicrosoftWindows.Client.WebExperience_cw5n1h2txyewy",
            programs=("widgetservice.exe", "widgetboard.exe", "widgets.exe", "microsoftstartfeedprovider.exe")),
    Setting("phone", "Phone link", "you cannot continue here what you did on your phone",
            r"Software\Microsoft\Windows\CurrentVersion\CrossDeviceResume\Configuration", "IsResumeAllowed", 0, 1,
            (None, 0, 1), user=True, programs=("crossdeviceresume.exe",), ends="CrossDeviceResume.exe"),
    _service("ai", "Windows AI Components", "no Recall, Click to Do or other AI of Windows", "WSAIFabricSvc", 2),
    _service("location", "Location", "no place for apps, automatic time zone or Find my device", "lfsvc", 3),
    _service("inventory", "Compatibility inventory", "Windows makes no list of your programs", "InventorySvc", 2),
    # The board cannot sleep: its firmware has no sleep state, and the button then does nothing (22-12-2026). Windows'
    # settings page offers Shut down for the power button, not for the sleep button.
    Setting("powerbutton", "Sleep on the power button", "the button shuts the board down", "", POWER_BUTTON, SHUT_DOWN, SLEEP,
            (0, SLEEP, 2, SHUT_DOWN, 4), power=(BUTTONS, POWER_BUTTON)),
    # Windows turned it on again by itself at the sign-in after a new GPU driver (Windows on BC-250, 23-12-2026)
    Setting("gamebar", "Game Bar recording", "no recordings or clips of your games with Game Bar", r"System\GameConfigStore",
            "GameDVR_Enabled", 0, 1, (None, 0, 1), user=True, next_game=True),
    # Not SysMain: without it Windows does not compress memory. A series of Cyberpunk 2077 on Windows on BC-250 was not
    # faster, and used 0.8 GB more memory and more of the swap file (20-12-2026).
)
BY_KEY = {setting.key: setting for setting in SETTINGS}
