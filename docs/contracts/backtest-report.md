# Backtest Report Contract

## Purpose

Defines the output structure used by the backtest engine and UI.

## Input Contract

- Method: `BacktestService.run(frame, strategy, config)`
- `frame` must include `Close`
- `strategy` must be a compiled strategy
- `config` must define dates, capital, and cost model

## Cost Model

- Commission defaults to `0.1425%`
- Sell tax defaults:
  - stock: `0.3%`
  - ETF: `0.1%`
- Slippage is applied on both buy and sell executions

## Output Contract

- `BacktestReport.metrics`
  - `roi`
  - `net_income`
  - `ending_equity`
  - `cagr`
  - `max_drawdown`
  - `sharpe_ratio`
  - `win_rate`
  - `profit_factor`
  - `number_of_trades`
- `BacktestReport.trades`
  - one entry per fill with date, action, price, quantity, fee, tax, cash_after
- `BacktestReport.equity_curve`
  - one entry per bar with timestamp and total equity

## End-of-Period Behavior

- If `force_close_on_end` is true, the engine must liquidate any open long position at the last available close.
