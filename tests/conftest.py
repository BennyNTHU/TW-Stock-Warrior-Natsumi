"""
#=============================================================================
#  TW Stocks Desktop App conftest.py - shared pytest fixtures and helpers.
#
#  Purpose
#  -------
#    - Provide reusable history fixtures and path setup for the test suite.
#    - Keep unit tests concise and deterministic.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Shared pytest support for the desktop stock app.
#
#  Notes for Future Developers
#  ---------------------------
#    - Favor deterministic synthetic data for unit tests over live HTTP calls.
#=============================================================================
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture()
def synthetic_history() -> pd.DataFrame:
    """Return a deterministic OHLCV history frame for tests.

    Returns:
        A timezone-aware OHLCV DataFrame suitable for indicators and backtests.
    """

    periods = 80
    index = pd.date_range("2024-01-02", periods=periods, freq="B", tz="Asia/Taipei")
    base = np.linspace(100, 140, periods) + np.sin(np.linspace(0, 6, periods)) * 4
    frame = pd.DataFrame(
        {
            "Open": base + 0.2,
            "High": base + 1.5,
            "Low": base - 1.3,
            "Close": base,
            "Volume": np.linspace(10_000, 50_000, periods),
            "Dividends": 0.0,
            "Stock Splits": 0.0,
        },
        index=index,
    )
    return frame


@pytest.fixture()
def workspace_root() -> Path:
    """Return the repository root used by the tests."""

    return Path(__file__).resolve().parents[1]
