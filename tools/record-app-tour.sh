#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Records the video tour of one app from this checkout (tools/app_tour.py): the same for every app, only the name
# changes. Nothing is shown on screen and nothing outside the output file is touched. The app reads this computer
# as it does when it starts, so watch the video before publishing it.
#
#   tools/record-app-tour.sh APP [OUT.mp4] [--package PACKAGE] [--seconds 40] [--music FILE | --no-music]
#                                           [--size 1080p|1440p|2160p]
#
# APP: its key in portal/apps.toml or its folder under apps/ (shadps4, xenia). --package says which program of an
# app with two. Music: tools/sounds/the_quiet_engine.mp3 (made with generative AI tools), faded out over the last
# two seconds. Default output: <tag prefix><app>-tour-v<its version>.mp4 in your Videos folder, the one Windows
# knows (an earlier file of that name is replaced; -2160p or -1440p before .mp4 with --size, which renders the tour
# at that size for YouTube). Runs in Git Bash, not as an administrator.
# Interpreter: $PYTHON if set, else the checkout's .venv-windows. Needs ffmpeg with libx264.
set -euo pipefail
if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
    sed -n '3,15p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
fi
SUITE=$(cd "$(dirname "$0")/.." && pwd -P)       # the suite: the repository
cd "$SUITE"                                      # the repository: the venvs and tools/app_tour.py

if [[ $# -lt 1 || "$1" == -* ]]; then
    echo "Usage: tools/record-app-tour.sh APP [OUT.mp4] [--package P] [--seconds S] [--music F | --no-music]" >&2
    exit 2
fi
PY=${PYTHON:-}
if [[ -z "$PY" && -x .venv-windows/Scripts/python.exe ]]; then
    PY="$PWD/.venv-windows/Scripts/python.exe"
fi
if [[ -z "$PY" ]]; then
    echo "No Windows venv in the checkout. Create it from the repository's root:" >&2
    echo "  py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt" >&2
    exit 1
fi
if ! command -v ffmpeg >/dev/null; then
    echo "ffmpeg is needed: winget install --id Gyan.FFmpeg" >&2
    exit 1
fi

echo "Recording the tour of $1..."
# Qt's notes about the offscreen platform (no raise, no keyboard grab) are left out.
"$PY" tools/app_tour.py "$@" 2> >(grep -v -e "does not support" -e "propagateSizeHints" >&2)
