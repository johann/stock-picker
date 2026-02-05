import logging

from app.config import settings
from app.data_providers.base import StockData
from app.data_providers.yfinance_provider import YFinanceProvider
from app.data_providers.fmp_provider import FMPProvider
from app.data_providers.edgar_provider import EdgarProvider
from app.data_providers.alphavantage_provider import AlphaVantageProvider

logger = logging.getLogger(__name__)


class DataAggregator:
    """Multi-provider orchestrator.

    Primary: yfinance (quotes, historical, company info) — no API key needed
    Secondary: FMP (sentiment, ESG, analyst, insider) — free tier 250 req/day
    Tertiary: EDGAR (10-K filings) — unlimited, no key
    Backup: Alpha Vantage (historical prices) — 25 req/day
    Optional: Finnhub — used only if FINNHUB_API_KEY is set
    """

    def __init__(self) -> None:
        self.yf = YFinanceProvider()
        self.fmp = FMPProvider()
        self.edgar = EdgarProvider()
        self.alphavantage = AlphaVantageProvider()

        # Finnhub is optional — only init if key is set
        self.finnhub = None
        if settings.finnhub_api_key:
            from app.data_providers.finnhub_provider import FinnhubProvider
            self.finnhub = FinnhubProvider()
            logger.info("Finnhub provider enabled (optional)")

    async def close(self) -> None:
        await self.fmp.close()
        await self.edgar.close()
        await self.alphavantage.close()
        await self.yf.close()
        if self.finnhub:
            await self.finnhub.close()

    async def get_stock_data(self, ticker: str) -> StockData:
        """Gather all available data for a ticker across providers."""
        data = StockData(ticker=ticker)
        raw: dict = {}

        # --- yfinance: quote + company info + institutional + analyst ---
        yf_quote = await self.yf.get_quote(ticker)
        if yf_quote:
            raw["yf_quote"] = yf_quote
            data.price = yf_quote.get("price")
            data.name = yf_quote.get("name", "")
            data.sector = yf_quote.get("sector", "")
            data.description = yf_quote.get("description", "")
            data.institutional_pct = yf_quote.get("institutional_pct")
            data.analyst_target_low = yf_quote.get("analyst_target_low")
            data.analyst_target_high = yf_quote.get("analyst_target_high")
            data.analyst_target_mean = yf_quote.get("analyst_target_mean")
            data.analyst_consensus = yf_quote.get("analyst_consensus", "")

        # --- FMP: company profile as supplement ---
        fmp_profile = await self.fmp.get_company_profile(ticker)
        if fmp_profile:
            raw["fmp_profile"] = fmp_profile
            if not data.name:
                data.name = fmp_profile.get("companyName", "")
            if not data.sector:
                data.sector = fmp_profile.get("sector", "")
            if not data.description:
                data.description = fmp_profile.get("description", "")
            if data.price is None:
                data.price = fmp_profile.get("price")

        # --- Insider transactions (FMP primary, Finnhub fallback) ---
        fmp_insider = await self.fmp.get_insider_trading(ticker)
        if fmp_insider:
            raw["fmp_insider"] = fmp_insider
            for txn in fmp_insider:
                txn_type = (txn.get("transactionType") or "").lower()
                if "purchase" in txn_type or "buy" in txn_type:
                    data.insider_buys += 1
                elif "sale" in txn_type or "sell" in txn_type:
                    data.insider_sells += 1
        elif self.finnhub:
            insider_txns = await self.finnhub.get_insider_transactions(ticker)
            if insider_txns:
                raw["finnhub_insider"] = insider_txns
                for txn in insider_txns:
                    change = txn.get("change", 0)
                    if change and change > 0:
                        data.insider_buys += 1
                    elif change and change < 0:
                        data.insider_sells += 1

        # --- ESG (FMP primary, Finnhub fallback) ---
        fmp_esg = await self.fmp.get_esg_score(ticker)
        if fmp_esg:
            raw["fmp_esg"] = fmp_esg
            data.esg_score = fmp_esg.get("ESGScore") or fmp_esg.get("totalEsg")
            data.esg_environmental = _esg_rating(
                fmp_esg.get("environmentalScore") or fmp_esg.get("environmentScore")
            )
            data.esg_social = _esg_rating(
                fmp_esg.get("socialScore")
            )
            data.esg_governance = _esg_rating(
                fmp_esg.get("governanceScore")
            )
        elif self.finnhub:
            esg = await self.finnhub.get_esg_score(ticker)
            if esg:
                raw["finnhub_esg"] = esg
                data.esg_score = esg.get("totalEsg")
                data.esg_environmental = _esg_rating(esg.get("environmentScore"))
                data.esg_social = _esg_rating(esg.get("socialScore"))
                data.esg_governance = _esg_rating(esg.get("governanceScore"))

        # --- Social sentiment (FMP) ---
        sentiment = await self.fmp.get_social_sentiment(ticker)
        if sentiment:
            raw["fmp_sentiment"] = sentiment
            data.sentiment_score = sentiment.get("score") or sentiment.get("sentiment")
            data.sentiment_label = sentiment.get("label", "")

        # --- Analyst targets (FMP supplement if yfinance didn't have them) ---
        if data.analyst_target_mean is None:
            targets = await self.fmp.get_analyst_targets(ticker)
            if targets:
                raw["fmp_analyst"] = targets
                data.analyst_target_low = targets.get("low")
                data.analyst_target_high = targets.get("high")
                data.analyst_target_mean = targets.get("avg")
                data.analyst_consensus = targets.get("consensus", "")

        # --- Historical prices (yfinance primary, FMP fallback, AV backup) ---
        hist = await self.yf.get_historical_prices(ticker)
        if hist:
            data.historical_prices = hist
            raw["yf_historical_count"] = len(hist)
        else:
            hist = await self.fmp.get_historical_prices(ticker)
            if hist:
                data.historical_prices = hist
                raw["fmp_historical_count"] = len(hist)
            else:
                hist = await self.alphavantage.get_daily_prices(ticker)
                if hist:
                    data.historical_prices = hist
                    raw["av_historical_count"] = len(hist)

        # --- News (yfinance primary, FMP fallback, Finnhub last resort) ---
        news = await self.yf.get_news(ticker)
        if news:
            data.news_articles = news[:5]
            raw["yf_news_count"] = len(news)
        else:
            fmp_news = await self.fmp.get_news(ticker)
            if fmp_news:
                data.news_articles = [
                    {
                        "title": n.get("title", ""),
                        "summary": n.get("text", ""),
                        "date": n.get("publishedDate", ""),
                        "url": n.get("url", ""),
                    }
                    for n in fmp_news[:5]
                ]
                raw["fmp_news_count"] = len(fmp_news)
            elif self.finnhub:
                fh_news = await self.finnhub.get_news(ticker)
                if fh_news:
                    data.news_articles = [
                        {
                            "title": n.get("headline", ""),
                            "summary": n.get("summary", ""),
                            "date": n.get("datetime", ""),
                            "url": n.get("url", ""),
                        }
                        for n in fh_news[:5]
                    ]
                    raw["finnhub_news_count"] = len(fh_news)

        # --- SEC EDGAR 10-K ---
        data.edgar_10k_url = await self.edgar.get_10k_url(ticker)

        data.raw_data = raw
        return data


def _esg_rating(score: float | None) -> str:
    """Convert numeric ESG sub-score to a label."""
    if score is None:
        return ""
    if score >= 70:
        return "Leader"
    if score >= 50:
        return "Average"
    if score >= 30:
        return "Below Average"
    return "Laggard"
