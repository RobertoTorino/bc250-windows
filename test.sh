#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Runs every test suite in the repo (core, tools, the development apps in dev/, the portal and each app with a tests/
# folder), offscreen.
# Extra arguments go to pytest, e.g. ./test.sh -k profile  or  ./test.sh -x -vv
#
# System: the portal and the apps are tested on the system the suite is made for (SYSTEM: windows). Core, tools and
# dev/ run on Linux too. NEXUS_SYSTEM=windows picks the portal and the apps by hand.
#
# Interpreter: $PYTHON if set, else the venv for this OS. A venv only runs on the OS that made it, so a checkout
# used from both Linux and Windows keeps one per OS: .venv-linux/ and .venv-windows/ (a plain .venv/ works too).
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-}
if [[ -z "$PY" ]]; then
    case "$(uname -s)" in
        MINGW*|MSYS*|CYGWIN*) candidates=(.venv-windows/Scripts/python.exe .venv/Scripts/python.exe) ;;
        *)                    candidates=(.venv-linux/bin/python .venv/bin/python) ;;
    esac
    for candidate in "${candidates[@]}"; do
        [[ -x "$candidate" ]] && PY="$PWD/$candidate" && break
    done
fi
if [[ -z "$PY" ]]; then
    echo "No venv for this OS. Create one, on Linux:" >&2
    echo "  python3 -m venv .venv-linux && .venv-linux/bin/python -m pip install -r requirements-dev.txt" >&2
    echo "or on Windows (Git Bash):" >&2
    echo "  py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt" >&2
    exit 1
fi

case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) system=${NEXUS_SYSTEM:-windows} ;;
    *)                    system=${NEXUS_SYSTEM:-linux} ;;
esac
suite_system=$(tr -d '[:space:]' < SYSTEM)

export QT_QPA_PLATFORM=offscreen
export PYTHONDONTWRITEBYTECODE=1
# A test that hangs (a dialog waiting for a click, owner 20-11-2026: one ran for 15 minutes without a word) prints where
# it is stuck after 2 minutes and ends the run, failed. The slowest test takes seconds.
HANG_LIMIT=(-o faulthandler_timeout=120 -o faulthandler_exit_on_timeout=true)
# The files of a test that passed go when it ends: pytest keeps those of its last three runs otherwise, in /tmp, which
# Bazzite keeps in memory (owner, 20-11-2026: gigabytes of them left the computer short of memory).
NO_LEFTOVERS=(-o tmp_path_retention_policy=failed)
rc=0
dirs=(core tools dev/*)
if [[ "$suite_system" == "$system" ]]; then
    dirs+=(portal apps/*)
else
    echo "== portal and apps: made for $suite_system, left out on $system (NEXUS_SYSTEM=$suite_system ./test.sh runs them)"
fi
for dir in "${dirs[@]}"; do
    [[ -d "$dir/tests" ]] || continue
    echo "== $dir"
    (cd "$dir" && "$PY" -m pytest -q -p no:cacheprovider "${HANG_LIMIT[@]}" "${NO_LEFTOVERS[@]}" tests "$@") || rc=1
done
exit $rc
