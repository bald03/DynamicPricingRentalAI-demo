from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.events import EventListResponse, EventSearchResponse
from app.services.event_service import EventService

router = APIRouter()


@router.get("/search", response_model=EventSearchResponse)
def search_events(
    city: str = Query(..., description="City name, e.g. Kazan"),
    query: str | None = Query(default=None, description="Keyword for title/description/category"),
    start_from: date | None = Query(default=None, description="Filter events with start_at >= date"),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> EventSearchResponse:
    service = EventService(db)
    return service.search(city=city, query=query, limit=limit, start_from=start_from)


@router.get("", response_model=EventListResponse)
def list_events(
    city: str = Query(..., description="City name"),
    date_from: date | None = Query(default=None, description="Start date inclusive"),
    date_to: date | None = Query(default=None, description="End date inclusive"),
    category: str | None = Query(default=None, description="Event category, e.g. concert"),
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> EventListResponse:
    service = EventService(db)
    return service.list_events(city=city, date_from=date_from, date_to=date_to, category=category, limit=limit)
