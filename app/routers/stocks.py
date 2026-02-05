import logging

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.stock import Stock
from app.schemas.stock import StockCreate, StockResponse, StockUpdate

logger = logging.getLogger(__name__)

router = APIRouter(tags=["stocks"])


# --- API endpoints ---

@router.get("/api/stocks", response_model=list[StockResponse])
def list_stocks(db: Session = Depends(get_db)):
    return db.query(Stock).order_by(Stock.ticker).all()


@router.post("/api/stocks", response_model=StockResponse)
def create_stock(stock: StockCreate, db: Session = Depends(get_db)):
    existing = db.query(Stock).filter(Stock.ticker == stock.ticker.upper()).first()
    if existing:
        return existing
    db_stock = Stock(
        ticker=stock.ticker.upper(),
        name=stock.name,
        sector=stock.sector,
    )
    db.add(db_stock)
    db.commit()
    db.refresh(db_stock)
    return db_stock


@router.patch("/api/stocks/{stock_id}", response_model=StockResponse)
def update_stock(stock_id: int, update: StockUpdate, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Stock not found")
    if update.name is not None:
        stock.name = update.name
    if update.sector is not None:
        stock.sector = update.sector
    if update.is_active is not None:
        stock.is_active = update.is_active
    db.commit()
    db.refresh(stock)
    return stock


@router.delete("/api/stocks/{stock_id}")
def delete_stock(stock_id: int, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if stock:
        db.delete(stock)
        db.commit()
    return {"ok": True}


# --- HTMX / Form endpoints ---

@router.post("/stocks/add")
def add_stock_form(
    ticker: str = Form(...),
    name: str = Form(""),
    sector: str = Form(""),
    db: Session = Depends(get_db),
):
    """Add a stock from the watchlist form."""
    ticker = ticker.strip().upper()
    existing = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not existing:
        db_stock = Stock(ticker=ticker, name=name, sector=sector)
        db.add(db_stock)
        db.commit()
    return RedirectResponse(url="/watchlist", status_code=303)


@router.post("/stocks/{stock_id}/toggle")
def toggle_stock(stock_id: int, db: Session = Depends(get_db)):
    """Toggle stock active status (HTMX)."""
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if stock:
        stock.is_active = not stock.is_active
        db.commit()
    return RedirectResponse(url="/watchlist", status_code=303)


@router.post("/stocks/{stock_id}/delete")
def delete_stock_form(stock_id: int, db: Session = Depends(get_db)):
    """Delete a stock from watchlist form."""
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if stock:
        db.delete(stock)
        db.commit()
    return RedirectResponse(url="/watchlist", status_code=303)
