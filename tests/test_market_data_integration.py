"""
#=============================================================================
#  TW Stocks Desktop App test_market_data_integration.py - local fixture integration tests.
#
#  Purpose
#  -------
#    - Verify the market-data provider can use repository CSV files as fallback.
#    - Protect the app against network-restricted environments.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Integration-style tests for local history loading.
#
#  Notes for Future Developers
#  ---------------------------
#    - This test intentionally uses bundled CSV data instead of remote APIs.
#=============================================================================
"""

from __future__ import annotations

from pathlib import Path

from stocks_app.infrastructure.market_data import CachedYFinanceMarketDataProvider


def test_market_data_provider_falls_back_to_local_csv(workspace_root) -> None:
    """Ensure local CSV history can satisfy a request without network access."""

    provider = CachedYFinanceMarketDataProvider(Path(workspace_root))
    frame = provider.fetch_history("2330", "2025-01-01", "2025-03-31")
    assert not frame.empty
    assert {"Open", "High", "Low", "Close", "Volume"}.issubset(frame.columns)
