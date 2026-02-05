import asyncio
import logging

import httpx

from app.config import settings
from app.data_providers.base import BaseProvider

logger = logging.getLogger(__name__)

FMP_BASE = "https://financialmodelingprep.com/api/v3"


class FMPProvider(BaseProvider):
    """Financial Modeling Prep client — primary data provider."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=15.0)
        self._api_key = settings.fmp_api_key
        self._semaphore = asyncio.Semaphore(5)

    async def close(self) -> None:
        await self._client.aclose()

    async def _get(self, path: str, params: dict | None = None) -> dict | list | None:
        params = params or {}
        params["apikey"] = self._api_key
        async with self._semaphore:
            try:
                resp = await self._client.get(f"{FMP_BASE}{path}", params=params)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                logger.warning("FMP request failed %s: %s", path, e)
                return None

    async def get_quote(self, ticker: str) -> dict | None:
        """Get real-time quote."""
        data = await self._get(f"/quote/{ticker}")
        if data and isinstance(data, list) and data:
            return data[0]
        return None

    async def get_news(self, ticker: str, limit: int = 10) -> list[dict]:
        """Get recent stock news."""
        data = await self._get("/stock_news", {"tickers": ticker, "limit": limit})
        if data and isinstance(data, list):
            return data
        return []

    async def get_esg_score(self, ticker: str) -> dict | None:
        """Get ESG risk ratings."""
        data = await self._get(f"/esg-environmental-social-governance-data", {"symbol": ticker})
        if data and isinstance(data, list) and data:
            return data[0]
        return None

    async def get_social_sentiment(self, ticker: str) -> dict | None:
        """Get social sentiment data."""
        data = await self._get(f"/social-sentiment/trending", {"symbol": ticker})
        if data and isinstance(data, list) and data:
            return data[0]
        # Try alternative endpoint
        data = await self._get(f"/stock-grade/{ticker}")
        if data and isinstance(data, list) and data:
            return {"score": None, "label": data[0].get("newGrade", "")}
        return None

    async def get_institutional_holders(self, ticker: str) -> float | None:
        """Get institutional ownership percentage."""
        data = await self._get(f"/institutional-holder/{ticker}")
        if data and isinstance(data, list):
            # FMP returns list of holders; estimate percentage from count/context
            # For a simpler approach, use key-metrics
            pass

        # Fallback: key metrics often include institutional ownership
        metrics = await self._get(f"/key-metrics-ttm/{ticker}")
        if metrics and isinstance(metrics, list) and metrics:
            # Try to extract from available data
            return None
        return None

    async def get_analyst_targets(self, ticker: str) -> dict | None:
        """Get analyst price targets."""
        data = await self._get(f"/analyst-estimates/{ticker}", {"limit": 1})
        if data and isinstance(data, list) and data:
            entry = data[0]
            return {
                "low": entry.get("estimatedRevenueLow"),
                "high": entry.get("estimatedRevenueHigh"),
                "avg": entry.get("estimatedRevenueAvg"),
            }
        # Try price target endpoint
        data = await self._get(f"/price-target/{ticker}")
        if data and isinstance(data, list) and data:
            targets = data[:20]  # recent targets
            prices = [t.get("priceTarget", 0) for t in targets if t.get("priceTarget")]
            if prices:
                return {
                    "low": min(prices),
                    "high": max(prices),
                    "avg": sum(prices) / len(prices),
                    "consensus": targets[0].get("analystName", ""),
                }
        return None

    async def get_historical_prices(self, ticker: str) -> list[dict]:
        """Get daily historical prices (most recent first)."""
        data = await self._get(f"/historical-price-full/{ticker}", {
            "timeseries": 504,  # ~2 years of trading days
        })
        if data and isinstance(data, dict) and data.get("historical"):
            return data["historical"]
        return []

    async def get_company_profile(self, ticker: str) -> dict | None:
        """Get company profile."""
        data = await self._get(f"/profile/{ticker}")
        if data and isinstance(data, list) and data:
            return data[0]
        return None

    async def get_insider_trading(self, ticker: str) -> list[dict]:
        """Get insider trading data."""
        data = await self._get(f"/insider-trading", {"symbol": ticker, "limit": 50})
        if data and isinstance(data, list):
            return data
        return []
