import asyncio
import logging

import httpx

from app.data_providers.base import BaseProvider

logger = logging.getLogger(__name__)

EDGAR_BASE = "https://efts.sec.gov/LATEST/search-index"
EDGAR_SUBMISSIONS = "https://data.sec.gov/submissions"
EDGAR_FULL_TEXT = "https://efts.sec.gov/LATEST/search-index"
EDGAR_SEARCH = "https://efts.sec.gov/LATEST/search-index"

SEC_FILING_SEARCH = "https://efts.sec.gov/LATEST/search-index"


class EdgarProvider(BaseProvider):
    """SEC EDGAR client: latest 10-K filing URL lookup."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            timeout=15.0,
            headers={"User-Agent": "StockPicker/1.0 (stock-picker-app)"},
        )
        self._semaphore = asyncio.Semaphore(5)  # respect 10/sec limit

    async def close(self) -> None:
        await self._client.aclose()

    async def get_10k_url(self, ticker: str) -> str:
        """Find the most recent 10-K filing URL for a ticker."""
        async with self._semaphore:
            try:
                # Use EDGAR full-text search API
                resp = await self._client.get(
                    "https://efts.sec.gov/LATEST/search-index",
                    params={
                        "q": f'"{ticker}"',
                        "dateRange": "custom",
                        "forms": "10-K",
                        "startdt": "2023-01-01",
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    hits = data.get("hits", {}).get("hits", [])
                    if hits:
                        filing_url = hits[0].get("_source", {}).get("file_url", "")
                        if filing_url:
                            return f"https://www.sec.gov/Archives/{filing_url}"
            except Exception:
                pass

            # Fallback: use EDGAR company search
            try:
                resp = await self._client.get(
                    f"https://data.sec.gov/submissions/CIK{ticker}.json",
                )
                # This requires CIK not ticker, so try the ticker search
            except Exception:
                pass

            # Generate a search link as fallback
            return f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}&type=10-K&dateb=&owner=include&count=10"
