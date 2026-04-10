"""
#=============================================================================
#  TW Stocks Desktop App sample_data.py - local CSV fallback market-data loader.
#
#  Purpose
#  -------
#    - Reuse historical CSV files already present in the repository.
#    - Provide deterministic local fixtures when online data is unavailable.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Offline and test fallback for the notebook refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep the loader tolerant of minor CSV schema drift.
#=============================================================================
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pandas as pd

from stocks_app.domain.constants import DEFAULT_TIMEZONE


class LocalCsvHistoryLoader:
    """Load market history from repository CSV files when available."""

    def __init__(self, workspace_root: Path) -> None:
        """Initialize the local CSV loader.

        Args:
            workspace_root: Repository root containing CSV fixture files.
        """

        self.workspace_root = Path(workspace_root)

    def load(self, symbol: str, start: date | datetime, end: date | datetime) -> pd.DataFrame | None:
        """Load and filter local CSV data for a symbol.

        Args:
            symbol: Raw or resolved symbol.
            start: Inclusive start date.
            end: Inclusive end date.

        Returns:
            A filtered history frame when a matching CSV exists, otherwise `None`.
        """

        candidates = [
            self.workspace_root / f"{symbol}.csv",
            self.workspace_root / f"{symbol.replace('.TW', '').replace('.TWO', '')}.csv",
        ]
        for path in candidates:
            if path.exists():
                frame = pd.read_csv(path, index_col="Date", parse_dates=True)
                if frame.index.tz is None:
                    frame.index = frame.index.tz_localize(DEFAULT_TIMEZONE)
                else:
                    frame.index = frame.index.tz_convert(DEFAULT_TIMEZONE)
                normalized = frame.rename(columns={"Stock Splits": "Stock Splits"})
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
                clipped = normalized.loc[(normalized.index >= start_ts) & (normalized.index <= end_ts)]
                if not clipped.empty:
                    return clipped
                if len(normalized) >= 180:
                    return normalized.tail(180).copy()
                return normalized.copy()
        return None
