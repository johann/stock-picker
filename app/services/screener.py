"""Main screening pipeline orchestrator."""

import logging
from datetime import date

from sqlalchemy.orm import Session

from app.data_providers.aggregator import DataAggregator
from app.models.daily_pick import DailyPick
from app.models.screening_result import ScreeningResult
from app.models.stock import Stock
from app.services.scorer import score_stock

logger = logging.getLogger(__name__)


async def run_screening(db: Session) -> list[DailyPick]:
    """Run the full screening pipeline.

    1. Fetch all active stocks from watchlist
    2. Gather data from providers for each stock
    3. Score each stock against 8 criteria
    4. Select top 3 passing stocks
    5. Store screening results and daily picks
    """
    today = date.today()

    # Check if we already ran today
    existing = db.query(DailyPick).filter(DailyPick.picked_at == today).first()
    if existing:
        logger.info("Screening already ran today (%s), skipping", today)
        return db.query(DailyPick).filter(DailyPick.picked_at == today).order_by(DailyPick.rank).all()

    # Get active stocks
    active_stocks = db.query(Stock).filter(Stock.is_active.is_(True)).all()
    if not active_stocks:
        logger.warning("No active stocks in watchlist")
        return []

    logger.info("Starting screening for %d active stocks", len(active_stocks))

    aggregator = DataAggregator()
    scored_stocks: list[tuple[Stock, dict, object]] = []

    try:
        for stock in active_stocks:
            try:
                logger.info("Fetching data for %s", stock.ticker)
                stock_data = await aggregator.get_stock_data(stock.ticker)

                # Update stock name/sector if we got better data
                if stock_data.name and not stock.name:
                    stock.name = stock_data.name
                if stock_data.sector and not stock.sector:
                    stock.sector = stock_data.sector

                score_result = score_stock(stock_data)
                scored_stocks.append((stock, score_result, stock_data))

                # Store screening result
                screening = ScreeningResult(
                    stock_id=stock.id,
                    screened_at=today,
                    price=stock_data.price,
                    criteria_met=score_result["criteria_met"],
                    criteria_total=score_result["criteria_total"],
                    score_details={k: {"passed": v["passed"], "reason": v["reason"]}
                                   for k, v in score_result["criteria"].items()},
                    passed=score_result["passed"],
                )
                db.add(screening)
                logger.info(
                    "%s: %d/%d criteria met (%s)",
                    stock.ticker,
                    score_result["criteria_met"],
                    score_result["criteria_total"],
                    "PASS" if score_result["passed"] else "fail",
                )
            except Exception as e:
                logger.error("Error screening %s: %s", stock.ticker, e)

        # Select top 3: passing stocks sorted by criteria_met desc, then sentiment
        passing = [
            (stock, result, data)
            for stock, result, data in scored_stocks
            if result["passed"]
        ]
        passing.sort(
            key=lambda x: (
                x[1]["criteria_met"],
                x[2].sentiment_score if x[2].sentiment_score else 0,
            ),
            reverse=True,
        )
        top_3 = passing[:3]

        # If fewer than 3 pass, fill with best non-passing
        if len(top_3) < 3:
            non_passing = [
                (stock, result, data)
                for stock, result, data in scored_stocks
                if not result["passed"]
            ]
            non_passing.sort(key=lambda x: x[1]["criteria_met"], reverse=True)
            top_3.extend(non_passing[: 3 - len(top_3)])

        # Store daily picks
        picks: list[DailyPick] = []
        for rank, (stock, result, data) in enumerate(top_3, 1):
            pick = DailyPick(
                stock_id=stock.id,
                picked_at=today,
                rank=rank,
                price=data.price,
                insider_buys=data.insider_buys,
                insider_sells=data.insider_sells,
                institutional_pct=data.institutional_pct,
                esg_score=data.esg_score,
                esg_environmental=data.esg_environmental,
                esg_social=data.esg_social,
                esg_governance=data.esg_governance,
                sentiment_score=data.sentiment_score,
                sentiment_label=data.sentiment_label,
                analyst_target_low=data.analyst_target_low,
                analyst_target_high=data.analyst_target_high,
                analyst_target_mean=data.analyst_target_mean,
                analyst_consensus=data.analyst_consensus,
                description=data.description,
                ai_relevance=result.get("ai_relevance", ""),
                sector_context=f"{stock.sector} sector" if stock.sector else "",
                govt_alignment=result.get("govt_alignment", ""),
                edgar_10k_url=data.edgar_10k_url,
                news_articles=data.news_articles,
                price_change_2_6wk=result.get("price_change_2_6wk"),
                price_change_6wk_2yr=result.get("price_change_6wk_2yr"),
                simply_wall_st_url=f"https://simplywall.st/stocks/us/{stock.ticker.lower()}",
                marketbeat_url=f"https://www.marketbeat.com/stocks/{stock.ticker}",
                takeaway=_generate_takeaway(stock, result, data),
                raw_data=data.raw_data,
            )
            db.add(pick)
            picks.append(pick)
            logger.info("Pick #%d: %s (%d/%d)", rank, stock.ticker,
                        result["criteria_met"], result["criteria_total"])

        db.commit()
        logger.info("Screening complete: %d picks stored", len(picks))
        return picks

    finally:
        await aggregator.close()


def _generate_takeaway(stock: Stock, result: dict, data) -> str:
    """Generate a one-sentence takeaway for a pick."""
    parts = []
    met = result["criteria_met"]
    total = result["criteria_total"]
    parts.append(f"{stock.ticker} meets {met}/{total} screening criteria")

    if data.price:
        parts.append(f"at ${data.price:.2f}")

    highlights = []
    criteria = result["criteria"]
    if criteria.get("insider_activity", {}).get("passed"):
        highlights.append("positive insider buying")
    if criteria.get("govt_alignment", {}).get("passed"):
        highlights.append("government policy alignment")
    if criteria.get("sentiment", {}).get("passed"):
        highlights.append("strong social sentiment")

    if highlights:
        parts.append(f"with {', '.join(highlights)}")

    return " ".join(parts) + "."
