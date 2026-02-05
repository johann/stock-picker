from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class StockData:
    """Aggregated data for a single stock from all providers."""
    ticker: str = ""
    price: float | None = None
    name: str = ""
    sector: str = ""
    description: str = ""

    # Insider activity
    insider_buys: int = 0
    insider_sells: int = 0

    # Institutional ownership
    institutional_pct: float | None = None

    # ESG
    esg_score: float | None = None
    esg_environmental: str = ""
    esg_social: str = ""
    esg_governance: str = ""

    # Sentiment
    sentiment_score: float | None = None
    sentiment_label: str = ""

    # Analyst targets
    analyst_target_low: float | None = None
    analyst_target_high: float | None = None
    analyst_target_mean: float | None = None
    analyst_consensus: str = ""

    # Price history (recent first)
    historical_prices: list[dict] = field(default_factory=list)

    # News
    news_articles: list[dict] = field(default_factory=list)

    # SEC EDGAR
    edgar_10k_url: str = ""

    # Raw data for debugging
    raw_data: dict = field(default_factory=dict)


class BaseProvider(ABC):
    """Abstract base for all data providers."""

    @abstractmethod
    async def close(self) -> None:
        """Clean up resources."""
        ...
