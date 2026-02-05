"""Yahoo Finance provider via yfinance — no API key needed."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import yfinance as yf

from app.data_providers.base import BaseProvider

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=4)


class YFinanceProvider(BaseProvider):
    """Yahoo Finance client: quotes, historical prices, company info, news.

    yfinance is synchronous, so we run calls in a thread pool.
    """

    async def close(self) -> None:
        pass  # no persistent connection

    async def _run_sync(self, fn, *args):
        loop = asyncio.get_event_loop()
        try:
            return await loop.run_in_executor(_executor, fn, *args)
        except Exception as e:
            logger.warning("yfinance call failed: %s", e)
            return None

    def _fetch_ticker_info(self, ticker: str) -> dict | None:
        t = yf.Ticker(ticker)
        try:
            info = t.info
            if info and info.get("symbol"):
                return info
        except Exception as e:
            logger.warning("yfinance info failed for %s: %s", ticker, e)
        return None

    def _fetch_history(self, ticker: str) -> list[dict]:
        t = yf.Ticker(ticker)
        try:
            df = t.history(period="2y")
            if df.empty:
                return []
            records = []
            for date_idx, row in df.iterrows():
                records.append({
                    "date": date_idx.strftime("%Y-%m-%d"),
                    "open": float(row.get("Open", 0)),
                    "high": float(row.get("High", 0)),
                    "low": float(row.get("Low", 0)),
                    "close": float(row.get("Close", 0)),
                    "volume": int(row.get("Volume", 0)),
                })
            records.reverse()  # most recent first
            return records
        except Exception as e:
            logger.warning("yfinance history failed for %s: %s", ticker, e)
            return []

    def _fetch_news(self, ticker: str) -> list[dict]:
        t = yf.Ticker(ticker)
        try:
            news = t.news or []
            return [
                {
                    "title": n.get("title", ""),
                    "summary": n.get("summary", n.get("title", "")),
                    "date": "",
                    "url": n.get("link", ""),
                }
                for n in news[:10]
            ]
        except Exception as e:
            logger.warning("yfinance news failed for %s: %s", ticker, e)
            return []

    async def get_quote(self, ticker: str) -> dict | None:
        """Get current price and basic info."""
        info = await self._run_sync(self._fetch_ticker_info, ticker)
        if not info:
            return None
        return {
            "price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "name": info.get("longName") or info.get("shortName", ""),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "description": info.get("longBusinessSummary", ""),
            "institutional_pct": _calc_inst_pct(info),
            "insider_buys": info.get("buyerCount", 0) or 0,
            "insider_sells": info.get("sellerCount", 0) or 0,
            "analyst_target_low": info.get("targetLowPrice"),
            "analyst_target_high": info.get("targetHighPrice"),
            "analyst_target_mean": info.get("targetMeanPrice"),
            "analyst_consensus": info.get("recommendationKey", ""),
            "esg_score": None,
        }

    async def get_historical_prices(self, ticker: str) -> list[dict]:
        """Get 2 years of daily prices (most recent first)."""
        result = await self._run_sync(self._fetch_history, ticker)
        return result or []

    async def get_news(self, ticker: str) -> list[dict]:
        """Get recent news articles."""
        result = await self._run_sync(self._fetch_news, ticker)
        return result or []


def _calc_inst_pct(info: dict) -> float | None:
    """Extract institutional ownership % from yfinance info."""
    pct = info.get("heldPercentInstitutions")
    if pct is not None:
        return round(pct * 100, 2)
    return None
