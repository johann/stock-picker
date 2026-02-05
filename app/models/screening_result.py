from datetime import date

from sqlalchemy import JSON, Boolean, Date, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ScreeningResult(Base):
    __tablename__ = "screening_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id"), nullable=False)
    screened_at: Mapped[date] = mapped_column(Date, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=True)
    criteria_met: Mapped[int] = mapped_column(Integer, default=0)
    criteria_total: Mapped[int] = mapped_column(Integer, default=8)
    score_details: Mapped[dict] = mapped_column(JSON, default=dict)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)

    stock = relationship("Stock", back_populates="screening_results")

    def __repr__(self) -> str:
        return f"<ScreeningResult {self.stock_id} {self.screened_at} {self.criteria_met}/{self.criteria_total}>"
