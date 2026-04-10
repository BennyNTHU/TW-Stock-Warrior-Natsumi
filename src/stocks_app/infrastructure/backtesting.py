"""
#=============================================================================
#  TW Stocks Desktop App backtesting.py - portfolio backtesting implementation.
#
#  Purpose
#  -------
#    - Execute long-only daily-bar backtests with realistic cost assumptions.
#    - Produce metrics, trade logs, and equity curves for the desktop app.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Backtesting engine for the notebook refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - Current execution model uses full-allocation trades and close-price fills.
#=============================================================================
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pandas as pd

from stocks_app.domain.constants import DEFAULT_TIMEZONE
from stocks_app.domain.contracts import BacktestService
from stocks_app.domain.models import BacktestConfig, BacktestReport, CompiledStrategy, EquityPoint, TradeRecord
from stocks_app.infrastructure.strategy import RuleTreeCompiler


class LongOnlyBacktestService(BacktestService):
    """Run a long-only daily-bar backtest over an indicator-enriched frame."""

    def __init__(self, compiler: RuleTreeCompiler | None = None) -> None:
        """Initialize the backtest service.

        Args:
            compiler: Optional strategy compiler used for evaluation.
        """

        self.compiler = compiler or RuleTreeCompiler()

    def run(
        self,
        frame: pd.DataFrame,
        strategy: CompiledStrategy,
        config: BacktestConfig,
    ) -> BacktestReport:
        """Run a backtest and return a structured report.

        Args:
            frame: Indicator-enriched market-data frame.
            strategy: Compiled buy and sell rules.
            config: Backtest configuration.

        Returns:
            A structured `BacktestReport`.
        """

        scoped = self._clip_frame(frame, config.start_date, config.end_date)
        cash = float(config.initial_capital)
        shares = 0
        trades: list[TradeRecord] = []
        equity_curve: list[EquityPoint] = []
        buy_dates: list[pd.Timestamp] = []
        sell_dates: list[pd.Timestamp] = []
        round_trip_pnls: list[float] = []
        entry_cost = 0.0
        for idx, (timestamp, row) in enumerate(scoped.iterrows()):
            action = self.compiler.evaluate(strategy, scoped, idx)
            close_price = float(row["Close"])
            if action == 1 and shares == 0:
                execution_price = close_price * (1 + config.slippage_rate)
                quantity = int(cash // (execution_price * (1 + config.commission_rate)))
                if quantity > 0:
                    gross = execution_price * quantity
                    fee = gross * config.commission_rate
                    cash -= gross + fee
                    shares = quantity
                    entry_cost = gross + fee
                    trades.append(
                        TradeRecord(
                            timestamp=timestamp.to_pydatetime(),
                            action="BUY",
                            price=execution_price,
                            quantity=quantity,
                            fee=fee,
                            tax=0.0,
                            cash_after=cash,
                        )
                    )
                    buy_dates.append(timestamp)
            elif action == -1 and shares > 0:
                pnl = self._sell_position(timestamp, close_price, shares, cash, config)
                cash = pnl["cash"]
                round_trip_pnls.append(cash - config.initial_capital if not sell_dates else pnl["net_proceeds"] - entry_cost)
                trades.append(pnl["trade"])
                sell_dates.append(timestamp)
                shares = 0
                entry_cost = 0.0
            equity_curve.append(EquityPoint(timestamp=timestamp.to_pydatetime(), equity=cash + shares * close_price))
        if shares > 0 and config.force_close_on_end and not scoped.empty:
            last_timestamp = scoped.index[-1]
            last_close = float(scoped.iloc[-1]["Close"])
            pnl = self._sell_position(last_timestamp, last_close, shares, cash, config)
            cash = pnl["cash"]
            trades.append(pnl["trade"])
            sell_dates.append(last_timestamp)
            equity_curve[-1] = replace(equity_curve[-1], equity=cash)
            shares = 0
        metrics = self._compute_metrics(config.initial_capital, cash, equity_curve, trades)
        return BacktestReport(
            metrics=metrics,
            trades=trades,
            equity_curve=equity_curve,
            buy_dates=[stamp.to_pydatetime() for stamp in buy_dates],
            sell_dates=[stamp.to_pydatetime() for stamp in sell_dates],
        )

    def _clip_frame(self, frame: pd.DataFrame, start: object, end: object) -> pd.DataFrame:
        """Clip a frame to an inclusive date range."""

        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        if start_ts.tzinfo is None:
            start_ts = start_ts.tz_localize(DEFAULT_TIMEZONE)
        if end_ts.tzinfo is None:
            end_ts = end_ts.tz_localize(DEFAULT_TIMEZONE)
        return frame.loc[(frame.index >= start_ts) & (frame.index <= end_ts)].copy()

    def _sell_position(self, timestamp: pd.Timestamp, close_price: float, shares: int, cash: float, config: BacktestConfig) -> dict[str, object]:
        """Sell an existing long position and return the updated cash state."""

        execution_price = close_price * (1 - config.slippage_rate)
        gross = execution_price * shares
        fee = gross * config.commission_rate
        tax_rate = config.sell_tax_rate_etf if config.asset_type == "etf" else config.sell_tax_rate_stock
        tax = gross * tax_rate
        net_proceeds = gross - fee - tax
        cash += net_proceeds
        return {
            "cash": cash,
            "net_proceeds": net_proceeds,
            "trade": TradeRecord(
                timestamp=timestamp.to_pydatetime(),
                action="SELL",
                price=execution_price,
                quantity=shares,
                fee=fee,
                tax=tax,
                cash_after=cash,
            ),
        }

    def _compute_metrics(
        self,
        initial_capital: float,
        ending_equity: float,
        equity_curve: list[EquityPoint],
        trades: list[TradeRecord],
    ) -> dict[str, float]:
        """Compute summary metrics from equity and trade data."""

        equity_values = np.array([point.equity for point in equity_curve], dtype=float)
        roi = (ending_equity - initial_capital) / initial_capital if initial_capital else 0.0
        net_income = ending_equity - initial_capital
        if len(equity_values) > 1:
            daily_returns = pd.Series(equity_values).pct_change().dropna()
            sharpe = 0.0 if daily_returns.std(ddof=0) == 0 else float((daily_returns.mean() / daily_returns.std(ddof=0)) * math.sqrt(252))
            peak = np.maximum.accumulate(equity_values)
            drawdown = np.divide(equity_values - peak, peak, out=np.zeros_like(equity_values), where=peak != 0)
            max_drawdown = float(drawdown.min())
            days = max(len(equity_curve), 1)
            cagr = float((ending_equity / initial_capital) ** (252 / days) - 1) if initial_capital > 0 and ending_equity > 0 else 0.0
        else:
            sharpe = 0.0
            max_drawdown = 0.0
            cagr = 0.0
        sell_trades = [trade for trade in trades if trade.action == "SELL"]
        paired_pnls: list[float] = []
        current_buy: TradeRecord | None = None
        for trade in trades:
            if trade.action == "BUY":
                current_buy = trade
            elif trade.action == "SELL" and current_buy is not None:
                entry = current_buy.price * current_buy.quantity + current_buy.fee
                exit_value = trade.price * trade.quantity - trade.fee - trade.tax
                paired_pnls.append(exit_value - entry)
                current_buy = None
        wins = [pnl for pnl in paired_pnls if pnl > 0]
        losses = [abs(pnl) for pnl in paired_pnls if pnl < 0]
        win_rate = float(len(wins) / len(paired_pnls)) if paired_pnls else 0.0
        profit_factor = float(sum(wins) / sum(losses)) if losses else float("inf") if wins else 0.0
        return {
            "roi": float(roi),
            "net_income": float(net_income),
            "ending_equity": float(ending_equity),
            "cagr": cagr,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe,
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "number_of_trades": float(len(sell_trades)),
        }
