# Development Guide

## Local Environment

Use the provided Anaconda environment:

```powershell
C:\Anaconda\Scripts\conda.exe env create -f environment.yml
C:\Anaconda\Scripts\conda.exe activate tw-stocks-app
```

Use the Python 3.12 environment defined in `environment.yml` for the most stable Windows desktop runtime.

## Launching the App

```powershell
python run_app.py
```

If interactive Plotly panels are unavailable, install the Qt web view module:

```powershell
conda install -n tw-stocks-app -c conda-forge pyside6-webengine
```

## Running Tests

```powershell
pytest
```

## Packaging

Windows:

```powershell
./scripts/build_windows.ps1
```

The clickable executable is:

```text
dist\tw-stocks-app.exe
```

Windows installer:

```powershell
./scripts/build_installer_windows.ps1
```

Installer output:

```text
dist\installer\tw-stocks-warrior-setup.exe
```

Installer behavior:

- Creates a desktop shortcut named `台股戰士`
- Creates a Start Menu entry named `台股戰士`
- Registers the application for uninstall through Windows

Ubuntu:

```bash
./scripts/build_linux.sh
```

## Coding Rules

- Write code comments in English.
- Add docstrings for public classes and functions.
- Keep domain objects framework-agnostic.
- Prefer contract-driven changes when extending features.

## Fallback Behavior

- If online market-data access fails, the app tries local CSV fixtures.
- If `PySide6-WebEngine` is unavailable, the UI falls back to a plain HTML text widget.
- If `torch` is unavailable, the neural forecast option raises a user-facing dependency message.

## Runtime Logs

- Packaged and development runs both write rotating logs to `%LOCALAPPDATA%\TWStocksDesktopApp\logs\app.log`.
- Keep the log file when diagnosing startup failures, chart rendering issues, or packaged-build regressions.
