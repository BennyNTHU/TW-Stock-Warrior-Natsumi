#=============================================================================
#  TW Stocks Desktop App build_installer_windows.ps1 - Windows installer build helper.
#
#  Purpose
#  -------
#    - Generate the Windows application icon and packaged executable.
#    - Compile an Inno Setup installer with shortcuts and uninstall support.
#=============================================================================

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = "C:\Anaconda\envs\tw-stocks-app\python.exe"
$isccPath = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"

if (-not (Test-Path $pythonExe)) {
    throw "Expected Python environment not found at $pythonExe"
}

if (-not (Test-Path $isccPath)) {
    throw "Inno Setup compiler not found at $isccPath"
}

Write-Host "Generating Windows icon..."
& $pythonExe "$projectRoot\scripts\build_icon.py" "$projectRoot\assets\icons\appimage.png" "$projectRoot\assets\icons\tw-stocks-app.ico"
if ($LASTEXITCODE -ne 0) {
    throw "Icon generation failed."
}

Write-Host "Building packaged application..."
& $pythonExe -m PyInstaller --noconfirm --clean "$projectRoot\tw_stocks_app.spec"
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
}

Write-Host "Compiling installer..."
& $isccPath "$projectRoot\installer\windows\tw_stocks_app_installer.iss"
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup build failed."
}

Write-Host "Installer completed: $projectRoot\dist\installer\tw-stocks-warrior-setup.exe"
