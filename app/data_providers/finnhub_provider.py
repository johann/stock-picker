import asyncio
import logging
from datetime import datetime, timedelta

import httpx

from app.config import settings
from app.data_providers.base import BaseProvider

logger = logging.getLogger(__name__)

FINNHUB_BASE = "https://finnhub.io/api/v1"


class FinnhubProvider(BaseProvider):
    """Finnhub API client: quotes, insider transactions, ESG, news, company profile."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=15.0)
        self._api_key = settings.finnhub_api_key
        self._semaphore = asyncio.Semaphore(10)  # limit concurrent requests

    async def close(self) -> None:
        await self._client.aclose()

    async def _get(self, path: str, params: dict | None = None) -> dict | list | None:
        params = params or {}
        params["token"] = self._api_key
        async with self._semaphore:
            try:
                resp = await self._client.get(f"{FINNHUB_BASE}{path}", params=params)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                logger.warning("Finnhub request failed %s: %s", path, e)
                return None

    async def get_quote(self, ticker: str) -> dict | None:
        """Get current price quote. Returns {'c': current, 'h': high, 'l': low, ...}"""
        data = await self._get("/quote", {"symbol": ticker})
        if data and isinstance(data, dict) and data.get("c"):
            return data
        return None

    async def get_company_profile(self, ticker: str) -> dict | None:
        """Get company profile with name, sector, description."""
        data = await self._get("/stock/profile2", {"symbol": ticker})
        if data and isinstance(data, dict) and data.get("name"):
            return data
        return None

    async def get_insider_transactions(self, ticker: str) -> list[dict]:
        """Get insider transactions for the last 3 months."""
        today = datetime.utcnow()
        from_date = (today - timedelta(days=90)).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
        data = await self._get("/stock/insider-transactions", {
            "symbol": ticker, "from": from_date, "to": to_date,
        })
        if data and isinstance(data, dict):
            return data.get("data", [])
        return []

    async def get_esg_score(self, ticker: str) -> dict | None:
        """Get ESG scores."""
        data = await self._get("/stock/esg", {"symbol": ticker})
        if data and isinstance(data, dict) and data.get("data"):
            # Return most recent entry
            entries = data["data"]
            if entries:
                return entries[0] if isinstance(entries, list) else entries
        return None

    async def get_news(self, ticker: str, days: int = 7) -> list[dict]:
        """Get recent company news."""
        today = datetime.utcnow()
        from_date = (today - timedelta(days=days)).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
        data = await self._get("/company-news", {
            "symbol": ticker, "from": from_date, "to": to_date,
        })
        if data and isinstance(data, list):
            return data[:10]  # limit to 10 most recent
        return []
