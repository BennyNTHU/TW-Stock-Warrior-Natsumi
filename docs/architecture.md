# Architecture Overview

## Layered Design

The project follows a layered design that keeps presentation concerns separate from domain logic and infrastructure details.

- `presentation`
  - Native `PySide6` widgets and windows
  - No direct HTTP or model-training logic
- `application`
  - Orchestrates market data, indicators, backtests, forecasts, and fundamentals
  - Provides a small facade for the UI
- `domain`
  - Contracts, constants, data models, and exceptions
  - No UI or provider-specific imports
- `infrastructure`
  - yfinance adapter
  - local cache and CSV fallback
  - indicator engine
  - strategy compiler
  - backtest engine
  - forecast engine
  - chart rendering
  - fundamentals access

## Dependency Rule

- `presentation -> application -> domain`
- `presentation -> domain`
- `application -> infrastructure -> domain`
- `domain` must not import `application`, `presentation`, or infrastructure code

## Runtime Flow

1. The user enters a symbol in the desktop app.
2. The application facade requests recent history from the market-data provider.
3. The provider resolves the symbol, checks cache, tries local CSV fallback, and then uses yfinance if needed.
4. The indicator engine enriches the history frame.
5. The UI renders overview and technical charts from Plotly HTML.
6. The backtest tab compiles visual rules into a safe AST and runs the long-only engine.
7. The forecast tab trains a statistical or neural model with walk-forward evaluation and returns prediction bands.
8. The fundamentals tab loads company information and financial summaries when available.

## Design Notes

- CSV fallback exists so the app still works in network-restricted environments.
- The strategy compiler avoids `eval` and only accepts supported operators.
- Forecasting uses expanding-window evaluation to correct the notebook's random split issue.
- Optional dependencies such as `PySide6-WebEngine` and `torch` are isolated behind feature-specific code paths.
