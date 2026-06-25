import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.listing import Listing


class ListingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        city: str,
        district: str | None,
        latitude: float | None,
        longitude: float | None,
        apartment_type: str,
        rooms: int,
        guests: int,
        base_price: float,
        amenities: list[str],
    ) -> Listing:
        listing = Listing(
            city=city,
            district=district,
            latitude=latitude,
            longitude=longitude,
            apartment_type=apartment_type,
            rooms=rooms,
            guests=guests,
            base_price=base_price,
            amenities=amenities,
        )
        self.db.add(listing)
        self.db.flush()
        return listing

    def get_by_id(self, listing_id: uuid.UUID) -> Listing | None:
        stmt = select(Listing).where(Listing.id == listing_id)
        return self.db.execute(stmt).scalar_one_or_none()
