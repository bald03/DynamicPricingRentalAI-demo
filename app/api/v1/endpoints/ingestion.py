from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.ingestion import (
    IngestEventsRequest,
    IngestSeedEventsRequest,
    IngestWeatherRequest,
    IngestionResponse,
    ReindexEventsRequest,
)
from app.services.ingestion_service import IngestionService

router = APIRouter()


@router.post("/events", response_model=IngestionResponse)
def ingest_events(payload: IngestEventsRequest, db: Session = Depends(get_db)) -> IngestionResponse:
    service = IngestionService(db)
    return service.ingest_events(payload)


@router.post("/weather", response_model=IngestionResponse)
def ingest_weather(payload: IngestWeatherRequest, db: Session = Depends(get_db)) -> IngestionResponse:
    service = IngestionService(db)
    return service.ingest_weather(payload)


@router.post("/events/seed", response_model=IngestionResponse)
def ingest_seed_events(payload: IngestSeedEventsRequest, db: Session = Depends(get_db)) -> IngestionResponse:
    service = IngestionService(db)
    return service.ingest_seed_events(payload)


@router.post("/events/reindex", response_model=IngestionResponse)
def reindex_events(payload: ReindexEventsRequest, db: Session = Depends(get_db)) -> IngestionResponse:
    service = IngestionService(db)
    return service.reindex_events(payload)
