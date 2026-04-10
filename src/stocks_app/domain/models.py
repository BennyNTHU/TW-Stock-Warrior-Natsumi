"""
#=============================================================================
#  TW Stocks Desktop App models.py - typed entities for the stock application.
#
#  Purpose
#  -------
#    - Define immutable and structured data models shared across layers.
#    - Keep contracts explicit for UI, services, and tests.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Domain entities for market data, strategies, backtests, and forecasts.
#
#  Notes for Future Developers
#  ---------------------------
#    - Prefer extending these models instead of passing anonymous dictionaries.
#=============================================================================
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal


ScalarValue = float | int | bool | str | None
AssetType = Literal["stock", "etf", "index"]
ModelFamily = Literal["statistical", "neural"]


@dataclass(slots=True, frozen=True)
class MarketDataRequest:
    """Represent the market-data query arguments used to fetch price history.

    Args:
        symbol: User-entered stock, ETF, or index symbol.
        start: Start date for the history request.
        end: End date for the history request.
        interval: Bar interval. V1 supports daily bars only.
    """

    symbol: str
    start: date | datetime
    end: date | datetime
    interval: str = "1d"


@dataclass(slots=True, frozen=True)
class IndicatorSpec:
    """Describe an indicator computation request.

    Args:
        name: Indicator identifier such as `macd` or `rsi`.
        params: Optional indicator parameters.
    """

    name: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True, frozen=True)
class Operand:
    """Describe the right-hand side of a strategy condition.

    Args:
        kind: Operand type, either `literal` or `field`.
        value: Literal numeric value or referenced field name.
    """

    kind: Literal["literal", "field"]
    value: ScalarValue


@dataclass(slots=True, frozen=True)
class ConditionNode:
    """Represent one atomic strategy condition.

    Args:
        left: Left-hand side field name.
        operator: Comparison or crossover operator.
        right: Right-hand side operand.
    """

    left: str
    operator: str
    right: Operand


@dataclass(slots=True, frozen=True)
class GroupNode:
    """Represent a Boolean group of strategy nodes.

    Args:
        logic: Group operator, either `AND` or `OR`.
        children: Nested conditions or child groups.
    """

    logic: Literal["AND", "OR"]
    children: tuple["GroupNode | ConditionNode", ...]


@dataclass(slots=True, frozen=True)
class CompiledStrategy:
    """Wrap compiled buy and sell rule trees used by the backtest engine.

    Args:
        buy: Compiled buy rule tree.
        sell: Compiled sell rule tree.
        source_tree: Original validated input tree for traceability.
    """

    buy: GroupNode
    sell: GroupNode
    source_tree: dict[str, Any]


@dataclass(slots=True, frozen=True)
class BacktestConfig:
    """Configure one backtest run.

    Args:
        start_date: Inclusive start date.
        end_date: Inclusive end date.
        initial_capital: Starting cash balance.
        asset_type: Asset cost profile.
        commission_rate: Broker fee applied on both buy and sell.
        sell_tax_rate_stock: Stock sell-side transaction tax.
        sell_tax_rate_etf: ETF sell-side transaction tax.
        slippage_rate: Execution slippage applied to fills.
        force_close_on_end: Whether to liquidate open positions at the end.
    """

    start_date: date | datetime
    end_date: date | datetime
    initial_capital: float
    asset_type: AssetType = "stock"
    commission_rate: float = 0.001425
    sell_tax_rate_stock: float = 0.003
    sell_tax_rate_etf: float = 0.001
    slippage_rate: float = 0.0005
    force_close_on_end: bool = True


@dataclass(slots=True, frozen=True)
class TradeRecord:
    """Represent one executed trade fill.

    Args:
        timestamp: Fill timestamp.
        action: `BUY` or `SELL`.
        price: Executed unit price.
        quantity: Filled quantity.
        fee: Commission paid.
        tax: Sell-side tax paid.
        cash_after: Cash balance after the fill.
    """

    timestamp: datetime
    action: Literal["BUY", "SELL"]
    price: float
    quantity: int
    fee: float
    tax: float
    cash_after: float


@dataclass(slots=True, frozen=True)
class EquityPoint:
    """Represent one mark-to-market portfolio value sample.

    Args:
        timestamp: Timestamp for the equity observation.
        equity: Total equity at the close of the bar.
    """

    timestamp: datetime
    equity: float


@dataclass(slots=True, frozen=True)
class BacktestReport:
    """Return the outcome of a backtest run.

    Args:
        metrics: Summary performance metrics.
        trades: Executed trade records.
        equity_curve: Equity time series.
        buy_dates: Buy timestamps.
        sell_dates: Sell timestamps.
    """

    metrics: dict[str, float]
    trades: list[TradeRecord]
    equity_curve: list[EquityPoint]
    buy_dates: list[datetime]
    sell_dates: list[datetime]


@dataclass(slots=True, frozen=True)
class ForecastPoint:
    """Represent a single forecasted close price.

    Args:
        timestamp: Forecasted trading day.
        predicted_close: Point estimate for the close.
        lower_bound: Lower confidence bound.
        upper_bound: Upper confidence bound.
    """

    timestamp: datetime
    predicted_close: float
    lower_bound: float
    upper_bound: float


@dataclass(slots=True, frozen=True)
class ForecastBundle:
    """Return the output of a forecast request.

    Args:
        symbol: Resolved symbol used by the forecast engine.
        model_family: Forecast model family.
        horizon: Forecast horizon in trading days.
        points: Ordered forecast points.
        metrics: Walk-forward evaluation metrics.
        interpretation: Human-readable statistical interpretation.
    """

    symbol: str
    model_family: ModelFamily
    horizon: int
    points: list[ForecastPoint]
    metrics: dict[str, float]
    interpretation: str


@dataclass(slots=True, frozen=True)
class QuoteSnapshot:
    """Represent the latest quote summary shown in the overview tab.

    Args:
        symbol: Resolved symbol.
        last_close: Latest close price.
        change: Absolute change versus the prior close.
        change_pct: Relative change versus the prior close.
        volume: Latest volume.
        timestamp: Timestamp of the latest bar.
    """

    symbol: str
    last_close: float
    change: float
    change_pct: float
    volume: float
    timestamp: datetime


@dataclass(slots=True, frozen=True)
class FundamentalsSnapshot:
    """Represent company and financial-summary data for the fundamentals view.

    Args:
        symbol: Resolved symbol.
        name: Company name.
        market: Market or exchange label.
        currency: Reporting currency.
        sector: Sector label when available.
        industry: Industry label when available.
        website: Company website when available.
        description: Long company description.
        market_cap: Market capitalization.
        pe_ratio: Trailing or forward PE ratio.
        price_to_book: Price-to-book ratio.
        income_statement: Recent income-statement rows.
        balance_sheet: Recent balance-sheet rows.
        cash_flow: Recent cash-flow rows.
    """

    symbol: str
    name: str | None = None
    market: str | None = None
    currency: str | None = None
    sector: str | None = None
    industry: str | None = None
    website: str | None = None
    description: str | None = None
    market_cap: float | None = None
    pe_ratio: float | None = None
    price_to_book: float | None = None
    income_statement: list[dict[str, Any]] = field(default_factory=list)
    balance_sheet: list[dict[str, Any]] = field(default_factory=list)
    cash_flow: list[dict[str, Any]] = field(default_factory=list)
