# Indicator Engine Contract

## Purpose

Specifies how the indicator engine accepts price history and how indicator columns are named.

## Input Contract

- Method: `IndicatorService.compute(frame, indicator_spec)`
- `frame` must satisfy the market-data contract.
- `indicator_spec` may be a single specification or a list of specifications.

## Output Contract

- Return type: `pandas.DataFrame`
- The returned frame includes original OHLCV columns plus requested indicator columns.

## Supported Indicators

- `sma`
- `ema`
- `bollinger`
- `macd`
- `rsi`
- `kdj`
- `dmi`
- `adx`
- `atr`
- `obv`

## Naming Contract

- `sma_20`
- `ema_20`
- `bb_mid_20`
- `bb_upper_20`
- `bb_lower_20`
- `macd`
- `macd_signal`
- `macd_histogram`
- `rsi_14`
- `kd_k`
- `kd_d`
- `kd_j`
- `dmi_plus`
- `dmi_minus`
- `adx`
- `atr_14`
- `obv`

## Null Handling

- Warm-up periods must remain `NaN`.
- The engine must never forward-fill indicator warm-up gaps.
- Inputs with fewer rows than an indicator window return the columns with all `NaN`.
