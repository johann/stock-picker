import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, SessionLocal, engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def scheduled_screening_job() -> None:
    """Run the daily screening pipeline."""
    from app.services.screener import run_screening

    logger.info("Scheduled screening job starting")
    db = SessionLocal()
    try:
        picks = await run_screening(db)
        logger.info("Scheduled screening complete: %d picks", len(picks))
    except Exception as e:
        logger.error("Scheduled screening failed: %s", e)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    scheduler.add_job(
        scheduled_screening_job,
        "cron",
        hour=settings.screener_schedule_hour,
        minute=settings.screener_schedule_minute,
        id="daily_screening",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Scheduler started — daily screening at %02d:%02d",
        settings.screener_schedule_hour,
        settings.screener_schedule_minute,
    )
    yield
    scheduler.shutdown()


app = FastAPI(title="Stock Picker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Import and include routers
from app.routers import pages, picks, scheduler as sched_router, stocks  # noqa: E402

app.include_router(pages.router)
app.include_router(stocks.router)
app.include_router(picks.router)
app.include_router(sched_router.router)
