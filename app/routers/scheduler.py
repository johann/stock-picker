import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.screener import run_screening

logger = logging.getLogger(__name__)

router = APIRouter(tags=["scheduler"])


@router.post("/api/run-screening")
async def trigger_screening(db: Session = Depends(get_db)):
    """Manually trigger the screening pipeline."""
    picks = await run_screening(db)
    return {"status": "complete", "picks": len(picks)}


@router.post("/run-screening")
async def trigger_screening_htmx(db: Session = Depends(get_db)):
    """Manually trigger screening (HTMX form post, redirects to dashboard)."""
    await run_screening(db)
    return RedirectResponse(url="/", status_code=303)


@router.get("/api/scheduler-status")
async def scheduler_status():
    """Get scheduler status."""
    from app.main import scheduler

    jobs = scheduler.get_jobs()
    job_info = []
    for job in jobs:
        job_info.append({
            "id": job.id,
            "next_run": str(job.next_run_time) if job.next_run_time else None,
        })
    return {
        "running": scheduler.running,
        "jobs": job_info,
    }
