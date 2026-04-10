![台股戰士](assets/icons/appimage.png)

[使用者說明書](docs/user-guide.html)

# TW Stocks Desktop App

This repository refactors the original `stock.ipynb` notebook into a layered Python desktop application for Taiwan stocks, ETFs, and the TAIEX use case.

## Highlights

- Native `PySide6` desktop app with a styled multi-tab workflow.
- Runtime market-data fetch with local cache instead of CSV-first processing.
- Technical analysis with candlestick charts and multiple indicators.
- Visual rule-based backtesting with ROI, net income, drawdown, Sharpe ratio, and trade logs.
- Statistical and neural-network forecasting with walk-forward evaluation and statistical interpretation.
- Contracts, tests, build scripts, and Anaconda environment files included.

## Project Structure

- `src/stocks_app/`
  - `application/`: application-level facades and use cases.
  - `domain/`: contracts, entities, and shared constants.
  - `infrastructure/`: data providers, cache, indicators, backtesting, forecasting, and charts.
  - `presentation/`: `PySide6` desktop user interface.
- `docs/contracts/`: architecture contracts for every core subsystem.
- `tests/`: unit tests, integration-style fixture tests, and GUI smoke tests.
- `scripts/`: build helpers for Windows and Ubuntu.

## Quick Start

### 1. Create the Conda Environment

```powershell
C:\Anaconda\Scripts\conda.exe env create -f environment.yml
C:\Anaconda\Scripts\conda.exe activate tw-stocks-app
```

The project currently targets the Python 3.12 conda environment because that combination is the most reliable for `PySide6` and `PySide6-WebEngine` on Windows.

### 2. Launch the Desktop App

```powershell
python run_app.py
```

If the app opens but the chart panels show a WebEngine dependency message, install:

```powershell
conda install -n tw-stocks-app -c conda-forge pyside6-webengine
```

### 3. Run the Test Suite

```powershell
pytest
```

### 4. Build a Clickable Windows App

```powershell
./scripts/build_windows.ps1
```

After packaging, double-click:

```text
dist\tw-stocks-app.exe
```

Runtime logs are written to:

```text
%LOCALAPPDATA%\TWStocksDesktopApp\logs\app.log
```

### 5. Build a Windows Installer

```powershell
./scripts/build_installer_windows.ps1
```

The installer output is:

```text
dist\installer\tw-stocks-warrior-setup.exe
```

The installer creates:

- A desktop shortcut named `台股戰士`
- A Start Menu entry named `台股戰士`
- A standard uninstall entry for removing the app

## Default Behavior

- Enter a Taiwan stock symbol such as `2330`, an ETF such as `00715L`, or an index such as `^TWII`.
- The overview tab loads basic company data and a three-month candlestick chart.
- The technical analysis tab overlays indicators onto price history.
- The backtest tab allows buy and sell logic built from visual rule rows and Boolean joins.
- The forecast tab supports a random-forest statistical model and a small MLP model.
- The fundamentals tab opens a dedicated window when company data is available.

## Notes

- The original notebook remains in the repository only as a historical reference.
- The application prefers online market data and falls back to local CSV fixtures where possible.
- Some features use optional dependencies. If `PySide6`, `torch`, or `PySide6-WebEngine` are not available, the app degrades gracefully and tests skip optional coverage.
- The packaged Windows build is emitted as a single `dist\tw-stocks-app.exe` launcher.
