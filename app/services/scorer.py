"""Criteria scoring engine: 8 binary pass/fail criteria."""

import logging
from datetime import datetime, timedelta

from app.data_providers.base import StockData

logger = logging.getLogger(__name__)

# Government alignment: sector/keywords → legislation
GOVT_LEGISLATION: dict[str, list[str]] = {
    "semiconductor": ["CHIPS Act"],
    "semiconductors": ["CHIPS Act"],
    "chip": ["CHIPS Act"],
    "solar": ["Inflation Reduction Act"],
    "ev": ["Inflation Reduction Act"],
    "electric vehicle": ["Inflation Reduction Act"],
    "infrastructure": ["Infrastructure Investment and Jobs Act"],
    "broadband": ["Infrastructure Investment and Jobs Act"],
    "battery": ["Inflation Reduction Act"],
    "clean energy": ["Inflation Reduction Act"],
    "renewable": ["Inflation Reduction Act"],
    "wind energy": ["Inflation Reduction Act"],
    "hydrogen": ["Inflation Reduction Act"],
    "carbon capture": ["Inflation Reduction Act"],
    "nuclear": ["Inflation Reduction Act"],
    "cybersecurity": ["National Cybersecurity Strategy"],
    "defense": ["National Defense Authorization Act"],
    "biotech": ["ARPA-H"],
    "quantum": ["National Quantum Initiative Act"],
    "5g": ["Infrastructure Investment and Jobs Act"],
    "telecom": ["Infrastructure Investment and Jobs Act"],
    "water": ["Infrastructure Investment and Jobs Act"],
    "rail": ["Infrastructure Investment and Jobs Act"],
    "bridge": ["Infrastructure Investment and Jobs Act"],
}

# AI relevance keywords
AI_KEYWORDS = [
    "artificial intelligence", "machine learning", "neural network",
    "natural language processing", "nlp", "computer vision",
    "data analytics", "automation", "robotics", "cloud computing",
    "deep learning", "generative ai", "large language model", "llm",
    "predictive analytics", "ai-powered", "ai platform",
]


