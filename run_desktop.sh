#!/usr/bin/env sh
# SORT Desktop launcher (Linux / macOS). First run creates .venv-desktop.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv-desktop/bin/python ]; then
  echo "Setting up SORT Desktop (first run only, needs internet)..."
  python3 -m venv .venv-desktop || exit 1
  .venv-desktop/bin/python -m pip install --upgrade pip
  .venv-desktop/bin/python -m pip install -r requirements-desktop.txt || { rm -rf .venv-desktop; exit 1; }
fi
exec .venv-desktop/bin/python -m sort_desktop "$@"
