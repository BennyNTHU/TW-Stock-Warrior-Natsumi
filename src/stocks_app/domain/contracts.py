"""
#=============================================================================
#  TW Stocks Desktop App contracts.py - abstract service contracts.
#
#  Purpose
#  -------
#    - Define boundary interfaces for architecture layering.
#    - Keep application and presentation code decoupled from implementations.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - SOLID-aligned contracts for the desktop refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - Presentation and application layers should depend on these contracts.
#=============================================================================
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime

import pandas as pd

from .models import (
    BacktestConfig,
    BacktestReport,
    CompiledStrategy,
    ForecastBundle,
    FundamentalsSnapshot,
    IndicatorSpec,
)


class MarketDataProvider(ABC):
    """Define the interface for historical market-data providers."""

    @abstractmethod
    def fetch_history(
        self,
        symbol: str,
        start: date | datetime,
        end: date | datetime,
        interval: str = "1d",
    ) -> pd.DataFrame:
        """Fetch and return normalized OHLCV history for a symbol."""


class IndicatorService(ABC):
    """Define the interface for technical-indicator computation services."""

    @abstractmethod
    def compute(
        self,
        frame: pd.DataFrame,
        indicator_spec: IndicatorSpec | list[IndicatorSpec],
    ) -> pd.DataFrame:
        """Compute requested indicators and return an enriched frame."""


class StrategyCompiler(ABC):
    """Define the interface for visual-rule compilation services."""

    @abstractmethod
    def compile(self, rule_tree: dict) -> CompiledStrategy:
        """Validate and compile a rule tree into an executable strategy."""


class BacktestService(ABC):
    """Define the interface for backtest execution services."""

    @abstractmethod
    def run(
        self,
        frame: pd.DataFrame,
        strategy: CompiledStrategy,
        config: BacktestConfig,
    ) -> BacktestReport:
        """Run a backtest on a prepared market-data frame."""


class ForecastService(ABC):
    """Define the interface for forecasting services."""

    @abstractmethod
    def predict(self, symbol: str, horizon: int, model_family: str) -> ForecastBundle:
        """Train and return a forecast bundle for the requested symbol."""


class FundamentalsService(ABC):
    """Define the interface for fundamentals providers."""

    @abstractmethod
    def get_snapshot(self, symbol: str) -> FundamentalsSnapshot:
        """Return fundamentals and financial statements for a symbol."""
