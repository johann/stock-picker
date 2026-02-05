from datetime import date

from sqlalchemy import JSON, Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DailyPick(Base):
    __tablename__ = "daily_picks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id"), nullable=False)
    picked_at: Mapped[date] = mapped_column(Date, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=True)

    # Insider activity
    insider_buys: Mapped[int] = mapped_column(Integer, default=0)
    insider_sells: Mapped[int] = mapped_column(Integer, default=0)

    # Institutional ownership
    institutional_pct: Mapped[float] = mapped_column(Float, nullable=True)

    # ESG
    esg_score: Mapped[float] = mapped_column(Float, nullable=True)
    esg_environmental: Mapped[str] = mapped_column(String(20), default="")
    esg_social: Mapped[str] = mapped_column(String(20), default="")
    esg_governance: Mapped[str] = mapped_column(String(20), default="")

    # Sentiment
    sentiment_score: Mapped[float] = mapped_column(Float, nullable=True)
    sentiment_label: Mapped[str] = mapped_column(String(20), default="")

    # Analyst targets
    analyst_target_low: Mapped[float] = mapped_column(Float, nullable=True)
    analyst_target_high: Mapped[float] = mapped_column(Float, nullable=True)
    analyst_target_mean: Mapped[float] = mapped_column(Float, nullable=True)
    analyst_consensus: Mapped[str] = mapped_column(String(20), default="")

    # Company info
    description: Mapped[str] = mapped_column(Text, default="")
    ai_relevance: Mapped[str] = mapped_column(Text, default="")
    sector_context: Mapped[str] = mapped_column(Text, default="")
    govt_alignment: Mapped[str] = mapped_column(Text, default="")

    # Filings
    edgar_10k_url: Mapped[str] = mapped_column(String(500), default="")

    # News
    news_articles: Mapped[dict] = mapped_column(JSON, default=list)

    # Price changes
    price_change_2_6wk: Mapped[float] = mapped_column(Float, nullable=True)
    price_change_6wk_2yr: Mapped[float] = mapped_column(Float, nullable=True)

    # External links
    simply_wall_st_url: Mapped[str] = mapped_column(String(500), default="")
    marketbeat_url: Mapped[str] = mapped_column(String(500), default="")

    # Summary
    takeaway: Mapped[str] = mapped_column(Text, default="")
    raw_data: Mapped[dict] = mapped_column(JSON, default=dict)

    stock = relationship("Stock", back_populates="daily_picks")

    def __repr__(self) -> str:
        return f"<DailyPick #{self.rank} {self.stock_id} {self.picked_at}>"
