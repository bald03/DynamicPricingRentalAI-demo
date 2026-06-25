import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ListingCreateRequest(BaseModel):
    city: str
    district: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    apartment_type: str
    rooms: int = Field(ge=1)
    guests: int = Field(ge=1)
    base_price: float = Field(gt=0)
    amenities: list[str] = Field(default_factory=list)


class ListingResponse(BaseModel):
    id: uuid.UUID
    city: str
    district: str | None
    latitude: float | None
    longitude: float | None
    apartment_type: str
    rooms: int
    guests: int
    base_price: float
    amenities: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
