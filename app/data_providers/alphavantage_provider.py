import asyncio
import logging

import httpx

from app.config import settings
from app.data_providers.base import BaseProvider

logger = logging.getLogger(__name__)

AV_BASE = "https://www.alphavantage.co/query"


class AlphaVantageProvider(BaseProvider):
    """Alpha Vantage client: historical prices (backup provider)."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=15.0)
        self._api_key = settings.alphavantage_api_key
        self._semaphore = asyncio.Semaphore(2)  # very limited: 25 calls/day

    async def close(self) -> None:
        await self._client.aclose()

    async def get_daily_prices(self, ticker: str) -> list[dict]:
        """Get daily prices (compact = last 100 days, full = 20 years)."""
        async with self._semaphore:
            try:
                resp = await self._client.get(AV_BASE, params={
                    "function": "TIME_SERIES_DAILY",
                    "symbol": ticker,
                    "outputsize": "full",
                    "apikey": self._api_key,
                })
                resp.raise_for_status()
                data = resp.json()
                ts = data.get("Time Series (Daily)", {})
                # Convert to list of dicts sorted by date descending
                result = []
                for date_str in sorted(ts.keys(), reverse=True):
                    entry = ts[date_str]
                    result.append({
                        "date": date_str,
                        "open": float(entry.get("1. open", 0)),
                        "high": float(entry.get("2. high", 0)),
                        "low": float(entry.get("3. low", 0)),
                        "close": float(entry.get("4. close", 0)),
                        "volume": int(float(entry.get("5. volume", 0))),
                    })
                return result
            except Exception as e:
                logger.warning("Alpha Vantage request failed for %s: %s", ticker, e)
                return []
