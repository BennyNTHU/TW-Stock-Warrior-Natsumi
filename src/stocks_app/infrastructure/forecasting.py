"""
#=============================================================================
#  TW Stocks Desktop App forecasting.py - statistical and neural forecasting.
#
#  Purpose
#  -------
#    - Train price-forecast models using walk-forward evaluation.
#    - Produce forecast points, confidence intervals, and interpretations.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Forecasting engine for the notebook refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - The neural model is optional and requires PyTorch at runtime.
#=============================================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from stocks_app.domain.constants import DEFAULT_FORECAST_HORIZONS, DEFAULT_TIMEZONE
from stocks_app.domain.contracts import ForecastService
from stocks_app.domain.exceptions import ForecastingError, OptionalDependencyError
from stocks_app.domain.models import ForecastBundle, ForecastPoint, IndicatorSpec
from stocks_app.infrastructure.indicators import PandasIndicatorService
from stocks_app.infrastructure.market_data import CachedYFinanceMarketDataProvider


@dataclass(slots=True)
class FeatureBundle:
    """Store supervised-learning matrices generated from price history.

    Args:
        features: Feature matrix.
        target: One-step-ahead close target.
        feature_columns: Ordered feature names.
        history: Indicator-enriched source history.
    """

    features: pd.DataFrame
    target: pd.Series
    feature_columns: list[str]
    history: pd.DataFrame


class WalkForwardForecastService(ForecastService):
    """Forecast future close prices using statistical or neural models."""

    def __init__(
        self,
        market_data_provider: CachedYFinanceMarketDataProvider,
        indicator_service: PandasIndicatorService | None = None,
    ) -> None:
        """Initialize the forecast service.

        Args:
            market_data_provider: Market-data provider used for training history.
            indicator_service: Optional indicator engine.
        """

        self.market_data_provider = market_data_provider
        self.indicator_service = indicator_service or PandasIndicatorService()

    def predict(self, symbol: str, horizon: int, model_family: str) -> ForecastBundle:
        """Train and return a forecast bundle for a symbol.

        Args:
            symbol: User-entered symbol.
            horizon: Forecast horizon in trading days.
            model_family: `statistical` or `neural`.

        Returns:
            A `ForecastBundle` containing forecast points and evaluation metrics.
        """

        if horizon not in DEFAULT_FORECAST_HORIZONS:
            raise ForecastingError(f"Unsupported forecast horizon: {horizon}")
        end = pd.Timestamp.now(tz=DEFAULT_TIMEZONE).normalize()
        start = end - pd.DateOffset(years=5)
        history = self.market_data_provider.fetch_history(symbol, start=start, end=end)
        prepared = self._prepare_features(history)
        if len(prepared.features) < 80:
            raise ForecastingError("Not enough historical rows to train the forecast models.")
        if model_family == "statistical":
            metrics, residuals = self._evaluate_walk_forward(prepared, model_family="statistical")
            points = self._forecast_future(symbol, prepared, horizon, model_family="statistical", residuals=residuals)
        elif model_family == "neural":
            metrics, residuals = self._evaluate_walk_forward(prepared, model_family="neural")
            points = self._forecast_future(symbol, prepared, horizon, model_family="neural", residuals=residuals)
        else:
            raise ForecastingError(f"Unsupported model family: {model_family}")
        interpretation = self._build_interpretation(symbol, model_family, horizon, metrics, residuals)
        return ForecastBundle(
            symbol=symbol,
            model_family=model_family,
            horizon=horizon,
            points=points,
            metrics=metrics,
            interpretation=interpretation,
        )

    def _prepare_features(self, history: pd.DataFrame) -> FeatureBundle:
        """Create lagged features and one-step targets from history."""

        enriched = self.indicator_service.compute(
            history,
            [
                IndicatorSpec("macd"),
                IndicatorSpec("rsi"),
                IndicatorSpec("kdj"),
                IndicatorSpec("dmi"),
                IndicatorSpec("ema", {"window": 20}),
                IndicatorSpec("sma", {"window": 20}),
            ],
        )
        dataset = enriched.copy()
        for lag in range(5):
            dataset[f"price(-{lag})"] = dataset["Close"].shift(lag)
            dataset[f"vol(-{lag})"] = dataset["Volume"].shift(lag)
        dataset["Price(+1)"] = dataset["Close"].shift(-1)
        dataset["direction"] = (dataset["Price(+1)"] > dataset["Close"]).astype(int)
        feature_columns = [
            column
            for column in dataset.columns
            if column.startswith("price(-")
            or column.startswith("vol(-")
            or column in {"macd", "macd_signal", "macd_histogram", "rsi", "kd_k", "kd_d", "kd_j", "dmi_plus", "dmi_minus", "adx", "ema_20", "sma_20"}
        ]
        supervised = dataset[feature_columns + ["Price(+1)"]].dropna().copy()
        return FeatureBundle(
            features=supervised[feature_columns],
            target=supervised["Price(+1)"],
            feature_columns=feature_columns,
            history=dataset,
        )

    def _evaluate_walk_forward(self, bundle: FeatureBundle, model_family: str) -> tuple[dict[str, float], list[float]]:
        """Evaluate a model family using expanding-window walk-forward logic."""

        features = bundle.features.reset_index(drop=True)
        target = bundle.target.reset_index(drop=True)
        min_train = max(40, int(len(features) * 0.55))
        evaluation_start = max(min_train, len(features) - 48)
        predictions: list[float] = []
        actuals: list[float] = []
        residuals: list[float] = []
        direction_hits: list[int] = []
        for idx in range(evaluation_start, len(features)):
            x_train = features.iloc[:idx]
            y_train = target.iloc[:idx]
            x_test = features.iloc[[idx]]
            y_test = float(target.iloc[idx])
            model = self._fit_model(x_train, y_train, model_family)
            prediction = float(model.predict(x_test)[0])
            predictions.append(prediction)
            actuals.append(y_test)
            residuals.append(y_test - prediction)
            prior_close = float(features.iloc[idx]["price(-0)"])
            predicted_direction = int(prediction > prior_close)
            actual_direction = int(y_test > prior_close)
            direction_hits.append(int(predicted_direction == actual_direction))
        mae = float(mean_absolute_error(actuals, predictions))
        rmse = float(np.sqrt(mean_squared_error(actuals, predictions)))
        mape = float(np.mean(np.abs((np.array(actuals) - np.array(predictions)) / np.maximum(np.abs(actuals), 1e-9))) * 100)
        directional_accuracy = float(np.mean(direction_hits)) if direction_hits else 0.0
        metrics = {
            "mae": mae,
            "rmse": rmse,
            "mape": mape,
            "directional_accuracy": directional_accuracy,
        }
        return metrics, residuals

    def _fit_model(self, x_train: pd.DataFrame, y_train: pd.Series, model_family: str) -> Any:
        """Fit and return the requested model family."""

        if model_family == "statistical":
            return Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "rf",
                        RandomForestRegressor(
                            n_estimators=80,
                            max_depth=10,
                            random_state=42,
                            n_jobs=1,
                        ),
                    ),
                ]
            ).fit(x_train, y_train)
        return self._fit_torch_model(x_train, y_train)

    def _fit_torch_model(self, x_train: pd.DataFrame, y_train: pd.Series) -> Any:
        """Fit a small MLP with PyTorch and return a predictor wrapper."""

        try:
            import torch
            from torch import nn
        except Exception as exc:  # pragma: no cover - depends on optional package
            raise OptionalDependencyError("PyTorch is required for the neural forecasting model.") from exc

        scaler = StandardScaler().fit(x_train)
        x_scaled = scaler.transform(x_train).astype(np.float32)
        y_scaled = y_train.to_numpy(dtype=np.float32).reshape(-1, 1)
        model = nn.Sequential(
            nn.Linear(x_scaled.shape[1], 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )
        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        loss_fn = nn.MSELoss()
        x_tensor = torch.tensor(x_scaled, dtype=torch.float32)
        y_tensor = torch.tensor(y_scaled, dtype=torch.float32)
        model.train()
        for _ in range(120):
            optimizer.zero_grad()
            prediction = model(x_tensor)
            loss = loss_fn(prediction, y_tensor)
            loss.backward()
            optimizer.step()

        class TorchPredictor:
            """Wrap a fitted PyTorch model with a scikit-like `predict` method."""

            def __init__(self, fitted_model: Any, fitted_scaler: StandardScaler) -> None:
                """Initialize the predictor wrapper."""

                self.fitted_model = fitted_model
                self.fitted_scaler = fitted_scaler

            def predict(self, features: pd.DataFrame) -> np.ndarray:
                """Predict close prices for a feature matrix."""

                self.fitted_model.eval()
                with torch.no_grad():
                    scaled = self.fitted_scaler.transform(features).astype(np.float32)
                    tensor = torch.tensor(scaled, dtype=torch.float32)
                    values = self.fitted_model(tensor).cpu().numpy().reshape(-1)
                return values

        return TorchPredictor(model, scaler)

    def _forecast_future(
        self,
        symbol: str,
        bundle: FeatureBundle,
        horizon: int,
        model_family: str,
        residuals: list[float],
    ) -> list[ForecastPoint]:
        """Forecast future close prices recursively for a given horizon."""

        model = self._fit_model(bundle.features, bundle.target, model_family)
        forecast_history = bundle.history.copy()
        points: list[ForecastPoint] = []
        lower_quantile = np.quantile(residuals, 0.1) if residuals else 0.0
        upper_quantile = np.quantile(residuals, 0.9) if residuals else 0.0
        last_timestamp = forecast_history.index.max()
        for step in range(horizon):
            feature_row = self._build_latest_feature_row(forecast_history, bundle.feature_columns)
            predicted_close = float(model.predict(feature_row)[0])
            next_timestamp = self._next_business_timestamp(last_timestamp)
            new_row = forecast_history.iloc[-1].copy()
            new_row.name = next_timestamp
            new_row["Open"] = forecast_history.iloc[-1]["Close"]
            new_row["High"] = max(new_row["Open"], predicted_close)
            new_row["Low"] = min(new_row["Open"], predicted_close)
            new_row["Close"] = predicted_close
            new_row["Volume"] = forecast_history.iloc[-5:]["Volume"].mean()
            forecast_history = pd.concat([forecast_history, pd.DataFrame([new_row])])
            forecast_history = self._prepare_features(forecast_history).history
            points.append(
                ForecastPoint(
                    timestamp=next_timestamp.to_pydatetime(),
                    predicted_close=predicted_close,
                    lower_bound=predicted_close + float(lower_quantile),
                    upper_bound=predicted_close + float(upper_quantile),
                )
            )
            last_timestamp = next_timestamp
        return points

    def _build_latest_feature_row(self, history: pd.DataFrame, feature_columns: list[str]) -> pd.DataFrame:
        """Build the most recent feature row used for recursive forecasting."""

        prepared = self._prepare_features(history)
        latest = prepared.features.iloc[[-1]].copy()
        return latest[feature_columns]

    def _next_business_timestamp(self, last_timestamp: pd.Timestamp) -> pd.Timestamp:
        """Return the next business-day timestamp in the Taiwan timezone."""

        next_day = last_timestamp + pd.tseries.offsets.BDay()
        if next_day.tz is None:
            return next_day.tz_localize(DEFAULT_TIMEZONE)
        return next_day.tz_convert(DEFAULT_TIMEZONE)

    def _build_interpretation(
        self,
        symbol: str,
        model_family: str,
        horizon: int,
        metrics: dict[str, float],
        residuals: list[float],
    ) -> str:
        """Build a concise statistical interpretation for the UI."""

        residual_scale = float(np.std(residuals)) if residuals else 0.0
        confidence = "higher" if metrics["directional_accuracy"] >= 0.55 else "limited"
        return (
            f"The {model_family} model for {symbol} was evaluated with walk-forward splits over recent history. "
            f"Its MAE is {metrics['mae']:.2f}, RMSE is {metrics['rmse']:.2f}, and directional accuracy is {metrics['directional_accuracy']:.2%}. "
            f"For the next {horizon} trading days, the residual spread is about {residual_scale:.2f}, so the prediction bands should be interpreted as uncertainty ranges rather than precise targets. "
            f"Current confidence is {confidence}, and the forecast should be combined with risk controls and scenario analysis."
        )
