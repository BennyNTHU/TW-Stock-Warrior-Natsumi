#!/usr/bin/env bash
#=============================================================================
#  TW Stocks Desktop App build_linux.sh - Linux packaging helper.
#
#  Purpose
#  -------
#    - Build a Linux desktop distribution with PyInstaller.
#=============================================================================

set -euo pipefail

echo "Building TW Stocks Desktop App for Linux..."
if ! command -v pyinstaller >/dev/null 2>&1; then
  echo "PyInstaller is not installed in the active environment." >&2
  exit 1
fi

pyinstaller \
  --noconfirm \
  --clean \
  --name tw-stocks-app \
  --windowed \
  --paths src \
  src/stocks_app/__main__.py
