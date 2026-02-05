# Stock Picker

Daily US stock screener that finds tickers priced $3–$20 meeting 90%+ of screening criteria, presents top 3 picks with comprehensive data, managed via a web dashboard.

## Stack

- **Backend**: Python 3.11+ · FastAPI · SQLAlchemy · SQLite · APScheduler
- **Frontend**: Jinja2 · HTMX · Pico CSS
- **Data APIs**: Finnhub · Financial Modeling Prep · SEC EDGAR · Alpha Vantage

## Quick Start

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env with your API keys

# Seed the watchlist with sample stocks
python -m app.seed

# Run the app
uvicorn app.main:app --reload
```

Open http://localhost:8000 to view the dashboard.

## API Keys (Free Tiers)

| Provider | Free Tier | Sign Up |
|----------|-----------|---------|
| Finnhub | 60 req/min | https://finnhub.io |
| FMP | 250 req/day | https://financialmodelingprep.com |
| Alpha Vantage | 25 req/day | https://www.alphavantage.co |
| SEC EDGAR | Unlimited (10/sec) | No key needed |

## Screening Criteria

Each stock is scored on 8 binary criteria. A stock passes if it meets 7 or more (≥ 87.5%):

1. **Price range**: $3 ≤ price ≤ $20
2. **Insider activity**: Net insider buys > 0 (last 3 months)
3. **Institutional ownership**: ≥ 20%
4. **ESG score**: Overall ≥ "Average" or 2+ sub-ratings at "Average"+"Leader"
5. **Social sentiment**: Strongly positive sentiment score
6. **2-6 week momentum**: Stable or positive price change
7. **6wk-2yr trend**: Positive long-term slope
8. **Government alignment**: Sector/keywords match known legislation

Top 3 picks are selected by total score, with ties broken by sentiment.

## Pages

- **Dashboard** (`/`) — Today's top 3 picks with full detail cards
- **Watchlist** (`/watchlist`) — Manage stocks: add, remove, toggle active
- **History** (`/history`) — Browse past daily picks
- **Status** (`/status`) — Scheduler info + manual run trigger

## Scheduler

The screener runs daily at 6:30 AM (configurable via `SCREENER_SCHEDULE_HOUR` and `SCREENER_SCHEDULE_MINUTE` in `.env`). You can also trigger a manual run from the Status page or via `POST /api/run-screening`.

## API Endpoints

- `GET /api/stocks` — List all watchlist stocks
- `POST /api/stocks` — Add a stock
- `PATCH /api/stocks/{id}` — Update a stock
- `DELETE /api/stocks/{id}` — Remove a stock
- `GET /api/picks/today` — Today's picks
- `GET /api/picks/history` — Historical picks
- `POST /api/run-screening` — Trigger manual screening
- `GET /api/scheduler-status` — Scheduler status
