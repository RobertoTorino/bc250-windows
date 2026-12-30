# SPDX-License-Identifier: GPL-3.0-or-later
"""The app's settings."""

from __future__ import annotations

import json

from bc250_core.settings import SettingsStore

from .controls import AUTO, IDS

# Each half of a side-by-side frame is the lens on that side as one faces the camera (the Bazzite app, 23-10-2026:
# with the lens on the left seen from behind covered, the right half of a 2560x800 frame went dark).
VIEWS = {"both": "Whole frame", "left": "Left half: the lens on your left",
         "right": "Right half: the lens on your right"}
BANDWIDTH_NAMES = {"reduced": "Reduced: works on more USB controllers",
                   "full": "Full: every mode at every rate, if the USB controller allows it"}


class CameraSettings(SettingsStore):
    DEFAULTS = {"autoload": True,           # the window sends the firmware when the camera is plugged in
                "bandwidth": "reduced",     # loader.BANDWIDTHS: the video endpoint the firmware is sent with
                "mode": "",                 # the preview's mode, "<width>x<height>@<fps>"; "": the camera's default
                "view": "both",             # VIEWS: what the preview shows of a stereo mode
                "gray": False,              # the full screen in black and white
                "controls": ""}             # JSON {controls.IDS key: value or "auto"}: the user's picture settings

    def controls(self) -> dict[str, int | str]:
        """The picture settings the user changed. The camera's own values count for the others."""
        try:
            chosen = json.loads(self.get("controls") or "{}")
        except ValueError:
            return {}
        if not isinstance(chosen, dict):
            return {}
        return {key: value for key, value in chosen.items() if key in IDS and (type(value) is int or value == AUTO)}

    def set_controls(self, chosen: dict[str, int | str]) -> None:
        self.set("controls", json.dumps(chosen, sort_keys=True) if chosen else "")
