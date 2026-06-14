#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo ""
echo "  🐾  Context Monster — Linux Installer"
echo "  ======================================="
echo ""

# Clean up any existing venv to avoid pipx/uv conflicts on reinstall
VENV_DIR="${HOME}/.local/pipx/venvs/context-monster"
if [ -d "$VENV_DIR" ]; then
  echo "  [·] Removing existing venv to ensure clean install..."
  rm -rf "$VENV_DIR"
fi

echo "  [1/3] Installing system dependencies..."
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y python3 python3-tk pipx
elif command -v dnf >/dev/null 2>&1; then
  sudo dnf install -y python3 python3-tkinter pipx
elif command -v pacman >/dev/null 2>&1; then
  sudo pacman -S --needed python tk python-pipx
else
  echo "  ⚠️  No supported package manager found. Trying pip fallback..."
fi

echo "  [2/3] Configuring pipx PATH..."
python3 -m pipx ensurepath

echo "  [3/3] Installing context-monster..."
python3 -m pipx install "$ROOT_DIR" --force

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
