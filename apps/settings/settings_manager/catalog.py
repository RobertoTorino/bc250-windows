# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings the app knows. Each is one value of the registry, a package of Windows that is there (1) or not (0), a
value of the active power plan, or that plan itself. What starts with Windows is found on the PC (startup.py).
A setting is off when the value is *off*, and on with any other. To add one, add it here and in the wiki's table, with
what else stops working. Only what can cost performance belongs here (owner, 31-12-2026)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

SERVICES = r"SYSTEM\CurrentControlSet\Services"
DISABLED = 4                            # a service's Start: 2 starts with Windows, 3 when something asks for it
BUTTONS = "4f971e89-eebd-4455-a8de-9e59040e7347"    # the power plan's part "Power buttons and lid"
POWER_BUTTON = "7648efa3-dd9c-4e3e-b566-50f929386280"   # its "Power button action"
BALANCED, HIGH_PERFORMANCE, POWER_SAVER, ULTIMATE = (uuid.UUID(plan).int for plan in (      # Windows' own plans
    "381b4222-f694-41f0-9685-ff5bb260df2e", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
    "a1841308-3541-4fab-bc81-f71556f20b4a", "e9a42b02-d5df-448d-aa00-03f14749eb61"))
PAGES = WINDOWS, GAMING, STARTUP = ("Windows", "Gaming", "Startup")
# The tasks of Windows that collect data, turned off on Windows on BC-250 on 25-12-2026
DATA_TASKS = tuple(rf"\Microsoft\Windows\{task}" for task in (
    r"Customer Experience Improvement Program\Consolidator", r"Customer Experience Improvement Program\UsbCeip",
    r"Application Experience\Microsoft Compatibility Appraiser Exp", r"Device Information\Device",
    r"Device Information\Device User", r"Feedback\Siuf\DmClient", r"Feedback\Siuf\DmClientOnScenarioDownload",
    r"Flighting\FeatureConfig\BootstrapUsageDataReporting", r"Flighting\FeatureConfig\GovernedFeatureUsageProcessing",
    r"Flighting\FeatureConfig\UsageDataFlushing", r"Flighting\FeatureConfig\UsageDataReceiver",
    r"Flighting\FeatureConfig\UsageDataReporting", r"DiskDiagnostic\Microsoft-Windows-DiskDiagnosticDataCollector",
    r"Autochk\Proxy", r"PI\Sqm-Tasks", r"Sustainability\SustainabilityTelemetry"))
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
    no_restart: bool = False            # it counts without a restart: at once, at the next game or the next sign-in
    page: str = WINDOWS
    missing: int | None = None          # what a value that is not there means
    plan: bool = False                  # the active power plan itself, as the number of its GUID
    hypervisor: bool = False            # whether Windows starts its hypervisor, in its start options
    everyone: bool = False              # a package that goes for every user, with its services: an administrator
    store: str = ""                     # its page in the Microsoft Store: Windows itself may have no copy to put back
    links: tuple[str, ...] = ()         # links that Windows would ask a program for once the package is gone
    tasks: tuple[str, ...] = ()         # tasks of Windows that go off with the service
    startup: str = ""                   # an entry that starts with Windows: "run", or "app" for one of the Store
    updater: str = ""                   # a program's updater (startup.py)

    @property
    def at_once(self) -> bool:
        """Whether a change counts without a restart of Windows."""
        return self.no_restart or bool(self.power[0])

    def fits(self, value: object) -> bool:
        """Whether *value* may be written, also when it comes from a file."""
        return value in self.allowed or (self.plan and isinstance(value, int) and 0 < value < 1 << 128)

    @property
    def needs_administrator(self) -> bool:
        return not self.user or bool(self.ends)


def _service(key: str, name: str, loss: str, service: str, normal: int, tasks: tuple[str, ...] = ()) -> Setting:
    return Setting(key, name, loss, rf"{SERVICES}\{service}", "Start", DISABLED, normal, (2, 3, DISABLED), service=service,
                   tasks=tasks)


