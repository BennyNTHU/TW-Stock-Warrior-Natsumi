#=============================================================================
#  TW Stocks Desktop App build_windows.ps1 - Windows packaging helper.
#
#  Purpose
#  -------
#    - Build a Windows desktop distribution with PyInstaller.
#=============================================================================

$ErrorActionPreference = "Stop"

Write-Host "Building TW Stocks Desktop App for Windows..."
python -m PyInstaller --version | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller is not installed in the active environment."
}

python -m PyInstaller `
  --noconfirm `
  --clean `
  tw_stocks_app.spec

if (Test-Path "dist\\tw-stocks-app") {
    Remove-Item -LiteralPath "dist\\tw-stocks-app" -Recurse -Force
}

Write-Host "Build completed: dist\\tw-stocks-app.exe"
