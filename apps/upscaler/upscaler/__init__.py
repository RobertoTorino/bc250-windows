# SPDX-License-Identifier: GPL-3.0-or-later
"""PyQt6 front-end that installs HelixSR (the FSR/DLSS hybrid upscaler) into games on an AMD BC-250 running Windows."""

APP_NAME = "Win Upscaler Manager"
APP_ID = "win-upscaler"
EXE_NAME = "Win-Upscaler-Manager"     # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.1.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402
from bc250_core.platform import app_data, suite_config  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
WINDOW_ICON_PATH = LOGO_PATH
DISPLAY_NAME = f"{APP_NAME} {__version__}"
# The app lives in the BC250 Windows Suite repository; its releases are tagged win-upscaler-v<x.y.z> there.
SUITE_URL = "https://github.com/RobertoTorino/bc250-windows"
REPO_URL = f"{SUITE_URL}/tree/main/apps/upscaler"
HELIXSR_URL = "https://github.com/lonewolf0622/HelixSR"
HELIXSR_RELEASES_URL = f"{HELIXSR_URL}/releases"

# Per-user data in the suite's own folders (workspace rule 53): the imported HelixSR payload, the downloads and the
# setup's Python and shader compiler in %LOCALAPPDATA%\bc250-windows-suite\win-upscaler, so updating or removing the
# app keeps them; the list of deployments in %APPDATA%\bc250-windows-suite\win-upscaler.
DATA_HOME = app_data(APP_ID)
PAYLOAD_DIR = DATA_HOME / "payload"
DEPLOYMENTS_FILE = suite_config(SUITE) / APP_ID / "deployments.json"

# Settings in %APPDATA%\bc250-windows-suite\win-upscaler.ini.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-upscaler-v",
               settings_org=SUITE, settings_ini=True)


def plain_tooltip(text: str) -> str:
    """Tooltip for text that comes from outside the app (paths, file contents).

    Qt renders a tooltip as HTML when it looks like HTML, so such text is escaped and shown in a
    paragraph that keeps its line breaks: it can never inject markup, links or images."""
    import html
    return f"<p style='white-space:pre-wrap; margin:0;'>{html.escape(text)}</p>"


def window_title(part: str) -> str:
    """Title of a secondary window. Qt appends " — <display name>" itself."""
    return part
