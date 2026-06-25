from datetime import date

from pydantic import BaseModel, Field


class RagSearchRequest(BaseModel):
    city: str
    query: str
    date_from: date | None = None
    date_to: date | None = None
    category: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    radius_km: float | None = Field(default=None, ge=0.1, le=100)
    top_k: int = Field(default=5, ge=1, le=30)


class RagSearchItem(BaseModel):
    score: float
    event_id: str | None
    city: str | None
    category: str | None
    district: str | None = None
    event_start_at: str | None
    popularity_score: float | None
    geo_lat: float | None = None
    geo_lon: float | None = None
    chunk_text: str
    source_url: str | None


class RagSearchResponse(BaseModel):
    query: str
    items: list[RagSearchItem]


class RagContextRequest(BaseModel):
    city: str
    apartment_context: str
    date: date
    category: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    radius_km: float | None = Field(default=None, ge=0.1, le=100)
    top_k: int = Field(default=7, ge=1, le=30)


class RagContextResponse(BaseModel):
    query: str
    context: str
    used_event_ids: list[str]
    items: list[RagSearchItem]
