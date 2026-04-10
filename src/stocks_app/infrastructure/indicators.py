"""
#=============================================================================
#  TW Stocks Desktop App indicators.py - pure-pandas technical indicator engine.
#
#  Purpose
#  -------
#    - Compute technical indicators used by the app and notebook migration.
#    - Avoid mandatory runtime dependence on third-party indicator packages.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Technical analysis engine for the desktop refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - Indicator formulas are intentionally transparent for testing.
#=============================================================================
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from stocks_app.domain.contracts import IndicatorService
from stocks_app.domain.models import IndicatorSpec


class PandasIndicatorService(IndicatorService):
    """Compute the application's supported technical indicators with pandas."""

    def compute(
        self,
        frame: pd.DataFrame,
        indicator_spec: IndicatorSpec | list[IndicatorSpec],
    ) -> pd.DataFrame:
        """Compute one or more indicators on a price-history frame.

        Args:
            frame: Normalized OHLCV history.
            indicator_spec: Indicator specification or list of specifications.

        Returns:
            A new DataFrame containing the requested indicator columns.
        """

        specs = indicator_spec if isinstance(indicator_spec, list) else [indicator_spec]
        result = frame.copy()
        for spec in specs:
            name = spec.name.lower()
            params = spec.params
            if name == "sma":
                self._add_sma(result, window=int(params.get("window", 20)))
            elif name == "ema":
                self._add_ema(result, window=int(params.get("window", 20)))
            elif name == "bollinger":
                self._add_bollinger(result, window=int(params.get("window", 20)), sigma=float(params.get("sigma", 2.0)))
            elif name == "macd":
                self._add_macd(result)
            elif name == "rsi":
                self._add_rsi(result, window=int(params.get("window", 14)))
            elif name in {"kd", "kdj"}:
                self._add_kdj(result, window=int(params.get("window", 9)))
            elif name in {"dmi", "adx"}:
                self._add_dmi(result, window=int(params.get("window", 14)))
            elif name == "atr":
                self._add_atr(result, window=int(params.get("window", 14)))
            elif name == "obv":
                self._add_obv(result)
        return result

    def _add_sma(self, frame: pd.DataFrame, window: int) -> None:
        """Append a simple moving average column to the frame."""

        frame[f"sma_{window}"] = frame["Close"].rolling(window=window).mean()

    def _add_ema(self, frame: pd.DataFrame, window: int) -> None:
        """Append an exponential moving average column to the frame."""

        frame[f"ema_{window}"] = frame["Close"].ewm(span=window, adjust=False).mean()

    def _add_bollinger(self, frame: pd.DataFrame, window: int, sigma: float) -> None:
        """Append Bollinger-band columns to the frame."""

        mid = frame["Close"].rolling(window=window).mean()
        std = frame["Close"].rolling(window=window).std(ddof=0)
        frame[f"bb_mid_{window}"] = mid
        frame[f"bb_upper_{window}"] = mid + sigma * std
        frame[f"bb_lower_{window}"] = mid - sigma * std

    def _add_macd(self, frame: pd.DataFrame) -> None:
        """Append MACD columns to the frame."""

        ema_fast = frame["Close"].ewm(span=12, adjust=False).mean()
        ema_slow = frame["Close"].ewm(span=26, adjust=False).mean()
        macd = ema_fast - ema_slow
        signal = macd.ewm(span=9, adjust=False).mean()
        frame["macd"] = macd
        frame["macd_signal"] = signal
        frame["macd_histogram"] = macd - signal

    def _add_rsi(self, frame: pd.DataFrame, window: int) -> None:
        """Append a relative-strength-index column to the frame."""

        delta = frame["Close"].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
        avg_loss = loss.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        frame[f"rsi_{window}"] = 100 - (100 / (1 + rs))
        frame["rsi"] = frame[f"rsi_{window}"]

    def _add_kdj(self, frame: pd.DataFrame, window: int) -> None:
        """Append stochastic K, D, and J columns to the frame."""

        low_min = frame["Low"].rolling(window=window).min()
        high_max = frame["High"].rolling(window=window).max()
        rsv = ((frame["Close"] - low_min) / (high_max - low_min).replace(0, np.nan)) * 100
        k = rsv.ewm(alpha=1 / 3, adjust=False).mean()
        d = k.ewm(alpha=1 / 3, adjust=False).mean()
        j = 3 * k - 2 * d
        frame["kd_k"] = k
        frame["kd_d"] = d
        frame["kd_j"] = j

    def _add_dmi(self, frame: pd.DataFrame, window: int) -> None:
        """Append DMI and ADX columns to the frame."""

        high_diff = frame["High"].diff()
        low_diff = -frame["Low"].diff()
        plus_dm = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
        minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
        prev_close = frame["Close"].shift(1)
        tr = pd.concat(
            [
                frame["High"] - frame["Low"],
                (frame["High"] - prev_close).abs(),
                (frame["Low"] - prev_close).abs(),
            ],
            axis=1,
        ).max(axis=1)
        atr = tr.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
        plus_di = 100 * pd.Series(plus_dm, index=frame.index).ewm(alpha=1 / window, adjust=False, min_periods=window).mean() / atr
        minus_di = 100 * pd.Series(minus_dm, index=frame.index).ewm(alpha=1 / window, adjust=False, min_periods=window).mean() / atr
        dx = ((plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)) * 100
        adx = dx.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
        frame["dmi_plus"] = plus_di
        frame["dmi_minus"] = minus_di
        frame["adx"] = adx

    def _add_atr(self, frame: pd.DataFrame, window: int) -> None:
        """Append an average-true-range column to the frame."""

        prev_close = frame["Close"].shift(1)
        tr = pd.concat(
            [
                frame["High"] - frame["Low"],
                (frame["High"] - prev_close).abs(),
                (frame["Low"] - prev_close).abs(),
            ],
            axis=1,
        ).max(axis=1)
        frame[f"atr_{window}"] = tr.rolling(window=window).mean()

    def _add_obv(self, frame: pd.DataFrame) -> None:
        """Append an on-balance-volume column to the frame."""

        direction = np.sign(frame["Close"].diff().fillna(0.0))
        frame["obv"] = (direction * frame["Volume"]).cumsum()
