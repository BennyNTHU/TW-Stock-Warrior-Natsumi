"""
#=============================================================================
#  TW Stocks Desktop App constants.py - shared domain constants and defaults.
#
#  Purpose
#  -------
#    - Centralize reusable constants for the application.
#    - Prevent magic numbers from leaking across modules.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Shared defaults for indicators, backtests, and forecasting.
#
#  Notes for Future Developers
#  ---------------------------
#    - Add new cross-cutting defaults here instead of scattering literals.
#=============================================================================
"""

from __future__ import annotations

APP_NAME = "TW Stocks Desktop App"
APP_ORGANIZATION = "Codex"
DEFAULT_TIMEZONE = "Asia/Taipei"
DEFAULT_INTERVAL = "1d"
DEFAULT_HISTORY_MONTHS = 3
DEFAULT_SYMBOL = "2330"
DEFAULT_INDEX_SYMBOL = "^TWII"
DEFAULT_FORECAST_HORIZONS = (5, 10, 20, 30)
DEFAULT_INITIAL_CAPITAL = 1_000_000.0
DEFAULT_COMMISSION_RATE = 0.001425
DEFAULT_STOCK_SELL_TAX_RATE = 0.003
DEFAULT_ETF_SELL_TAX_RATE = 0.001
DEFAULT_SLIPPAGE_RATE = 0.0005
DEFAULT_CACHE_TTL_HOURS = 12
BUY = 1
SELL = -1
HOLD = 0
