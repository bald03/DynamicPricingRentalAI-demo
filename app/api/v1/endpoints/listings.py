import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.listing import ListingCreateRequest, ListingResponse
from app.services.listing_service import ListingService

router = APIRouter()


@router.post("", response_model=ListingResponse)
def create_listing(payload: ListingCreateRequest, db: Session = Depends(get_db)) -> ListingResponse:
    service = ListingService(db)
    return service.create(payload)


@router.get("/{listing_id}", response_model=ListingResponse)
def get_listing(listing_id: uuid.UUID, db: Session = Depends(get_db)) -> ListingResponse:
    service = ListingService(db)
    return service.get_by_id(listing_id)
