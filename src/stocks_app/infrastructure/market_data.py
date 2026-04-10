"""
#=============================================================================
#  TW Stocks Desktop App market_data.py - market-data provider implementations.
#
#  Purpose
#  -------
#    - Fetch Taiwan market history from yfinance with local cache and fallback.
#    - Normalize all history frames into a shared OHLCV contract.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Runtime data access for the desktop stock app.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep the normalization logic provider-agnostic when possible.
#=============================================================================
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import yfinance as yf

from stocks_app.domain.constants import DEFAULT_HISTORY_MONTHS, DEFAULT_TIMEZONE
from stocks_app.domain.contracts import MarketDataProvider
from stocks_app.domain.exceptions import DataUnavailableError
from stocks_app.infrastructure.cache import FileCacheRepository
from stocks_app.infrastructure.sample_data import LocalCsvHistoryLoader
from stocks_app.infrastructure.symbol_resolver import TaiwanSymbolResolver


class CachedYFinanceMarketDataProvider(MarketDataProvider):
    """Fetch OHLCV history from yfinance with cache and local CSV fallback."""

    def __init__(self, workspace_root: Path, cache_root: Path | None = None) -> None:
        """Initialize the market-data provider.

        Args:
            workspace_root: Repository root used for CSV fallback.
            cache_root: Optional cache directory. Defaults to `.cache/market`.
        """

        self.workspace_root = Path(workspace_root)
        self.cache = FileCacheRepository(cache_root or self.workspace_root / ".cache" / "market")
        self.local_loader = LocalCsvHistoryLoader(self.workspace_root)
        self.resolver = TaiwanSymbolResolver()

    def fetch_history(
        self,
        symbol: str,
        start: date | datetime,
        end: date | datetime,
        interval: str = "1d",
    ) -> pd.DataFrame:
        """Fetch normalized OHLCV history for a symbol.

        Args:
            symbol: User-entered symbol or resolved provider symbol.
            start: Inclusive start date.
            end: Inclusive end date.
            interval: Requested bar interval.

        Returns:
            A normalized OHLCV history DataFrame.

        Raises:
            DataUnavailableError: Raised when no provider can return data.
        """

        resolved = self.resolver.resolve(symbol)
        key = f"{resolved.primary}_{interval}_{pd.Timestamp(start).date()}_{pd.Timestamp(end).date()}"
        cached = self.cache.load(key)
        if cached is not None:
            clipped_cached = self._clip_frame(cached.frame, start, end)
            if not clipped_cached.empty:
                return clipped_cached
            if cached.metadata.get("source") == "local_csv":
                return cached.frame.copy()
        local = self.local_loader.load(symbol=resolved.raw, start=start, end=end)
        if local is not None and not local.empty:
            normalized = self._normalize_frame(local)
            self.cache.save(key, normalized, {"source": "local_csv", "resolved_symbol": resolved.primary})
            return normalized
        errors: list[str] = []
        history_start = pd.Timestamp(start) - pd.Timedelta(days=20)
        history_end = pd.Timestamp(end) + pd.Timedelta(days=2)
        for candidate in resolved.candidates:
            try:
                ticker = yf.Ticker(candidate)
                frame = ticker.history(start=history_start, end=history_end + timedelta(days=1), interval=interval, auto_adjust=False)
                if frame is None or frame.empty:
                    errors.append(f"{candidate}: empty response")
                    continue
                normalized = self._normalize_frame(frame)
                clipped = self._clip_frame(normalized, start, end)
                if clipped.empty:
                    errors.append(f"{candidate}: no rows in requested range")
                    continue
                self.cache.save(key, clipped, {"source": "yfinance", "resolved_symbol": candidate})
                return clipped
            except Exception as exc:  # pragma: no cover - exercised through failure handling
                errors.append(f"{candidate}: {exc}")
        raise DataUnavailableError(f"Unable to fetch data for symbol '{symbol}'. Details: {' | '.join(errors)}")

    def fetch_recent_history(self, symbol: str, months: int = DEFAULT_HISTORY_MONTHS) -> pd.DataFrame:
        """Fetch recent history ending today for overview charts.

        Args:
            symbol: User-entered symbol.
            months: Number of trailing months to request.

        Returns:
            A recent OHLCV history frame.
        """

        end = pd.Timestamp.now(tz=DEFAULT_TIMEZONE).normalize()
        start = end - pd.DateOffset(months=months)
        return self.fetch_history(symbol=symbol, start=start, end=end)

    def _normalize_frame(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Normalize a provider frame into the application OHLCV contract."""

        normalized = frame.copy()
        if "Date" in normalized.columns:
            normalized = normalized.set_index("Date")
        normalized.index = pd.to_datetime(normalized.index)
        if normalized.index.tz is None:
            normalized.index = normalized.index.tz_localize(DEFAULT_TIMEZONE)
        else:
            normalized.index = normalized.index.tz_convert(DEFAULT_TIMEZONE)
        expected_columns = ["Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits"]
        for column in expected_columns:
            if column not in normalized.columns:
                normalized[column] = 0.0 if column not in {"Open", "High", "Low", "Close"} else pd.NA
        normalized = normalized[expected_columns]
        normalized = normalized[~normalized.index.duplicated(keep="last")].sort_index()
        numeric_columns = ["Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits"]
        normalized[numeric_columns] = normalized[numeric_columns].apply(pd.to_numeric, errors="coerce")
        return normalized.dropna(subset=["Open", "High", "Low", "Close"])

    def _clip_frame(self, frame: pd.DataFrame, start: date | datetime, end: date | datetime) -> pd.DataFrame:
        """Return a frame clipped to an inclusive date range."""

        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        if start_ts.tzinfo is None:
            start_ts = start_ts.tz_localize(DEFAULT_TIMEZONE)
        else:
            start_ts = start_ts.tz_convert(DEFAULT_TIMEZONE)
        if end_ts.tzinfo is None:
            end_ts = end_ts.tz_localize(DEFAULT_TIMEZONE)
        else:
            end_ts = end_ts.tz_convert(DEFAULT_TIMEZONE)
        return frame.loc[(frame.index >= start_ts) & (frame.index <= end_ts)].copy()
