"""
#=============================================================================
#  TW Stocks Desktop App test_indicator_service.py - indicator engine tests.
#
#  Purpose
#  -------
#    - Verify indicator columns and warm-up behavior.
#    - Guard core technical-analysis calculations used by the app.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Unit tests for the pandas indicator service.
#
#  Notes for Future Developers
#  ---------------------------
#    - Add contract-oriented assertions when new indicators are introduced.
#=============================================================================
"""

from __future__ import annotations

from stocks_app.domain.models import IndicatorSpec
from stocks_app.infrastructure.indicators import PandasIndicatorService


def test_indicator_service_adds_expected_columns(synthetic_history) -> None:
    """Ensure the indicator engine appends notebook and v1 indicator columns."""

    service = PandasIndicatorService()
    enriched = service.compute(
        synthetic_history,
        [
            IndicatorSpec("macd"),
            IndicatorSpec("rsi", {"window": 14}),
            IndicatorSpec("kdj", {"window": 9}),
            IndicatorSpec("dmi", {"window": 14}),
            IndicatorSpec("atr", {"window": 14}),
            IndicatorSpec("obv"),
            IndicatorSpec("ema", {"window": 20}),
            IndicatorSpec("sma", {"window": 20}),
            IndicatorSpec("bollinger", {"window": 20}),
        ],
    )
    for column in [
        "macd",
        "macd_signal",
        "macd_histogram",
        "rsi",
        "kd_k",
        "kd_d",
        "kd_j",
        "dmi_plus",
        "dmi_minus",
        "adx",
        "atr_14",
        "obv",
        "ema_20",
        "sma_20",
        "bb_upper_20",
        "bb_lower_20",
    ]:
        assert column in enriched.columns


def test_indicator_service_preserves_nan_warmup(synthetic_history) -> None:
    """Ensure warm-up windows remain NaN instead of being filled."""

    service = PandasIndicatorService()
    enriched = service.compute(synthetic_history.head(10), [IndicatorSpec("sma", {"window": 20})])
    assert enriched["sma_20"].isna().all()
