# Forecasting Contract

## Purpose

Defines the expected output for statistical and neural-network forecasting.

## Model Families

- `statistical`
- `neural`

## Method Contract

- `ForecastService.predict(symbol, horizon, model_family) -> ForecastBundle`

## Output Contract

- `ForecastBundle.points`
  - ordered forecast points
  - each point contains `date`, `predicted_close`, `lower_bound`, `upper_bound`
- `ForecastBundle.metrics`
  - `mae`
  - `rmse`
  - `mape`
  - `directional_accuracy`
- `ForecastBundle.interpretation`
  - short statistical summary
  - limitations
  - confidence context
- `ForecastBundle.model_family`
  - `statistical` or `neural`

## Evaluation Rules

- Evaluation must use time-series walk-forward logic.
- Confidence bands are derived from out-of-sample residual quantiles.
- Forecast horizons supported in v1:
  - `5`
  - `10`
  - `20`
  - `30`
