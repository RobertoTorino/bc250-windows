#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Records the portal's video tour again from this checkout (tools/portal_tour.py), e.g. after a change to the
# portal's window. Takes a few minutes; nothing is shown on screen and nothing outside the output file is touched.
#
#   tools/record-tour.sh [OUT.mp4] [--music FILE | --no-music] [--no-voice] [--wiki | --wiki-only]
#                        [--size 1080p|1440p|2160p]
#
# --wiki also writes the copy on the wiki's Portal Tour page (docs/videos/portal-tour.mp4 and its poster).
# --wiki-only writes only that copy and its poster, nothing in Videos: the release's one video (Nexus Release Tool).
# --size 2160p renders the tour at 3840 x 2160 for YouTube (about four times the time); the file is then named
# ...-2160p.mp4 unless OUT says otherwise.
#
# Sound: the portal's intro sound and welcome, then tools/sounds/the_quiet_engine_remix.ogg (made with generative AI
# tools), faded out over the last two seconds. A voice reads the captions out (Nexus TTS's speech engine, set up
# once in Nexus TTS). --no-voice records without it. With the voice, recording takes about five minutes.
# Default output: <tag prefix>portal-tour-v<portal version>.mp4 in your Videos folder, the one Windows knows (an
# earlier file of that name is replaced). Runs in Git Bash, as Nexus Release Tool's command line runs it.
# Interpreter: $PYTHON if set, else the checkout's .venv-windows. Needs ffmpeg with libx264.
set -euo pipefail
if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
    sed -n '3,19p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
fi
SUITE=$(cd "$(dirname "$0")/.." && pwd -P)       # the suite: the repository
cd "$SUITE"                                      # the repository: the venvs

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

size=""                                          # the --size in the arguments, when not the default
wiki_only=false
for ((i = 1; i <= $#; i++)); do
    if [[ "${!i}" == --size && $i -lt $# ]]; then
        j=$((i + 1))
        [[ "${!j}" == 1080p ]] || size=-${!j}
    fi
    [[ "${!i}" == --wiki-only ]] && wiki_only=true
done
prefix=$(tr -d '[:space:]' < "$SUITE/TAG_PREFIX")
videos=$("$PY" -c "import sys; sys.path[:0] = ['tools']; import tour_frames; print(tour_frames.videos_folder().as_posix())" \
         | tr -d '\r')                           # your Videos folder, as Windows knows it
out=$videos/${prefix}portal-tour-v$(tr -d '[:space:]' < "$SUITE/portal/VERSION")$size.mp4
if [[ $# -gt 0 && "$1" != -* ]]; then
    out=$1
    shift
fi
if $wiki_only; then
    echo "Recording the portal tour for the wiki's Portal Tour page (a few minutes)..."
else
    mkdir -p "$(dirname "$out")"
    echo "Recording the portal tour into $out (a few minutes)..."
fi
# Qt's notes about the offscreen platform (no raise, no keyboard grab) are left out.
"$PY" "$SUITE/tools/portal_tour.py" "$out" "$@" 2> >(grep -v -e "does not support" -e "propagateSizeHints" >&2)
if $wiki_only; then
    echo "Done: $(basename "$SUITE")/docs/videos/portal-tour.mp4, the wiki's copy in this checkout."
    echo "Nothing is stored in your own Videos folder."
else
    echo "Done: $out"
fi
