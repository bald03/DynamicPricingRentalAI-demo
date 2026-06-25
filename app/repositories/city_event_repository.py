from datetime import date, datetime, time

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models.city_event import CityEvent


class CityEventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert(
        self,
        source: str,
        external_id: str,
        city: str,
        title: str,
        description: str | None,
        category: str | None,
        venue_name: str | None,
        district: str | None,
        popularity_score: float | None,
        start_at: datetime | None,
        end_at: datetime | None,
        latitude: float | None,
        longitude: float | None,
        source_url: str | None,
        raw_payload: dict,
    ) -> CityEvent:
        stmt = select(CityEvent).where(
            and_(CityEvent.source == source, CityEvent.external_id == external_id)
        )
        entity = self.db.execute(stmt).scalar_one_or_none()
        if entity is None:
            entity = CityEvent(
                source=source,
                external_id=external_id,
                city=city,
                title=title,
                description=description,
                category=category,
                venue_name=venue_name,
                district=district,
                popularity_score=popularity_score,
                start_at=start_at,
                end_at=end_at,
                latitude=latitude,
                longitude=longitude,
                source_url=source_url,
                raw_payload=raw_payload,
            )
            self.db.add(entity)
        else:
            entity.city = city
            entity.title = title
            entity.description = description
            entity.category = category
            entity.venue_name = venue_name
            entity.district = district
            entity.popularity_score = popularity_score
            entity.start_at = start_at
            entity.end_at = end_at
            entity.latitude = latitude
            entity.longitude = longitude
            entity.source_url = source_url
            entity.raw_payload = raw_payload

        self.db.flush()
        return entity

    def search(self, city: str, query: str | None, limit: int, start_from: date | None = None) -> list[CityEvent]:
        stmt = select(CityEvent).where(CityEvent.city.ilike(city)).order_by(CityEvent.start_at.desc())
        if start_from is not None:
            stmt = stmt.where(CityEvent.start_at >= datetime.combine(start_from, time.min))
        if query:
            pattern = f"%{query}%"
            stmt = stmt.where(
                or_(
                    CityEvent.title.ilike(pattern),
                    CityEvent.description.ilike(pattern),
                    CityEvent.category.ilike(pattern),
                )
            )
        stmt = stmt.limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def count(self, city: str, query: str | None, start_from: date | None = None) -> int:
        stmt = select(func.count(CityEvent.id)).where(CityEvent.city.ilike(city))
        if start_from is not None:
            stmt = stmt.where(CityEvent.start_at >= datetime.combine(start_from, time.min))
        if query:
            pattern = f"%{query}%"
            stmt = stmt.where(
                or_(
                    CityEvent.title.ilike(pattern),
                    CityEvent.description.ilike(pattern),
                    CityEvent.category.ilike(pattern),
                )
            )
        return int(self.db.execute(stmt).scalar_one())

    def list_filtered(
        self,
        city: str,
        date_from: date | None,
        date_to: date | None,
        category: str | None,
        limit: int,
    ) -> list[CityEvent]:
        stmt = select(CityEvent).where(CityEvent.city.ilike(city)).order_by(CityEvent.start_at.asc())
        if date_from is not None:
            stmt = stmt.where(CityEvent.start_at >= datetime.combine(date_from, time.min))
        if date_to is not None:
            stmt = stmt.where(CityEvent.start_at <= datetime.combine(date_to, time.max))
        if category:
            stmt = stmt.where(CityEvent.category.ilike(category))
        stmt = stmt.limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def list_for_reindex(self, city: str | None, start_date: date | None, limit: int) -> list[CityEvent]:
        stmt = select(CityEvent).order_by(CityEvent.start_at.desc())
        if city:
            stmt = stmt.where(CityEvent.city.ilike(city))
        if start_date:
            stmt = stmt.where(CityEvent.start_at >= datetime.combine(start_date, time.min))
        stmt = stmt.limit(limit)
        return list(self.db.execute(stmt).scalars().all())
