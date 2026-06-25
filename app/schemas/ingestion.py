from datetime import date

from pydantic import BaseModel, Field


class IngestEventsRequest(BaseModel):
    location: str = Field(description="KudaGo location slug, e.g. kzn, msk, spb")
    page_size: int = Field(default=50, ge=1, le=100)
    max_pages: int = Field(default=2, ge=1, le=20)
    actual_since: date | None = Field(default=None, description="Ingest events active since this date")
    categories: list[str] = Field(default_factory=list, description="Optional KudaGo categories filter")


class IngestWeatherRequest(BaseModel):
    city: str
    latitude: float
    longitude: float
    date_from: date
    date_to: date


class IngestionResponse(BaseModel):
    job_id: str
    status: str
    processed_count: int


class IngestSeedEventsRequest(BaseModel):
    city: str
    district: str | None = None
    start_date: date
    days: int = Field(default=30, ge=7, le=180)
    items_count: int = Field(default=40, ge=20, le=200)


class ReindexEventsRequest(BaseModel):
    city: str | None = None
    start_date: date | None = None
    limit: int = Field(default=500, ge=1, le=5000)
