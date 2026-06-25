from datetime import date

from sqlalchemy.orm import Session

from app.repositories.city_event_repository import CityEventRepository
from app.schemas.events import EventListResponse, EventSearchResponse


class EventService:
    def __init__(self, db: Session) -> None:
        self.repository = CityEventRepository(db)

    def search(self, city: str, query: str | None, limit: int, start_from: date | None = None) -> EventSearchResponse:
        total = self.repository.count(city=city, query=query, start_from=start_from)
        items = self.repository.search(city=city, query=query, limit=limit, start_from=start_from)
        return EventSearchResponse(total=total, items=items)

    def list_events(
        self,
        city: str,
        date_from: date | None,
        date_to: date | None,
        category: str | None,
        limit: int,
    ) -> EventListResponse:
        items = self.repository.list_filtered(
            city=city,
            date_from=date_from,
            date_to=date_to,
            category=category,
            limit=limit,
        )
        return EventListResponse(items=items)
