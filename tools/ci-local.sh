#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Runs the jobs of the CI workflow (ci.yml) on this computer, as GitHub runs them on Windows (each job in a venv of
# its own on the Python its setup-python names, with only its own requirements): tools/ci_local.py. Before a push
# or a release, so "passes here, fails in CI" shows up here first. Run it from Git Bash.
#
#   tools/ci-local.sh                                      # the workflows this push starts on GitHub (--all: every one)
#   tools/ci-local.sh rules pytest/tools                   # jobs by name
#   tools/ci-local.sh --list                               # the jobs
#
# Needs the checkout's .venv-windows and the Python CI names (3.12: winget install --id Python.Python.3.12).
# The copy, the venvs, pip's downloads and the logs stay in %LOCALAPPDATA%\bc250-windows-ci-local.
set -euo pipefail
if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
    sed -n '3,12p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
fi
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
PY="$ROOT/.venv-windows/Scripts/python.exe"

die() { printf '\033[1;31mERROR:\033[0m %s\n' "$1" >&2; exit 1; }

[ -x "$PY" ] || die "No .venv-windows in $ROOT: py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt"
case " $* " in *" --list "*) ;; *)
    # What earlier runs and tests left behind goes first (venvs no run uses, old pytest folders):
    # tools/clean_caches.py. It never stops a run.
    "$PY" "$ROOT/tools/clean_caches.py" --quiet || true ;;
esac
exec "$PY" "$ROOT/tools/ci_local.py" "$@"
