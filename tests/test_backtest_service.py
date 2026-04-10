"""
#=============================================================================
#  TW Stocks Desktop App test_backtest_service.py - backtesting engine tests.
#
#  Purpose
#  -------
#    - Verify trade execution, forced liquidation, and cost-model behavior.
#    - Protect backtest metrics required by the desktop app.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Unit tests for the long-only backtest engine.
#
#  Notes for Future Developers
#  ---------------------------
#    - These tests intentionally use deterministic indicator columns.
#=============================================================================
"""

from __future__ import annotations

from stocks_app.domain.models import BacktestConfig
from stocks_app.infrastructure.backtesting import LongOnlyBacktestService
from stocks_app.infrastructure.strategy import RuleTreeCompiler


def _build_strategy() -> dict:
    """Return a deterministic buy-low sell-high rule tree."""

    return {
        "buy": {
            "type": "group",
            "logic": "AND",
            "children": [
                {"type": "condition", "left": "signal", "operator": "==", "right": {"kind": "literal", "value": 1}},
            ],
        },
        "sell": {
            "type": "group",
            "logic": "AND",
            "children": [
                {"type": "condition", "left": "signal", "operator": "==", "right": {"kind": "literal", "value": -1}},
            ],
        },
    }


def test_backtest_runs_single_round_trip(synthetic_history) -> None:
    """Ensure one buy and one sell trade produce a valid report."""

    frame = synthetic_history.copy()
    frame["signal"] = 0
    frame.iloc[5, frame.columns.get_loc("signal")] = 1
    frame.iloc[20, frame.columns.get_loc("signal")] = -1
    compiler = RuleTreeCompiler()
    strategy = compiler.compile(_build_strategy())
    service = LongOnlyBacktestService(compiler)
    report = service.run(
        frame,
        strategy,
        BacktestConfig(
            start_date=frame.index[0],
            end_date=frame.index[-1],
            initial_capital=100_000,
        ),
    )
    assert len(report.trades) == 2
    assert report.trades[0].action == "BUY"
    assert report.trades[1].action == "SELL"
    assert "roi" in report.metrics


def test_backtest_forces_end_of_period_close(synthetic_history) -> None:
    """Ensure open positions are closed at the end when configured."""

    frame = synthetic_history.copy()
    frame["signal"] = 0
    frame.iloc[5, frame.columns.get_loc("signal")] = 1
    compiler = RuleTreeCompiler()
    strategy = compiler.compile(_build_strategy())
    service = LongOnlyBacktestService(compiler)
    report = service.run(
        frame,
        strategy,
        BacktestConfig(
            start_date=frame.index[0],
            end_date=frame.index[-1],
            initial_capital=100_000,
            force_close_on_end=True,
        ),
    )
    assert report.trades[-1].action == "SELL"
    assert report.metrics["number_of_trades"] == 1.0


def test_backtest_applies_etf_tax_profile(synthetic_history) -> None:
    """Ensure ETF tax assumptions are lower than stock sell tax."""

    frame = synthetic_history.copy()
    frame["signal"] = 0
    frame.iloc[5, frame.columns.get_loc("signal")] = 1
    frame.iloc[20, frame.columns.get_loc("signal")] = -1
    compiler = RuleTreeCompiler()
    strategy = compiler.compile(_build_strategy())
    service = LongOnlyBacktestService(compiler)
    stock_report = service.run(
        frame,
        strategy,
        BacktestConfig(start_date=frame.index[0], end_date=frame.index[-1], initial_capital=100_000, asset_type="stock"),
    )
    etf_report = service.run(
        frame,
        strategy,
        BacktestConfig(start_date=frame.index[0], end_date=frame.index[-1], initial_capital=100_000, asset_type="etf"),
    )
    assert stock_report.trades[-1].tax > etf_report.trades[-1].tax
