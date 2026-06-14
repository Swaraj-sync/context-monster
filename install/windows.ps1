$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot

Write-Host ""
Write-Host "  🐾  Context Monster — Windows Installer"
Write-Host "  ========================================="
Write-Host ""

# Clean up any existing venv to avoid pipx/uv conflicts on reinstall
$VenvDir = "$env:USERPROFILE\.local\pipx\venvs\context-monster"
if (Test-Path $VenvDir) {
  Write-Host "  [·] Removing existing venv to ensure clean install..."
  Remove-Item -Recurse -Force $VenvDir
}

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
  Write-Host "  [1/3] Installing Python via winget..."
  winget install --id Python.Python.3.13 -e
} else {
  Write-Host "  [1/3] Python already installed ✓"
}

Write-Host "  [2/3] Installing and configuring pipx..."
py -m pip install --user pipx
py -m pipx ensurepath

Write-Host "  [3/3] Installing context-monster..."
py -m pipx install $RootDir --force

Write-Host ""
Write-Host "  ✅  Installation complete!"
Write-Host ""
Write-Host "  To start Context Monster, run:"
Write-Host ""
Write-Host "      context-monster run"
Write-Host ""
Write-Host "  (You may need to restart your terminal for PATH changes to take effect.)"
Write-Host ""

exit 0
