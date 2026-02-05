import logging
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.daily_pick import DailyPick

logger = logging.getLogger(__name__)

router = APIRouter(tags=["picks"])


@router.get("/api/picks/today")
def get_today_picks(db: Session = Depends(get_db)):
    """Get today's picks."""
    today = date.today()
    picks = (
        db.query(DailyPick)
        .options(joinedload(DailyPick.stock))
        .filter(DailyPick.picked_at == today)
        .order_by(DailyPick.rank)
        .all()
    )
    return picks


@router.get("/api/picks/history")
def get_picks_history(limit: int = 30, db: Session = Depends(get_db)):
    """Get historical picks grouped by date."""
    picks = (
        db.query(DailyPick)
        .options(joinedload(DailyPick.stock))
        .order_by(DailyPick.picked_at.desc(), DailyPick.rank)
        .limit(limit * 3)
        .all()
    )
    return picks


@router.get("/api/picks/{pick_date}")
def get_picks_by_date(pick_date: date, db: Session = Depends(get_db)):
    """Get picks for a specific date."""
    picks = (
        db.query(DailyPick)
        .options(joinedload(DailyPick.stock))
        .filter(DailyPick.picked_at == pick_date)
        .order_by(DailyPick.rank)
        .all()
    )
    return picks
