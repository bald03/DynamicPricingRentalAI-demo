import uuid
from datetime import date

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.historical_price import HistoricalPrice


class HistoricalPriceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def average_price_for_window(self, listing_id: uuid.UUID, date_from: date, date_to: date) -> float | None:
        stmt = select(func.avg(HistoricalPrice.price)).where(
            and_(
                HistoricalPrice.listing_id == listing_id,
                HistoricalPrice.stay_date >= date_from,
                HistoricalPrice.stay_date <= date_to,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def average_occupancy_for_window(self, listing_id: uuid.UUID, date_from: date, date_to: date) -> float | None:
        stmt = select(func.avg(HistoricalPrice.occupancy_rate)).where(
            and_(
                HistoricalPrice.listing_id == listing_id,
                HistoricalPrice.stay_date >= date_from,
                HistoricalPrice.stay_date <= date_to,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()