SETTINGS = (
    # Not the policy AllowNewsAndInterests: Windows guards its key with the driver UCPD (20-12-2026). The other two
    # programs are in packages of their own, and only this package calls them.
    Setting("widgets", "Widgets and their news", "no news and weather on the taskbar", "", "", 0, 1, (0, 1), user=True,
            package="MicrosoftWindows.Client.WebExperience_cw5n1h2txyewy",
            programs=("widgetservice.exe", "widgetboard.exe", "widgets.exe", "microsoftstartfeedprovider.exe")),
    Setting("phone", "Phone link", "you cannot continue here what you did on your phone",
            r"Software\Microsoft\Windows\CurrentVersion\CrossDeviceResume\Configuration", "IsResumeAllowed", 0, 1,
            (None, 0, 1), user=True, programs=("crossdeviceresume.exe",), ends="CrossDeviceResume.exe"),
    _service("ai", "Windows AI Components", "no Recall, Click to Do or other AI features of Windows", "WSAIFabricSvc", 2),
    _service("location", "Location", "no location for apps, automatic time zone or Find my device", "lfsvc", 3),
    _service("inventory", "Compatibility inventory", "Windows makes no list of your programs", "InventorySvc", 2),
    _service("search", "Windows Search", "finding files takes longer", "WSearch", 2),
    _service("telemetry", "Diagnostic data", "Windows sends Microsoft less data about this PC", "DiagTrack", 2, DATA_TASKS),
    Setting("effects", "Visual effects", "no see-through taskbar",
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 0, 1, (None, 0, 1),
            user=True, no_restart=True),
    # The board cannot sleep: its firmware has no sleep state, and the button then does nothing (22-12-2026). Windows'
    # settings page offers Shut down for the power button, not for the sleep button.
    Setting("powerbutton", "Sleep on the power button", "the button shuts the board down", "", POWER_BUTTON, SHUT_DOWN, SLEEP,
            (0, SLEEP, 2, SHUT_DOWN, 4), power=(BUTTONS, POWER_BUTTON), page=GAMING),
    Setting("plan", "Power saving", "the High performance plan, which uses more power", "", "", HIGH_PERFORMANCE, BALANCED,
            (BALANCED, HIGH_PERFORMANCE, POWER_SAVER, ULTIMATE), user=True, plan=True, no_restart=True, page=GAMING),
    # Only an administrator may read Windows' start options, so the app keeps what it wrote there
    Setting("hypervisor", "Virtualization", "WSL and virtual machines do not work", "", "", 0, 1, (0, 1), hypervisor=True,
            programs=("hypervisor",), page=GAMING),
    Setting("integrity", "Memory integrity", "less protection against bad drivers",
            r"SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled", 0, 1,
            (None, 0, 1), missing=0, page=GAMING),
    Setting("gamebarapp", "Game Bar", "Game Bar is removed", "", "", 0, 1, (0, 1), user=True, no_restart=True, page=GAMING,
            package="Microsoft.XboxGamingOverlay_8wekyb3d8bbwe", store="9NZKPSTSNW4P",
            programs=("gamebar.exe", "gamebarftserver.exe"), links=("ms-gamebar", "ms-gamebarservices", "ms-gamingoverlay")),
    # Windows turned it on again by itself at the sign-in after a new GPU driver (Windows on BC-250, 23-12-2026)
    Setting("gamebar", "Game Bar recording", "no recordings or clips of your games with Game Bar", r"System\GameConfigStore",
            "GameDVR_Enabled", 0, 1, (None, 0, 1), user=True, no_restart=True, page=GAMING),
    Setting("gamingservices", "Gaming Services", "no games from the XBOX app or Game Pass", "", "", 0, 1, (0, 1),
            package="Microsoft.GamingServices_8wekyb3d8bbwe", everyone=True, store="9MWPM2CQNLHN", page=GAMING,
            programs=("gamingservices", "gamingservicesnet", "gamingservices.exe", "gamingservicesnet.exe")),
    # Not SysMain: without it Windows does not compress memory. A series of Cyberpunk 2077 on Windows on BC-250 was not
    # faster, and used 0.8 GB more memory and more of the swap file (20-12-2026).
)
BY_KEY = {setting.key: setting for setting in SETTINGS}
