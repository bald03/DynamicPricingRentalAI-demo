from __future__ import annotations

import logging
from datetime import date, timedelta

try:
    from apscheduler.schedulers.background import BackgroundScheduler
except ModuleNotFoundError:
    BackgroundScheduler = None

from app.core.config import settings
from app.db.session import SessionLocal
from app.schemas.ingestion import IngestEventsRequest, IngestWeatherRequest, ReindexEventsRequest
from app.services.ingestion_service import IngestionService

logger = logging.getLogger(__name__)


class AppScheduler:
    def __init__(self) -> None:
        self.scheduler = BackgroundScheduler(timezone=settings.scheduler_timezone) if BackgroundScheduler else None
        self.started = False

    def start(self) -> None:
        if not settings.scheduler_enabled or self.started or self.scheduler is None:
            if settings.scheduler_enabled and self.scheduler is None:
                logger.warning("Scheduler is enabled in config, but APScheduler is not installed")
            return

        self._register_jobs()
        self.scheduler.start()
        self.started = True
        logger.info("Background scheduler started")

    def shutdown(self) -> None:
        if not self.started or self.scheduler is None:
            return
        self.scheduler.shutdown(wait=False)
        self.started = False
        logger.info("Background scheduler stopped")

    def status(self) -> dict[str, object]:
        return {
            "enabled": settings.scheduler_enabled,
            "started": self.started,
            "dependency_installed": self.scheduler is not None,
            "jobs": [job.id for job in self.scheduler.get_jobs()] if self.scheduler is not None else [],
        }

    def _register_jobs(self) -> None:
        if self.scheduler is None:
            return
        if settings.scheduler_events_enabled:
            self.scheduler.add_job(
                self._run_events_ingestion,
                "interval",
                minutes=settings.scheduler_events_interval_minutes,
                id="events_ingestion",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )

        if settings.scheduler_weather_enabled:
            self.scheduler.add_job(
                self._run_weather_ingestion,
                "interval",
                minutes=settings.scheduler_weather_interval_minutes,
                id="weather_ingestion",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )

        if settings.scheduler_reindex_enabled:
            self.scheduler.add_job(
                self._run_events_reindex,
                "interval",
                minutes=settings.scheduler_reindex_interval_minutes,
                id="events_reindex",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )

    def _run_events_ingestion(self) -> None:
        today = date.today() - timedelta(days=settings.scheduler_events_actual_since_days)
        payload = IngestEventsRequest(
            location=settings.scheduler_events_location,
            page_size=settings.scheduler_events_page_size,
            max_pages=settings.scheduler_events_max_pages,
            actual_since=today,
            categories=[],
        )
        self._run_job("scheduled events ingestion", lambda service: service.ingest_events(payload))

    def _run_weather_ingestion(self) -> None:
        start_date = date.today() + timedelta(days=1)
        end_date = start_date + timedelta(days=max(settings.scheduler_weather_forecast_days - 1, 0))
        payload = IngestWeatherRequest(
            city=settings.scheduler_weather_city,
            latitude=settings.scheduler_weather_latitude,
            longitude=settings.scheduler_weather_longitude,
            date_from=start_date,
            date_to=end_date,
        )
        self._run_job("scheduled weather ingestion", lambda service: service.ingest_weather(payload))

    def _run_events_reindex(self) -> None:
        payload = ReindexEventsRequest(
            city=settings.scheduler_reindex_city,
            start_date=date.today(),
            limit=settings.scheduler_reindex_limit,
        )
        self._run_job("scheduled events reindex", lambda service: service.reindex_events(payload))

    @staticmethod
    def _run_job(job_name: str, operation) -> None:
        db = SessionLocal()
        try:
            service = IngestionService(db)
            result = operation(service)
            logger.info("%s completed: %s", job_name, result)
        except Exception as exc:
            logger.exception("%s failed: %s", job_name, exc)
        finally:
            db.close()


app_scheduler = AppScheduler()
