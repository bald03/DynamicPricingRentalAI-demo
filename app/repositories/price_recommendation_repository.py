import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.models.price_recommendation import PriceRecommendation


class PriceRecommendationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        listing_id: uuid.UUID,
        date_from: date,
        date_to: date,
        base_price: float,
        recommended_price: float,
        price_delta_percent: float,
        confidence_score: float,
        top_factors: list[str],
        explanation: str,
    ) -> PriceRecommendation:
        entity = PriceRecommendation(
            listing_id=listing_id,
            date_from=date_from,
            date_to=date_to,
            base_price=base_price,
            recommended_price=recommended_price,
            price_delta_percent=price_delta_percent,
            confidence_score=confidence_score,
            top_factors=top_factors,
            explanation=explanation,
        )
        self.db.add(entity)
        self.db.flush()
        return entity
