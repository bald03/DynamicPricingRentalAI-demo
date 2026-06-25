import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EventSearchItem(BaseModel):
    id: uuid.UUID
    source: str
    external_id: str
    city: str
    title: str
    description: str | None
    category: str | None
    venue_name: str | None
    district: str | None
    popularity_score: float | None
    start_at: datetime | None
    end_at: datetime | None
    latitude: float | None
    longitude: float | None
    source_url: str | None

    model_config = ConfigDict(from_attributes=True)


class EventSearchResponse(BaseModel):
    total: int
    items: list[EventSearchItem]


class EventListResponse(BaseModel):
    items: list[EventSearchItem]


class EventsSearchQuery(BaseModel):
    city: str
    query: str | None = None
    limit: int = Field(default=20, ge=1, le=100)
