from datetime import date, datetime

from pydantic import BaseModel


class StockCreate(BaseModel):
    ticker: str
    name: str
    sector: str = ""


class StockUpdate(BaseModel):
    name: str | None = None
    sector: str | None = None
    is_active: bool | None = None


class StockResponse(BaseModel):
    id: int
    ticker: str
    name: str
    sector: str
    is_active: bool
    added_at: datetime

    model_config = {"from_attributes": True}


class DailyPickResponse(BaseModel):
    id: int
    stock_id: int
    picked_at: date
    rank: int
    price: float | None
    insider_buys: int
    insider_sells: int
    institutional_pct: float | None
    esg_score: float | None
    esg_environmental: str
    esg_social: str
    esg_governance: str
    sentiment_score: float | None
    sentiment_label: str
    analyst_target_low: float | None
    analyst_target_high: float | None
    analyst_target_mean: float | None
    analyst_consensus: str
    description: str
    ai_relevance: str
    sector_context: str
    govt_alignment: str
    edgar_10k_url: str
    news_articles: list | None = None
    price_change_2_6wk: float | None
    price_change_6wk_2yr: float | None
    simply_wall_st_url: str
    marketbeat_url: str
    takeaway: str

    model_config = {"from_attributes": True}


class DailyPickWithStock(DailyPickResponse):
    stock: StockResponse


class ScreeningResultResponse(BaseModel):
    id: int
    stock_id: int
    screened_at: date
    price: float | None
    criteria_met: int
    criteria_total: int
    score_details: dict | None = None
    passed: bool

    model_config = {"from_attributes": True}
