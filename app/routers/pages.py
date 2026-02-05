"""HTML page routes rendered with Jinja2."""

from collections import OrderedDict
from datetime import date

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.models.daily_pick import DailyPick
from app.models.stock import Stock

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    today = date.today()
    picks = (
        db.query(DailyPick)
        .options(joinedload(DailyPick.stock))
        .filter(DailyPick.picked_at == today)
        .order_by(DailyPick.rank)
        .all()
    )
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "active_page": "dashboard",
        "today": today.strftime("%B %d, %Y"),
        "picks": picks,
    })


@router.get("/watchlist", response_class=HTMLResponse)
def watchlist(request: Request, db: Session = Depends(get_db)):
    stocks = db.query(Stock).order_by(Stock.ticker).all()
    return templates.TemplateResponse("watchlist.html", {
        "request": request,
        "active_page": "watchlist",
        "stocks": stocks,
    })


@router.get("/history", response_class=HTMLResponse)
def history(request: Request, db: Session = Depends(get_db)):
    picks = (
        db.query(DailyPick)
        .options(joinedload(DailyPick.stock))
        .order_by(DailyPick.picked_at.desc(), DailyPick.rank)
        .limit(90)  # last 30 days * 3 picks
        .all()
    )
    grouped: OrderedDict[str, list] = OrderedDict()
    for pick in picks:
        key = pick.picked_at.strftime("%B %d, %Y")
        grouped.setdefault(key, []).append(pick)

    return templates.TemplateResponse("history.html", {
        "request": request,
        "active_page": "history",
        "grouped_picks": grouped,
    })


@router.get("/status", response_class=HTMLResponse)
def status_page(request: Request, db: Session = Depends(get_db)):
    from app.main import scheduler

    jobs = scheduler.get_jobs()
    job_info = []
    for job in jobs:
        job_info.append({
            "id": job.id,
            "next_run": str(job.next_run_time) if job.next_run_time else None,
        })

    last_pick = (
        db.query(DailyPick)
        .order_by(DailyPick.picked_at.desc())
        .first()
    )
    total_picks = db.query(func.count(DailyPick.id)).scalar()
    active_stocks = db.query(func.count(Stock.id)).filter(Stock.is_active.is_(True)).scalar()

    return templates.TemplateResponse("status.html", {
        "request": request,
        "active_page": "status",
        "scheduler_running": scheduler.running,
        "schedule_hour": settings.screener_schedule_hour,
        "schedule_minute": settings.screener_schedule_minute,
        "jobs": job_info,
        "last_run": last_pick.picked_at.strftime("%B %d, %Y") if last_pick else None,
        "total_picks": total_picks,
        "active_stocks": active_stocks,
    })
