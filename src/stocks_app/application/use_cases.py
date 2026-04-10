"""
#=============================================================================
#  TW Stocks Desktop App use_cases.py - application facade and UI-facing flows.
#
#  Purpose
#  -------
#    - Orchestrate market-data, indicators, backtests, forecasts, and fundamentals.
#    - Provide a small, testable API for the presentation layer.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - UI-facing orchestration for the notebook refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep this layer thin and focused on composition rather than heavy logic.
#=============================================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import logging

import pandas as pd

from stocks_app.app_paths import get_bundle_root, get_cache_root
from stocks_app.domain.constants import DEFAULT_HISTORY_MONTHS, DEFAULT_INITIAL_CAPITAL
from stocks_app.domain.models import BacktestConfig, ForecastBundle, FundamentalsSnapshot, IndicatorSpec, QuoteSnapshot
from stocks_app.infrastructure.backtesting import LongOnlyBacktestService
from stocks_app.infrastructure.charts import PlotlyChartBuilder
from stocks_app.infrastructure.forecasting import WalkForwardForecastService
from stocks_app.infrastructure.fundamentals import HybridFundamentalsService
from stocks_app.infrastructure.indicators import PandasIndicatorService
from stocks_app.infrastructure.market_data import CachedYFinanceMarketDataProvider
from stocks_app.infrastructure.strategy import RuleTreeCompiler
from stocks_app.infrastructure.symbol_resolver import TaiwanSymbolResolver


@dataclass(slots=True)
class OverviewPayload:
    """Represent the overview data required by the main dashboard.

    Args:
        history: Recent market history.
        quote: Latest quote summary.
        overview_chart_html: Candlestick chart HTML.
    """

    history: pd.DataFrame
    quote: QuoteSnapshot
    overview_chart_html: str


class StocksAppFacade:
    """Expose UI-friendly application use cases for the desktop app."""

    def __init__(self, workspace_root: str) -> None:
        """Initialize the facade and wire infrastructure dependencies.

        Args:
            workspace_root: Repository root used for local cache and CSV fallback.
        """

        self.logger = logging.getLogger(__name__)
        bundle_root = get_bundle_root()
        cache_root = get_cache_root()
        resolved_root = str(bundle_root if bundle_root.exists() else workspace_root)
        self.market_data = CachedYFinanceMarketDataProvider(workspace_root=resolved_root, cache_root=cache_root / "market")
        self.indicators = PandasIndicatorService()
        self.compiler = RuleTreeCompiler()
        self.backtester = LongOnlyBacktestService(self.compiler)
        self.forecaster = WalkForwardForecastService(self.market_data, self.indicators)
        self.fundamentals = HybridFundamentalsService()
        self.charts = PlotlyChartBuilder()
        self.symbol_resolver = TaiwanSymbolResolver()
        self.logger.info(
            "Facade initialized | bundle_root=%s | cache_root=%s | workspace_root=%s",
            bundle_root,
            cache_root,
            workspace_root,
        )

    def load_overview(self, symbol: str, months: int = DEFAULT_HISTORY_MONTHS, overlays: list[str] | None = None) -> OverviewPayload:
        """Load the overview payload for the main dashboard.

        Args:
            symbol: User-entered symbol.
            months: Trailing history window shown in the chart.
            overlays: Optional overlay columns to draw on the price panel.

        Returns:
            A dashboard-friendly overview payload.
        """

        self.logger.info("Loading overview | symbol=%s | months=%s | overlays=%s", symbol, months, overlays)
        history = self.market_data.fetch_recent_history(symbol, months=months)
        history = self.indicators.compute(history, [IndicatorSpec("ema", {"window": 20})])
        quote = self._build_quote_snapshot(symbol, history)
        selected_overlays = overlays if overlays is not None else ["ema_20"]
        chart_html = self.charts.candlestick_html(history, overlays=[name for name in selected_overlays if name in history.columns])
        return OverviewPayload(history=history, quote=quote, overview_chart_html=chart_html)

    def load_technical_analysis(self, symbol: str, months: int = 6, overlays: list[str] | None = None) -> tuple[pd.DataFrame, str]:
        """Load indicator-enriched history and chart HTML.

        Args:
            symbol: User-entered symbol.
            months: Number of trailing months to display.
            overlays: Optional overlay columns for the candlestick panel.

        Returns:
            A tuple containing the enriched frame and chart HTML.
        """

        self.logger.info("Loading technical analysis | symbol=%s | months=%s | overlays=%s", symbol, months, overlays)
        end = pd.Timestamp.now(tz="Asia/Taipei").normalize()
        start = end - pd.DateOffset(months=months)
        history = self.market_data.fetch_history(symbol, start=start, end=end)
        enriched = self.indicators.compute(
            history,
            [
                IndicatorSpec("ema", {"window": 20}),
                IndicatorSpec("sma", {"window": 20}),
                IndicatorSpec("bollinger", {"window": 20}),
                IndicatorSpec("macd"),
                IndicatorSpec("rsi", {"window": 14}),
                IndicatorSpec("kdj", {"window": 9}),
                IndicatorSpec("dmi", {"window": 14}),
                IndicatorSpec("atr", {"window": 14}),
                IndicatorSpec("obv"),
            ],
        )
        if overlays:
            selected = {"ema_20", "sma_20", "bb_upper_20", "bb_lower_20"} & set(overlays)
            for overlay in ["ema_20", "sma_20", "bb_upper_20", "bb_lower_20"]:
                if overlay not in selected and overlay in enriched.columns:
                    enriched = enriched.drop(columns=[overlay])
        return enriched, self.charts.technical_html(enriched)

    def run_backtest(
        self,
        symbol: str,
        rule_tree: dict,
        start_date: date,
        end_date: date,
        initial_capital: float = DEFAULT_INITIAL_CAPITAL,
        asset_type: str | None = None,
    ):
        """Run a backtest for a symbol using a visual rule tree.

        Args:
            symbol: User-entered symbol.
            rule_tree: Strategy tree with buy and sell roots.
            start_date: Inclusive backtest start date.
            end_date: Inclusive backtest end date.
            initial_capital: Starting cash balance.
            asset_type: Optional override for cost assumptions.

        Returns:
            A `BacktestReport` object.
        """

        self.logger.info(
            "Running backtest | symbol=%s | start=%s | end=%s | initial_capital=%s | asset_type=%s",
            symbol,
            start_date,
            end_date,
            initial_capital,
            asset_type,
        )
        history, _ = self.load_technical_analysis(symbol, months=12)
        resolved = self.symbol_resolver.resolve(symbol)
        compiled = self.compiler.compile(rule_tree)
        config = BacktestConfig(
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            asset_type=(asset_type or resolved.asset_type),  # type: ignore[arg-type]
        )
        return self.backtester.run(history, compiled, config)

    def run_forecast(self, symbol: str, horizon: int, model_family: str) -> tuple[ForecastBundle, str]:
        """Run a forecast request and return both the bundle and chart HTML.

        Args:
            symbol: User-entered symbol.
            horizon: Forecast horizon in trading days.
            model_family: Requested model family.

        Returns:
            A tuple containing the forecast bundle and chart HTML.
        """

        self.logger.info("Running forecast | symbol=%s | horizon=%s | model_family=%s", symbol, horizon, model_family)
        bundle = self.forecaster.predict(symbol, horizon, model_family)
        history = self.market_data.fetch_recent_history(symbol, months=DEFAULT_HISTORY_MONTHS)
        return bundle, self.charts.forecast_html(history, bundle)

    def load_fundamentals(self, symbol: str) -> FundamentalsSnapshot:
        """Load a fundamentals snapshot for a symbol.

        Args:
            symbol: User-entered symbol.

        Returns:
            A fundamentals snapshot.
        """

        self.logger.info("Loading fundamentals | symbol=%s", symbol)
        return self.fundamentals.get_snapshot(symbol)

    def _build_quote_snapshot(self, symbol: str, history: pd.DataFrame) -> QuoteSnapshot:
        """Build a quote snapshot from recent market history."""

        latest = history.iloc[-1]
        prior = history.iloc[-2] if len(history) > 1 else latest
        change = float(latest["Close"] - prior["Close"])
        change_pct = float(change / prior["Close"]) if float(prior["Close"]) else 0.0
        return QuoteSnapshot(
            symbol=self.symbol_resolver.resolve(symbol).primary,
            last_close=float(latest["Close"]),
            change=change,
            change_pct=change_pct,
            volume=float(latest["Volume"]),
            timestamp=history.index[-1].to_pydatetime(),
        )
