# Market Data Contract

## Purpose

Defines the normalized OHLCV payload returned by market-data providers and the cache semantics shared by the application.

## Request Contract

- Method: `MarketDataProvider.fetch_history(symbol, start, end, interval='1d')`
- Input fields:
  - `symbol`: raw user input such as `2330`, `00715L`, or `^TWII`
  - `start`: date or datetime
  - `end`: date or datetime
  - `interval`: currently only `1d`

## Output Contract

- Return type: `pandas.DataFrame`
- Index:
  - timezone-aware `DatetimeIndex`
  - normalized to `Asia/Taipei`
  - ascending order
- Required columns:
  - `Open`
  - `High`
  - `Low`
  - `Close`
  - `Volume`
- Optional columns:
  - `Dividends`
  - `Stock Splits`
- Derived metadata returned alongside history when requested:
  - `resolved_symbol`
  - `source`
  - `cache_hit`

## Rules

- Price fields must be numeric and non-string.
- Duplicate timestamps must be removed by keeping the last record.
- Providers may fetch broader ranges internally, but returned frames must be clipped to `[start, end]`.
- Empty responses raise `DataUnavailableError`.

## Cache Semantics

- Cache key: `resolved_symbol + interval + start + end`
- Cache format: CSV plus JSON metadata
- Default TTL: 12 hours for history
- Cache misses may fall back to bundled CSV fixtures
