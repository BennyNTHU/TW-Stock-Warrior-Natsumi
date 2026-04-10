"""
#=============================================================================
#  TW Stocks Desktop App fundamentals.py - fundamentals and company-data access.
#
#  Purpose
#  -------
#    - Fetch company snapshots and basic financial tables for the UI.
#    - Combine provider data and degrade gracefully when fields are unavailable.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Fundamentals backend for the desktop refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - The official TWSE open-data endpoints may evolve, so keep fallbacks robust.
#=============================================================================
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import requests
import yfinance as yf

from stocks_app.domain.contracts import FundamentalsService
from stocks_app.domain.models import FundamentalsSnapshot
from stocks_app.infrastructure.symbol_resolver import TaiwanSymbolResolver


class HybridFundamentalsService(FundamentalsService):
    """Fetch fundamentals from yfinance and optional TWSE open data."""

    TWSE_LISTED_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"
    TWSE_OTC_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap03_O"

    def __init__(self, timeout_seconds: int = 10) -> None:
        """Initialize the fundamentals service.

        Args:
            timeout_seconds: Timeout used for remote HTTP requests.
        """

        self.timeout_seconds = timeout_seconds
        self.resolver = TaiwanSymbolResolver()

    def get_snapshot(self, symbol: str) -> FundamentalsSnapshot:
        """Return fundamentals and financial summary data for a symbol.

        Args:
            symbol: User-entered symbol.

        Returns:
            A `FundamentalsSnapshot`.
        """

        resolved = self.resolver.resolve(symbol)
        yf_symbol = resolved.primary
        ticker = yf.Ticker(yf_symbol)
        info = self._safe_get_info(ticker)
        official = self._fetch_twse_profile(symbol)
        income_statement = self._table_to_records(getattr(ticker, "income_stmt", None))
        balance_sheet = self._table_to_records(getattr(ticker, "balance_sheet", None))
        cash_flow = self._table_to_records(getattr(ticker, "cashflow", None))
        name = info.get("longName") or official.get("CompanyName") or official.get("公司名稱")
        market = info.get("exchange") or official.get("市場別") or official.get("Market")
        return FundamentalsSnapshot(
            symbol=yf_symbol,
            name=name,
            market=market,
            currency=info.get("currency"),
            sector=info.get("sector"),
            industry=info.get("industry"),
            website=info.get("website"),
            description=info.get("longBusinessSummary"),
            market_cap=self._safe_float(info.get("marketCap")),
            pe_ratio=self._safe_float(info.get("trailingPE") or info.get("forwardPE")),
            price_to_book=self._safe_float(info.get("priceToBook")),
            income_statement=income_statement,
            balance_sheet=balance_sheet,
            cash_flow=cash_flow,
        )

    def _safe_get_info(self, ticker: yf.Ticker) -> dict[str, Any]:
        """Return a ticker info dictionary without failing hard."""

        try:
            return ticker.info or {}
        except Exception:
            return {}

    def _fetch_twse_profile(self, symbol: str) -> dict[str, Any]:
        """Fetch official TWSE profile data when available."""

        numeric_symbol = symbol.replace(".TW", "").replace(".TWO", "")
        if not numeric_symbol.isdigit():
            return {}
        for url in (self.TWSE_LISTED_URL, self.TWSE_OTC_URL):
            try:
                response = requests.get(url, timeout=self.timeout_seconds)
                response.raise_for_status()
                payload = response.json()
                if isinstance(payload, list):
                    for item in payload:
                        code = str(item.get("CompanyCode") or item.get("公司代號") or item.get("SecuritiesCompanyCode") or "")
                        if code == numeric_symbol:
                            return item
            except Exception:
                continue
        return {}

    def _table_to_records(self, table: pd.DataFrame | None) -> list[dict[str, Any]]:
        """Convert a yfinance statement table into UI-friendly row records."""

        if table is None or getattr(table, "empty", True):
            return []
        normalized = table.transpose().reset_index().rename(columns={"index": "Period"})
        records = normalized.head(6).to_dict(orient="records")
        return records

    def _safe_float(self, value: Any) -> float | None:
        """Convert a value to float when possible."""

        try:
            return None if value is None else float(value)
        except (TypeError, ValueError):
            return None
