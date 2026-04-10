"""
#=============================================================================
#  TW Stocks Desktop App symbol_resolver.py - Taiwan symbol normalization logic.
#
#  Purpose
#  -------
#    - Normalize raw user-entered symbols into candidate provider symbols.
#    - Support TWSE, TPEX, ETF, and TAIEX index workflows.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Symbol normalization for yfinance and fallback CSV loading.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep heuristics permissive, because providers may support multiple suffixes.
#=============================================================================
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class ResolvedSymbol:
    """Represent the normalized symbol candidates for a user-entered symbol.

    Args:
        raw: Original user-entered symbol.
        primary: Preferred provider symbol.
        candidates: Ordered candidate symbols to try.
        asset_type: Inferred asset type for cost defaults.
    """

    raw: str
    primary: str
    candidates: tuple[str, ...]
    asset_type: str


class TaiwanSymbolResolver:
    """Resolve raw Taiwan market symbols into provider-specific candidates."""

    INDEX_ALIASES = {
        "TAIEX": "^TWII",
        "TWII": "^TWII",
        "^TWII": "^TWII",
    }

    def resolve(self, symbol: str) -> ResolvedSymbol:
        """Resolve a raw symbol into candidate provider symbols.

        Args:
            symbol: Raw user-entered value from the UI.

        Returns:
            A `ResolvedSymbol` containing ordered fetch candidates.
        """

        cleaned = symbol.strip().upper()
        if cleaned in self.INDEX_ALIASES:
            primary = self.INDEX_ALIASES[cleaned]
            return ResolvedSymbol(raw=symbol, primary=primary, candidates=(primary,), asset_type="index")
        if "." in cleaned or cleaned.startswith("^"):
            asset_type = "etf" if cleaned[:1] == "0" else "stock"
            return ResolvedSymbol(raw=symbol, primary=cleaned, candidates=(cleaned,), asset_type=asset_type)
        if cleaned.isdigit():
            asset_type = "etf" if cleaned.startswith("00") else "stock"
            candidates = (f"{cleaned}.TW", f"{cleaned}.TWO", cleaned)
            return ResolvedSymbol(raw=symbol, primary=candidates[0], candidates=candidates, asset_type=asset_type)
        return ResolvedSymbol(raw=symbol, primary=cleaned, candidates=(cleaned,), asset_type="stock")
