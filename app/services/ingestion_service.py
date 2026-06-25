from datetime import UTC, date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.integrations.kudago_client import KudaGoClient
from app.integrations.openmeteo_client import OpenMeteoClient
from app.integrations.qdrant_event_indexer import QdrantEventIndexer
from app.repositories.city_event_repository import CityEventRepository
from app.repositories.ingestion_job_repository import IngestionJobRepository
from app.repositories.weather_repository import WeatherRepository
from app.schemas.ingestion import (
    IngestEventsRequest,
    IngestSeedEventsRequest,
    IngestWeatherRequest,
    IngestionResponse,
    ReindexEventsRequest,
)


class IngestionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.kudago_client = KudaGoClient()
        self.openmeteo_client = OpenMeteoClient()
        self.event_repository = CityEventRepository(db)
        self.weather_repository = WeatherRepository(db)
        self.job_repository = IngestionJobRepository(db)
        self.event_indexer: QdrantEventIndexer | None = None

    def _get_event_indexer(self) -> QdrantEventIndexer:
        if self.event_indexer is not None:
            return self.event_indexer
        try:
            self.event_indexer = QdrantEventIndexer()
            return self.event_indexer
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Event indexer initialization failed: {exc}",
            )

    def ingest_events(self, payload: IngestEventsRequest) -> IngestionResponse:
        indexer = self._get_event_indexer()
        job = self.job_repository.create(source="kudago", entity_type="city_events")
        processed_count = 0
        try:
            city_name = self._resolve_city_name(payload.location)
            since_date = payload.actual_since or date.today()
            since_dt = datetime.combine(since_date, time.min)
            since_ts = int(since_dt.replace(tzinfo=UTC).timestamp())
            for page in range(1, payload.max_pages + 1):
                batch = self.kudago_client.get_events(
                    location=payload.location,
                    page=page,
                    page_size=payload.page_size,
                    actual_since=since_ts,
                    categories=payload.categories,
                )
                results = batch.get("results", [])
                if not results:
                    break
                for item in results:
                    start_at, end_at = self._extract_range(item.get("dates", []), since_ts)
                    category = (item.get("categories") or [None])[0]
                    venue_name = self._extract_venue_name(item)
                    district = self._extract_district(item)
                    popularity_score = self._estimate_popularity(category, item.get("title"))
                    latitude, longitude = self._extract_coordinates(item)
                    entity = self.event_repository.upsert(
                        source="kudago",
                        external_id=str(item.get("id")),
                        city=city_name,
                        title=item.get("title", "Untitled event"),
                        description=item.get("description"),
                        category=category,
                        venue_name=venue_name,
                        district=district,
                        popularity_score=popularity_score,
                        start_at=start_at,
                        end_at=end_at,
                        latitude=latitude,
                        longitude=longitude,
                        source_url=item.get("site_url"),
                        raw_payload=item,
                    )
                    chunks = indexer.chunk_text(
                        title=item.get("title", ""),
                        description=item.get("description"),
                    )
                    if chunks:
                        try:
                            indexer.delete_event_chunks(entity.id)
                            for chunk_text in chunks:
                                indexer.index_event_chunk(
                                    event_id=entity.id,
                                    chunk_text=chunk_text,
                                    payload={
                                        "source": "kudago",
                                        "city": city_name,
                                        "category": category,
                                        "district": district,
                                        "popularity_score": popularity_score,
                                        "source_url": item.get("site_url"),
                                        "event_start_at": start_at.isoformat() if start_at else None,
                                        "event_end_at": end_at.isoformat() if end_at else None,
                                        "geo": (
                                            {"lat": latitude, "lon": longitude}
                                            if latitude is not None and longitude is not None
                                            else None
                                        ),
                                    },
                                )
                        except Exception:
                            pass
                    processed_count += 1

            self.job_repository.mark_success(job_id=job.id, processed_count=processed_count)
            self.db.commit()
            return IngestionResponse(
                job_id=str(job.id),
                status="success",
                processed_count=processed_count,
            )
        except Exception as exc:
            self.job_repository.mark_failed(job_id=job.id, error_message=str(exc))
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"KudaGo ingestion failed: {exc}",
            )

    def ingest_seed_events(self, payload: IngestSeedEventsRequest) -> IngestionResponse:
        indexer = self._get_event_indexer()
        job = self.job_repository.create(source="local-seed", entity_type="city_events")
        processed_count = 0
        try:
            categories = ["concert", "festival", "theater", "exhibition", "education"]
            venues = [
                "City Hall",
                "Riverside Arena",
                "Central Park Stage",
                "Art Space Loft",
                "Tech Hub",
            ]
            lat_base, lon_base = self._city_coords(payload.city)

            for idx in range(payload.items_count):
                category = categories[idx % len(categories)]
                event_date = payload.start_date + timedelta(days=(idx % payload.days))
                start_at = datetime.combine(event_date, time(hour=18 if category == "concert" else 12))
                end_at = start_at + timedelta(hours=2)
                lat = lat_base + ((idx % 7) - 3) * 0.01
                lon = lon_base + ((idx % 9) - 4) * 0.01
                title = f"{category.title()} event #{idx + 1}"
                description = (
                    f"Seed dataset event for {payload.city}. Category: {category}. "
                    "Used for diploma event ingestion and filtering demos."
                )

                entity = self.event_repository.upsert(
                    source="local-seed",
                    external_id=f"{payload.city.lower()}-{idx + 1}",
                    city=payload.city,
                    title=title,
                    description=description,
                    category=category,
                    venue_name=venues[idx % len(venues)],
                    district=payload.district,
                    popularity_score=round(0.45 + (idx % 10) * 0.05, 2),
                    start_at=start_at,
                    end_at=end_at,
                    latitude=lat,
                    longitude=lon,
                    source_url=None,
                    raw_payload={"seed": True, "index": idx + 1},
                )
                chunk_text = f"{title} {description} {payload.city} {category}"
                try:
                    indexer.delete_event_chunks(entity.id)
                    for piece in indexer.chunk_text(title=title, description=description):
                        indexer.index_event_chunk(
                            event_id=entity.id,
                            chunk_text=piece,
                            payload={
                                "source": "local-seed",
                                "city": payload.city,
                                "category": category,
                                "district": payload.district,
                                "popularity_score": round(0.45 + (idx % 10) * 0.05, 2),
                                "event_start_at": start_at.isoformat(),
                                "event_end_at": end_at.isoformat(),
                                "geo": {"lat": lat, "lon": lon},
                            },
                        )
                except Exception:
                    pass
                processed_count += 1

            self.job_repository.mark_success(job_id=job.id, processed_count=processed_count)
            self.db.commit()
            return IngestionResponse(job_id=str(job.id), status="success", processed_count=processed_count)
        except Exception as exc:
            self.job_repository.mark_failed(job_id=job.id, error_message=str(exc))
            self.db.commit()
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Seed ingestion failed: {exc}")

    def reindex_events(self, payload: ReindexEventsRequest) -> IngestionResponse:
        indexer = self._get_event_indexer()
        job = self.job_repository.create(source="reindex", entity_type="event_chunks")
        processed_count = 0
        try:
            events = self.event_repository.list_for_reindex(
                city=payload.city,
                start_date=payload.start_date,
                limit=payload.limit,
            )
            for event in events:
                indexer.delete_event_chunks(event.id)
                chunks = indexer.chunk_text(event.title, event.description)
                for chunk in chunks:
                    indexer.index_event_chunk(
                        event_id=event.id,
                        chunk_text=chunk,
                        payload={
                            "source": event.source,
                            "city": event.city,
                            "category": event.category,
                            "district": event.district,
                            "popularity_score": event.popularity_score,
                            "source_url": event.source_url,
                            "event_start_at": event.start_at.isoformat() if event.start_at else None,
                            "event_end_at": event.end_at.isoformat() if event.end_at else None,
                            "geo": (
                                {"lat": event.latitude, "lon": event.longitude}
                                if event.latitude is not None and event.longitude is not None
                                else None
                            ),
                        },
                    )
                processed_count += 1

            self.job_repository.mark_success(job_id=job.id, processed_count=processed_count)
            self.db.commit()
            return IngestionResponse(job_id=str(job.id), status="success", processed_count=processed_count)
        except Exception as exc:
            self.job_repository.mark_failed(job_id=job.id, error_message=str(exc))
            self.db.commit()
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Reindex failed: {exc}")

    def ingest_weather(self, payload: IngestWeatherRequest) -> IngestionResponse:
        job = self.job_repository.create(source="open-meteo", entity_type="weather_data")
        processed_count = 0
        try:
            weather = self.openmeteo_client.get_daily_weather(
                latitude=payload.latitude,
                longitude=payload.longitude,
                date_from=payload.date_from.isoformat(),
                date_to=payload.date_to.isoformat(),
            )
            daily = weather.get("daily", {})
            dates = daily.get("time", [])
            temperature = daily.get("temperature_2m_mean", [])
            precipitation = daily.get("precipitation_sum", [])
            wind_speed = daily.get("windspeed_10m_max", [])
            weather_code = daily.get("weathercode", [])

            for index, weather_day in enumerate(dates):
                code = weather_code[index] if index < len(weather_code) else None
                description = self._weather_description(code)
                precip = precipitation[index] if index < len(precipitation) else None
                wind = wind_speed[index] if index < len(wind_speed) else None
                self.weather_repository.upsert(
                    city=payload.city,
                    weather_date=datetime.fromisoformat(weather_day).date(),
                    temperature_c=temperature[index] if index < len(temperature) else None,
                    precipitation_mm=precip,
                    wind_speed_mps=wind,
                    weather_description=description,
                    severe_weather_flag=self._is_severe_weather(code=code, precipitation_mm=precip, wind_speed_mps=wind),
                    source="open-meteo",
                )
                processed_count += 1

            self.job_repository.mark_success(job_id=job.id, processed_count=processed_count)
            self.db.commit()
            return IngestionResponse(
                job_id=str(job.id),
                status="success",
                processed_count=processed_count,
            )
        except Exception as exc:
            self.job_repository.mark_failed(job_id=job.id, error_message=str(exc))
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Open-Meteo ingestion failed: {exc}",
            )

    def _resolve_city_name(self, location_slug: str) -> str:
        locations = self.kudago_client.get_locations(lang="ru")
        for location in locations:
            if location.get("slug") == location_slug:
                return location.get("name", location_slug)
        return location_slug

    @staticmethod
    def _extract_venue_name(item: dict) -> str | None:
        place = item.get("place")
        if isinstance(place, dict):
            return place.get("title") or place.get("address")
        return None

    @staticmethod
    def _extract_district(item: dict) -> str | None:
        place = item.get("place")
        if isinstance(place, dict):
            return place.get("subway") or place.get("address")
        return None

    @staticmethod
    def _extract_coordinates(item: dict) -> tuple[float | None, float | None]:
        place = item.get("place")
        if isinstance(place, dict):
            coords = place.get("coords")
            if isinstance(coords, dict):
                return coords.get("lat"), coords.get("lon")
        return None, None

    @staticmethod
    def _estimate_popularity(category: str | None, title: str | None) -> float:
        base = {
            "concert": 0.85,
            "festival": 0.9,
            "party": 0.78,
            "theater": 0.72,
            "exhibition": 0.65,
            "education": 0.58,
        }.get((category or "").lower(), 0.6)
        if title and len(title) > 40:
            base += 0.03
        return min(round(base, 2), 1.0)

    @staticmethod
    def _city_coords(city: str) -> tuple[float, float]:
        mapping = {
            "москва": (55.7558, 37.6176),
            "казань": (55.7961, 49.1064),
            "санкт-петербург": (59.9343, 30.3351),
        }
        return mapping.get(city.lower(), (55.75, 37.61))

    @staticmethod
    def _extract_range(dates: list[dict], since_ts: int) -> tuple[datetime | None, datetime | None]:
        if not dates:
            return None, None

        candidates: list[dict] = []
        fallback: list[dict] = []

        for item in dates:
            start_ts = item.get("start")
            end_ts = item.get("end")
            if start_ts is None and end_ts is None:
                continue
            if (start_ts is not None and start_ts >= since_ts) or (end_ts is not None and end_ts >= since_ts):
                candidates.append(item)
            if start_ts is not None and start_ts > 0:
                fallback.append(item)

        selected = candidates[0] if candidates else (fallback[0] if fallback else dates[0])
        start_ts = selected.get("start")
        end_ts = selected.get("end")

        start_at = IngestionService._safe_ts_to_datetime(start_ts)
        end_at = IngestionService._safe_ts_to_datetime(end_ts)
        return start_at, end_at

    @staticmethod
    def _safe_ts_to_datetime(value: int | None) -> datetime | None:
        if value is None:
            return None
        try:
            if value <= 0 or value > 4102444800:
                return None
            return datetime.fromtimestamp(value, tz=UTC).replace(tzinfo=None)
        except (OverflowError, OSError, ValueError):
            return None

    @staticmethod
    def _is_severe_weather(code: int | None, precipitation_mm: float | None, wind_speed_mps: float | None) -> bool:
        severe_codes = {65, 67, 75, 82, 86, 95, 96, 99}
        if code in severe_codes:
            return True
        if precipitation_mm is not None and precipitation_mm >= 15:
            return True
        if wind_speed_mps is not None and wind_speed_mps >= 15:
            return True
        return False

    @staticmethod
    def _weather_description(code: int | None) -> str:
        mapping = {
            0: "clear sky",
            1: "mainly clear",
            2: "partly cloudy",
            3: "overcast",
            45: "fog",
            48: "depositing rime fog",
            51: "light drizzle",
            53: "moderate drizzle",
            55: "dense drizzle",
            61: "slight rain",
            63: "moderate rain",
            65: "heavy rain",
            71: "slight snow",
            73: "moderate snow",
            75: "heavy snow",
            80: "slight rain showers",
            81: "moderate rain showers",
            82: "violent rain showers",
            95: "thunderstorm",
            96: "thunderstorm with hail",
            99: "severe thunderstorm with hail",
        }
        if code is None:
            return "unknown"
        return mapping.get(code, "unknown")
