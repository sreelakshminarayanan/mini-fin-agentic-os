import json
from typing import Any, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import yfinance as yf


class YahooFinanceEntityInfoInput(BaseModel):
    """Input schema for Yahoo Finance entity enrichment."""

    entity_name: str = Field(..., description="Business entity name to look up.")
    ticker: str = Field(
        default="Unknown",
        description="Known stock ticker symbol when available, otherwise 'Unknown'.",
    )


class YahooFinanceEntityInfoTool(BaseTool):
    name: str = "yahoo_finance_entity_info_tool"
    description: str = (
        "Look up a business entity on Yahoo Finance and return canonical company details, "
        "ticker, investors, stockholders, board of directors, and products or business lines."
    )
    args_schema: Type[BaseModel] = YahooFinanceEntityInfoInput

    def _run(self, entity_name: str, ticker: str = "Unknown") -> str:
        try:
            symbol = ticker if ticker and ticker != "Unknown" else self._search_symbol(entity_name)
            if not symbol or symbol == "Unknown":
                return json.dumps(self._empty_payload(entity_name, ticker), indent=2)

            yahoo_ticker = yf.Ticker(symbol)
            payload = self._build_payload(entity_name, symbol, yahoo_ticker)
            return json.dumps(payload, indent=2)
        except Exception:
            return json.dumps(self._empty_payload(entity_name, ticker), indent=2)

    def _search_symbol(self, entity_name: str) -> str:
        try:
            search = yf.Search(entity_name, max_results=5)
            for item in getattr(search, "quotes", []) or []:
                symbol = item.get("symbol")
                quote_type = item.get("quoteType")
                if symbol and quote_type == "EQUITY":
                    return symbol
        except Exception:
            return "Unknown"
        return "Unknown"

    def _build_payload(self, entity_name: str, symbol: str, yahoo_ticker: Any) -> dict[str, Any]:
        info = self._safe_get_info(yahoo_ticker)
        investors = self._extract_holders(yahoo_ticker.institutional_holders)
        fund_investors = self._extract_holders(yahoo_ticker.mutualfund_holders)
        stockholders = self._extract_holders(yahoo_ticker.major_holders)

        canonical_name = (
            info.get("longName")
            or info.get("shortName")
            or info.get("displayName")
            or entity_name
        )
        investor_list = self._dedupe(investors + fund_investors)
        products = self._extract_products(info)

        return {
            "name": canonical_name,
            "ticker": symbol,
            "investor": investor_list,
            "investor Impact": self._build_investor_impact(investor_list, info),
            "stockholders": stockholders,
            "stockHolderImpact": self._build_stockholder_impact(stockholders, info),
            "boardofdirectors": self._extract_board_members(info),
            "productsOfEntities": products,
        }

    def _extract_board_members(self, info: dict[str, Any]) -> list[str]:
        board: list[str] = []
        for officer in info.get("companyOfficers", []) or []:
            name = officer.get("name")
            title = officer.get("title")
            if name and title:
                board.append(f"{name} ({title})")
            elif name:
                board.append(name)
        return self._dedupe(board[:10])

    def _extract_products(self, info: dict[str, Any]) -> list[str]:
        products: list[str] = []
        sector = info.get("sector") or info.get("category")
        industry = info.get("industry")
        business_summary = info.get("longBusinessSummary", "")

        if sector:
            products.append(f"Sector: {sector}")
        if industry:
            products.append(f"Industry: {industry}")
        if business_summary:
            sentences = [item.strip() for item in business_summary.split(".") if item.strip()]
            products.extend(sentences[:2])

        return self._dedupe(products[:5])

    def _build_investor_impact(self, investors: list[str], info: dict[str, Any]) -> list[str]:
        impacts: list[str] = []
        institutional = self._raw_value(info.get("heldPercentInstitutions"))
        insider = self._raw_value(info.get("heldPercentInsiders"))

        if investors:
            impacts.append(
                "Institutional ownership suggests the stock may react quickly to earnings, guidance, and macro fund flows."
            )
        if institutional is not None and institutional >= 0.5:
            impacts.append(
                "High institutional ownership can amplify price moves when large funds rebalance."
            )
        if insider is not None and insider >= 0.1:
            impacts.append(
                "Meaningful insider ownership can improve management alignment with long-term shareholders."
            )

        return impacts[:3]

    def _build_stockholder_impact(self, stockholders: list[str], info: dict[str, Any]) -> list[str]:
        impacts: list[str] = []
        institutional_float = self._raw_value(info.get("heldPercentInstitutions"))

        if stockholders:
            impacts.append(
                "Known major holders can influence governance, voting outcomes, and capital allocation priorities."
            )
        if institutional_float is not None and institutional_float >= 0.5:
            impacts.append(
                "A large institutionally held float can increase sensitivity to market sentiment and ETF flows."
            )

        return impacts[:3]

    def _empty_payload(self, entity_name: str, ticker: str) -> dict[str, Any]:
        return {
            "name": entity_name,
            "ticker": ticker or "Unknown",
            "investor": [],
            "investor Impact": [],
            "stockholders": [],
            "stockHolderImpact": [],
            "boardofdirectors": [],
            "productsOfEntities": [],
        }

    def _dedupe(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for value in values:
            if value and value not in seen:
                seen.add(value)
                result.append(value)
        return result

    def _extract_holders(self, holders: Any) -> list[str]:
        if holders is None:
            return []

        names: list[str] = []

        if hasattr(holders, "iterrows"):
            for _, row in holders.iterrows():
                for key in ("Holder", "holder", "Organization", "organization"):
                    value = row.get(key)
                    if value:
                        names.append(str(value))
                        break
        elif isinstance(holders, list):
            for item in holders:
                if isinstance(item, dict):
                    value = (
                        item.get("Holder")
                        or item.get("holder")
                        or item.get("Organization")
                        or item.get("organization")
                    )
                    if value:
                        names.append(str(value))

        return self._dedupe(names[:5])

    def _safe_get_info(self, yahoo_ticker: Any) -> dict[str, Any]:
        try:
            info = yahoo_ticker.info
            if isinstance(info, dict):
                return info
        except Exception:
            pass
        return {}

    def _raw_value(self, value: Any) -> float | None:
        if isinstance(value, dict):
            raw = value.get("raw")
            if isinstance(raw, (int, float)):
                return float(raw)
        if isinstance(value, (int, float)):
            return float(value)
        return None
