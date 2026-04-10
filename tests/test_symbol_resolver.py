"""
#=============================================================================
#  TW Stocks Desktop App test_symbol_resolver.py - symbol resolution tests.
#
#  Purpose
#  -------
#    - Verify Taiwan stock, ETF, and index symbol normalization behavior.
#    - Protect app workflows that depend on candidate provider symbols.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Unit tests for the symbol resolver.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep expected candidates aligned with the resolver heuristics.
#=============================================================================
"""

from __future__ import annotations

from stocks_app.infrastructure.symbol_resolver import TaiwanSymbolResolver


def test_resolves_stock_symbol_to_tw_and_two_candidates() -> None:
    """Ensure numeric stock codes generate `.TW` and `.TWO` candidates."""

    resolver = TaiwanSymbolResolver()
    resolved = resolver.resolve("2330")
    assert resolved.primary == "2330.TW"
    assert resolved.candidates == ("2330.TW", "2330.TWO", "2330")
    assert resolved.asset_type == "stock"


def test_resolves_index_alias_to_twii() -> None:
    """Ensure index aliases normalize to `^TWII`."""

    resolver = TaiwanSymbolResolver()
    resolved = resolver.resolve("TAIEX")
    assert resolved.primary == "^TWII"
    assert resolved.candidates == ("^TWII",)
    assert resolved.asset_type == "index"
