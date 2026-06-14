#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo ""
echo "  🐾  Context Monster — macOS Installer"
echo "  ======================================="
echo ""

# Clean up any existing venv to avoid pipx/uv conflicts on reinstall
VENV_DIR="${HOME}/.local/pipx/venvs/context-monster"
if [ -d "$VENV_DIR" ]; then
  echo "  [·] Removing existing venv to ensure clean install..."
  rm -rf "$VENV_DIR"
fi

if command -v brew >/dev/null 2>&1; then
  echo "  [1/3] Installing dependencies via Homebrew..."
  brew install pipx python-tk@3.14
  PIPX_BIN="$(brew --prefix)/bin/pipx"
  PYTHON_BIN="$(brew --prefix python@3.14)/bin/python3.14"
  echo "  [2/3] Configuring pipx PATH..."
  "$PIPX_BIN" ensurepath
  echo "  [3/3] Installing context-monster..."
  "$PIPX_BIN" install "$ROOT_DIR" --force --python "$PYTHON_BIN"
else
  echo "  [1/3] Installing pipx..."
  python3 -m pip install --user pipx
  echo "  [2/3] Configuring pipx PATH..."
  python3 -m pipx ensurepath
  echo "  [3/3] Installing context-monster..."
  python3 -m pipx install "$ROOT_DIR" --force
fi

echo ""
echo "  ✅  Installation complete!"
echo ""
echo "  To start Context Monster, run:"
echo ""
echo "      context-monster run"
echo ""
echo "  (You may need to restart your terminal for PATH changes to take effect.)"
echo ""

exit 0
