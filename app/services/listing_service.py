import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.listing_repository import ListingRepository
from app.schemas.listing import ListingCreateRequest


class ListingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ListingRepository(db)

    def create(self, payload: ListingCreateRequest):
        listing = self.repository.create(
            city=payload.city,
            district=payload.district,
            latitude=payload.latitude,
            longitude=payload.longitude,
            apartment_type=payload.apartment_type,
            rooms=payload.rooms,
            guests=payload.guests,
            base_price=payload.base_price,
            amenities=payload.amenities,
        )
        self.db.commit()
        self.db.refresh(listing)
        return listing

    def get_by_id(self, listing_id: uuid.UUID):
        listing = self.repository.get_by_id(listing_id)
        if listing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
        return listing
