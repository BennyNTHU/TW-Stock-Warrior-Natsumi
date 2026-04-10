"""
#=============================================================================
#  TW Stocks Desktop App exceptions.py - domain-level exception definitions.
#
#  Purpose
#  -------
#    - Provide stable exception types across application layers.
#    - Improve error handling and UI messaging consistency.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Exception hierarchy for the desktop refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - Raise specific exceptions whenever possible for better UX.
#=============================================================================
"""

from __future__ import annotations


class StocksAppError(Exception):
    """Base exception for the TW Stocks desktop application."""


class DataUnavailableError(StocksAppError):
    """Raised when a requested market-data payload cannot be produced."""


class StrategyValidationError(StocksAppError):
    """Raised when a strategy rule tree is invalid or unsupported."""


class ForecastingError(StocksAppError):
    """Raised when a forecast model cannot train or predict."""


class OptionalDependencyError(StocksAppError):
    """Raised when a feature requires a package that is not installed."""