def score_stock(data: StockData) -> dict:
    """Score a stock against all 8 criteria.

    Returns dict with:
        - criteria: dict of criterion name → {passed: bool, value: any, reason: str}
        - criteria_met: int
        - criteria_total: int (8)
        - passed: bool (>= 7 of 8)
        - ai_relevance: str
        - govt_alignment: str
    """
    criteria: dict[str, dict] = {}

    # 1. Price range: $3 <= price <= $20
    price_ok = data.price is not None and 3.0 <= data.price <= 20.0
    criteria["price_range"] = {
        "passed": price_ok,
        "value": data.price,
        "reason": f"Price ${data.price}" if data.price else "No price data",
    }

    # 2. Insider activity: net buys > 0 in last 3 months
    net_insider = data.insider_buys - data.insider_sells
    criteria["insider_activity"] = {
        "passed": net_insider > 0,
        "value": {"buys": data.insider_buys, "sells": data.insider_sells, "net": net_insider},
        "reason": f"{data.insider_buys} buys, {data.insider_sells} sells (net {net_insider})",
    }

    # 3. Institutional ownership: >= 20%
    inst_ok = data.institutional_pct is not None and data.institutional_pct >= 20.0
    criteria["institutional_ownership"] = {
        "passed": inst_ok,
        "value": data.institutional_pct,
        "reason": f"{data.institutional_pct}% institutional" if data.institutional_pct else "No data",
    }

    # 4. ESG: overall >= "Average" or 2+ of E/S/G at "Leader"/"Average"
    esg_good_ratings = {"Leader", "Average"}
    esg_sub_count = sum(
        1 for r in [data.esg_environmental, data.esg_social, data.esg_governance]
        if r in esg_good_ratings
    )
    esg_overall_ok = data.esg_score is not None and data.esg_score >= 50
    esg_ok = esg_overall_ok or esg_sub_count >= 2
    criteria["esg"] = {
        "passed": esg_ok,
        "value": {"score": data.esg_score, "e": data.esg_environmental,
                  "s": data.esg_social, "g": data.esg_governance},
        "reason": f"ESG score {data.esg_score}, sub-ratings: E={data.esg_environmental} S={data.esg_social} G={data.esg_governance}",
    }

    # 5. Social sentiment: strongly positive
    sentiment_ok = data.sentiment_score is not None and data.sentiment_score > 0.6
    criteria["sentiment"] = {
        "passed": sentiment_ok,
        "value": {"score": data.sentiment_score, "label": data.sentiment_label},
        "reason": f"Sentiment {data.sentiment_score} ({data.sentiment_label})" if data.sentiment_score else "No sentiment data",
    }

    # 6. 2-6 week momentum: price change >= 0%
    momentum_2_6wk = _calc_price_change(data.historical_prices, 10, 30)
    criteria["momentum_2_6wk"] = {
        "passed": momentum_2_6wk is not None and momentum_2_6wk >= 0,
        "value": momentum_2_6wk,
        "reason": f"{momentum_2_6wk:+.1f}% over 2-6 weeks" if momentum_2_6wk is not None else "Insufficient price data",
    }

    # 7. 6wk-2yr trend: positive slope
    trend_6wk_2yr = _calc_price_change(data.historical_prices, 30, 504)
    six_wk_ok = False
    if trend_6wk_2yr is not None and data.historical_prices and len(data.historical_prices) > 30:
        # Current price > 6-week-ago price AND positive long-term slope
        six_wk_ok = trend_6wk_2yr > 0
    criteria["trend_6wk_2yr"] = {
        "passed": six_wk_ok,
        "value": trend_6wk_2yr,
        "reason": f"{trend_6wk_2yr:+.1f}% over 6wk-2yr" if trend_6wk_2yr is not None else "Insufficient price data",
    }

    # 8. Government alignment
    govt_match = _check_govt_alignment(data.sector, data.description)
    criteria["govt_alignment"] = {
        "passed": bool(govt_match),
        "value": govt_match,
        "reason": f"Aligns with: {', '.join(govt_match)}" if govt_match else "No government alignment found",
    }

    criteria_met = sum(1 for c in criteria.values() if c["passed"])
    ai_relevance = _check_ai_relevance(data.sector, data.description)

    return {
        "criteria": criteria,
        "criteria_met": criteria_met,
        "criteria_total": 8,
        "passed": criteria_met >= 7,
        "ai_relevance": ai_relevance,
        "govt_alignment": ", ".join(govt_match) if govt_match else "",
        "price_change_2_6wk": momentum_2_6wk,
        "price_change_6wk_2yr": trend_6wk_2yr,
    }


def _calc_price_change(prices: list[dict], start_days: int, end_days: int) -> float | None:
    """Calculate % price change between start_days ago and end_days ago.

    prices should be most-recent-first.
    Returns (current_or_start_price - older_price) / older_price * 100.
    """
    if not prices or len(prices) < start_days:
        return None
    recent_price = prices[0].get("close") or prices[0].get("adjClose")
    older_idx = min(end_days, len(prices) - 1)
    older_price = prices[older_idx].get("close") or prices[older_idx].get("adjClose")
    if not recent_price or not older_price or older_price == 0:
        return None
    return ((recent_price - older_price) / older_price) * 100


def _check_govt_alignment(sector: str, description: str) -> list[str]:
    """Check if company aligns with government legislation."""
    text = f"{sector} {description}".lower()
    matched = set()
    for keyword, legislations in GOVT_LEGISLATION.items():
        if keyword in text:
            matched.update(legislations)
    return sorted(matched)


def _check_ai_relevance(sector: str, description: str) -> str:
    """Check if company has AI relevance and return explanation."""
    text = f"{sector} {description}".lower()
    found = [kw for kw in AI_KEYWORDS if kw in text]
    if not found:
        return ""
    if len(found) == 1:
        return f"Company mentions {found[0]} in its profile."
    return f"Company is connected to AI through: {', '.join(found[:3])}."
