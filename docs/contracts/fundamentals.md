# Fundamentals Contract

## Purpose

Defines the company snapshot and financial-summary payload used by the fundamentals window.

## Method Contract

- `FundamentalsService.get_snapshot(symbol) -> FundamentalsSnapshot`

## Output Contract

- Snapshot fields:
  - `symbol`
  - `name`
  - `market`
  - `currency`
  - `sector`
  - `industry`
  - `website`
  - `description`
  - `market_cap`
  - `pe_ratio`
  - `price_to_book`
- Financial summaries:
  - recent income statement rows
  - recent balance-sheet rows
  - recent cash-flow rows

## Missing Data Behavior

- Missing fields must be returned as `None` or empty tables.
- The UI must render a human-readable unavailable state instead of crashing.
