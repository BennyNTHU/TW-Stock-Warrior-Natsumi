"""
#=============================================================================
#  TW Stocks Desktop App test_forecasting_service.py - forecasting pipeline tests.
#
#  Purpose
#  -------
#    - Verify feature generation and statistical forecast output.
#    - Protect walk-forward evaluation and prediction payload contracts.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Unit tests for the forecast service.
#
#  Notes for Future Developers
#  ---------------------------
#    - The neural model is intentionally not mandatory for baseline CI coverage.
#=============================================================================
"""

from __future__ import annotations

from pathlib import Path

from stocks_app.infrastructure.forecasting import WalkForwardForecastService
from stocks_app.infrastructure.indicators import PandasIndicatorService
from stocks_app.infrastructure.market_data import CachedYFinanceMarketDataProvider


def test_statistical_forecast_produces_points_and_metrics(workspace_root) -> None:
    """Ensure the statistical model returns forecast points and metrics."""

    service = WalkForwardForecastService(
        CachedYFinanceMarketDataProvider(Path(workspace_root)),
        PandasIndicatorService(),
    )
    bundle = service.predict("2330", 5, "statistical")
    assert len(bundle.points) == 5
    assert set(bundle.metrics) == {"mae", "rmse", "mape", "directional_accuracy"}
    assert "walk-forward" in bundle.interpretation
